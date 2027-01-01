# Commands

- [install.ps1 and install.sh](#install-scripts): put the program on your computer
- [support-agent](#support-agent): connect, check, start, remove
- [setup.php](#setupphp): on the server of osTicket
- [For developers](#for-developers): build, tests, demo

## Install scripts

They lie in the [package](installation.md#1-get-the-package). The files in the folder `install/` of this repository do not work
without it: `build.py` fills in versions and checksums.

| Windows | Ubuntu, macOS | What it does |
| --- | --- | --- |
| `powershell -ExecutionPolicy Bypass -File install.ps1` | `sh install.sh` | Looks, installs, and starts the setup |
| `… install.ps1 -Check` | `sh install.sh --check` | Only looks. Installs nothing |
| `… install.ps1 -NoSetup` | `sh install.sh --no-setup` | Installs, but does not ask anything |

| Exit code | Meaning |
| --- | --- |
| 0 | Everything is done, or everything is ready |
| 1 | Stopped. The text says why, and after `Next:` what to do. `install.log` has the details |

Example, on Windows:

```powershell
powershell -ExecutionPolicy Bypass -File install.ps1 -Check
```

```text
Looking at this computer
  ok  Windows 10.0.26200.0
  ok  C:\Users\you\support-agent can be written, 319878 MB are free
  ok  This package is complete and unchanged
  ok  Claude Code is installed

Everything is ready. Next: powershell -ExecutionPolicy Bypass -File "C:\…\install.ps1"
```

A wrong word:

```bash
sh install.sh --wrong
```

```text
Stopped: not understood: --wrong
Next: sh install.sh, sh install.sh --check or sh install.sh --no-setup
```

Variables for another folder or a proxy: [configuration.md](configuration.md#environment-variables).

## support-agent

The program is in the folder `support-agent` of your user folder. It is not in the search path, so type where it is:

| System | How to start it |
| --- | --- |
| Windows PowerShell | `& "$HOME\support-agent\support-agent.cmd" doctor` |
| Ubuntu, macOS | `~/support-agent/support-agent doctor` |

Its source is in [support-agent-core](https://github.com/JMartynov/support-agent-core/blob/main/docs/cli.md); this page has what belongs
to the installation.

| Command | What it does |
| --- | --- |
| `setup` | Connects osTicket, asks for the test tickets, writes the settings and tries everything once. Run it again for other tickets or another server; your rules stay |
| `connect` | Only the connection and the test tickets. Use it when Claude guides you and no window opens |
| `doctor` | Looks at everything and changes nothing |
| `start` | Opens Claude in the right folder |
| `log` | Shows where the log is, and its last 30 lines |
| `undo` | Removes the key, settings and records from this computer. Asks first |

| Option | For | Meaning |
| --- | --- | --- |
| `--helpdesk NAME` | all commands | Only if several are installed, for example `--helpdesk osticket` |
| `--with-claude` | `setup` | Claude guides you. Without one of these two options, the setup asks |
| `--without-claude` | `setup` | The program asks you itself |
| `--fix` | `doctor` | Repairs what is safe, and asks for what it cannot know |
| `--help`, `-h` | all commands | Shows the options |

Two more commands, `serve` and `guide`, are started by Claude Code and not by people.

| Exit code | Meaning |
| --- | --- |
| 0 | Done. For `doctor`: everything works |
| 1 | A problem is left. The text says what to do |
| 2 | The command or an option does not exist |

### doctor

```bash
~/support-agent/support-agent doctor
```

If all is well:

```text
  ok  The settings files are readable.
  ok  osTicket 1.18.5 is connected.
  ok  Replies to customers and changes of tickets are off.
  ok  FAQ articles: 4 public, 0 internal.
  ok  The folder for Claude is complete.
  ok  Claude Code is installed.
  ok  The server for Claude starts and reads a test ticket.

Everything works.
```

If somebody changed a file:

```text
  X   The folder for Claude was changed: .mcp.json.
      -> To repair it, run: support-agent doctor --fix
…
1 problem(s) left.
```

And after `doctor --fix`:

```text
  ok  The folder for Claude was changed: .mcp.json. Repaired.
```

### undo

```text
This deletes the stored key and the folder …/support-agent/osticket
with settings, rules and the agent's own records. Notes in tickets stay.
Delete them? [y/N]: y
Removed from this computer. osTicket still accepts the key.
On the server an administrator takes everything back with:
  sudo php ~/support-agent-setup/server/setup.php remove
(or in the folder 'server' that was copied by hand). After that, delete this folder there.
The program is still there. To remove it too, delete …/support-agent
```

### Before the setup

A command that needs a finished setup, such as `start`, says:

```text
support-agent: nothing is set up yet.
Next: Run: support-agent setup
```

## setup.php

Runs on the server of osTicket. It is in the folder `server` of the package. After the way over SSH it is in
`~/support-agent-setup/server` on the server.

> **Warning.** The script runs osTicket's own files as administrator. Somebody who already controls that osTicket could take over the server
> this way. Use it only on a test server that you trust.

| Command | What it does |
| --- | --- |
| `sudo php setup.php check` | Looks, changes nothing |
| `sudo php setup.php install --allow 192.0.2.10` | Installs the plugin for this one address. Asks first |
| `sudo php setup.php new-code` | A new connection code. The old one stops working at once |
| `sudo php setup.php allow --allow 192.0.2.11` | One more address |
| `sudo php setup.php remove` | Removes everything that `install` made. Asks first |

All options, exit codes and outputs are in the
[documentation of the plugin](https://github.com/JMartynov/osticket-ai-bridge/blob/main/docs/cli.md#setupphp).

## For developers

Run these commands in the folder of this repository. `uv sync` first makes an environment with pytest, ruff and mypy; then put
`uv run` before `python`, or activate `.venv`.

### build.py

Builds the package into `dist/`. It needs Git and uv.

| Option | What it does | Without it |
| --- | --- | --- |
| `--folder PATH` | Takes the other repositories as they lie in `PATH`, also with changes that are not committed | They are loaded from GitHub, with the commits in `sources.toml` |
| `--lock` | Looks up the packages of others again and writes `third-party.txt` | `third-party.txt` is used as it is |
| `--help`, `-h` | Shows the options | |

Exit code 0: built, the two paths are printed. 1: `build:` and the reason. For `--folder ..` these folders have to lie side by side:

```text
your-folder/
├── support-agent-core/
├── adapter-osticket/
├── osticket-ai-bridge/
└── support-agent-osticket-installer/
```

```bash
python build.py --folder ..
```

```text
…/support-agent-osticket-installer/dist/support-agent-osticket-0.1.0
…/support-agent-osticket-installer/dist/support-agent-osticket-0.1.0.zip
```

### demo.py

Shows the whole way on made-up data. It needs Docker, the built package, and once
[the image of the original osTicket](quick-start.md#without-a-helpdesk-the-demo).

| Option | What it does |
| --- | --- |
| none | Step by step. You type, and each step says what to look at |
| `--auto` | Plays the same steps alone and checks them, with a real Claude. Needs a Claude subscription |
| `--cleanup` | Removes what a stopped demo has left |
| `--help`, `-h` | Shows the options |

Exit code 0: done. 1: `demo:` and what to do, for example:

```text
demo: the package is not built yet. Run: python build.py
Next: python demo.py --cleanup, then start again.
```

### Tests

| Command | What it tests | Needs |
| --- | --- | --- |
| `python -m pytest` | Package, decisions, documents, completeness. Takes seconds | – |
| `python -m pytest -m installer` | The install scripts, each condition missing once. Installs into a temporary folder | The built package, internet |
| `python -m pytest -m clean` | The good way and each fault once, on an original osTicket | The built package, internet, Docker |
| `python -m pytest -m clean --system 1.17.9` | The same with another osTicket: 1.18.5 (without the option), 1.17.9, 1.18.1 or 1.16.6 | Docker |
| `python -m pytest -m clean tests/test_nginx.py` | osTicket 1.18.5 behind Nginx | Docker |
| `python -m pytest -m claude` | The setup with a real Claude. Started by a person | A Claude subscription |
| `python -m ruff check . && python -m mypy` | Style and types | – |

### The folder clean/

Clean systems for tests and demo. Only one of its files is a command: [`clean/clean.py`](../clean/clean.py) starts an original osTicket that
knows nothing of this project.

```bash
python clean/clean.py up 1.18.5
python clean/clean.py down 1.18.5
```

| Word | Values | Meaning |
| --- | --- | --- |
| command | `up`, `down` | Start it, or remove it with its data |
| version | `1.18.5`, `1.17.9`, `1.18.1`, `1.16.6` | The version of osTicket |
| `--name` | `test` (without the option), `demo`, `nginx` (only 1.18.5) | So that the demo and the tests do not disturb each other |

It needs Docker and the images that [adapter-osticket](https://github.com/JMartynov/adapter-osticket/blob/main/docs/cli.md) builds.
Everything in Docker begins with `saf-ost-clean-` and can be reached only from this computer. A version that does not exist ends with exit
code 2.

The other files are helpers: `computer.py` (an empty Ubuntu as the computer), `office.py` (computer and server together), the files for
Docker, and `versions.toml` with the versions and ports.
