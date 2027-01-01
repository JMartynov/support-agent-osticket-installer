# Quick start

From the package to a first ticket with Claude. What you need, and the details of each step: [installation.md](installation.md).

Only want to see it? The [demo](#without-a-helpdesk-the-demo) needs no helpdesk.

## 1. Build the package

```bash
git clone https://github.com/JMartynov/support-agent-osticket-installer.git
cd support-agent-osticket-installer
python build.py
cd dist/support-agent-osticket-0.1.0
```

`build.py` prints the folder and the zip file that it made. It needs [Git, Python and uv](installation.md#what-you-need).

## 2. Run one line

| System | Line |
| --- | --- |
| Windows | `powershell -ExecutionPolicy Bypass -File install.ps1` |
| Ubuntu, macOS | `sh install.sh` |

It looks first, then it installs into the folder `support-agent` in your user folder:

```text
Looking at this computer
  ok  …

Installing, a few minutes at the first time
  ok  The helper program uv 0.14.0 is loaded
  ok  Python 3.13 is installed, only for this program
  ok  All packages are installed and fit together
  ok  The program starts

Installed: …/support-agent/support-agent
```

## 3. Answer the questions

| Question | What to answer |
| --- | --- |
| Shall Claude guide you? | As you like. Both ways lead to the same result, and Claude never sees the key |
| How do you reach the server? | `user@server`. Your password goes only to the program `ssh` of your computer. Nothing, if there is no SSH |
| Connection code (only without SSH) | Paste what `sudo php setup.php install` printed on the server. It is not shown |
| Which tickets are for the test? | One or two made-up tickets. Claude can open only these |

This is how it looks without SSH, with made-up data:

```text
Support agent for osTicket
Nothing is written to the helpdesk during the setup. Stop with Ctrl+C at any time.

1 of 4  Connect the helpdesk
  …
  Connection code:
  ok  osTicket 1.18.5 is connected.
  ok  Replies to customers and changes of tickets are off.
  ok  FAQ articles: 4 public, 0 internal.

2 of 4  Choose test tickets
  Claude can open only the tickets that you choose. Take test tickets.
   1  #100021  FAKE Cannot connect after the update
   2  #100070  FAKE Editor loses changes
Tickets for the test (numbers with commas): 1,2

3 of 4  Rules
  ok  The key is stored outside of the settings and of Claude.
  ok  The settings are written.
  ok  The folder for Claude is ready.
  ok  Everything can be taken back with 'undo'.

4 of 4  Try everything once
  ok  The settings files are readable.
  ok  osTicket 1.18.5 is connected.
  ok  Replies to customers and changes of tickets are off.
  ok  FAQ articles: 4 public, 0 internal.
  ok  The folder for Claude is complete.
  ok  Claude Code is installed.
  ok  The server for Claude starts and reads a test ticket.

Ready. Start Claude in one of these ways:
  Terminal:            support-agent start
  VS Code, JetBrains:  open the folder …/support-agent/osticket/workspace
Then type: Triage ticket 3
```

`ok` is done, `!` works but deserves a look, `X` must be solved.

## 4. Ask Claude

```powershell
& "$HOME\support-agent\support-agent.cmd" start
```

```bash
~/support-agent/support-agent start
```

Type the last line that the setup showed, for example `Triage ticket 3`. The number is the one that osTicket uses inside; the setup
names it.

| Say to Claude | What happens |
| --- | --- |
| `Triage ticket 3` | It says what the ticket is about, what is missing and what to do next |
| `Is there an article about this?` | It searches the FAQ of osTicket |
| `Draft a reply that asks for the missing data` | You get a text. **You** copy and send it |
| `Write a note for the second level` | Claude Code asks you first. After your yes, an internal note is in the ticket |

Look into the ticket in osTicket: the note is there, and the customer did not get anything.

## 5. Take it back

```bash
~/support-agent/support-agent undo
```

It says what is left to do on the server. Everything about it: [removal](installation.md#update-go-back-remove).

## Without a helpdesk: the demo

The demo needs Docker, the built package, and once an image with the original osTicket, which another project builds:

```bash
git clone https://github.com/JMartynov/support-agent-core.git ../support-agent-core
git clone https://github.com/JMartynov/adapter-osticket.git ../adapter-osticket
cd ../adapter-osticket
uv run python docker/stand.py up 1.18.5
uv run python docker/stand.py down 1.18.5
cd ../support-agent-osticket-installer
```

Then, each time:

```bash
python demo.py
```

On Ubuntu and macOS the command is often `python3`. The demo starts an original osTicket with one made-up ticket on your computer, and shows the whole
way in 11 steps: look, install, connect, repair, remove. Everything lies in the folder `.demo`. If you stop in the middle:
`python demo.py --cleanup`.

## If something does not work

[troubleshooting.md](troubleshooting.md), or the short way: `support-agent doctor --fix`.
