# Documentation of support-agent-osticket-installer

The installer connects a test copy of osTicket with Claude on one computer.

## I want to…

| I want to | Page |
| --- | --- |
| Know what I need, and install, update or remove it | [installation.md](installation.md) |
| Triage a first ticket with Claude | [quick-start.md](quick-start.md) |
| Look up a command or an option | [cli.md](cli.md) |
| Change a setting or a rule | [configuration.md](configuration.md) |
| Find out why something does not work | [troubleshooting.md](troubleshooting.md) |
| Look up a message | [ERRORS.md](ERRORS.md) |
| Understand how the parts work together | [ARCHITECTURE.md](ARCHITECTURE.md) |
| Know why it is built this way | [best-practices.md](best-practices.md), [decisions](decisions/README.md) |
| Change the code | [AGENTS.md](../AGENTS.md), [development commands](cli.md#for-developers) |

## All documents

| Document | Contents |
| --- | --- |
| [installation.md](installation.md) | What you need, accounts and rights, every step with a check, update and removal |
| [quick-start.md](quick-start.md) | The shortest way to a first ticket, with what the screen shows |
| [cli.md](cli.md) | The install scripts, `support-agent`, `setup.php`, and the scripts for developers |
| [configuration.md](configuration.md) | Environment variables, every file that is made, `sources.toml` |
| [troubleshooting.md](troubleshooting.md) | By what you see: cause, solution, and how to see that it works |
| [ERRORS.md](ERRORS.md) | Every message of the installer. This page is also in the package |
| [ARCHITECTURE.md](ARCHITECTURE.md) | Parts, the way through the setup, the way of one ticket, secrets, tests, open points |
| [best-practices.md](best-practices.md) | The reasons behind the design |
| [decisions/](decisions/README.md) | One page for each decision, with what was refused and why |
| [install/README.md](../install/README.md) | The short guide that lies in the package |
| [install/LICENSES.md](../install/LICENSES.md) | Which licence holds for which part of the package |

Outside of this folder: [README](../README.md), [AGENTS](../AGENTS.md) (rules for everybody who changes the code),
[SECURITY](../SECURITY.md), [LICENSE](../LICENSE).

## The other repositories

| Repository | What it is | Start with |
| --- | --- | --- |
| [support-agent-core](https://github.com/JMartynov/support-agent-core) | Core, MCP server and the setup program `support-agent` | [Documentation](https://github.com/JMartynov/support-agent-core/blob/main/docs/README.md), [overview of all installations](https://github.com/JMartynov/support-agent-core/blob/main/docs/installation.md) |
| [adapter-osticket](https://github.com/JMartynov/adapter-osticket) | The part that talks to osTicket | [Documentation](https://github.com/JMartynov/adapter-osticket/blob/main/docs/README.md) |
| [osticket-ai-bridge](https://github.com/JMartynov/osticket-ai-bridge) | The plugin for osTicket, and `setup.php` | [Documentation](https://github.com/JMartynov/osticket-ai-bridge/blob/main/docs/README.md) |
| [support-agent-osticket-template](https://github.com/JMartynov/support-agent-osticket-template) | Starting point for an own setup | [Documentation](https://github.com/JMartynov/support-agent-osticket-template/blob/main/docs/README.md) |
| [support-agent-hubspot-installer](https://github.com/JMartynov/support-agent-hubspot-installer) | The same installer for HubSpot | [Documentation](https://github.com/JMartynov/support-agent-hubspot-installer/blob/main/docs/README.md) |
