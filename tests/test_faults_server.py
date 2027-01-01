"""Everything that can stand in the way on the osTicket server: the setup finds it, says what to
do, and leaves nothing half done. Each fault is made, looked at and taken back.

    python -m pytest -m clean tests/test_faults_server.py --system 1.18.5
"""

from __future__ import annotations

from collections.abc import Iterator

import pytest

from clean import WEB
from computer import Done
from world import World, fails, problems, works

pytestmark = pytest.mark.clean
SCRIPT = "/opt/support-agent/setup.php"
PLUGIN = f"{WEB}/include/plugins/ai-bridge"
CHECK = f"php {SCRIPT} check --plain-http --yes"
INSTALL = f"php {SCRIPT} install --plain-http --yes --allow 192.0.2.7"


def run(world: World, script: str) -> Done:
    text = world.system.shell(f"({script}) 2>&1 && echo code=0 || echo code=1")
    text, _, code = text.rpartition("code=")
    return Done(int(code), text)


@pytest.fixture(autouse=True)
def nothing_left(world: World) -> Iterator[None]:
    yield
    if run(world, f"test -e {PLUGIN}").code == 0:
        world.system.shell(f"php {SCRIPT} remove --yes >/dev/null 2>&1; rm -rf {PLUGIN}")
    assert counts(world) == ["0", "0", "0"], "something is left in osTicket"


def counts(world: World) -> list[str]:
    tables = (
        "ost_plugin",
        "ost_staff WHERE username='support-agent'",
        "ost_role WHERE name='Support agent (AI)'",
    )
    return [world.system.rows(f"SELECT COUNT(*) FROM {table}")[0][0] for table in tables]


# what is broken, what is run, how it is taken back, what is said, what to do
FAULTS = {
    "files missing": (
        "mv /opt/support-agent/ai-bridge /tmp/away",
        CHECK,
        "mv /tmp/away /opt/support-agent/ai-bridge",
        'The folder "ai-bridge" is missing next to setup.php',
        "Copy the whole folder",
    ),
    "plugin put there by hand": (
        f"mkdir {PLUGIN}",
        INSTALL,
        f"rmdir {PLUGIN}",
        "exists already and was not made by this script",
        "Remove the plugin",
    ),
    "no right to write": (
        f"chmod o+r {WEB}/include/ost-config.php",
        f'su -s /bin/sh nobody -c "{CHECK}"',
        f"chmod o-r {WEB}/include/ost-config.php",
        "This account may not write to",
        "with sudo",
    ),
    "disk full": (
        f"cp -r {WEB}/include/plugins/. /almost-full/ && mv {WEB}/include/plugins /tmp/plugins"
        f" && ln -s /almost-full {WEB}/include/plugins",
        INSTALL,
        f"rm {WEB}/include/plugins && mv /tmp/plugins {WEB}/include/plugins",
        "MB are free",
        "Make at least 20 MB free",
    ),
    "unknown series of osTicket": (
        f"cp {WEB}/bootstrap.php /tmp/b && sed -i \"s/'THIS_VERSION', 'v[0-9.]*'/"
        f"'THIS_VERSION', 'v1.99.1'/\" {WEB}/bootstrap.php",
        INSTALL,
        f"cp /tmp/b {WEB}/bootstrap.php",
        "osTicket 1.99.1 is not supported",
        "Supported are the series 1.16, 1.17, 1.18",
    ),
    "PHP too old for osTicket": (
        "rm -rf /tmp/v && cp -r /opt/support-agent/versions /tmp/v"
        " && sed -i \"s/'8.1', '8.5'/'9.8', '9.9'/\""
        " /opt/support-agent/versions/version.php",
        INSTALL,
        "cp /tmp/v/* /opt/support-agent/versions/",
        "is too old",
        "Use PHP 9.8 or later",
    ),
    "PHP module missing": (
        "rm -rf /tmp/v && cp -r /opt/support-agent/versions /tmp/v"
        " && sed -i \"s/'json', 'mbstring'/'not_there'/\""
        " /opt/support-agent/versions/version.php",
        INSTALL,
        "cp /tmp/v/* /opt/support-agent/versions/",
        'PHP lacks the module "not_there"',
        "apt-get install php-not_there",
    ),
    "no HTTPS": (
        "true",
        INSTALL.replace(" --plain-http", ""),
        "true",
        "The address of osTicket is http",
        "--plain-http",
    ),
}


@pytest.mark.parametrize("name", FAULTS)
def test_a_missing_condition_stops_before_the_first_change(world: World, name: str) -> None:
    broken, command, back, what, advice = FAULTS[name]
    world.system.shell(broken)
    try:
        text = fails(run(world, command))
    finally:
        world.system.shell(back)

    found = problems(text)
    assert "found; nothing was changed" in text
    assert any(what in item and advice in found[item] for item in found), found
    assert counts(world) == ["0", "0", "0"]


# what is run, what is said, what to do; nothing is broken before
STOPS = {
    f"php {SCRIPT} install --port 80": ("not understood: --port", "help"),
    f"php {SCRIPT} check --web-root /tmp": ("not the folder of an installed osTicket", "Choose"),
    f"{INSTALL} --allow 10.0.0.0/8": ("no single address or small network", "192.0.2.0/24"),
    INSTALL.replace(" --allow 192.0.2.7", ""): ("an address is needed", "Add --allow"),
    f"{INSTALL} --department Nowhere": ('no active department "Nowhere"', "Choose from: "),
    f"php {SCRIPT} new-code --yes": ("not installed by this script", "Install it first"),
    f"php {SCRIPT} remove --yes": ("this script installed nothing here", "Check --web-root"),
    INSTALL.replace(" --yes", " </dev/null"): ("stopped, nothing was changed", "again"),
}


@pytest.mark.parametrize("command", STOPS)
def test_a_wrong_call_is_explained(world: World, command: str) -> None:
    what, advice = STOPS[command]

    text = fails(run(world, command))

    assert what in text and advice in text.split("Next: ")[1]
    assert counts(world) == ["0", "0", "0"]


def test_an_account_that_may_not_read_the_settings(world: World) -> None:
    text = fails(run(world, f'su -s /bin/sh nobody -c "{CHECK}"'))

    assert "may not read the settings" in text and "with sudo" in text


def test_two_copies_of_osticket_are_both_named(world: World) -> None:
    world.system.shell(
        "mkdir -p /srv/osticket/include && touch /srv/osticket/include/ost-config.php"
    )

    text = fails(run(world, CHECK))

    world.system.shell("rm -r /srv/osticket")
    assert "--web-root /var/www/html or --web-root /srv/osticket" in text


def test_an_old_php_gets_an_answer_instead_of_a_syntax_error(world: World) -> None:
    script = f"sed 's/80100/990000/' {SCRIPT} >/opt/support-agent/old.php"

    text = fails(run(world, f"{script}; php /opt/support-agent/old.php check"))

    world.system.shell("rm /opt/support-agent/old.php")
    assert "too old; nothing was changed" in text and "sudo php8.3 setup.php" in text


def test_a_php_without_the_database_module(world: World) -> None:
    text = fails(run(world, f"php -n {SCRIPT} check"))

    assert 'module "mysqli" is missing' in text and "apt-get install php-mysql" in text


def test_the_database_is_down(world: World) -> None:
    config = f"{WEB}/include/ost-config.php"
    world.system.shell(
        f"cp -p {config} /tmp/c && sed -i \"s/'DBHOST',.*/'DBHOST','nowhere');/\" {config}"
    )
    try:
        text = fails(run(world, INSTALL))
    finally:
        world.system.shell(f"cp -p /tmp/c {config}")

    assert "osTicket itself does not start here" in text and "database is running" in text


def test_the_names_are_taken_already(world: World) -> None:
    """All of them are named at once: the plugin, the agent and the role."""
    works(run(world, INSTALL))
    world.system.shell(f"mv {PLUGIN}/.setup.json /tmp/record")
    try:
        found = problems(fails(run(world, INSTALL)))
    finally:
        world.system.shell(f"mv /tmp/record {PLUGIN}/.setup.json")

    for what in ("exists already and was", "already has a plugin", "An agent", "A role"):
        assert any(what in text for text in found), found
    works(run(world, f"php {SCRIPT} remove --yes"))


def test_osticket_refuses_the_account(world: World) -> None:
    text = fails(run(world, f"{INSTALL} --email nonsense"))

    assert "the bot account was refused" in text and "Try another address with --email" in text
    works(run(world, f"{INSTALL} --email agent@example.org"))


def test_a_step_does_not_start_without_its_condition(world: World) -> None:
    """The role is there, but this setup did not make it: nobody knows what it may do."""
    world.system.shell(f"mkdir {PLUGIN} && echo '{{}}' >{PLUGIN}/.setup.json")
    make = (
        "Role::__create(array('name'=>'Support agent (AI)','flags'=>1,'permissions'=>array()),$e);"
    )
    world.system.php(f"require_once INCLUDE_DIR.'class.role.php'; {make} echo '1';")
    try:
        text = fails(run(world, INSTALL))
    finally:
        world.system.php(
            "require_once INCLUDE_DIR.'class.role.php';"
            "Role::lookup(array('name'=>'Support agent (AI)'))->delete(); echo '1';"
        )

    assert 'the step "role" was not started' in text and "check" in text


def test_a_step_with_a_wrong_result_is_not_called_done(world: World) -> None:
    """The record names a role that is gone."""
    world.system.shell(f"mkdir {PLUGIN} && echo '{{\"role\": 999}}' >{PLUGIN}/.setup.json")

    text = fails(run(world, INSTALL))

    assert 'the step "role" did not have the expected result' in text and "remove" in text


def test_a_broken_record(world: World) -> None:
    world.system.shell(f"mkdir {PLUGIN} && echo broken >{PLUGIN}/.setup.json")

    text = fails(run(world, INSTALL))

    assert ".setup.json cannot be read" in text and "install again" in text


def test_a_file_that_cannot_be_written(world: World) -> None:
    world.system.shell(f"mkdir -p {PLUGIN}/plugin.php && echo '{{}}' >{PLUGIN}/.setup.json")

    text = fails(run(world, INSTALL))

    assert "could not write" in text and "Check the rights" in text


def test_a_stopped_installation_goes_on_and_can_be_removed(world: World) -> None:
    world.system.shell(f"mkdir -p {PLUGIN}/plugin.php && echo '{{}}' >{PLUGIN}/.setup.json")
    fails(run(world, INSTALL))
    assert "was started and not finished" in works(run(world, CHECK))

    world.system.shell(f"rm -r {PLUGIN}/plugin.php")
    text = works(run(world, INSTALL))

    assert text.count("\n  ok  ") >= 4 and "saf1." in text
    works(run(world, f"php {SCRIPT} remove --yes"))
    assert run(world, f"test -e {PLUGIN}").code == 1


def test_an_untested_version_of_a_known_series_is_only_a_warning(world: World) -> None:
    series = world.system.version.rpartition(".")[0]
    change = f"s/'THIS_VERSION', 'v[0-9.]*'/'THIS_VERSION', 'v{series}.99'/"
    world.system.shell(f'cp {WEB}/bootstrap.php /tmp/b && sed -i "{change}" {WEB}/bootstrap.php')
    try:
        text = works(run(world, CHECK))
    finally:
        world.system.shell(f"cp /tmp/b {WEB}/bootstrap.php")

    assert f"  !   osTicket {series}.99 was not tested" in text
    assert "Try it on a copy of your osTicket first" in text


def test_the_log_names_steps_but_no_address_and_no_key(world: World) -> None:
    log = world.system.shell("cat /opt/support-agent/setup.log")

    assert "stopped at line" in log and "osTicket did not start" in log
    assert "192.0.2.7" not in log and "saf1." not in log


# what somebody changed after the installation, how it is taken back, what is said, what to do
LATER = {
    "plugin switched off": (
        "UPDATE ost_plugin SET isactive=0",
        "UPDATE ost_plugin SET isactive=1",
        "The plugin is switched off",
        "exactly one instance",
    ),
    "agent locked": (
        "UPDATE ost_staff SET isactive=0 WHERE username='support-agent'",
        "UPDATE ost_staff SET isactive=1 WHERE username='support-agent'",
        "is locked or was deleted",
        "Unlock",
    ),
}


@pytest.mark.parametrize("name", LATER)
def test_check_finds_what_was_changed_later(world: World, name: str) -> None:
    broken, back, what, advice = LATER[name]
    works(run(world, INSTALL))
    world.system.rows(broken)
    try:
        found = problems(fails(run(world, CHECK)))
    finally:
        world.system.rows(back)

    assert any(what in text and advice in found[text] for text in found), found
    works(run(world, CHECK))


def test_damaged_files_of_the_plugin_are_copied_again(world: World) -> None:
    works(run(world, INSTALL))
    before = world.system.rows("SELECT value FROM ost_config WHERE `key`='reading_key'")
    world.system.shell(f"echo broken >{PLUGIN}/plugin.php.new && rm {PLUGIN}/lib/db.php")

    assert "not those of this package" in works(run(world, CHECK))
    assert "copied and complete" in works(run(world, INSTALL))

    assert "The plugin is installed." in works(run(world, CHECK))
    assert world.system.rows("SELECT value FROM ost_config WHERE `key`='reading_key'") == before


def test_a_link_never_leads_the_copy_to_another_file(world: World) -> None:
    works(run(world, INSTALL))
    world.system.shell(f"echo mine >/tmp/other && ln -sf /tmp/other {PLUGIN}/lib/db.php")

    text = fails(run(world, INSTALL))

    assert "there is a link in the folder" in text and "Find out who made it" in text
    assert world.system.shell("cat /tmp/other").strip() == "mine"


def test_a_plugin_that_was_deleted_in_the_panel(world: World) -> None:
    works(run(world, INSTALL))
    world.system.rows("DELETE FROM ost_plugin")

    assert any("deleted in the Admin Panel" in what for what in problems(fails(run(world, CHECK))))
    for command in (INSTALL, f"php {SCRIPT} new-code --yes"):
        text = fails(run(world, command))
        assert "deleted in the Admin Panel" in text and "Run: remove. After that: install" in text

    works(run(world, f"php {SCRIPT} remove --yes"))


def test_after_an_update_to_an_unknown_series_it_can_still_be_removed(world: World) -> None:
    works(run(world, INSTALL))
    world.system.shell(
        f"cp {WEB}/bootstrap.php /tmp/b && sed -i \"s/'THIS_VERSION', 'v[0-9.]*'/"
        f"'THIS_VERSION', 'v1.99.1'/\" {WEB}/bootstrap.php"
    )
    try:
        text = fails(run(world, f"php {SCRIPT} new-code --yes"))
        works(run(world, f"php {SCRIPT} remove --yes"))
    finally:
        world.system.shell(f"cp /tmp/b {WEB}/bootstrap.php")

    assert "osTicket 1.99.1 is not supported" in text and 'Only "remove" works here' in text
    assert counts(world) == ["0", "0", "0"]


def test_an_instance_that_was_deleted_in_the_panel(world: World) -> None:
    if world.system.version.startswith("1.16"):
        pytest.skip("osTicket 1.16 has no instances")
    works(run(world, INSTALL))
    world.system.rows("DELETE FROM ost_plugin_instance")

    found = problems(fails(run(world, CHECK)))
    text = fails(run(world, f"php {SCRIPT} new-code --yes"))

    assert any("Is there no instance?" in advice for advice in found.values()), found
    assert "has no instance any more" in text and "Run: remove. After that: install" in text
    works(run(world, f"php {SCRIPT} remove --yes"))


def test_a_missing_main_file_is_not_called_switched_off(world: World) -> None:
    works(run(world, INSTALL))
    world.system.shell(f"rm {PLUGIN}/plugin.php")

    assert "To repair or update them: install" in works(run(world, CHECK))
    works(run(world, INSTALL))
    works(run(world, CHECK))


def articles(world: World, *, category: int, article: int) -> None:
    now = "created=NOW(), updated=NOW()"
    world.system.rows(
        f"INSERT INTO ost_faq_category SET category_id=990, ispublic={category}, name='FAKE',"
        f" description='', notes='', {now};"
        f"INSERT INTO ost_faq SET category_id=990, ispublished={article}, question='FAKE',"
        f" answer='FAKE', {now}"
    )


def test_check_counts_the_articles(world: World) -> None:
    delete = "DELETE FROM ost_faq; DELETE FROM ost_faq_category WHERE category_id=990"
    try:
        world.system.rows(delete)
        empty = works(run(world, CHECK))
        articles(world, category=1, article=0)
        internal = works(run(world, CHECK))
        world.system.rows(delete)
        articles(world, category=0, article=1)
        hidden_category = works(run(world, CHECK))
        world.system.rows("UPDATE ost_faq_category SET ispublic=1 WHERE category_id=990")
        public = works(run(world, CHECK))
    finally:
        world.system.rows(delete)

    assert "  !   The FAQ of osTicket is empty" in empty and "Knowledgebase" in empty
    assert "  !   No FAQ article is public (1 internal)" in internal
    assert "Claude finds them, but takes no text for customers" in internal
    assert "  !   No FAQ article is public (1 internal)" in hidden_category
    assert "  ok  FAQ articles: 1 public, 0 internal" in public


OFF = CHECK.replace("php ", "php -d sendmail_path=/bin/true ", 1)


def test_check_warns_if_mail_can_leave_the_server(world: World) -> None:
    """The clean system sends with PHP's mail function, as osTicket does without a mail server."""
    on, off = works(run(world, CHECK)), works(run(world, OFF))

    assert "  !   This osTicket can send e-mail with the program" in on
    assert "sendmail_path = /bin/true" in on and "restart PHP-FPM (with Nginx) or Apache" in on
    assert "can send e-mail" not in off and "No way to send e-mail was found" in off


def test_check_warns_about_a_mail_server(world: World) -> None:
    if world.system.version.startswith("1.16"):
        on = "UPDATE ost_email SET smtp_active=1 LIMIT 1"
        off = "UPDATE ost_email SET smtp_active=0"
    else:
        on = (
            "INSERT INTO ost_email_account SET email_id=1, type='smtp', auth_bk='none', active=1,"
            " host='mail.example.org', port=25, created=NOW(), updated=NOW()"
        )
        off = "DELETE FROM ost_email_account WHERE host='mail.example.org'"
    world.system.rows(on)
    try:
        text = works(run(world, OFF))
    finally:
        world.system.rows(off)

    assert "  !   This osTicket can send e-mail over 1 mail server(s)" in text
    old = world.system.version.startswith("1.16")
    assert (
        "Sending Email via SMTP" if old else "Outgoing (SMTP)"
    ) in text and "No way to send" not in text
    assert "mail.example.org" not in text


# what is changed in the files, what is said, what to do; each time everything goes on
WARNED = {
    "old version": (
        f"sed -i \"s/'THIS_VERSION', 'v[0-9.]*'/'THIS_VERSION', 'v1.18.1'/\" {WEB}/bootstrap.php",
        "osTicket 1.18.1 works, but gets no security fixes any more",
        "Plan an update",
    ),
    "new PHP": (
        "sed -i \"s/'8.1', '8.5'/'8.1', '8.1'/\" /opt/support-agent/versions/version.php",
        " was not tested\n      -> Try it on a copy",
        "Try it on a copy of your osTicket first",
    ),
    "module that helps": ("true", 'The PHP module "intl" is missing', "apt-get install php-intl"),
    "no HTTPS": ("true", "osTicket has no HTTPS: the key travels unprotected", "one computer"),
}


@pytest.mark.parametrize("name", WARNED)
def test_a_warning_does_not_stop_the_setup(world: World, name: str) -> None:
    change, what, advice = WARNED[name]
    if name == "old version" and not world.system.version.startswith("1.18"):
        pytest.skip("each series names its own old versions")
    files = f"{WEB}/bootstrap.php /opt/support-agent/versions/version.php"
    world.system.shell(f"mkdir -p /tmp/w && cp -p {files} /tmp/w/ && {change}")
    try:
        text = works(run(world, CHECK))
    finally:
        world.system.shell(
            f"cp -p /tmp/w/bootstrap.php {WEB}/"
            " && cp -p /tmp/w/version.php /opt/support-agent/versions/"
        )

    assert what in text and advice in text
