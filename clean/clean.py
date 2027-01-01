"""Original osTicket systems without the plugin, for tests and the demo. Needs Docker.

    python clean/clean.py up 1.18.5
    python clean/clean.py down 1.18.5

The images are built by ``docker/stand.py up <version>`` of adapter-osticket. Every Docker object
has the prefix ``saf-ost-clean-``; nothing else is touched.
"""

from __future__ import annotations

import argparse
import getpass
import json
import os
import secrets
import subprocess
import sys
import tempfile
import tomllib
from pathlib import Path
from typing import IO

HERE = Path(__file__).resolve().parent
RUN = HERE / ".run"
VERSIONS = tomllib.loads((HERE / "versions.toml").read_text(encoding="utf-8"))
WEB = "/var/www/html"
SERVER = "/opt/support-agent"


class InUseError(RuntimeError):
    """Another run uses this system now. Nothing was touched."""


class CleanError(RuntimeError):
    """What went wrong, for the person at the keyboard."""


def docker(*command: str, stdin: str | None = None, timeout: int = 300) -> str:
    done = _docker(*command, stdin=stdin, timeout=timeout)
    if done.returncode != 0:
        # The command itself can hold a password, so only its beginning is named.
        raise CleanError(f"docker {command[0]}: {(done.stderr or done.stdout)[-2000:]}")
    return done.stdout


def _docker(
    *command: str, stdin: str | None = None, timeout: int = 300
) -> subprocess.CompletedProcess[str]:
    env = {name: value for name, value in os.environ.items() if not name.startswith("OST_")}
    return subprocess.run(
        ["docker", *command],
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        env=env,
        input=stdin,
        timeout=timeout,
        check=False,
    )


def locked(file: Path) -> IO[str] | None:
    """Held until this program ends, however it ends. None: another one holds it."""
    stream = file.open("w", encoding="utf-8")
    try:
        if sys.platform == "win32":
            import msvcrt

            msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl

            fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        stream.close()
        return None
    return stream


class CleanOsTicket:
    """One original osTicket with its database. ``name`` keeps tests and demo apart; "nginx" is a
    test with another web server."""

    def __init__(self, version: str, name: str = "test") -> None:
        spec = VERSIONS["versions"][version]
        self.version = version
        self.port = int(spec["ports"][name])
        self.url = f"http://127.0.0.1:{self.port}"
        self.project = f"saf-ost-clean-{name}-{version.replace('.', '-')}"
        self.env_file = RUN / f"{name}-{version}.env"
        self._lock: IO[str] | None = None
        self._web = "nginx" if name == "nginx" else "apache"
        image = "nginx" if name == "nginx" else "server"
        self._images = {
            "OST_IMAGE": f"saf-ost-clean-{image}:{version}",
            "OST_MARIADB_IMAGE": spec["mariadb_image"],
            "OST_MAILPIT_IMAGE": VERSIONS["mailpit_image"],
        }

    def up(self) -> None:
        original = f"saf-ost-osticket:{self.version}"
        if _docker("image", "inspect", original).returncode != 0:
            raise CleanError(
                f"the image of osTicket {self.version} is missing; build it once with"
                f" 'python docker/stand.py up {self.version}' in adapter-osticket"
            )
        self._take()
        if self.exists():
            raise CleanError(f"{self.project} exists already; remove it with 'down'")
        docker(
            *("build", "--quiet", "--build-arg", f"BASE={original}", "--target", self._web),
            *("--tag", self._images["OST_IMAGE"], "--file", str(HERE / "server.Dockerfile")),
            str(HERE),
        )
        RUN.mkdir(exist_ok=True)
        values = {
            **self._images,
            "OST_SERVE": "serve-nginx" if self._web == "nginx" else "apache2-foreground",
            "OST_WEB_PORT": str(self.port),
            "OST_ADMIN_PASSWORD": secrets.token_urlsafe(18),
            "OST_DB_PASSWORD": secrets.token_urlsafe(18),
        }
        self.env_file.touch(mode=0o600)
        self.env_file.write_text("".join(f"{k}={v}\n" for k, v in values.items()), "utf-8")
        self.compose("up", "--detach", "--wait", "--wait-timeout", "240")

    def down(self) -> None:
        self._must_be_ours()
        if self.exists():
            words = ("down", "--volumes", "--remove-orphans", "--timeout", "3")
            docker("compose", "--project-name", self.project, *words)  # needs no file
        self.env_file.unlink(missing_ok=True)

    def exists(self) -> bool:
        label = f"label=com.docker.compose.project={self.project}"
        return bool(docker("ps", "--all", "--quiet", "--filter", label).strip())

    def remove_own(self) -> None:
        """Before a run: takes the system for this program, and removes what a stopped run left."""
        self._take()
        self.down()

    def _take(self) -> None:
        """All folders of one user share the lock, because Docker knows each name once."""
        if self._lock is None:
            name = f"{self.project}-{getpass.getuser()}.lock"
            self._lock = locked(Path(tempfile.gettempdir(), name))
        if self._lock is None:
            raise InUseError(f"{self.project} is used by another run now. Wait until it has ended")

    def _must_be_ours(self) -> None:
        label = '{{.Label "com.docker.compose.project.working_dir"}}'
        of_project = f"label=com.docker.compose.project={self.project}"
        folders = docker("ps", "--all", "--filter", of_project, "--format", label).split("\n")
        strange = {folder for folder in folders if folder and Path(folder).resolve() != HERE}
        if strange:
            raise CleanError(
                f"{self.project} belongs to another folder: {', '.join(sorted(strange))}. Wait"
                " until the run there has ended, or remove it there with 'down'"
            )

    def compose(self, *command: str) -> str:
        return docker(
            *("compose", "--project-name", self.project, "--env-file", str(self.env_file)),
            *("--file", str(HERE / "compose.yaml"), *command),
        )

    # ------------------------------------------------------------------ as an administrator

    def upload(self, folder: Path) -> None:
        """Copies the files for the server, as an administrator does with scp."""
        self.compose("exec", "-T", "osticket", "rm", "-rf", SERVER)
        self.compose("cp", str(folder), f"osticket:{SERVER}")

    def setup(self, *words: str) -> subprocess.CompletedProcess[str]:
        """Runs the script for the server. The answer is not checked."""
        return _docker(
            *("compose", "--project-name", self.project, "--env-file", str(self.env_file)),
            *("--file", str(HERE / "compose.yaml"), "exec", "-T", "osticket"),
            *("php", f"{SERVER}/setup.php", *words, "--web-root", WEB),
            stdin="",
        )

    def shell(self, script: str) -> str:
        return self.compose("exec", "-T", "osticket", "sh", "-c", script)

    def open_ssh(self, public_key: str) -> None:
        """The administrator may sign in with this key, and with nothing else."""
        self.compose(
            "exec",
            "-T",
            "osticket",
            "sh",
            "-c",
            'echo "$1" >/root/.ssh/authorized_keys',
            "sh",
            public_key,
        )
        self.compose(
            "exec", "-d", "osticket", "/usr/sbin/sshd", "-D", "-o", "PasswordAuthentication=no"
        )

    def address_of_callers(self) -> str:
        """From where osTicket sees requests of this computer."""
        return self.shell("getent hosts gateway").split()[0]

    def rows(self, sql: str) -> list[list[str]]:
        """Reads the database, to check what the setup left there. Tests only."""
        client = 'MYSQL_PWD="$MARIADB_PASSWORD" exec mariadb -u osticket -N -B osticket -e "$1"'
        out = self.compose("exec", "-T", "db", "sh", "-c", client, "sh", sql)
        return [line.split("\t") for line in out.splitlines()]

    def php(self, code: str, *arguments: str) -> object:
        """Runs PHP inside osTicket and returns the JSON it prints. Tests and demo only."""
        begin = (
            "<?php error_reporting(0); chdir('/var/www/html'); $_SERVER['REMOTE_ADDR']='127.0.0.1';"
            "$_SERVER['HTTP_HOST']='localhost'; $_SERVER['REQUEST_METHOD']='GET';"
            "require 'main.inc.php'; require_once INCLUDE_DIR.'class.ticket.php';\n"
        )
        out = docker(
            *("compose", "--project-name", self.project, "--env-file", str(self.env_file)),
            *("--file", str(HERE / "compose.yaml"), "exec", "-T", "osticket"),
            *("php", "--", *arguments),
            stdin=begin + code,
        )
        return json.loads(out.strip().splitlines()[-1])


def main() -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("command", choices=("up", "down"))
    parser.add_argument("version", choices=tuple(VERSIONS["versions"]))
    parser.add_argument("--name", default="test", help="test, demo or nginx")
    options = parser.parse_args()
    if options.name not in VERSIONS["versions"][options.version]["ports"]:
        parser.error(f"there is no system '{options.name}' with osTicket {options.version}")
    system = CleanOsTicket(options.version, options.name)
    try:
        if options.command == "up":
            system.up()
            print(f"osTicket {options.version} without the plugin: {system.url}/scp/")
        else:
            system.remove_own()
            print("removed")
    except (CleanError, InUseError) as error:
        print(f"clean: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
