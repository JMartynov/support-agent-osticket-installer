"""install.ps1 on this Windows, in a temporary folder with a space in its name. Needs the internet.

python -m pytest -m installer tests/test_install_windows.py
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from collections.abc import Callable, Iterator, Mapping
from pathlib import Path

import pytest

from computer import Done
from world import fails, problems, works

pytestmark = [
    pytest.mark.installer,
    pytest.mark.skipif(sys.platform != "win32", reason="needs Windows"),
]
Run = Callable[..., Done]


def start(words: list[str], env: Mapping[str, str]) -> Done:
    own = {k: v for k, v in os.environ.items() if not k.upper().startswith(("UV_", "SUPPORT_"))}
    done = subprocess.run(
        words, env={**own, **env}, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT, timeout=600, check=False,
    )  # fmt: skip
    text = done.stdout.decode("utf-8", "replace").replace("\r\n", "\n")
    return Done(done.returncode, text)


@pytest.fixture(scope="module")
def home(tmp_path_factory: pytest.TempPathFactory) -> Iterator[Path]:
    folder = tmp_path_factory.mktemp("home") / "Mia Müller" / "support-agent"
    yield folder
    shutil.rmtree(folder, ignore_errors=True)


@pytest.fixture
def install(package: Path, home: Path) -> Run:
    def run(*words: str, source: Path = package, **env: str) -> Done:
        script = str(source / "install.ps1")
        command = ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", script]
        return start([*command, *words], {"SUPPORT_AGENT_HOME": str(home), **env})

    return run


def test_it_only_looks(install: Run, home: Path) -> None:
    assert "Everything is ready. Next: powershell" in works(install("-Check"))
    assert not (home / "app").exists()


@pytest.mark.parametrize("name", ["README.md", "SHA256SUMS"])
def test_a_damaged_package(
    install: Run, package: Path, home: Path, tmp_path: Path, name: str
) -> None:
    copy = tmp_path / "package"
    shutil.copytree(package, copy)
    (copy / name).unlink()

    found = problems(fails(install("-NoSetup", source=copy)))

    assert any(name in text and "Unpack the package" in found[text] for text in found), found
    assert not (home / "app").exists()


def test_a_folder_that_cannot_be_written(install: Run) -> None:
    text = fails(install("-NoSetup", SUPPORT_AGENT_HOME=r"Q:\nowhere"))

    assert "cannot be written" in text and "Choose another folder" in text


def test_no_internet(install: Run, home: Path) -> None:
    found = problems(fails(install("-NoSetup", HTTPS_PROXY="http://127.0.0.1:9")))

    assert len(found) == 3 and all("HTTPS_PROXY" in advice for advice in found.values())
    assert not (home / "app").exists()


def test_python_cannot_be_loaded(install: Run) -> None:
    text = fails(install("-NoSetup", UV_PYTHON_INSTALL_MIRROR="https://127.0.0.1:9"))

    assert "ok  The helper program uv" in text
    assert 'only for this program" was not reached' in text


def test_packages_cannot_be_loaded(install: Run) -> None:
    text = fails(install("-NoSetup", UV_DEFAULT_INDEX="https://127.0.0.1:9/simple"))

    assert 'fit together" was not reached' in text


def test_it_goes_on_where_it_stopped(install: Run, home: Path) -> None:
    text = works(install("-NoSetup"))

    assert text.count("(already there)") == 2
    program = str(home / "support-agent.cmd")
    assert "doctor --fix" in works(start([program, "--help"], {}))
    assert "nothing is set up yet" in fails(start([program, "doctor"], {}))


def test_the_program_runs_while_it_is_installed_again(install: Run, home: Path) -> None:
    python = home / "app/venv/Scripts/python.exe"
    with subprocess.Popen([str(python), "-c", "input()"], stdin=subprocess.PIPE) as running:
        try:
            found = problems(fails(install("-NoSetup")))
        finally:
            running.kill()

    assert any("is running" in text and "Close Claude" in found[text] for text in found), found


def test_files_of_the_program_are_gone(install: Run, home: Path) -> None:
    shutil.rmtree(home / "app/venv/Lib/site-packages/saf_setup")

    text = fails(start([str(home / "support-agent.cmd"), "doctor"], {}))

    assert "files of the program are missing" in text and "install it again" in text
    works(install("-NoSetup"))


def test_the_log_has_each_step(home: Path) -> None:
    log = (home / "install.log").read_text(encoding="utf-8-sig", errors="replace")

    for word in ("problem: package", "stopped: python", "step packages done"):
        assert word in log
