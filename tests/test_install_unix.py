"""install.sh with every condition missing once, and the whole way with nothing missing.

On Linux and macOS it runs on this computer in a temporary folder. On Windows it runs in Docker, on
the empty Ubuntu of the clean systems. Faults are made with small programs of the same name that
stand first in PATH. Needs the internet.

    python -m pytest -m installer tests/test_install_unix.py
"""

from __future__ import annotations

import os
import subprocess
import sys
from collections.abc import Iterator, Mapping
from pathlib import Path
from typing import Protocol

import pytest

from clean import HERE, docker
from computer import IMAGE, Done
from world import fails, problems, works

pytestmark = pytest.mark.installer
NAME = "saf-ost-clean-installer"


class Shell(Protocol):
    def __call__(self, script: str, env: Mapping[str, str] | None = None) -> Done: ...


@pytest.fixture(scope="module")
def shell(package: Path, tmp_path_factory: pytest.TempPathFactory) -> Iterator[Shell]:
    """Runs a script in an empty folder; the package is next to it in "package"."""
    if sys.platform != "win32":
        folder = tmp_path_factory.mktemp("computer")
        (folder / "package").symlink_to(package)
        prefix: list[str] = ["sh", "-c"]
        clean = {k: v for k, v in os.environ.items() if not k.startswith(("UV_", "SUPPORT_"))}

        def here(script: str, env: Mapping[str, str] | None = None) -> Done:
            own = {**clean, "HOME": str(folder), **(env or {})}
            done = subprocess.run(
                [*prefix, script], cwd=folder, env=own, stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=600, check=False,
            )  # fmt: skip
            return Done(done.returncode, done.stdout.decode("utf-8", "replace"))

        yield here
        return
    file = str(HERE / "computer.Dockerfile")
    docker("build", "--quiet", "--tag", IMAGE, "--file", file, str(HERE))
    if docker("ps", "--all", "--quiet", "--filter", f"name=^{NAME}$").strip():
        docker("rm", "--force", NAME)
    mount = f"{package}:/home/person/package:ro"
    docker("run", "--detach", "--init", "--name", NAME, "--volume", mount, IMAGE, "sleep", "3600")

    def there(script: str, env: Mapping[str, str] | None = None) -> Done:
        words = [w for name, value in (env or {}).items() for w in ("--env", f"{name}={value}")]
        done = subprocess.run(
            ["docker", "exec", *words, NAME, "sh", "-c", script],
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=600, check=False,
        )  # fmt: skip
        return Done(done.returncode, done.stdout.decode("utf-8", "replace"))

    yield there
    docker("rm", "--force", NAME)


def fake(name: str, body: str) -> str:
    """A program that takes the place of a real one for the rest of the script."""
    return (
        f"rm -rf fake; mkdir fake && printf '%s\\n' '#!/bin/sh' '{body}' >fake/{name}"
        f' && chmod 755 fake/{name} && PATH="$PWD/fake:$PATH" && export PATH; '
    )


INSTALL = "sh package/install.sh --no-setup"
CURL_REFUSES = 'case "$*" in *pypi.org*) exit 60;; esac'
# what is broken, what is said, what to do
FAULTS = {
    "system": (fake("uname", "echo Plan9"), "kind of computer is not supported", "Use Windows"),
    "musl": (fake("ls", "exit 0"), "uses musl", "glibc"),
    "root": (fake("id", "echo 0"), "runs as root", "without sudo"),
    "space": (
        fake("df", "echo x; echo x 9 9 12 9 9"),
        "Only 12 MB are free",
        "another disk: SUPPORT_AGENT_HOME",
    ),
    "folder": ("export SUPPORT_AGENT_HOME=/nowhere/a; ", "cannot be written", "another folder"),
    "tools": (
        "mkdir -p few && for t in sh dirname uname ls id mkdir df awk date tar; do"
        ' ln -sf "$(command -v $t)" few/$t; done; PATH="$PWD/few"; export PATH; ',
        "Basic programs are missing: gzip curl",
        "curl",
    ),
    "package": (
        "rm -rf other && cp -RL package other && echo >>other/README.md && package=other; ",
        "damaged or were changed",
        "Unpack the package again",
    ),
    "list of the package": (
        "rm -rf other && cp -RL package other && rm other/SHA256SUMS && package=other; ",
        "damaged or were changed",
        "Unpack the package again",
    ),
    "reach": (
        "export HTTPS_PROXY=http://127.0.0.1:9; ",
        "github.com cannot be reached",
        "HTTPS_PROXY",
    ),
    "certificate": (
        fake("curl", CURL_REFUSES),
        "certificate of pypi.org is not trusted",
        "SSL_CERT_FILE",
    ),
}


@pytest.mark.parametrize("code", FAULTS)
def test_a_missing_condition_stops_before_the_first_step(shell: Shell, code: str) -> None:
    broken, what, advice = FAULTS[code]
    script = f"{broken} sh ${{package:-package}}/install.sh --no-setup"

    text = fails(shell(script))

    found = problems(text)
    assert any(what in item and advice in found[item] for item in found), text
    assert "nothing was installed" in text
    assert shell("ls support-agent/app").code != 0


def test_an_unknown_option(shell: Shell) -> None:
    assert "not understood: --fast" in fails(shell("sh package/install.sh --fast"))


def test_a_changed_download_is_never_unpacked(shell: Shell) -> None:
    body = 'for a; do case "$p" in -o) echo changed >"$a";; esac; p="$a"; done'

    text = fails(shell(fake("curl", body) + INSTALL))

    assert "uv" in text and "Next: Check the internet connection. Then run this again" in text
    assert "wrong checksum" in shell("cat support-agent/install.log").text
    assert shell("ls support-agent/app/bin/uv").code != 0


def test_it_only_looks(shell: Shell) -> None:
    text = works(shell("sh package/install.sh --check"))

    assert "Everything is ready. Next: sh " in text
    assert shell("ls support-agent/app/bin/uv").code != 0


def test_python_cannot_be_loaded(shell: Shell) -> None:
    text = fails(shell(INSTALL, {"UV_PYTHON_INSTALL_MIRROR": "https://127.0.0.1:9"}))

    assert "ok  The helper program uv" in text
    assert '"Python 3.13 is installed, only for this program" was not reached' in text


def test_packages_cannot_be_loaded(shell: Shell) -> None:
    text = fails(shell(INSTALL, {"UV_DEFAULT_INDEX": "https://127.0.0.1:9/simple"}))

    assert "ok  Python 3.13 is installed" in text
    assert '"All packages are installed and fit together" was not reached' in text


def test_it_goes_on_where_it_stopped(shell: Shell) -> None:
    text = works(shell(INSTALL))

    assert text.count("(already there)") == 2
    assert "Next: " in text and "support-agent setup" in text
    assert "support-agent doctor --fix" in works(shell("support-agent/support-agent --help"))
    assert "nothing is set up yet" in fails(shell("support-agent/support-agent doctor"))


def test_the_program_cannot_be_made(shell: Shell) -> None:
    shell("mv support-agent/support-agent kept && mkdir support-agent/support-agent")

    text = fails(shell(INSTALL))

    assert '"The program starts" was not reached' in text and "Send the log" in text
    shell("rmdir support-agent/support-agent && mv kept support-agent/support-agent")


def test_files_of_the_program_are_gone(shell: Shell) -> None:
    shell("rm -rf support-agent/app/venv/lib/python*/site-packages/saf_setup")

    text = fails(shell("support-agent/support-agent doctor"))

    assert "files of the program are missing" in text and "install it again" in text
    works(shell(INSTALL))


def test_the_log_has_each_step_and_no_address(shell: Shell) -> None:
    log = shell("cat support-agent/install.log").text

    for word in (
        "problem: root",
        "stopped: preconditions",
        "step packages done",
        "stopped: python",
    ):
        assert word in log
