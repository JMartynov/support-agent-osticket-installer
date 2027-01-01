"""Warnings of the doctor: everything works, but somebody should know. Each is caused once.

python -m pytest -m clean tests/test_warnings.py --system 1.18.5
"""

from __future__ import annotations

from collections.abc import Iterator

import pytest

from clean import WEB
from world import OFFICE, World, problems, works

pytestmark = pytest.mark.clean
#: The plugin looks for a part that 1.17 and later bring themselves.
NEEDS_INTL = "1.16"
VERSION = "sed -i \"s/'THIS_VERSION', 'v[0-9.]*'/'THIS_VERSION', 'v{}'/\" "
SETTING = (
    "INSERT INTO ost_config (namespace, `key`, value) SELECT namespace, '{0}', '{1}'"
    " FROM ost_config WHERE `key`='reading_key' ON DUPLICATE KEY UPDATE value='{1}'"
)
ROLE = "UPDATE ost_role SET permissions='{}' WHERE name='Support agent (AI)'"


@pytest.fixture(scope="module", autouse=True)
def connected(world: World) -> Iterator[None]:
    computer = world.computer
    if computer.run("test -x support-agent/support-agent").code != 0:
        works(computer.run("sh /package/install.sh --no-setup"))
    here = world.system.address_of_callers()
    works(world.server("install", "--allow", here, "--plain-http", "--yes"))
    works(computer.program("setup", "", world.code, "1"))
    yield
    computer.program("undo", "y")
    works(world.server("remove", "--yes"))


def doctor(world: World, what: str, advice: str) -> str:
    """A warning is no problem: the doctor ends well."""
    text = works(world.computer.program("doctor"))
    assert problems(text) == {}
    found = text.partition(f"  !   {what}")[2]
    assert found, text
    assert advice in found.split("\n  ok  ")[0].split("\n  !   ")[0], text
    return text


def test_what_an_ordinary_new_osticket_lacks(world: World) -> None:
    """This clean system has no article, and a proxy that osTicket does not know."""
    doctor(world, "The FAQ of osTicket is empty", "Knowledgebase")  # articles_none
    if world.system.version.startswith(NEEDS_INTL):
        doctor(world, "The PHP module 'intl' is missing", "php-intl")
    doctor(world, "A proxy stands before osTicket", "TRUSTED_PROXIES")
    doctor(world, "The command 'claude' was not found", "https://")  # claude_missing


def test_the_articles_are_named(world: World) -> None:
    now = "created=NOW(), updated=NOW()"
    world.system.rows(
        "INSERT INTO ost_faq_category SET category_id=991, ispublic=1, name='FAKE',"
        f" description='', notes='', {now};"
        "INSERT INTO ost_faq SET category_id=991, ispublished=0, question='FAKE', answer='FAKE',"
        f" {now}"
    )
    try:
        # articles_internal
        doctor(world, "No FAQ article is public (1 internal)", "make it and its category public")
        world.system.rows("UPDATE ost_faq SET ispublished=1")
        text = works(world.computer.program("doctor"))
    finally:
        world.system.rows("DELETE FROM ost_faq; DELETE FROM ost_faq_category WHERE category_id=991")

    assert "  ok  FAQ articles: 1 public, 0 internal" in text


# what is changed in the database, how it is taken back, what is said, what to do
CHANGES = {
    "actions_on": (
        SETTING.format("apply_status", "1"),
        SETTING.format("apply_status", "0"),
        "Replies or changes are switched on in the plugin",
        "Switch them off",
    ),
    "bot_role_can_delete": (
        ROLE.format('{"ticket.delete":1}'),
        ROLE.format("{}"),
        "The bot account may delete tickets",
        "Roles",
    ),
    "tables_without_transactions": (
        "ALTER TABLE ost_thread_event ENGINE=MyISAM",
        "ALTER TABLE ost_thread_event ENGINE=InnoDB",
        "Some tables of the database are of an old type",
        "after a backup",
    ),
}


@pytest.mark.parametrize("code", CHANGES)
def test_what_somebody_changed_in_osticket(world: World, code: str) -> None:
    change, back, what, advice = CHANGES[code]
    world.system.rows(change)
    try:
        doctor(world, what, advice)
    finally:
        world.system.rows(back)

    assert what not in works(world.computer.program("doctor"))


def test_every_address_may_connect(world: World) -> None:
    # osTicket can keep settings of an instance that was removed before: each row gets its own back.
    rows = world.system.rows("SELECT id, value FROM ost_config WHERE `key`='allowed_ips'")
    world.system.rows(SETTING.format("allowed_ips", "*"))
    try:
        doctor(world, "The plugin accepts connections from every address", "Allowed addresses")
    finally:
        for number, value in rows:
            world.system.rows(f"UPDATE ost_config SET value='{value}' WHERE id={number}")


@pytest.mark.parametrize(
    ("version", "what", "advice"),
    [
        ("1.18.99", "This version of osTicket was not tested", "copy of your osTicket"),
        ("1.18.1", "This version of osTicket has known security problems", "Plan an update"),
    ],
)
def test_the_version_of_osticket(world: World, version: str, what: str, advice: str) -> None:
    if not world.system.version.startswith("1.18"):
        pytest.skip("another series is a problem, not a warning")
    file = f"{WEB}/bootstrap.php"
    # PHP looks only every two seconds whether a file has changed.
    world.system.shell(f"cp {file} /tmp/b && {VERSION.format(version)} {file} && sleep 3")
    try:
        doctor(world, what, advice)
    finally:
        world.system.shell(f"cp /tmp/b {WEB}/bootstrap.php && sleep 3")


def test_no_test_ticket_was_chosen(world: World) -> None:
    config = f"{OFFICE}/settings/saf.yaml"
    world.computer.run(f"cp -p {config} saf.saved")
    works(world.computer.program("setup", "y", ""))
    try:
        text = works(world.computer.program("doctor"))  # no_test_ticket
    finally:
        world.computer.run(f"cp -p saf.saved {config}")

    assert "  !   No test ticket is chosen" in text
