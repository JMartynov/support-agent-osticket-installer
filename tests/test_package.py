"""The built package and its scripts, without Docker and without the internet."""

from __future__ import annotations

import hashlib
import re
from pathlib import Path

import pytest

import build

SCRIPTS = ("install.sh", "install.ps1")


@pytest.fixture(params=SCRIPTS)
def script(request: pytest.FixtureRequest, tmp_path: Path) -> str:
    build.fill(build.HERE / "install" / request.param, tmp_path / request.param)
    return Path(tmp_path / request.param).read_text(encoding="utf-8")


def test_scripts_load_one_fixed_version_and_check_it(script: str) -> None:
    uv = build.SOURCES["uv"]
    assert not re.search(r"@[A-Z_0-9]+@", script)
    assert uv["version"] in script
    assert any(uv[name] in script for name in uv if name.startswith("SUM_"))
    loads = re.findall(r"^.*(?:load |-Uri )\"(https?://[\w./-]+)", script, re.MULTILINE)
    assert loads and all(url.startswith("https://github.com/astral-sh/uv/") for url in loads)


def test_scripts_run_nothing_from_the_internet_directly(script: str) -> None:
    assert not re.search(r"\|\s*(sh|bash|iex)\b|Invoke-Expression|latest", script)


def test_scripts_are_readable_for_old_shells(script: str) -> None:
    """PowerShell 5.1 reads a file without BOM as ANSI: other letters would be damaged."""
    assert script.isascii()


def test_scripts_name_their_helpdesk(script: str) -> None:
    """Another helpdesk can be installed in the same folder; then a bare "setup" stops."""
    calls = [line for line in script.splitlines() if re.search(r"start\S* setup", line, re.I)]
    assert len(calls) == 2
    assert all("setup --helpdesk osticket" in line for line in calls)


def test_an_unknown_value_stops_the_build(tmp_path: Path) -> None:
    (tmp_path / "in.sh").write_text("x=@NOT_THERE@", encoding="utf-8")
    with pytest.raises(build.BuildError, match="NOT_THERE"):
        build.fill(tmp_path / "in.sh", tmp_path / "out.sh")


def test_every_foreign_package_has_a_version_and_checksums() -> None:
    text = build.LOCK.read_text(encoding="utf-8")
    entries = [e for e in re.split(r"\n(?=\S)", text.strip()) if not e.startswith("#")]
    assert len(entries) > 20
    assert all("==" in entry and "--hash=sha256:" in entry for entry in entries)
    assert not [entry for entry in entries if entry.startswith("saf-")]


def test_the_sources_are_fixed_commits() -> None:
    commits = build.SOURCES["projects"].values()
    assert all(re.fullmatch(r"[0-9a-f]{40}", commit) for commit in commits)


def test_the_built_package_is_complete(package: Path) -> None:
    lines = (package / "SHA256SUMS").read_text(encoding="utf-8").splitlines()
    named = {name: checksum for checksum, name in (line.split("  ", 1) for line in lines)}
    files = {
        file.relative_to(package).as_posix(): hashlib.sha256(file.read_bytes()).hexdigest()
        for file in package.rglob("*")
        if file.is_file() and file.name != "SHA256SUMS"
    }
    assert named == files
    assert {"install.sh", "install.ps1", "README.md", "ERRORS.md", "LICENSE", "LICENSES.md"} <= set(
        files
    )
    assert {"server/setup.php", "server/LICENSE", "server/ai-bridge/plugin.php"} <= set(files)
    assert not [name for name in files if "dev-only" in name or name.endswith(".log")]
