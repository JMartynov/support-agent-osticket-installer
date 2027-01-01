"""Builds the package that an administrator gets: one folder, and the same as a zip file.

    python build.py                    from the commits in sources.toml
    python build.py --folder PATH      from checkouts in PATH as they are, for development
    python build.py --lock             also look up the packages of others again (third-party.txt)

Needs git and uv. The package holds no key and no address.
"""

from __future__ import annotations

import argparse
import hashlib
import os
import re
import shutil
import subprocess
import sys
import tempfile
import tomllib
from collections.abc import Sequence
from pathlib import Path

HERE = Path(__file__).resolve().parent
SOURCES = tomllib.loads((HERE / "sources.toml").read_text(encoding="utf-8"))
LOCK = HERE / "third-party.txt"
DIST = HERE / "dist"
NAME = "support-agent-osticket"
OWNER = "https://github.com/JMartynov"
CORE = tuple(
    f"support-agent-core/packages/{p}"
    for p in ("adapter-sdk", "storage-sqlite", "core", "mcp-server", "setup")
)
WHEELS = (*CORE, "adapter-osticket")
PLUGIN = "osticket-ai-bridge/include/plugins/ai-bridge"


class BuildError(RuntimeError):
    """What went wrong, for the person at the keyboard."""


def run(command: Sequence[str], folder: Path = HERE) -> str:
    env = {name: value for name, value in os.environ.items() if name != "VIRTUAL_ENV"}
    done = subprocess.run(
        command, cwd=folder, env=env, capture_output=True, encoding="utf-8", check=False
    )
    if done.returncode != 0:
        raise BuildError(f"{' '.join(command[:4])} failed:\n{done.stderr[-2000:]}")
    return done.stdout


def uv() -> list[str]:
    return ["uv"] if shutil.which("uv") else [sys.executable, "-m", "uv"]


def checkout(into: Path) -> Path:
    for name, commit in SOURCES["projects"].items():
        run(["git", "clone", "--quiet", "--no-checkout", f"{OWNER}/{name}", str(into / name)])
        run(["git", "checkout", "--quiet", "--detach", commit], into / name)
    return into


def lock(packages: Path) -> None:
    """All packages of others with their checksums, for every system."""
    wheels = [f"./{wheel.name}" for wheel in sorted(packages.glob("*.whl"))]
    (packages / "wheels.in").write_text("\n".join(wheels) + "\n", encoding="utf-8")
    text = run(
        [*uv(), "pip", "compile", "--quiet", "--universal", "--generate-hashes", "--no-header"]
        + ["--no-annotate", "--python-version", SOURCES["python"], "wheels.in"],
        packages,
    )
    (packages / "wheels.in").unlink()
    entries = re.split(r"\n(?=\S)", text.strip())
    others = [entry for entry in entries if re.match(r"[a-z0-9._-]+(\[[^\]]*\])?==", entry)]
    head = "# Packages of others with checksums. Made by: python build.py --lock\n"
    LOCK.write_text(head + "\n".join(others) + "\n", encoding="utf-8", newline="\n")


def fill(source: Path, target: Path) -> None:
    text = source.read_text(encoding="utf-8")
    values = {**SOURCES["uv"], "UV_VERSION": SOURCES["uv"]["version"], "PYTHON": SOURCES["python"]}
    values["HELPDESK"] = SOURCES["helpdesk"]
    for name, value in values.items():
        text = text.replace(f"@{name}@", value)
    if left := re.findall(r"@[A-Z_0-9]+@", text):
        raise BuildError(f"{source.name} has a value that sources.toml does not name: {left[0]}")
    target.write_text(text, encoding="utf-8", newline="\n")


def server_part(projects: Path, target: Path) -> None:
    """The files for the osTicket server. GPL-2.0, therefore apart and with its licence."""
    skipped = shutil.ignore_patterns("dev-only", ".*")
    shutil.copytree(projects / PLUGIN, target / "ai-bridge", ignore=skipped)
    shutil.copytree(
        projects / "osticket-ai-bridge/installer", target, dirs_exist_ok=True, ignore=skipped
    )
    shutil.copy(projects / "osticket-ai-bridge/LICENSE", target)


def build(projects: Path, *, new_lock: bool) -> Path:
    target = DIST / f"{NAME}-{SOURCES['version']}"
    shutil.rmtree(target, ignore_errors=True)
    packages = target / "packages"
    packages.mkdir(parents=True)
    for wheel in WHEELS:
        run([*uv(), "build", "--quiet", "--wheel", "-o", str(packages), str(projects / wheel)])
    (packages / ".gitignore").unlink(missing_ok=True)
    if new_lock:
        lock(packages)
    shutil.copy(LOCK, target)
    server_part(projects, target / "server")
    for name in ("install.sh", "install.ps1"):
        fill(HERE / "install" / name, target / name)
    shutil.copy(HERE / "install/README.md", target)
    shutil.copy(HERE / "install/LICENSES.md", target)
    # The same guide, but the package has its own README.
    guide = (HERE / "docs/ERRORS.md").read_text(encoding="utf-8")
    guide = guide.replace("../README.md#without-ssh", "README.md#2-only-if-there-is-no-ssh")
    (target / "ERRORS.md").write_text(guide, encoding="utf-8", newline="\n")
    shutil.copy(HERE / "LICENSE", target)
    files = sorted(path for path in target.rglob("*") if path.is_file())
    sums = (
        f"{hashlib.sha256(f.read_bytes()).hexdigest()}  {f.relative_to(target).as_posix()}\n"
        for f in files
    )
    (target / "SHA256SUMS").write_text("".join(sums), encoding="utf-8", newline="\n")
    shutil.make_archive(str(target), "zip", DIST, target.name)
    return target


def main() -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--folder", type=Path)
    parser.add_argument("--lock", action="store_true")
    options = parser.parse_args()
    try:
        if options.folder:
            target = build(options.folder.resolve(), new_lock=options.lock)
        else:
            with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
                target = build(checkout(Path(folder)), new_lock=options.lock)
    except BuildError as error:
        print(f"build: {error}", file=sys.stderr)
        return 1
    print(f"{target}\n{target}.zip")
    return 0


if __name__ == "__main__":
    sys.exit(main())
