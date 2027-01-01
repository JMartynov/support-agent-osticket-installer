# Something does not work

Find what you see. Every single message of the installer is explained in [ERRORS.md](ERRORS.md).

## The short way

```powershell
& "$HOME\support-agent\support-agent.cmd" doctor --fix
```

```bash
~/support-agent/support-agent doctor --fix
```

It looks at everything, repairs what is safe and says what you have to do for the rest. **It works when** the last line is
`Everything works.`

Repeating a command breaks nothing: finished steps are not done twice.

## The installation stops

| You see | Cause | What to do | It works when |
| --- | --- | --- | --- |
| "running scripts is disabled on this system" | You started `install.ps1` directly | Use the whole line: `powershell -ExecutionPolicy Bypass -File install.ps1` | The list "Looking at this computer" appears |
| "… cannot be reached" | No internet, or only through a proxy | Set [`HTTPS_PROXY`](configuration.md#environment-variables) | `-Check` or `--check` shows only `ok` |
| "The certificate of … is not trusted here" | Your company checks HTTPS traffic | Ask your IT for the certificate file. [More](ERRORS.md#1-installing-on-your-computer) | The same |
| "Files of this package are damaged or were changed" | You started a script from `install/` of the repository, or the package is incomplete | [Build the package](installation.md#1-get-the-package), and start the script in `dist/` | "This package is complete and unchanged" |
| "This runs as root" | You used `sudo` | Without `sudo` | The list goes on |
| "… was not reached" | A download stopped | Run the same line again. It goes on where it stopped | `ok` for this step |
| `build: … failed` | Git or uv is missing, or there is no internet | Look at the lines below it. Check `git --version` and `uv --version` | Two paths are printed |

## The server or osTicket

| You see | Cause | What to do | It works when |
| --- | --- | --- | --- |
| "Permission denied" | Wrong user, password or key for SSH | Try `ssh user@server` yourself | You are signed in |
| "Host key verification failed" | The server is not the one from before | **Stop** and ask the administrator whether it was changed | The administrator has explained it |
| "This user cannot act as administrator (sudo)" | The user has too few rights | Another user, or [without SSH](../README.md#without-ssh) | The list on the server begins |
| "the folder of osTicket is not clear" | None or several were found | Add `--web-root /path/to/osticket` | `check` shows the version |
| "… without HTTPS" | The key would travel readable | Correct the address in Admin Panel > Settings > System > Helpdesk URL | `ok  osTicket uses HTTPS` |
| "This osTicket can send e-mail" | A copy still has the mail settings of the real helpdesk | [Switch it off](ERRORS.md#a-test-copy-must-not-write-to-real-customers) before you go on | The warning is gone |
| "The code is not complete" | A part was lost while copying | Copy from `saf1.` to the end, without a line break | "osTicket … is connected" |
| "osTicket does not accept connections from this computer" | Your address is new, for example after a change of network | On the server: `sudo php setup.php allow --allow ADDRESS` | `doctor` shows "is connected" |
| "The key is wrong or was replaced" | Somebody made a new code | `doctor --fix`, or a new code: `sudo php setup.php new-code` | The same |
| "The server answers, but not the plugin" | The plugin is off | `sudo php setup.php check` says why | The same |

More: [signing in](ERRORS.md#2-signing-in-to-the-server), [the plugin](ERRORS.md#3-installing-the-plugin-on-the-server),
[the connection](ERRORS.md#4-connecting-your-computer-with-osticket).

## Claude

| You see | Cause | What to do | It works when |
| --- | --- | --- | --- |
| "Claude Code is not installed" or "is too old" | Version 2.1.295 or later is needed | [Install or update it](https://code.claude.com/docs/en/setup), then `claude --version` | `ok  Claude Code is installed` |
| Claude knows no tools for tickets | It was started in another folder, or you refused the server | `support-agent start`. In an IDE open the folder `workspace`, and accept the server | `/mcp` in Claude shows the server |
| Claude says that it may not open a ticket | It is not one of your test tickets. This is on purpose | `support-agent setup`, and choose it | Claude reads it |
| Claude does not write a draft | The topic is in `stop_topics_high` | This is on purpose. Your rules: [policy.yaml](configuration.md#policyyaml) | – |
| "There is no ticket yet" | The helpdesk is empty | Make a test ticket, then `support-agent setup` | The ticket is in the list |
| "The folder for Claude was changed" | A file in `workspace` was edited | `support-agent doctor --fix` | "Repaired" |
| A change in `saf.yaml` or `policy.yaml` does nothing | They are read at the start | Close Claude and start it again | – |
| `support-agent` is not found | It is not in the search path | Type the [whole path](cli.md#support-agent) | – |

More: [daily use](ERRORS.md#5-daily-use), [removing everything](ERRORS.md#6-removing-everything).

## Look into the log

```bash
~/support-agent/support-agent log
```

```text
…/support-agent/osticket/log/setup.log
2027-01-01 20:30:16,435 INFO found: ok settings
2027-01-01 20:30:16,796 INFO found: ok helpdesk
2027-01-01 20:30:16,828 INFO found: ok workspace
```

It holds no key, no address and no ticket text. The install script has its own: `support-agent/install.log`. On the
server it is `setup.log` next to `setup.php`.

## Ask for help

Not in the list? [Report it](https://github.com/JMartynov/support-agent-osticket-installer/issues/new/choose), with the message, your system
and the
version of the package. Never send a connection code, a key, a server address or the text of a real
ticket. A security problem goes the way in [SECURITY.md](../SECURITY.md).
