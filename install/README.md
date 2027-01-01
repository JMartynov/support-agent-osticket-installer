# Support agent for osTicket

Connects a **test copy** of your osTicket with Claude on one computer. The agent reads tickets that you choose and writes
internal notes. It never writes to a customer.

## 1. Start

Open a terminal in this folder and run one line. Nothing else has to be installed before.

| System | Line |
| --- | --- |
| Windows | `powershell -ExecutionPolicy Bypass -File install.ps1` |
| Ubuntu, macOS | `sh install.sh` |

It looks first whether everything is there. If something is missing, it says what to do. Then it asks:

1. **Shall Claude guide you?** Both ways lead to the same result. Claude never sees the key.
2. **How do you reach the server?** Type `user@server`, and it does the work there over SSH.
3. **Which tickets are for the test?** Claude can open only these.

## 2. Only if there is no SSH

Copy the folder `server` to the osTicket server. An administrator runs there:

```sh
sudo php setup.php install --allow <address of your computer>
```

**Use it only on a test server that you trust:** the script runs osTicket's own files as administrator. Somebody who already controls
that osTicket could take over the server this way.

It asks before it changes something. At the end it shows a **connection code**. Treat it like a password, and paste it into the
setup on your computer.

## 3. Work with Claude

- **Terminal:** `support-agent start`
- **VS Code or a JetBrains IDE** with Claude Code: open the folder `support-agent/osticket/workspace`

Then type, for example: `Triage ticket 1`. Claude asks you before it writes a note.

## If something does not work

All messages, why they appear and what helps: [ERRORS.md](ERRORS.md).

| Command | What it does |
| --- | --- |
| `support-agent doctor --fix` | finds problems, repairs what is safe, and says what you have to do for the rest |
| `support-agent log` | shows the log. It holds no key, no address and no ticket text |
| `support-agent undo` | removes key, settings and records from this computer |
| `sudo php setup.php remove` | removes the plugin and its account from osTicket; notes stay |

`support-agent` lies in the folder `support-agent` of your user folder. The setup shows the complete path.

## Good to know

- Text of the tickets goes to Claude, a service of Anthropic. Use made-up tickets until the responsible person has agreed.
- The key is in the password store of your computer. Other programs that you start could read it there.

## Disclaimer

This software is given away free of charge, as is and without warranty. The [licences](LICENSES.md) apply; this text does not limit
the rights that they grant. No support, updates or availability are promised.

The software uses AI. Results can be wrong, incomplete or unsafe and need review by a person before use. It is not designed
for emergencies or for medical, legal, financial or other high-risk decisions. You choose which data goes to an AI provider.
You are responsible for data protection, your accounts and the terms of the connected services.

This is an independent project, neither affiliated with nor endorsed by the owners of the named products. Product names belong to
their owners and only say what the software works with.
