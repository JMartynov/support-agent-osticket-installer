# support-agent-osticket-installer

[![tests](https://github.com/JMartynov/support-agent-osticket-installer/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/JMartynov/support-agent-osticket-installer/actions/workflows/ci.yml) [![licence: MIT](https://img.shields.io/badge/licence-MIT-blue)](LICENSE) [![Python 3.11 or later to build](https://img.shields.io/badge/Python%20to%20build-3.11%2B-3776ab)](docs/installation.md#what-you-need)

Connects a **test copy** of [osTicket](https://osticket.com) with Claude. One line installs everything: the plugin on the server,
the MCP server (the program that gives Claude its tools) on your computer, and a ready folder for Claude Code. Part of the
[Support Agent Framework](https://github.com/JMartynov/support-agent-core).

> **Status:** early. Tested on Windows 11 and Ubuntu 24.04 with osTicket 1.16.6, 1.17.9, 1.18.1 and 1.18.5 on
> Apache, and 1.18.5 on Nginx, with made-up tickets only. On macOS only the installation was
> tested, on GitHub's computers, not the whole way. Do not connect it to a helpdesk with real customers.

## Which problem do you have?

| Problem | What to do | What happens |
| --- | --- | --- |
| "I want to understand a new ticket quickly" | Say to Claude: `Triage ticket 1` | Claude reads it, says what it is about, what is missing and what to do next |
| "Somebody must have answered this before" | `Is there an article about this?` | It searches the FAQ of osTicket and the ticket history |
| "Writing replies takes long" | `Draft a reply that asks for the missing data` | You get a text. **You** copy and send it |
| "The second level asks for the same facts again" | `Write a note for the second level` | An internal note with the facts, after you have said yes |
| "I only want to see it first" | [`python demo.py`](docs/quick-start.md#without-a-helpdesk-the-demo) | The whole way on made-up data. Needs Docker and [one preparation](docs/quick-start.md#without-a-helpdesk-the-demo) |
| "An AI must not do harm" | [What protects you](docs/ARCHITECTURE.md#claude-and-secrets) | See the next line |

**What it never does:** write to a customer, change a ticket, or open a ticket that you did not choose for the test.

## What you need

- A **test copy** of osTicket 1.16, 1.17 or 1.18 with PHP 8.1 or later, and a backup of it
- No e-mail from this copy to real customers, and none fetched from their mailbox. The check on the server warns you, and
  [this page](docs/ERRORS.md#a-test-copy-must-not-write-to-real-customers) says how to switch it off
- Access to its server as administrator: SSH, or a person who runs one command for you
- A computer with Windows 10 or later, Ubuntu or macOS, and about 600 MB of space
- For the work with Claude: [Claude Code](https://code.claude.com/docs/en/setup) 2.1.295 or later and an account
- To build the package: Git, Python 3.11 or later, and [uv](https://docs.astral.sh/uv/)

Versions, rights and how to check each point: [docs/installation.md](docs/installation.md).

## Quick start

**1.** Build the package. There is no public download yet.

```bash
git clone https://github.com/JMartynov/support-agent-osticket-installer.git
cd support-agent-osticket-installer
python build.py
cd dist/support-agent-osticket-0.1.0
```

**2.** Run one line. It looks first and says what is missing.

| System | Line | Only look |
| --- | --- | --- |
| Windows | `powershell -ExecutionPolicy Bypass -File install.ps1` | add `-Check` |
| Ubuntu, macOS | `sh install.sh` | add `--check` |

**3.** Answer the questions: [what to answer](docs/quick-start.md#3-answer-the-questions). At the end you read "Ready".

**4.** Start Claude with `support-agent start`, or open the folder `support-agent/osticket/workspace` in your IDE. Then type
`Triage ticket` and its number.

### Without SSH

Give the folder `server` of the package to the administrator of the server. There:

```sh
sudo php setup.php check                         # looks, changes nothing
sudo php setup.php install --allow 192.0.2.10    # the address of your computer; asks before it changes something
```

**Use it only on a test server that you trust:** the script runs osTicket's own files as administrator. Somebody who already controls
that osTicket could take over the server this way.

At the end it shows a **connection code**. Treat it like a password. On your computer, leave the question for the server empty and paste
the code.

## Most used commands

`support-agent` is in the folder `support-agent` of your user folder. Type `~/support-agent/support-agent doctor`, or on Windows
`& "$HOME\support-agent\support-agent.cmd" doctor`.

| Command | What it does |
| --- | --- |
| `support-agent start` | Opens Claude in the right folder |
| `support-agent doctor --fix` | Finds problems, repairs what is safe, and says what you have to do for the rest |
| `support-agent setup` | Other tickets or another server. Your rules stay |
| `support-agent log` | Shows what happened, without keys, addresses and ticket text |
| `support-agent undo` | Removes key, settings and records from this computer. [What is left to do](docs/installation.md#update-go-back-remove) |
| `sudo php setup.php remove` | On the server: removes the plugin and its account. Notes in tickets stay |

All commands and options: [docs/cli.md](docs/cli.md).

## Something does not work?

The short way: `support-agent doctor --fix`.

| You see | Do this |
| --- | --- |
| "Files of this package are damaged or were changed" | Start the script in `dist/`, not the one in `install/` |
| "… cannot be reached" | Behind a company proxy set `HTTPS_PROXY` |
| "osTicket does not accept connections from this computer" | On the server: `sudo php setup.php allow --allow ADDRESS` |
| "The key is wrong or was replaced" | `support-agent doctor --fix`, or on the server `sudo php setup.php new-code` |
| Claude may not open a ticket | It is not one of your test tickets: `support-agent setup` |

More: [troubleshooting](docs/troubleshooting.md), [all messages](docs/ERRORS.md). Not there?
[Report it](https://github.com/JMartynov/support-agent-osticket-installer/issues/new/choose), without keys, server addresses and text of
real tickets.

## Documentation

| Document | For what |
| --- | --- |
| [Installation](docs/installation.md), [quick start](docs/quick-start.md) | What you need, every step with a check, update and removal |
| [Commands](docs/cli.md), [configuration](docs/configuration.md) | Every option, file and variable; also build, tests and demo for developers |
| [Troubleshooting](docs/troubleshooting.md), [messages](docs/ERRORS.md) | From what you see to the solution |
| [Architecture](docs/ARCHITECTURE.md), [why it is built this way](docs/best-practices.md), [decisions](docs/decisions/README.md) | Parts, reasons, what was refused. The decisions bind everybody |
| [Rules](AGENTS.md), [text in the package](install/README.md) | For people and coding agents who change something |

The index with every page: [docs/README.md](docs/README.md).

## Related repositories

- [support-agent-core](https://github.com/JMartynov/support-agent-core): core and setup program
- [adapter-osticket](https://github.com/JMartynov/adapter-osticket): talks to osTicket
- [osticket-ai-bridge](https://github.com/JMartynov/osticket-ai-bridge): the plugin
- [support-agent-osticket-template](https://github.com/JMartynov/support-agent-osticket-template): starting point for an own setup
- [support-agent-hubspot-installer](https://github.com/JMartynov/support-agent-hubspot-installer): the same for HubSpot

## Security and privacy

- **Text of the tickets goes to Claude,** a service of Anthropic. Use made-up tickets until the responsible person has agreed.
- The key lies in the password store of your computer. Claude never sees it, but other programs that you start could read it there.
- The plugin changes no file of osTicket and can be removed completely.
- Found a security problem? [SECURITY.md](SECURITY.md).

## Disclaimer

This software is given away free of charge, as is and without warranty. The [licence](LICENSE) applies; this text does not limit
the rights that it grants. No support, updates or availability are promised.

The software uses AI. Results can be wrong, incomplete or unsafe and need review by a person before use. It is not designed
for emergencies or for medical, legal, financial or other high-risk decisions. You choose which data goes to an AI provider.
You are responsible for data protection, your accounts and the terms of the connected services.

This is an independent project, neither affiliated with nor endorsed by the owners of the named products. Product names belong to
their owners and only say what the software works with.

## Licence

MIT, see [LICENSE](LICENSE). The folder `server` of the package comes from osticket-ai-bridge and has the licence GPL-2.0;
the package says so in `LICENSES.md`.

### Licence of contributions

By opening a pull request you offer your contribution under the licence of this repository. Sign off each commit
(`git commit -s`) to confirm the [Developer Certificate of Origin](https://developercertificate.org/): you may submit this code,
and your employer or others with rights to it agree. Check generated code for copied parts before you submit it.
