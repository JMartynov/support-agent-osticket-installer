# Best practices in this project

This page shows which practices of product development this installer follows, why, and where you can see them in the
code. An installer changes the computer of another person, so most practices here are about honesty: look first, say
what is wrong, and take everything back if asked. The program that is installed is explained in [the page of the
core](https://github.com/JMartynov/support-agent-core/blob/main/docs/best-practices.md). Every code excerpt is copied
from this repository.

| Practice | What it means here | Main file |
| --- | --- | --- |
| [1. Decisions have a file, a price and a moment to think again](#1-decisions-have-a-file-a-price-and-a-moment-to-think-again) | Each decision that is expensive to change is one short record. | [`README.md`](decisions/README.md) |
| [2. Look at everything first, then change something](#2-look-at-everything-first-then-change-something) | All conditions are checked and shown as one list. Each step then proves its own result. | [`install.sh`](../install/install.sh) |
| [3. One package, fixed versions, checked files](#3-one-package-fixed-versions-checked-files) | The package is built from named commits. Every download has a checksum and is compared before it is used. | [`build.py`](../build.py) |
| [4. Every problem that can be reported is caused once](#4-every-problem-that-can-be-reported-is-caused-once) | A test reads the package, finds all messages and asks for a test that causes each of them. | [`test_every_fault.py`](../tests/test_every_fault.py) |
| [5. The assistant helps, but sees no secret](#5-the-assistant-helps-but-sees-no-secret) | Claude can guide through the setup. Key, address and ticket text never reach the conversation. | [`test_with_claude.py`](../tests/test_with_claude.py) |
| [6. osTicket itself is not changed](#6-osticket-itself-is-not-changed) | The setup uses osTicket's own functions. What differs between versions is in one file for each series. | [`D-103.md`](decisions/D-103.md) |
| [7. Everything can be taken back](#7-everything-can-be-taken-back) | One command on the computer and one on the server remove what the installer has made. Notes in tickets stay. | [`test_clean_systems.py`](../tests/test_clean_systems.py) |

## 1. Decisions have a file, a price and a moment to think again

**What it means.** You write down not only what you chose, but also what it costs and what you did not choose.

**Why.** Six months later somebody asks "why so complicated?" and removes the one line that was there for a reason.

**How it is done here.** There is one file for each decision in [docs/decisions](decisions/README.md). This is one of
them:

From [`docs/decisions/D-009.md`](decisions/D-009.md):

```markdown
# D-009

- **title:** Each step checks its own condition, works, and checks its result.
- **status:** accepted
- **date:** 2026-12-31
- **owner:** the maintainer
- **why:** A call that reports success is not a proof. A step on a wrong basis makes the damage larger.
- **rejected:** Trust the exit code. It is right nearly always.
- **price:** A little more code and time for each step.
- **reopen when:** Never without another proof of the result.
- **check:** [tests/test_faults_server.py](../../tests/test_faults_server.py)
```

"Rejected" holds the best argument for the other way, and "price" what we pay for ours. "Check" names the file that
notices if somebody breaks the decision.

**Proof.** [`test_a_record_is_complete`](../tests/test_decisions.py),
[`test_the_table_says_the_same_as_the_records`](../tests/test_decisions.py) and
[`test_other_texts_name_only_decisions_that_are_in_force`](../tests/test_decisions.py).

**Limits.** The test sees that a field is filled, not that the reason is good.

## 2. Look at everything first, then change something

**What it means.** Before you paint a room you look whether you have enough paint, brushes and time. You do not notice
it in the middle of the wall.

**Why.** An installation that stops halfway is worse than none. And one error after the other costs an administrator an
hour.

**How it is done here.** The script first looks at the system, space, tools and connections. Only if nothing is missing
does it begin. Each step has three functions: is it ready to start, do the work, look at the result.

From [`install/install.sh`](../install/install.sh):

```sh
step() { # name, text when done, next step after a failure; functions: NAME_ready NAME_work NAME_verify
  note "step $1"
  "$1_ready" >>"$LOG" 2>&1 || stop "$1-not-ready" "\"$2\" cannot start, because an earlier step is not complete." "$AGAIN"
  "$1_verify" >>"$LOG" 2>&1 && [ "$1" != packages ] && [ "$1" != start ] && { ok "$2 (already there)"; return; }
  "$1_work" >>"$LOG" 2>&1 || stop "$1" "\"$2\" was not reached." "$3 $AGAIN"
  "$1_verify" >>"$LOG" 2>&1 || stop "$1-result" "\"$2\" was checked and is not right." "$3 $AGAIN"
  note "step $1 done"
  ok "$2"
}
```

"The command reported success" is not enough; the result is looked at. A step whose result is already there is skipped,
so the same command goes on after an interruption.

**Proof.** [`test_a_missing_condition_stops_before_the_first_step`](../tests/test_install_unix.py),
[`test_it_goes_on_where_it_stopped`](../tests/test_install_unix.py) and
[`test_python_cannot_be_loaded`](../tests/test_install_unix.py). For the server:
[`test_everything_that_is_missing_is_named_at_once`](../tests/test_faults_ssh.py) and
[`test_a_step_with_a_wrong_result_is_not_called_done`](../tests/test_faults_server.py).

**Limits.** Something can change between the look and the work, for example the free space. Then the step stops and says
so.

## 3. One package, fixed versions, checked files

**What it means.** A medicine has a seal and a number. You know what is in it, and you see if it was opened.

**Why.** "Install the newest" gives every person another program. And a file that was changed on the way would be run.

**How it is done here.** [`sources.toml`](../sources.toml) names the commits. The build gets exactly these:

From [`build.py`](../build.py):

```python
def checkout(into: Path) -> Path:
    for name, commit in SOURCES["projects"].items():
        run(["git", "clone", "--quiet", "--no-checkout", f"{OWNER}/{name}", str(into / name)])
        run(["git", "checkout", "--quiet", "--detach", commit], into / name)
    return into
```

Packages of others are in [`third-party.txt`](../third-party.txt) with version and checksum. In the install script, a
download with a wrong checksum is deleted and not unpacked:

From [`install/install.sh`](../install/install.sh):

```sh
uv_work() {
  mkdir -p "$APP/bin" &&
    load "https://github.com/astral-sh/uv/releases/download/$UV_VERSION/uv-$target.tar.gz" "$APP/uv.tar.gz" || return 1
  # A file with another checksum is never unpacked.
  printf '%s  %s\n' "$sum" "$APP/uv.tar.gz" | check_sums || { echo "wrong checksum"; rm -f "$APP/uv.tar.gz"; return 1; }
  tar -xzf "$APP/uv.tar.gz" -C "$APP/bin" --strip-components=1 "uv-$target/uv" && rm -f "$APP/uv.tar.gz"
}
```

**Proof.** [`test_the_sources_are_fixed_commits`](../tests/test_package.py),
[`test_every_foreign_package_has_a_version_and_checksums`](../tests/test_package.py),
[`test_scripts_run_nothing_from_the_internet_directly`](../tests/test_package.py) and
[`test_a_changed_download_is_never_unpacked`](../tests/test_install_unix.py).

**Limits.** New versions do not come by themselves. There is no release yet; you build the package yourself.

## 4. Every problem that can be reported is caused once

**What it means.** The fire brigade practises with real smoke, not with the picture of a fire.

**Why.** The message for a rare problem is otherwise read for the first time by the person who has it. Then it is wrong
or helps nobody.

**How it is done here.** The codes are taken from the finished package, not from a list that somebody must keep:

From [`tests/test_every_fault.py`](../tests/test_every_fault.py):

```python
def test_each_problem_of_the_install_scripts_is_caused(package: Path) -> None:
    unix = (package / "install.sh").read_text(encoding="utf-8")
    windows = (package / "install.ps1").read_text(encoding="utf-8")
    codes = set(re.findall(r"\bproblem ([a-z]+) \"", unix))
    codes |= set(re.findall(r"Write-Problem '([a-z]+)'", windows))

    assert len(codes) > 8
    assert [code for code in codes if f'"{code}"' not in TESTS and code != "running"] == []
```

Whoever adds a new message without a test gets a red result. A second test looks whether each message is explained in
[`ERRORS.md`](ERRORS.md). Every message says what is wrong and what to do next.

**Proof.** The file itself, with [`test_each_problem_is_explained_in_the_guide`](../tests/test_every_fault.py) and
[`test_each_warning_is_caused`](../tests/test_every_fault.py).

**Limits.** The test looks for the name of the code in the tests. Whether a test really causes the problem is for a
reader to judge. A few guards cannot be caused from outside; the file names each of them with the reason.

## 5. The assistant helps, but sees no secret

**What it means.** A friend helps you at the cash machine and turns around while you type the number.

**Why.** What is in a conversation cannot be taken back. And an assistant that may run commands could read the key from
a file, even with good intentions.

**How it is done here.** The key is typed into a second window and goes into the password store of the system. Claude
gets only the tools of the support agent. The test does not have a list of bad tools. It counts everything that is not
expected:

From [`tests/test_with_claude.py`](../tests/test_with_claude.py):

```python
#: They ask, list, or find a skill or a tool. Everything else must come from the support agent.
HARMLESS = {"Skill", "ToolSearch", "AskUserQuestion", "TodoWrite"}


def foreign(offered: set[str]) -> set[str]:
    """Tools of Claude Code or of other servers: also one that a later version brings."""
    return {t for t in offered if not t.startswith("mcp__support-agent")} - HARMLESS
```

A tool that a later version of Claude Code brings is found in this way, although nobody knew its name.

**Proof.** [`test_claude_has_no_tool_for_files_and_commands`](../tests/test_with_claude.py) and
[`test_claude_cannot_get_the_key`](../tests/test_with_claude.py). A person starts them, because they need a Claude
subscription. Without Claude, the core tests the same rule:
[test_guide.py](https://github.com/JMartynov/support-agent-core/blob/main/packages/setup/tests/test_guide.py).

**Limits.** Later, when you work with tickets, their text does go to the provider of the model. Where the system has no
password store, the key is in a private file, and the setup says so.

## 6. osTicket itself is not changed

**What it means.** A guest brings their own plates and does not saw at the table.

**Why.** A changed file of osTicket is overwritten by the next update, or stops it. Values that are written directly
into the database skip the checks of osTicket.

**How it is done here.** The setup works with a folder for the plugin, a role and an account of its own. It writes no
SQL. The list of supported versions is short and exact:

From [`clean/versions.toml`](../clean/versions.toml):

```toml
[versions."1.18.5"]
mariadb_image = "mariadb:11.8.10@sha256:2b25eed044d8a905fc485627cd479a424b44561ae5f5a39b63cc3e89edbb20d8"
ports = { test = 18285, demo = 18295, nginx = 18289 }

[versions."1.17.9"]
mariadb_image = "mariadb:11.4.14@sha256:a106fece95d9c406df814614fb6c7922df0687a04b38810c794223e12758eca0"
ports = { test = 18286, demo = 18296 }

[versions."1.18.1"]
mariadb_image = "mariadb:10.11.20@sha256:c337adf7a93246ddfda55015e45c8c7a0c7cb04674e4fcde7f8c471dd4f1cf71"
ports = { test = 18287, demo = 18297 }

[versions."1.16.6"]
mariadb_image = "mariadb:10.11.20@sha256:c337adf7a93246ddfda55015e45c8c7a0c7cb04674e4fcde7f8c471dd4f1cf71"
ports = { test = 18288, demo = 18298 }
```

These are test systems with an unmodified osTicket in Docker. If a new series of osTicket appears, it gets a file of its
own and the tested ones are not touched ([D-104](decisions/D-104.md)). The script for the server is in
[osticket-ai-bridge](https://github.com/JMartynov/osticket-ai-bridge/blob/main/installer/setup.php).

**Proof.** [`test_a_missing_condition_stops_before_the_first_change`](../tests/test_faults_server.py) has the case
"unknown series of osTicket", and [`test_the_check_on_the_server_changes_nothing`](../tests/test_clean_systems.py).

**Limits.** The test systems are new. An osTicket with other plugins or with MySQL is not tested.

## 7. Everything can be taken back

**What it means.** A tent that you can take down leaves the meadow as it was.

**Why.** Nobody likes to try a program that cannot be removed. And a forgotten account in a helpdesk is an open door.

**How it is done here.** The test removes the part on the server and then asks the database:

From [`tests/test_clean_systems.py`](../tests/test_clean_systems.py):

```python
def test_remove_leaves_nothing_in_osticket(world: World) -> None:
    works(world.server("remove", "--yes"))

    assert world.system.rows("SELECT COUNT(*) FROM ost_plugin") == [["0"]]
    assert world.system.rows("SELECT COUNT(*) FROM ost_staff WHERE username='support-agent'") == [
        ["0"]
    ]
    assert world.system.shell("ls include/plugins | grep -c ai-bridge || true").strip() == "0"
```

Plugin, account and folder must be gone. The installer writes down what it has made, so it removes only that. The reason
is in [D-015](decisions/D-015.md).

**Proof.** The test above and [`test_undo_leaves_nothing_on_the_computer`](../tests/test_clean_systems.py).

**Limits.** The command on the computer removes the connection. The folder of the program stays until you delete it.

## Not done or only partly done

| What | State |
| --- | --- |
| Use in a real helpdesk | Has not happened. Install it on a copy of your osTicket first |
| macOS, and the first run of the pipeline | Written, but not tested on a Mac ([support-agent-osticket-installer #1](https://github.com/JMartynov/support-agent-osticket-installer/issues/1)) |
| VS Code and JetBrains | The folder has the files that they read. Nobody has tried it |
| Replies to customers and changes of tickets | Off on purpose ([D-016](decisions/D-016.md)) |

## The same page in the other repositories

- [support-agent-core](https://github.com/JMartynov/support-agent-core/blob/main/docs/best-practices.md): the program with the rules, and the setup that both installers use.
- [adapter-osticket](https://github.com/JMartynov/adapter-osticket/blob/main/docs/best-practices.md): the connector for this helpdesk.
- [osticket-ai-bridge](https://github.com/JMartynov/osticket-ai-bridge/blob/main/docs/best-practices.md): the plugin that this installer puts into osTicket.
- [support-agent-hubspot-installer](https://github.com/JMartynov/support-agent-hubspot-installer/blob/main/docs/best-practices.md): the same for the other helpdesk.
- [support-agent-osticket-template](https://github.com/JMartynov/support-agent-osticket-template/blob/main/docs/best-practices.md): for people who want to work with the files themselves.
