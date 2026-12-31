"""The way of an administrator and of a support engineer, on systems that know nothing of us.

The tests build on each other and run in this order: one installation, then one fault after the
other. Needs Docker and the internet (uv, Python and packages in fixed versions).

    python -m pytest -m clean --system 1.18.5
"""

from __future__ import annotations

import pytest

from world import CODE, OFFICE, SUBJECT, World, fails, problems, works

pytestmark = pytest.mark.clean


# ------------------------------------------------------------------ the good way


def test_the_check_on_the_server_changes_nothing(world: World) -> None:
    assert "Everything is ready" in works(world.server("check", "--plain-http"))
    assert world.system.rows("SELECT COUNT(*) FROM ost_plugin") == [["0"]]


def test_the_plugin_is_installed_with_one_command(world: World) -> None:
    text = works(world.server("install", "--allow", "192.0.2.7", "--plain-http", "--yes"))

    assert len(CODE.findall(text)) == 1


def test_the_program_is_installed_without_rights_and_tools(world: World) -> None:
    text = works(world.computer.run("sh /package/install.sh --no-setup"))

    assert "Installed" in text
    left = world.computer.run("ls -A | grep -v -E '^(support-agent|\\.bash.*|\\.profile)$'").text
    assert left == ""


def test_a_computer_that_is_not_allowed_is_explained(world: World) -> None:
    text = fails(world.computer.program("setup", "", world.code, "", "n", "n"))

    assert "does not accept connections from this computer" in text
    assert "allow --allow <address>" in text
    assert "Next:" in text
    assert world.computer.run(f"ls {OFFICE}/settings").code != 0
    works(world.server("allow", "--allow", world.system.address_of_callers(), "--yes"))


def test_the_setup_connects_and_reads_a_ticket(world: World) -> None:
    text = works(world.computer.program("setup", "", world.code, "1"))

    assert SUBJECT in text
    assert "starts and reads a test ticket" in text
    assert world.code not in text


def test_the_setup_wrote_nothing_into_the_helpdesk(world: World) -> None:
    assert world.system.rows("SELECT COUNT(*) FROM ost_thread_entry WHERE type='N'") == [["0"]]


def test_the_key_lies_only_in_its_private_file(world: World) -> None:
    found = world.computer.run(f"grep -rl '{world.key}' support-agent --exclude-dir=app").text

    assert found.split() == [f"{OFFICE}/settings/keys.json"]
    assert world.computer.run(f"stat -c %a {OFFICE}/settings/keys.json").text.strip() == "600"


def test_the_logs_hold_no_key_no_address_and_no_ticket(world: World) -> None:
    office = world.computer.run(f"cat {OFFICE}/log/setup.log support-agent/install.log").text
    server = world.system.shell("cat /opt/support-agent/setup.log")

    assert "found: ok server" in office
    assert "install" in server
    for secret in (world.key, world.code, SUBJECT, "127.0.0.1"):
        assert secret not in office + server


# ------------------------------------------------------------------ faults


def test_a_changed_package_is_refused(world: World) -> None:
    script = "cp -r /package copy && echo >>copy/third-party.txt && sh copy/install.sh --no-setup"

    text = world.computer.run(f"{script}; code=$?; rm -rf copy; exit $code")

    assert "damaged or were changed" in fails(text)


def test_all_missing_things_are_named_at_once(world: World) -> None:
    script = "cp -r /package copy && echo >>copy/README.md && sh copy/install.sh"
    env = {"SUPPORT_AGENT_HOME": "/nowhere", "HTTPS_PROXY": "http://127.0.0.1:9"}

    text = fails(world.computer.run(script, env=env))

    assert len(problems(text)) == 5
    assert "5 problem(s) found; nothing was installed" in text


def test_no_internet_is_explained(world: World) -> None:
    env = {"SUPPORT_AGENT_HOME": "/home/person/other", "HTTPS_PROXY": "http://127.0.0.1:9"}

    text = fails(world.computer.run("sh /package/install.sh --no-setup", env=env))

    assert "github.com cannot be reached" in text and "HTTPS_PROXY" in text
    assert world.computer.run("ls other/app").code != 0


def test_a_stopped_installation_goes_on(world: World) -> None:
    world.computer.run("rm -rf support-agent/app/venv/lib/python*/site-packages/saf_*")
    assert "install it again" in fails(world.computer.program("doctor"))

    works(world.computer.run("sh /package/install.sh --no-setup"))

    works(world.computer.program("doctor"))


def test_damaged_files_are_repaired(world: World) -> None:
    world.computer.run(f"rm {OFFICE}/workspace/.mcp.json {OFFICE}/settings/policy.yaml")

    fails(world.computer.program("doctor"))
    text = works(world.computer.program("doctor --fix"))

    assert text.count("Repaired.") == 2


def test_a_replaced_key(world: World) -> None:
    old = world.key
    works(world.server("new-code", "--yes"))
    assert "key is wrong" in fails(world.computer.program("doctor"))

    text = works(world.computer.program("doctor --fix", "", world.code))

    assert "Everything works" in text
    assert world.key != old


def test_the_short_address_is_not_served(world: World) -> None:
    world.system.shell("mv /var/www/html/api/.htaccess /var/www/html/api/htaccess.off")
    fails(world.computer.program("doctor"))

    text = works(world.computer.program("doctor --fix"))

    assert "longer address" in text
    world.system.shell("mv /var/www/html/api/htaccess.off /var/www/html/api/.htaccess")


def test_osticket_is_not_running(world: World) -> None:
    world.system.compose("stop", "--timeout", "3", "osticket")
    try:
        assert "The server answers" not in problems(fails(world.computer.program("doctor")))
    finally:
        world.system.compose("up", "--detach", "--wait", "osticket")
    works(world.computer.program("doctor"))


def test_everything_can_be_repeated(world: World) -> None:
    works(world.server("install", "--plain-http", "--yes"))
    works(world.computer.program("setup", "y", "1"))

    assert world.system.rows("SELECT COUNT(*) FROM ost_plugin") == [["1"]]


# ------------------------------------------------------------------ the way back


def test_undo_leaves_nothing_on_the_computer(world: World) -> None:
    works(world.computer.program("undo", "y"))

    assert world.computer.run(f"ls {OFFICE}").code != 0


def test_remove_leaves_nothing_in_osticket(world: World) -> None:
    works(world.server("remove", "--yes"))

    assert world.system.rows("SELECT COUNT(*) FROM ost_plugin") == [["0"]]
    assert world.system.rows("SELECT COUNT(*) FROM ost_staff WHERE username='support-agent'") == [
        ["0"]
    ]
    assert world.system.shell("ls include/plugins | grep -c ai-bridge || true").strip() == "0"


# ------------------------------------------------------------------ over SSH, with one answer


def test_everything_works_over_ssh_without_copying_anything(world: World) -> None:
    computer = world.computer
    computer.run("mkdir -m 700 .ssh; ssh-keygen -q -t ed25519 -N '' -f .ssh/id_ed25519")
    world.system.open_ssh(computer.run("cat .ssh/id_ed25519.pub").text.strip())
    server = world.system.shell("getent hosts osticket").split()[0]
    computer.run(f"ssh-keyscan -T 10 {server} >.ssh/known_hosts 2>/dev/null")

    done = computer.program("setup", f"root@{server}", "y", "y", "1")

    text = works(done)
    assert not CODE.search(text)
    assert "starts and reads a test ticket" in text
    works(computer.program("undo", "y"))
    works(world.server("remove", "--yes"))
