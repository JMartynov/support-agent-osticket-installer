"""osTicket behind Nginx and PHP-FPM: its interface has only the longer address there.

python -m pytest -m clean tests/test_nginx.py
"""

from __future__ import annotations

import pytest

from world import OFFICE, SUBJECT, World, works

pytestmark = pytest.mark.clean


def test_nginx_serves_only_the_longer_address(nginx: World) -> None:
    works(nginx.server("check", "--plain-http"))
    allow = nginx.system.address_of_callers()
    works(nginx.server("install", "--allow", allow, "--plain-http", "--yes"))

    def status(path: str) -> str:
        call = f"curl -s -o /dev/null -w '%{{http_code}}' {nginx.system.url}{path}"
        return nginx.computer.run(call).text

    assert "nginx" in nginx.computer.run(f"curl -sI {nginx.system.url}/").text.lower()
    assert status("/api/ai-bridge/v1/health") == "404"
    assert status("/api/http.php/ai-bridge/v1/health") == "401"  # the plugin asks for the key


def test_the_setup_finds_the_address_and_reads_a_ticket(nginx: World) -> None:
    works(nginx.computer.run("sh /package/install.sh --no-setup"))

    text = works(nginx.computer.program("setup", "", nginx.code, "1"))

    assert "longer address" in text and SUBJECT in text
    assert "starts and reads a test ticket" in text
    settings = nginx.computer.run(f"cat {OFFICE}/workspace/saf.yaml {OFFICE}/settings/*.yaml").text
    assert "/api/http.php/ai-bridge/v1" in settings
    works(nginx.computer.program("doctor"))


def test_everything_can_be_removed_again(nginx: World) -> None:
    works(nginx.computer.program("undo", "y"))
    works(nginx.server("remove", "--yes"))

    assert nginx.system.rows("SELECT COUNT(*) FROM ost_plugin") == [["0"]]
    assert nginx.system.shell("ls include/plugins | grep -c ai-bridge || true").strip() == "0"
