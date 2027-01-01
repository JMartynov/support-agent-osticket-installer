# support-agent-osticket-installer

Connects a **test copy** of [osTicket](https://osticket.com) with Claude. One line installs everything: the plugin on the server, the MCP
server on your computer, and a ready folder for Claude Code. Part of the
[Support Agent Framework](https://github.com/JMartynov/support-agent-core).

> **Status:** early. Tested on Windows 11 and Ubuntu 24.04 with osTicket 1.16.6, 1.17.9, 1.18.1 and 1.18.5 on
> Apache, and 1.18.5 on Nginx, with made-up tickets only. **Not tested on macOS yet.** Do not connect it to a helpdesk with real customers.

## What you can do with it

| You want to | Say to Claude | What happens |
| --- | --- | --- |
| Understand a new ticket quickly | `Triage ticket 1` | Claude reads it, says what it is about, what is missing and what to do next |
| Find the answer | `Is there an article about this?` | It searches the FAQ of osTicket and the ticket history |
| Prepare a reply | `Draft a reply that asks for the missing data` | You get a text. **You** copy and send it |
| Hand a case over | `Write a note for the second level` | An internal note with the facts, after you have said yes |

**What it never does:** write to a customer, change a ticket, or open a ticket that you did not choose for the test.

## What you need

- A **test copy** of osTicket 1.16, 1.17 or 1.18 with PHP 8.1 or later, and a backup of it
- No e-mail from this copy to real customers. The check on the server warns you, and
  [this page](docs/ERRORS.md#a-test-copy-must-not-write-to-real-customers) says how to switch it off
- Access to its server as administrator: SSH, or a person who runs one command for you
- A computer with Windows 10 or later, Ubuntu or macOS, and about 600 MB of space
- For the work with Claude: [Claude Code](https://code.claude.com/docs/en/setup) 2.1.295 or later and an account

## Install

> **There is no public download yet.** Until the first release the package has to be [built](#for-developers); it is then in `dist/`. The
> scripts in `install/` do not work without it.

**1.** Unpack the package, open a terminal in its folder and run one line. Nothing else has to be installed before.

| System | Line |
| --- | --- |
| Windows | `powershell -ExecutionPolicy Bypass -File install.ps1` |
| Ubuntu, macOS | `sh install.sh` |

Only want to look? Add `-Check` on Windows or `--check` elsewhere: it lists what is missing and installs nothing.

**2.** Answer the questions.

| Question | What to answer |
| --- | --- |
| Shall Claude guide you? | As you like. Both ways lead to the same result, and Claude never sees the key |
| How do you reach the server? | `user@server`. Your password goes only to the SSH program of your computer |
| Which tickets are for the test? | One or two made-up tickets. Claude can open only these |

**3.** At the end you read "Ready". Start Claude with `support-agent start`, or open the folder `support-agent/osticket/workspace` in
your IDE. Then type `Triage ticket` and its number.

### Without SSH

Give the folder `server` of the package to the administrator of the server. There:

```sh
sudo php setup.php check                                         # looks, changes nothing
sudo php setup.php install --allow <address of your computer>    # asks before it changes something
```

**Use it only on a test server that you trust:** the script runs osTicket's own files as administrator. Somebody who already controls
that osTicket could take over the server this way.

At the end it shows a **connection code**. Treat it like a password. On your computer, leave the question for the server empty and paste
the code.

## Commands for later

`support-agent` is in the folder `support-agent` of your user folder, so type for example `~/support-agent/support-agent doctor`, or on Windows
`& "$HOME\support-agent\support-agent.cmd" doctor`. `setup.php` is in the folder that you gave to the administrator, or after the way over SSH in
`~/support-agent-setup/server` on the server.

| Command | What it does |
| --- | --- |
| `support-agent start` | Opens Claude in the right folder |
| `support-agent doctor --fix` | Finds problems, repairs what is safe, and says what you have to do for the rest |
| `support-agent setup` | Other tickets or another server. Your rules stay |
| `support-agent log` | Shows what happened, without keys, addresses and ticket text |
| `support-agent undo` | Removes key, settings and records from this computer. The program stays until you delete the folder `support-agent` |
| `sudo php setup.php remove` | Removes the plugin and its account from osTicket. Notes in tickets stay |

## Something does not work?

**[All errors, what they mean and how to solve them](docs/ERRORS.md).** The short way: `support-agent doctor --fix`.

Not in the list? [Report it](https://github.com/JMartynov/support-agent-osticket-installer/issues/new/choose). The form asks for everything that we
need. Never send a connection code, a key, a server address or the text of a real ticket.

## Good to know

- **Text of the tickets goes to Claude,** a service of Anthropic. Use made-up tickets until the responsible person has agreed.
- The key lies in the password store of your computer. Other programs that you start could read it there.
- The plugin changes no file of osTicket and can be removed completely.

## For developers

```sh
python build.py                                  # builds the package into dist/ (needs git and uv)
python -m pytest                                 # package, decisions, completeness: a second
python -m pytest -m installer                    # installs on this computer into a temporary folder
python -m pytest -m clean --system 1.18.5        # an original osTicket in Docker, with each fault and warning once
python -m pytest -m clean tests/test_nginx.py    # the same osTicket behind Nginx
python demo.py                                   # shows the whole way in 11 steps, on an osTicket in Docker
```

| Document | For what |
| --- | --- |
| [Architecture](docs/ARCHITECTURE.md) | Parts, steps, access to the server, versions of osTicket, secrets |
| [Decisions](docs/decisions/README.md) | What was chosen, what was refused and why. They bind everybody |
| [Rules](AGENTS.md) | For people and coding agents, with five skills |
| [Text in the package](install/README.md) | The short guide that users get |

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
