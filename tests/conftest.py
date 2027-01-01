from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

import pytest

import build
from clean import VERSIONS, CleanOsTicket
from computer import Computer
from world import SUBJECT, World

MAKE_TICKET = """
$errors = array();
$ticket = Ticket::create(array('name' => 'FAKE Mia', 'email' => 'mia@example.org', 'topicId' => 1,
    'subject' => $argv[1], 'message' => 'The app does not connect any more.', 'source' => 'API'),
    $errors, 'api', false, false);
echo json_encode($ticket ? $ticket->getId() : $errors);
"""


@pytest.fixture(scope="session")
def package() -> Path:
    folder = build.DIST / f"{build.NAME}-{build.SOURCES['version']}"
    if not (folder / "SHA256SUMS").is_file():
        pytest.skip("build the package first: python build.py")
    return folder


def pytest_addoption(parser: pytest.Parser) -> None:
    parser.addoption("--system", default="1.18.5", help="version of osTicket for the clean system")


@contextmanager
def a_world(system: CleanOsTicket, package: Path) -> Iterator[World]:
    computer = Computer(system, package)
    system.remove_own()
    computer.down()
    try:
        system.up()
        system.upload(package / "server")
        assert isinstance(system.php(MAKE_TICKET, SUBJECT), int)
        computer.up()
        yield World(system, computer)
    finally:
        computer.down()
        system.down()


@pytest.fixture(scope="session")
def world(request: pytest.FixtureRequest, package: Path) -> Iterator[World]:
    with a_world(CleanOsTicket(request.config.getoption("--system")), package) as found:
        yield found


@pytest.fixture(scope="module")
def nginx(request: pytest.FixtureRequest, package: Path) -> Iterator[World]:
    version = request.config.getoption("--system")
    if "nginx" not in VERSIONS["versions"][version]["ports"]:
        pytest.skip("the web server does not depend on the version; one version is enough")
    with a_world(CleanOsTicket(version, "nginx"), package) as found:
        yield found
