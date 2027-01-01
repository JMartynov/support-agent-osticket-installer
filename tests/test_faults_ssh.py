"""The way over SSH, with everything that can stand in its way. Each time the person reads what is
wrong, and neither osTicket nor this computer keeps anything.

    python -m pytest -m clean tests/test_faults_ssh.py --system 1.18.5
"""

from __future__ import annotations

import re
from collections.abc import Iterator

import pytest

from world import CODE, OFFICE, World, fails, works

pytestmark = pytest.mark.clean
#: As in world.py, but the answer to a question can stand on the same line before the sign.
PROBLEM = re.compile(r"  X   (.+)\n +-> (.+)")
SETUP = "/opt/support-agent/setup.php"
FILES = "/root/support-agent-setup"
PHP = "/usr/local/bin/php"


@pytest.fixture(scope="module", autouse=True)
def server(world: World) -> Iterator[str]:
    """A server with the administrator "root" and a user "guest" without any right."""
    computer, system = world.computer, world.system
    if computer.run("test -x support-agent/support-agent").code != 0:
        works(computer.run("sh /package/install.sh --no-setup"))
    key = ".ssh/id_ed25519"
    computer.run(f"mkdir -p -m 700 .ssh; test -f {key} || ssh-keygen -q -t ed25519 -N '' -f {key}")
    system.open_ssh(computer.run(f"cat {key}.pub").text.strip())
    system.shell(
        "id guest >/dev/null 2>&1 || useradd --create-home guest; mkdir -p /home/guest/.ssh"
        " && cp /root/.ssh/authorized_keys /home/guest/.ssh/ && chown -R guest /home/guest/.ssh"
    )
    address = system.shell("getent hosts osticket").split()[0]
    look = f"ssh-keyscan -T 10 {address} >.ssh/known_hosts 2>/dev/null; test -s .ssh/known_hosts"
    assert computer.run(f"{look} || {{ sleep 3; {look}; }}").code == 0
    yield address
    system.shell(f"rm -rf {FILES}")


@pytest.fixture(autouse=True)
def nothing_left(world: World) -> Iterator[None]:
    yield
    assert world.computer.run(f"ls {OFFICE}/settings").code != 0
    assert world.system.rows("SELECT COUNT(*) FROM ost_plugin") == [["0"]]


def reported(world: World, *typed: str) -> dict[str, str]:
    text = fails(world.computer.program("setup", *typed))
    assert not CODE.search(text)
    return dict(PROBLEM.findall(text))


def test_signing_in_is_refused(world: World, server: str) -> None:
    found = reported(world, f"nobody@{server}", "y")

    advice = found["Signing in to the server did not work."]
    assert f"Try it yourself: ssh nobody@{server}" in advice


def test_no_ssh_at_this_port(world: World, server: str) -> None:
    found = reported(world, f"root@{server}:9", "y")

    advice = found["Signing in to the server did not work."]
    assert f"ssh -p 9 root@{server}" in advice


def test_an_unknown_server_is_not_trusted_silently(world: World, server: str) -> None:
    world.computer.run("mv .ssh/known_hosts .ssh/away")
    try:
        found = reported(world, f"root@{server}", "y")
    finally:
        world.computer.run("mv .ssh/away .ssh/known_hosts")

    assert "Signing in to the server did not work." in found


def test_everything_that_is_missing_is_named_at_once(world: World, server: str) -> None:
    world.system.shell(f"mv {PHP} {PHP}.off; chown root /home/guest; chmod 555 /home/guest")
    try:
        found = reported(world, f"guest@{server}", "y")
    finally:
        world.system.shell(f"mv {PHP}.off {PHP}; chown guest /home/guest; chmod 750 /home/guest")

    assert "apt-get install php-cli" in found["The command 'php' is missing on the server."]
    assert "another user" in found["This user cannot act as administrator (sudo)."]
    assert "Make 20 MB free" in found["The home folder of this user is full or cannot be written."]


@pytest.mark.parametrize(
    ("folder", "what", "advice"),
    [
        ("/opt", "There is no installed osTicket in this folder.", "main.inc.php"),
        ("/var/www/my folder", "This folder cannot be used here.", "without spaces"),
        ("$(id)", "This folder cannot be used here.", "complete path"),
    ],
)
def test_the_folder_is_wrong(
    world: World, server: str, folder: str, what: str, advice: str
) -> None:
    second = "/srv/osticket/include"  # two are found, so the person has to choose
    world.system.shell(f"mkdir -p {second} && touch {second}/ost-config.php")
    try:
        found = reported(world, f"root@{server}", "y", folder)
    finally:
        world.system.shell("rm -r /srv/osticket")

    assert advice in found[what]


def test_the_files_do_not_arrive(world: World, server: str) -> None:
    world.system.shell(f"rm -rf {FILES} && touch {FILES}")
    try:
        found = reported(world, f"root@{server}", "y")
    finally:
        world.system.shell(f"rm -rf {FILES}")

    assert "Try it once more" in found["The files did not arrive on the server."]


def test_the_part_on_the_server_stops(world: World, server: str) -> None:
    """Its own message is shown, and then that this part is not finished."""
    folder = "/var/www/html/include/plugins/ai-bridge"
    world.system.shell(f"mkdir {folder}")
    try:
        found = reported(world, f"root@{server}", "y", "y")
    finally:
        world.system.shell(f"rmdir {folder}")

    assert any("was not made by this script" in what for what in found), found
    assert "by hand" in found["The part on the server is not finished."]


def test_a_plugin_that_is_there_already_gives_a_new_code(world: World, server: str) -> None:
    here = world.system.address_of_callers()
    works(world.server("install", "--allow", here, "--plain-http", "--yes"))
    try:
        text = works(world.computer.program("setup", f"root@{server}", "y", "y", "y", "1"))
        works(world.computer.program("undo", "y"))
    finally:
        works(world.server("remove", "--yes"))

    assert "The plugin is installed already" in text
    assert "starts and reads a test ticket" in text and not CODE.search(text)
