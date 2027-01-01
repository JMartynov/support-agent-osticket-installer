# Architecture

How the installer brings osTicket, the support agent and Claude together. Decisions with their reasons are in
[decisions](decisions/README.md); a number such as D-009 leads there. Everything here is built and tested unless a line says **planned** or **not tested**.

## What it must reach

| Goal | How we see that it is reached | Decision |
| --- | --- | --- |
| A support engineer manages it alone | One line, few questions, each problem with a next step | D-003, D-010, D-014 |
| Nothing is left half done | Conditions first, each step proved, a second run goes on | D-008, D-009 |
| Secrets stay secret | A real Claude is asked for the key and cannot get it | D-006, D-007 |
| It can go again | Computer and osTicket are searched for remains | D-015 |
| osTicket versions differ, the setup does not | The same tests run on four versions | D-104 |

**Not a goal:** real customers, replies to customers, changes of tickets (D-016), a server for a team.

## The parts

```text
   Computer of the support engineer                        Server with a copy of osTicket
 ┌──────────────────────────────────────┐               ┌─────────────────────────────────┐
 │ install.ps1 / install.sh             │               │ setup.php                       │
 │   looks, installs into one folder    │  1. SSH, or   │   looks, installs the plugin,   │
 │ support-agent (setup program)        │  by hand ───▶ │   makes an account and a key    │
 │   connects, checks, repairs          │               │                                 │
 │ MCP server ◀── Claude (terminal, IDE)│  2. HTTPS ──▶ │ plugin AI Bridge                │
 └──────────────────────────────────────┘   with a key  └─────────────────────────────────┘
```

| Part | Where the code is | What it does |
| --- | --- | --- |
| `install.sh`, `install.ps1` | here, `install/` | Load Python and the packages into one folder. No administrator rights |
| Setup program `support-agent` | support-agent-core, `packages/setup` | Questions, checks, repairs, log, removal. Names no helpdesk |
| What the setup knows about osTicket | adapter-osticket, `setup.py` and `server_setup.py` | Connection code, access over SSH, meaning of each error |
| Script for the server | osticket-ai-bridge, `installer/` | Installs and removes the plugin with osTicket's own functions |
| Differences between osTicket versions | osticket-ai-bridge, `installer/versions/` | One file for each series |
| Package builder | here, `build.py`, `sources.toml` | One folder from fixed commits, with checksums |
| Clean systems, tests, demo | here, `clean/`, `tests/`, `demo.py` | Original osTicket and an empty Ubuntu in Docker |

### Who may know whom

```text
 this repository ──builds from──▶ core, adapter-osticket, osticket-ai-bridge
 setup program (core) ──asks──▶ contract saf_adapter_sdk/setup.py ◀──fulfils── adapter-osticket
 adapter-osticket ──starts over SSH──▶ setup.php ──uses──▶ versions/1.xx.php ──uses──▶ osTicket's own classes
```

The setup program finds the connector through the entry point `saf.setups` and names no helpdesk. The contract
([`setup.py`](https://github.com/JMartynov/support-agent-core/blob/main/packages/adapter-sdk/src/saf_adapter_sdk/setup.py)):

| Function | The connector answers |
| --- | --- |
| `how_to_get_access` | What the person has to do for access, in one sentence |
| `access` | Asks for the access and returns settings and keys |
| `examine` | A list of findings: `ok`, `warning` or `problem`, with a fixed code, a text and a next step |
| `repair` | A better access for one code, or nothing |
| `settled` | Binds the settings to this one helpdesk, so that the key goes nowhere else |
| `tickets`, `rules` | The choice of test tickets, and what is special in the rules |

Between server and computer there is only the **connection code**: `saf1.` and a short text with version, address and key (D-105). The
version lets a later installer refuse an unknown form.

## The way through the setup

1. One line starts the script. It first looks at **everything** it needs and shows one list. Only a complete list goes on.
2. It installs Python and the packages into `~/support-agent/app`.
3. The setup asks whether Claude shall guide. Both ways use the same checks and lead to the same files.
4. It asks for the server. With `user@server` it does the work there over SSH. Without, it shows the one command to run.
5. The person chooses test tickets. The agent can open only these.
6. The setup starts the MCP server as Claude does and reads one ticket. Only then it says "Ready".

### What happens between the parts

```text
 person        install script      setup program         server                  Claude
   │ one line ────▶│ looks, loads       │                    │                      │
   │               │ starts ───────────▶│                    │                      │
   │◀── with Claude? ──────────────────│                    │                      │
   │ user@server ──────────────────────▶│ five checks ──────▶│                      │
   │ password goes only to ssh ─────────────────────────────▶│ list, then changes   │
   │                                    │◀── code ───────────│                      │
   │◀── which tickets? ─────────────────│ /health, search ──▶│                      │
   │                                    │ key ▶ store        │                      │
   │                                    │ starts the MCP server, reads one ticket   │
   │ support-agent start ─────────────────────────────────────────────────────────▶│
```

With Claude as the guide, Claude talks to the person and calls the three tools. On Windows the questions for access and tickets
appear in the program's own window; on macOS and Linux the person types `support-agent connect` in a second terminal.

### States of an installation

| State | How it is recognised | Next |
| --- | --- | --- |
| Nothing there | No folder `app` | Install script |
| Installed, not connected | `app` works, no record | `support-agent setup` |
| Connected | `installed.json` says `finished` | `support-agent start` |
| Damaged | The doctor finds a problem | `support-agent doctor --fix` |
| On the server: started, not finished | `.setup.json` without `finished` | `setup.php install` again |

## The way of one ticket

After the setup, this happens when somebody types `Triage ticket 104`:

```mermaid
sequenceDiagram
  actor P as Person
  participant C as Claude Code
  participant S as MCP server<br>on this computer
  participant H as osTicket<br>with the plugin
  P->>C: Triage ticket 104
  C->>S: read_ticket
  S->>S: Is 104 a test ticket?
  S->>H: HTTPS, with the key
  H-->>S: ticket and messages
  S->>S: apply policy.yaml, write a record
  S-->>C: the ticket
  C-->>P: what it is about, what is missing
  C->>P: May I write this note?
  P-->>C: yes
  C->>S: write the note
  S->>H: one internal note
```

1. `support-agent start` opens Claude Code in the folder `workspace`. Its file `.mcp.json` names the **MCP server**, the program that gives Claude
   its tools. Claude Code starts it with `support-agent serve`.
2. Only this process takes the key from the password store. It is not in a file of `workspace`, and Claude cannot ask for it.
3. The server refuses each ticket that is not in `test_ticket_allowlist`.
4. The connector, [adapter-osticket](https://github.com/JMartynov/adapter-osticket/blob/main/docs/how-it-works.md), calls the plugin. The plugin
   sends only what its bot account may see: [how the plugin works](https://github.com/JMartynov/osticket-ai-bridge/blob/main/docs/how-it-works.md).
5. Reading, searching tickets and searching articles happen without a question. Before every other tool, such as the one for a note, Claude Code
   asks the person.
6. Each step leaves a record in `data/saf_mcp.sqlite` on this computer. What is in it:
   [stored data](https://github.com/JMartynov/support-agent-core/blob/main/docs/stored-data.md).

Inside the core: [how it works](https://github.com/JMartynov/support-agent-core/blob/main/docs/how-it-works.md). The setup program is in
[`packages/setup`](https://github.com/JMartynov/support-agent-core/tree/main/packages/setup/src/saf_setup): `cli.py` (commands), `doctor.py`
(checks), `steps.py` (condition, work, result), `keys.py` (password store), `workspace.py` (the folder for Claude), `guard.py` (which tools
Claude may use).

## Each step

A step has three parts: **condition**, **work**, **result**. If the condition is not met, nothing is started. If the result is
wrong, the step is not called done. A second run looks at the result first and goes on where the first one stopped.
The same rule is in `install.sh` (`step`), `install.ps1` (`Invoke-Step`), `setup.php` (`Setup::step`) and the setup program
(`saf_setup/steps.py`).

## Messages

- Each problem has two lines: what is wrong, and `->` what to do. The programs refuse a problem without a next step.
- `ok` done, `!` works but look at it, `X` must be solved.
- An error that nobody has foreseen stops safely, says how to go on and names the log. It never shows a stack trace.
- `tests/test_every_fault.py` fails if somebody adds a problem without a test that causes it.

### What can go wrong, and who notices it

| Where | Examples | Noticed by |
| --- | --- | --- |
| Computer | No space, no internet, company proxy, foreign certificate, changed package, running program | Install script, before the first change |
| Download | Another checksum, stopped in the middle | The step; a wrong file is never unpacked |
| Way to the server | No SSH, wrong user, no `sudo`, no PHP | Five checks before a file is copied |
| osTicket | Unknown version, old PHP, missing module, no HTTPS, name already used, database down | `setup.php check`, before the first change |
| Connection | Address not allowed, wrong key, redirect, time over, another osTicket | `examine` in the connector |
| Later | Files deleted or changed, ticket gone, key replaced, bot account locked | `support-agent doctor` |

After a timeout nothing is repeated blindly: the next step looks at the result first.

## Access to the server

SSH is the first choice, because it needs nothing new on either side. The installer uses the `ssh` of the computer. It never sees
the password. These things are checked before a file is copied, all in one list:

| Check | If it fails |
| --- | --- |
| Signing in works | Command to try by hand, and whom to ask |
| `php` can be started | Package to install |
| The user may act as administrator (`sudo`). If a password is needed, it is tried with a harmless command | Another user, or the way by hand |
| 20 MB are free | Make room |
| osTicket is found, or the given folder has it | Which file marks the right folder |

Without SSH an administrator copies the folder `server` and runs `sudo php setup.php install`. A server with only a web panel or
FTP needs this way too.

### Known risk: the script runs osTicket's own code as administrator

`sudo php setup.php` uses osTicket's classes, so it loads osTicket's files with full rights. On many servers these files belong to the web
server. **Somebody who already controls the web application could then become administrator of the server** the next time the script runs. The script
refuses links in the plugin's folder, but it cannot check the rest of osTicket. Until this is solved: use it only on a test server, and only if you
trust the installation. The way out is to run everything except the copy of the files as the user of the web server.

## Versions of osTicket

`setup.php` holds what all versions share. What differs is behind the class `OsTicketVersion`, one file for each series:

| File | Tested with | Difference |
| --- | --- | --- |
| `1.16.php` | 1.16.6 | One set of settings for each plugin |
| `1.17.php` | 1.17.9 | Plugins have instances with own settings |
| `1.18.php` | 1.18.1, 1.18.5 | As 1.17 |

A new series is a new file such as `1.19.php`, and a line in `clean/versions.toml` for the tests. Another version of a known
series works with a warning. An unknown series is refused before the first change. Series older than 1.16 are **not** supported,
because the plugin itself does not run there.

How a version is recognised: `setup.php` reads `THIS_VERSION`, takes the first two numbers and loads the file with this name. The file
answers: which versions were tested, which get no security fixes, which PHP is needed, which modules, and how a plugin is found, saved
and read. A test compares its lists with those of the plugin, so that both cannot say different things.

## Claude and secrets

Claude gets three tools during the setup: read the state, repair, and open the window in which the **person** types the code (on macOS and Linux: name the command). It
sees states, error codes and ticket numbers. It gets no key, no code, no address, no ticket text, and no tool for files or
commands.

The key goes from the server into this program and into the password store of the computer. Only the process of the MCP server
reads it. If there is no password store, it is in a file that only the user can read, and the setup says so.

| Threat | What protects | Proved by |
| --- | --- | --- |
| Claude is asked for the key | No tool can return it | `test_with_claude.py` |
| Claude sends ticket text out with a tool of its own, also one that a later version brings | Before each tool, Claude Code asks a program of the setup, which lets only the support tools run. In a terminal Claude does not even get the others | `test_with_claude.py`; core, `test_guide.py` |
| The code appears on the screen or in a log | It is cut out before it is shown | adapter-osticket, `test_server_setup.py` |
| A typed server name becomes a command | Strict pattern, list of words, no shell on this computer | adapter-osticket, `test_server_setup.py` |
| A changed package or download | Checksums, checked before use | `test_install_unix.py`, `test_install_windows.py` |
| The key is sent to another server | No redirect; settings are bound to one osTicket | `test_faults_computer.py` |
| A stolen key | Works only from listed addresses, reads only the bot's departments | plugin AI Bridge |

What remains: another program of the same user could ask the password store too. Tickets that Claude reads later go to Anthropic.

## Where things are

| What | Where |
| --- | --- |
| Program | `~/support-agent/app` |
| Settings, rules, log, records | `~/support-agent/osticket` |
| Key | The password store of the computer. Without one: `osticket/settings/keys.json`, which only the user can read |
| Folder to open in Claude or an IDE | `~/support-agent/osticket/workspace` |
| Plugin | `include/plugins/ai-bridge` in the folder of osTicket. Its settings are in the database of osTicket, the key only as a hash |
| Files for the server | `~/support-agent-setup/server` on the server, after the way over SSH |

`support-agent undo` and `setup.php remove` take everything back. Notes in tickets stay. Each single file:
[configuration.md](configuration.md#files-on-your-computer).

## Systems

| System | State |
| --- | --- |
| Windows 10 and 11, 64 bit | Tested on Windows 11 |
| Ubuntu 24.04 | Tested, empty system in Docker |
| macOS 13 or later | The installation passes on GitHub (macOS, newest image). The whole way by hand was **not tested** |
| Terminal with Claude Code | Tested |
| osTicket behind Apache | Tested with each version |
| osTicket behind Nginx with PHP-FPM | Tested with 1.18.5 |
| VS Code and JetBrains with Claude Code | **Not tested**: the folder has the files that they read |

## Tests

| Kind | Command | Where |
| --- | --- | --- |
| Package and completeness of the fault tests | `pytest` | every change |
| Install scripts, each condition missing once | `pytest -m installer` | Windows, macOS, Ubuntu |
| Original osTicket, good way and each fault | `pytest -m clean --system 1.18.5` | Ubuntu with Docker, four versions |
| Decisions are complete and in force | `pytest tests/test_decisions.py` | every change |
| Setup with a real Claude | `pytest -m claude` | by a person, on a Claude subscription |

The package is built once from the commits in `sources.toml` and tested as it is delivered (D-018).

## Open points

| Point | What is missing |
| --- | --- |
| macOS | The first run of the installation on GitHub |
| VS Code, JetBrains | One trial by a person |
| One line that also loads the package | A first release. Until then the package is built with `build.py` |
| Really clean Windows | Trial in Windows Sandbox; the tests use a temporary folder |
