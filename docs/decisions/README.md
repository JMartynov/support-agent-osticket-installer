# Decisions

One file for each decision that is expensive to reverse. **These decisions bind everybody who changes this repository, people and
coding agents.** Whoever wants something else asks the owner first and does not start to build.

| Nr | Decision | Status |
| --- | --- | --- |
| [D-001](D-001.md) | One small repository for each helpdesk; the shared setup program lives in the core. | accepted |
| [D-002](D-002.md) | osTicket comes first, then HubSpot. | accepted |
| [D-003](D-003.md) | One line starts the installation, and nothing has to be installed before. | accepted |
| [D-004](D-004.md) | Windows, macOS and Ubuntu are supported, and the pipeline tests all three. | accepted |
| [D-005](D-005.md) | The setup works with Claude and without it, and asks at the start. | accepted |
| [D-006](D-006.md) | Claude never sees a key, a connection code, an address or the text of a ticket during the setup. | accepted |
| [D-007](D-007.md) | Keys are kept in the password store of the operating system. | accepted |
| [D-008](D-008.md) | First all conditions are checked and shown as one list. Nothing is changed before all are met. | accepted |
| [D-009](D-009.md) | Each step checks its own condition, works, and checks its result. | accepted |
| [D-010](D-010.md) | Every message is meaningful: what is wrong, and what to do next. | accepted |
| [D-011](D-011.md) | Every problem that an installer can report has a test that causes it. | accepted |
| [D-012](D-012.md) | The installers find problems, repair what is safe, and write a log without secrets. | accepted |
| [D-013](D-013.md) | Steps are automatic where possible. A manual step shows the exact command, and the program checks the result itself. | accepted |
| [D-014](D-014.md) | Easy for people comes first: few questions, a sensible answer already given, progress, and one next step at the end. | accepted |
| [D-015](D-015.md) | Everything that an installer makes can be taken back, except notes in tickets. | accepted |
| [D-016](D-016.md) | Replies to customers and changes of tickets stay off. | accepted |
| [D-017](D-017.md) | Automatic runs with a real Claude use only a subscription, never a paid key. | accepted |
| [D-018](D-018.md) | The package is built once, from fixed commits, and exactly this package is tested on all systems. | accepted |
| [D-019](D-019.md) | The scripts are written in the shell of the system. There is no installer program. | accepted |
| [D-020](D-020.md) | Claude Code comes first. A package for the Claude desktop app follows later. | accepted |
| [D-101](D-101.md) | The part on the server is done over SSH, or by hand with one command. | accepted |
| [D-102](D-102.md) | The access to the server is proved before a file is copied: sign-in, PHP, administrator, space, folder of osTicket. | accepted |
| [D-103](D-103.md) | osTicket itself is never changed. The setup uses osTicket's own functions and writes no SQL. | accepted |
| [D-104](D-104.md) | All versions of osTicket that the plugin can support are supported. What differs is in one file for each series. | accepted |
| [D-105](D-105.md) | One connection code holds address and key. | accepted |
| [D-106](D-106.md) | A refused request never says which address the server saw. | accepted |
| [D-107](D-107.md) | The plugin is installed as a folder, not as one .phar file. | accepted |

*Accepted* means in force. *Proposed* means that the code follows it, but the maintainer has not confirmed it yet.
Numbers below 100 are the same in both installer repositories.

## What a record holds

`title`, `status`, `date`, `owner` who can say yes, `why`, `rejected` with its best argument, `price`, `reopen when`, and `check`: the
file that notices a break. `check missing` says why there is none.

## How a decision changes

1. Write a new record with `replaces: D-…`. Do not rewrite the old one: set its status to `replaced` and add `replaced by: D-…`.
2. Correct this table, [ARCHITECTURE.md](../ARCHITECTURE.md), [AGENTS.md](../../AGENTS.md) and the test in the same change.
3. Do not invent a reason that nobody remembers. Write "reason unknown".

`tests/test_decisions.py` checks the fields, the links and this table.
