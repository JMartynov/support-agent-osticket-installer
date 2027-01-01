"""Everything that can stand in the way on the computer of the support engineer, after the program
was installed: the connection, the settings, the key, the folder for Claude.

    python -m pytest -m clean tests/test_faults_computer.py --system 1.18.5
"""

from __future__ import annotations

from collections.abc import Iterator

import pytest

from computer import PROGRAM
from world import OFFICE, World, fails, problems, works

pytestmark = pytest.mark.clean
PYTHON = "support-agent/app/venv/bin/python"
CONFIG = f"{OFFICE}/settings/saf.yaml"
#: Answers like an osTicket with one fault. The first argument chooses it.
FAKE_SERVER = r"""
import http.server, json, ssl, sys, time
kind = sys.argv[1]
class Answer(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        if kind == "timeout":
            time.sleep(40)
        body, status = {"ok": True, "contract": "9.0", "installation_id": "x"}, 200
        if kind == "moved":
            status = 302
        if kind == "server_error":
            body, status = {"ok": False, "error_code": "INTERNAL"}, 500
        if kind in ("HTTPS_REQUIRED", "FEATURE_DISABLED"):
            body, status = {"ok": False, "error_code": kind}, 403
        self.send_response(status)
        self.send_header("Location", "https://example.org/")
        self.end_headers()
        self.wfile.write(json.dumps(body).encode())
    def log_message(self, *_):
        pass
server = http.server.HTTPServer(("127.0.0.1", 8899), Answer)
if kind == "certificate":
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.load_cert_chain("cert.pem", "key.pem")
    server.socket = context.wrap_socket(server.socket, server_side=True)
server.serve_forever()
"""


@pytest.fixture(scope="module", autouse=True)
def connected(world: World) -> Iterator[None]:
    """A working installation, which each test breaks and repairs."""
    computer = world.computer
    if computer.run(f"test -x {PYTHON}").code != 0:
        works(computer.run("sh /package/install.sh --no-setup"))
    here = world.system.address_of_callers()
    works(world.server("install", "--allow", here, "--plain-http", "--yes"))
    works(computer.program("setup", "", world.code, "1"))
    computer.run("cat >fake.py", FAKE_SERVER)
    yield
    computer.program("undo", "y")
    works(world.server("remove", "--yes"))


@pytest.fixture(autouse=True)
def untouched(world: World) -> Iterator[None]:
    world.computer.run(f"rm -rf saved && cp -rp {OFFICE} saved")
    yield
    world.computer.run(f"pkill -f '[f]ake.py'; rm -rf {OFFICE} && cp -rp saved {OFFICE}")


def point_to(world: World, url: str) -> None:
    change = f"s#bridge_url: .*#bridge_url: {url}/api/ai-bridge/v1#"
    assert world.computer.run(f"sed -i '{change}' {CONFIG} && grep -q '{url}' {CONFIG}").code == 0


# fault -> what is said, what to do
ANSWERS = {
    "moved": ("sends every request to another address", "that a browser shows"),
    "timeout": ("took too long to answer", "Try again in a minute"),
    "server_error": ("reports an internal error", "PHP error log"),
    "HTTPS_REQUIRED": ("accepts only HTTPS", "TRUSTED_PROXIES"),
    "FEATURE_DISABLED": ("no working bot account", "Admin Panel"),
    "other_helpdesk": ("leads to another osTicket", "support-agent setup"),
    "certificate": ("certificate of the server is not trusted", "It may have ended"),
}


@pytest.mark.parametrize("kind", ANSWERS)
def test_a_strange_answer_of_the_server(world: World, kind: str) -> None:
    what, advice = ANSWERS[kind]
    if kind == "certificate":
        names = "-subj /CN=localhost -addext subjectAltName=DNS:localhost"
        make = f"openssl req -x509 -newkey rsa:2048 -nodes -keyout key.pem -out cert.pem {names}"
        assert world.computer.run(make).code == 0
    world.computer.run(f"{PYTHON} fake.py {kind} >/dev/null 2>&1 & sleep 1.5")
    secure = kind == "certificate"
    point_to(world, "https://localhost:8899" if secure else "http://127.0.0.1:8899")

    found = problems(fails(world.computer.program("doctor")))

    assert any(what in text and advice in found[text] for text in found), found
    assert len(found) == 1, "what only follows from the first problem is not shown"


def test_the_contract_does_not_fit(world: World) -> None:
    world.computer.run(f"{PYTHON} fake.py contract >/dev/null 2>&1 & sleep 1.5")
    point_to(world, "http://127.0.0.1:8899")
    # the same osTicket as the one that answers here: only its version is wrong
    world.computer.run(f"sed -i 's/installation_id: .*/installation_id: x/' {CONFIG}")

    found = problems(fails(world.computer.program("doctor")))

    assert "same package" in found["This version of the plugin does not fit."], found


@pytest.mark.parametrize(
    ("url", "what"),
    [
        ("http://127.0.0.1:9", "does not answer"),
        ("https://nowhere.invalid", "name of the server was not found"),
        ("http://127.0.0.1:18299", "does not answer"),
    ],
)
def test_the_server_is_not_reached(world: World, url: str, what: str) -> None:
    point_to(world, url)

    found = problems(fails(world.computer.program("doctor")))

    assert any(what in text and "Check the address" in found[text] for text in found), found


def test_the_bot_account_is_locked(world: World) -> None:
    sql = "UPDATE ost_staff SET isactive={} WHERE username='support-agent'"
    world.system.rows(sql.format(0))
    try:
        found = problems(fails(world.computer.program("doctor")))
    finally:
        world.system.rows(sql.format(1))

    assert any("bot account" in text and "Admin Panel" in found[text] for text in found), found


# what is broken, what is said, what to do, whether "doctor --fix" repairs it alone
FILES = {
    "settings_missing": (f"rm {CONFIG}", "saf.yaml is missing", "setup", False),
    "settings_broken": (f"echo '[' >{CONFIG}", "saf.yaml cannot be read", "setup", False),
    "settings_lost": (
        f"sed -i '/installation_id:/d' {CONFIG}",
        "lacks a setting that the setup wrote: installation_id",
        "setup",
        False,
    ),
    "policy_missing": (f"rm {OFFICE}/settings/policy.yaml", "missing", "doctor --fix", True),
    "policy_broken": (f"echo '[' >{OFFICE}/settings/policy.yaml", "valid YAML", "Correct", False),
    "workspace_changed": (
        f"echo '{{}}' >{OFFICE}/workspace/.claude/settings.json",
        "folder for Claude was changed",
        "doctor --fix",
        True,
    ),
    "UNAUTHORIZED": (f"rm {OFFICE}/settings/keys.json", "key is wrong", "new code", False),
}


@pytest.mark.parametrize("code", FILES)
def test_damaged_files(world: World, code: str) -> None:
    broken, what, advice, is_repaired = FILES[code]
    world.computer.run(broken)

    found = problems(fails(world.computer.program("doctor")))

    assert any(what in text and advice in found[text] for text in found), found
    assert code in world.computer.run(f"grep 'found: problem' {OFFICE}/log/setup.log").text
    if is_repaired:
        assert "Repaired." in works(world.computer.program("doctor --fix"))
        works(world.computer.program("doctor"))


def test_the_test_ticket_is_gone(world: World) -> None:
    world.computer.run(f"sed -i -E \"s/^( *- )'?[0-9]+'?$/\\1'999999'/\" {CONFIG}")

    found = problems(fails(world.computer.program("doctor")))

    advice = [found[text] for text in found if "test ticket cannot be opened" in text]
    assert advice and "choose another one" in advice[0], found


def test_the_file_of_a_private_authority_solves_it(world: World) -> None:
    """The company made the certificate itself. The answer of this server is wrong on purpose:
    what counts is that the certificate is no problem any more."""
    names = "-subj /CN=localhost -addext subjectAltName=DNS:localhost"
    make = f"openssl req -x509 -newkey rsa:2048 -nodes -keyout key.pem -out cert.pem {names}"
    assert world.computer.run(make).code == 0
    world.computer.run(f"{PYTHON} fake.py certificate >/dev/null 2>&1 & sleep 1.5")
    point_to(world, "https://localhost:8899")

    text = fails(world.computer.program("doctor --fix", "cert.pem"))

    assert "certificate of the server is not trusted" in text
    assert "leads to another osTicket" in text


def test_a_wrong_code_is_asked_again(world: World) -> None:
    works(world.server("new-code", "--yes"))

    done = world.computer.program("doctor --fix", "", "hello", "saf1.%%%", world.code)

    assert "Everything works" in works(done)
    world.computer.run(f"rm -rf saved && cp -rp {OFFICE} saved")


def test_nobody_answers(world: World) -> None:
    """The input ends in the middle of the setup. Nothing half done is left."""
    world.computer.run(f"rm -rf {OFFICE}")

    text = fails(world.computer.program("setup"))

    assert "setup" in text.split("Next: ")[1]
    assert world.computer.run(f"ls {OFFICE}/settings").code != 0


def test_a_command_before_the_setup(world: World) -> None:
    world.computer.run(f"rm -rf {OFFICE}")

    for command in ("doctor", "start", "undo"):
        text = fails(world.computer.program(command))
        assert "nothing is set up yet" in text and "support-agent setup" in text


def test_claude_is_not_installed(world: World) -> None:
    text = fails(world.computer.program("start"))

    assert "Claude Code is not installed" in text and "https://code.claude.com" in text
    assert "goes on without it" in world.computer.program("setup --with-claude", "y", "1").text


def test_an_old_claude(world: World) -> None:
    """claude_too_old"""
    make = "mkdir -p old && cat >old/claude && chmod 755 old/claude"
    assert world.computer.run(make, "#!/bin/sh\necho 2.1.294\n").code == 0

    for command in ("doctor", "start"):
        text = fails(world.computer.run(f'PATH="$PWD/old:$PATH" {PROGRAM} {command}'))
        assert "too old to keep to the support tools" in text and "claude update" in text
