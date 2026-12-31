from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest

import build
from clean import CleanOsTicket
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


@pytest.fixture(scope="session")
def world(request: pytest.FixtureRequest, package: Path) -> Iterator[World]:
    system = CleanOsTicket(request.config.getoption("--system"))
    computer = Computer(system, package)
    computer_down, system_down = computer.down, system.down
    if system.exists():
        computer_down()
        system_down()
    try:
        system.up()
        system.upload(package / "server")
        assert isinstance(system.php(MAKE_TICKET, SUBJECT), int)
        computer.up()
        yield World(system, computer)
    finally:
        computer_down()
        system_down()
