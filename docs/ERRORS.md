# When something goes wrong

Every message of the installer has two parts: **what is wrong**, and after `->` or `Next:` **what to do**. This page explains more:
why it happens, and how to solve it. Search it for the words that you see.

## First try this

`support-agent` is in the folder `support-agent` of your user folder. Type the complete path:

| System | Example |
| --- | --- |
| Windows (PowerShell) | `& "$HOME\support-agent\support-agent.cmd" doctor` |
| Ubuntu, macOS | `~/support-agent/support-agent doctor` |

| Step | Command | What happens |
| --- | --- | --- |
| 1 | `support-agent doctor` | Looks at everything and changes nothing |
| 2 | `support-agent doctor --fix` | Repairs what is safe, and asks you for what it cannot know |
| 3 | `support-agent log` | Shows what happened. No key, no address and no ticket text is in it |

On the server the same is `sudo php setup.php check`. If the installation went over SSH, the script is in the home folder of the user who
signed in: `sudo php ~/support-agent-setup/server/setup.php check`.

**Nothing breaks if you repeat a command.** Finished steps are not done twice. One exception: each `new-code` makes the code before it
worthless, also on other computers. If the installer stops before the first change, it says
"nothing was installed" or "nothing was changed", and that is meant literally.

## Where are you?

- [Installing on your computer](#1-installing-on-your-computer)
- [Signing in to the server](#2-signing-in-to-the-server)
- [Installing the plugin on the server](#3-installing-the-plugin-on-the-server)
- [Connecting your computer with osTicket](#4-connecting-your-computer-with-osticket)
- [Daily use](#5-daily-use)
- [Removing everything](#6-removing-everything)
- [Reporting an error](#7-reporting-an-error)

## 1. Installing on your computer

| You see | Why | What helps |
| --- | --- | --- |
| **This kind of computer is not supported**, or **This Windows is not supported** | The program exists for 64-bit Windows 10 and later, macOS, and Linux on x86_64 or ARM64 | Use another computer |
| **This Linux uses musl** | Small systems such as Alpine lack a part that Python needs | Use Debian, Ubuntu or Fedora |
| **This runs as root** | Everything would belong to the administrator, and Claude could not use it | Start it without `sudo` |
| **Only … MB are free** | Python and its packages need about 600 MB while they are installed | Make room, or choose another disk with `SUPPORT_AGENT_HOME` as shown |
| **… cannot be written** | The folder belongs to somebody else or is protected | Choose another folder as shown |
| **Basic programs are missing** (Linux) | A very small system has no `curl` or `tar` | Run the line that is shown; it fits your system |
| **Files of this package are damaged or were changed** | The download stopped early, or somebody changed a file. The installer uses none of them | Unpack the original again. If it happens twice, download it again |
| **… cannot be reached** | No internet, or your company allows it only through a proxy | Open the address in a browser. If that works, ask your IT for the proxy and set `HTTPS_PROXY` as shown |
| **The certificate of … is not trusted here** | Your company reads HTTPS traffic with its own certificate, or `ca-certificates` is missing | Ask your IT for the certificate file and set it as shown. **Do not** switch the check off |
| **The support agent is running, so its files are locked** (Windows) | Claude or your IDE still uses it | Close them and start again |
| **not understood: …** | A typing mistake in the command | Use one of the lines that are shown |
| **"…" was not reached** | A step stopped, often because of the internet | Start the same line again. It goes on where it stopped |
| **"…" was checked and is not right** | The step ended without an error, but its result is wrong | Start again. If it stays, [report it](#7-reporting-an-error) |
| **"…" cannot start, because an earlier step is not complete** | Something was deleted in between | Start again |
| **An unexpected error** | We did not think of this | Start again. If it stays, [report it](#7-reporting-an-error) |

## 2. Signing in to the server

You type `user@server`. The installer uses the SSH program of your computer. Your password goes only to that program.

| You see | Why | What helps |
| --- | --- | --- |
| **ssh: Could not resolve hostname** | The name is wrong, or the server is only known inside the company | Check the name. Switch on the VPN |
| **Permission denied** | Wrong user or password, or the server wants a key | Try `ssh user@server` yourself. If that fails too, ask the administrator |
| **Host key verification failed** | The server is not the one that you met before. It may be new, or somebody is in between | **Stop.** Ask the administrator whether the server was changed |
| **The command 'php' is missing on the server** | osTicket runs in the web server, but there is no PHP for the command line | An administrator installs `php-cli` |
| **This user cannot act as administrator (sudo)** | The files of osTicket belong to another user | Sign in as another user, or [do it by hand](../README.md#without-ssh) |
| **The home folder of this user is full or cannot be written** | There is no room for 20 MB | Make room there |
| **The administrator's password (sudo) was refused, or osTicket is not in this folder** | One of the two; the text above it says which | Type the password again, or use another user |
| **This folder cannot be used here** | The path has a space or a special character, or does not begin with `/` | Correct it. If it really has one, do this part by hand |
| **The files did not arrive on the server** | The connection was lost in the middle | Try again. The half copy is deleted first |
| **There is no installed osTicket in this folder** | osTicket is in an unusual place | Ask for the folder that has `main.inc.php` in it. With Docker, the folder is inside the container: do it by hand there |

## 3. Installing the plugin on the server

First the script looks and lists what is missing. **Until it says "Continue?", nothing was changed.** The last line is then for example "2 problems found; nothing was changed". If it stops later, start it again:
it goes on where it stopped. Or take everything back with `remove`.

| You see | Why | What helps |
| --- | --- | --- |
| **the folder of osTicket is not clear** | None or more than one osTicket was found | Add `--web-root` with the right folder |
| **this is not the folder of an installed osTicket** | The folder exists, but `main.inc.php` or the settings are missing | Take the folder that has both |
| **osTicket … is not supported** | The plugin runs with 1.16, 1.17 and 1.18 | Update osTicket, or use a test copy with such a version |
| **osTicket … works, but gets no security fixes any more** | A warning. It goes on | Plan an update |
| **PHP … is too old** | The server has several PHP versions, or an old one | Start it with the newer one, for example `sudo php8.3 setup.php check` |
| **PHP lacks the module "…"** | The command line can have other modules than the web server | Install the named module, then `check` again |
| **The PHP module "mysqli" is missing** | The same, for the database | `sudo apt-get install php-mysql` |
| **osTicket itself does not start here** | Most often the database is not running | Open osTicket in a browser. If it does not work there either, the administrator has to look first |
| **The folder "ai-bridge" is missing next to setup.php** | Only a part was copied | Copy the whole folder `server` |
| **This account may not write to …** | It was started without `sudo` | Start it with `sudo` |
| **… exists already and was not made by this script**, or **osTicket already has a plugin "ai-bridge"** | Somebody installed the plugin by hand | Remove it in Admin Panel > Manage > Plugins, then move its folder away |
| **An agent "…" exists already**, or **A role "…" exists already** | The script wants to make its own and takes over nobody else's | Rename or delete the old one |
| **The address of osTicket is …, without HTTPS** | The key would travel readable through the network | Correct the Helpdesk URL. `--plain-http` is only for a test on one computer |
| **there is no active department "…"** | A typing mistake | Choose from the names that are shown |
| **--allow: "…" is no single address or small network** | The plugin would be open to too many computers | Give one address, such as `192.0.2.10` |
| **an address is needed** | Without `--allow` nobody could connect | Add the address of the computer with Claude, as the server sees it |
| **the bot account was refused** | osTicket did not like a value, most often the e-mail address | Add another one with `--email` |
| **the settings were refused** | A value does not fit | Change the named value |
| **could not make**, **could not write** or **could not delete …** | Rights or a full disk | Check both and start again |
| **… cannot be read** (`.setup.json`) | The note of the script about its own work is damaged, so it does not guess | Remove the plugin in the Admin Panel, delete its folder, install again |
| **The files of the plugin are not those of this package** | The package is newer, or files were changed | `install` copies them again. Settings and key stay |
| **This account may not read the settings of osTicket** | The command ran without administrator rights | Put `sudo` before it |
| **there is a link in the folder of the plugin** | This script makes no links. Somebody else did | Find out who and why. Delete the link, then start again |
| **The plugin is switched off, or it is set up twice** | Somebody changed it in the Admin Panel | Admin Panel > Manage > Plugins: switch on the plugin and exactly one instance |
| **The bot account is locked or was deleted** | The same | Unlock the agent "support-agent" in Admin Panel > Agents. If it is gone: `remove`, then `install` |
| **The plugin has no instance any more** | Somebody deleted it in the Admin Panel | `remove`, then `install`. You get a new code |
| **The plugin was deleted in the Admin Panel, but its files are still there** | Somebody removed it there | `remove`, then `install`. You get a new code |
| **osTicket did not take the plugin** | osTicket refused it while it was loading | Look for `ai-bridge` in the PHP error log |
| **osTicket did not store the settings** | They were sent, but are not there | Start again |
| **the step "…" was not started, because something it needs is missing**, or **the step "…" did not have the expected result** | Something changed in between | Start again; finished steps are skipped. If it stays: `remove`, then `install` |
| **stopped, nothing was changed** | You answered no | Start again whenever you want |

## 4. Connecting your computer with osTicket

| You see | Why | What helps |
| --- | --- | --- |
| **The code is not complete** | A part was lost while copying | Copy it again, from `saf1.` to its end, without a line break |
| **The code comes from another version** | Script and program are from different packages | Use the same package on both sides |
| **The address must start with https://** | See above: the key must not travel readable | Use the address with `https://` |
| **The name of the server was not found** | Typing mistake, or a VPN is needed | Open the address in a browser on this computer |
| **The server does not answer** | Off, a firewall, or a wrong port | Open osTicket in a browser on this computer. If that works, ask about the firewall |
| **The server took too long to answer** | Busy or a slow connection | Wait a minute |
| **The certificate of the server is not trusted by this computer** | It has run out, belongs to another name, or your company made it itself | A valid certificate. If your company made it: ask your IT for the file of its authority, and name it when the setup asks |
| **The server sends every request to another address** | For example from `http` to `https`, or from `example.org` to `www.example.org`. The key is not sent after it | Type the address that the browser shows at the end |
| **The server answers, but not the plugin** | The plugin is off, or the web server does not know the short address | `doctor --fix` tries the longer address by itself. Otherwise `sudo php setup.php check` |
| **osTicket reports an internal error** | A fault in PHP or in the plugin | Look for `ai-bridge` in the PHP error log |
| **osTicket does not accept connections from this computer** | Only named addresses may connect, and yours is new. This happens after a change of network or VPN | On the server: `sudo php setup.php allow --allow <address>`. `doctor --fix` does it over SSH |
| **osTicket accepts only HTTPS here** | A proxy handles HTTPS, and osTicket does not know it | `TRUSTED_PROXIES` in `include/ost-config.php` |
| **The key is wrong or was replaced** | Somebody made a new code | `doctor --fix`, or on the server `sudo php setup.php new-code` |
| **The plugin has no working bot account, or it is set up twice** | The account was deleted or locked, or there are two instances | Admin Panel > Manage > Plugins > AI Bridge: exactly one instance |
| **The plugin cannot write notes** | The account `support-agent` is missing or locked | Unlock it in Admin Panel > Agents |
| **This version of the plugin does not fit** | Plugin and program come from different packages | Install both from the same package |
| **This address now leads to another osTicket than before** | A new installation or a wrong address. The program stops, so that the key and the notes do not go to the wrong system | If it is right, run `support-agent setup` |
| **the helpdesk is not connected; nothing was stored** | You stopped before it worked | Solve the point marked with X, then `support-agent setup` |
| **the tickets cannot be read; nothing was stored** | The connection works, but the search in osTicket fails | Solve the point marked with X. Often osTicket is busy: try again |
| **Connected, but not ready** | There is no test ticket yet | Make one, then `support-agent setup` |
| **the setup is not finished** | You stopped, or Claude ended early | `support-agent setup` goes on |
| **There is no ticket yet** | A new osTicket is empty | Make a test ticket, then `support-agent setup` |

**Warnings** (`!`) do not stop you:

| You see | What it means |
| --- | --- |
| **The bot account may delete tickets** | It works, but the account can do more than it needs. Take the right away |
| **The plugin accepts connections from every address** | Name only this computer |
| **A proxy stands before osTicket** | osTicket sees the proxy and not you. Set `TRUSTED_PROXIES` |
| **The PHP module 'intl' is missing** | Some languages are searched less well |
| **Some tables of the database are of an old type** | A write that stops halfway could leave a part behind. Convert them after a backup |
| **This version of osTicket was not tested with the plugin** | Use it only with a copy |
| **This version of osTicket has known security problems** | Plan an update |
| **The FAQ of osTicket is empty** | Claude finds no article, because there is none. Everything else works. Add articles in the Agent Panel > Knowledgebase > FAQs |
| **No FAQ article is public** | All articles are internal, or their category is. Claude finds them and tells you, but takes no text for a customer from them. Make those public that customers may read |
| **This osTicket can send e-mail** | See [below](#a-test-copy-must-not-write-to-real-customers) |
| **Replies or changes are switched on in the plugin** | This setup does not use them. Switch them off |

### A test copy must not write to real customers

The support agent sends no e-mail. But a copy of a real osTicket keeps its mail settings, so a **person** who answers a ticket there writes
to the real customer, and osTicket itself can send automatic answers. `setup.php check` and `install` look for two ways:

| You see | How to switch it off |
| --- | --- |
| **This osTicket can send e-mail over … mail server(s) (SMTP)** | Admin Panel > Emails > Emails > open each address. In osTicket 1.17 and 1.18: Outgoing (SMTP). In 1.16: Sending Email via SMTP. Set it to Disable |
| **This osTicket can send e-mail with the program … of this server** | osTicket uses it without a mail server, **and also if the mail server fails**. Set `sendmail_path = /bin/true` in two places: in the `php.ini` of the web server, and in that of the command line, which the message names. If files next to it (`conf.d/*.ini`) set it too, change it there: they win. Then restart **PHP-FPM** (with Nginx, for example `sudo systemctl restart php8.4-fpm`) or Apache. Restarting Nginx alone changes nothing. If it still sends, look for `sendmail_path` in the pool files of PHP-FPM (`pool.d/*.conf`): they win over `php.ini` |

Then look again with `sudo php setup.php check`. It reads the PHP settings of the command line; those of the web server can differ, so make one
test: answer a made-up ticket that has your own address. Nothing may arrive. The setup changes none of these settings itself.

## 5. Daily use

| You see | Why | What helps |
| --- | --- | --- |
| **nothing is set up yet** | The program is installed, but not connected | `support-agent setup` |
| **Claude Code is too old to keep to the support tools, or does not tell its version** | Before version 2.1.295, Claude Code goes on with a tool even if the check before it cannot run | Look with `claude --version`, then `claude update`. In VS Code, update the extension as well: the program cannot see its version |
| **Claude Code is not installed**, or **The command 'claude' was not found** | The program works with Claude Code, but does not bring it | Install Claude Code, or use the extension in VS Code |
| **saf.yaml is missing**, or **cannot be read** | Deleted, or a mistake while editing, often a wrong indent | `support-agent setup`. It writes the file again. Your last file stays next to it as `saf.yaml.before`. If the file is gone, you need a new connection code: `new-code` on the server |
| **saf.yaml lacks a setting that the setup wrote** | Somebody deleted it. The number of the osTicket installation, for example, keeps the key away from another system | `support-agent setup` |
| **policy.yaml** or **kill_switch.yaml is missing** | Deleted | `doctor --fix` writes the example again |
| **… is no valid YAML** | A mistake while editing. The program does not overwrite your rules | Correct the file. Or delete it, then `doctor --fix` |
| **The folder for Claude was changed** | Somebody edited its files, or an older version of this program made them | `doctor --fix` puts them back |
| **the key … is missing in the password store** | It was deleted, or you are another user | `doctor --fix` |
| **No test ticket is chosen** | Claude can open none | `support-agent setup` |
| **The test ticket cannot be opened** | It was deleted, or moved to a department that the bot does not see | `support-agent setup`, and choose another |
| **The server for Claude did not answer within a minute** | The computer is busy, or a virus scanner looks at the new files | Wait, then `support-agent doctor` |
| **The server for Claude stops at once**<br>**The server for Claude is not complete**<br>**The server for Claude refuses requests** | Files are missing or damaged | Read what stands after "It says". Install the package again; your settings stay |
| **the last check found a problem** | Everything is stored, but the trial did not work. The point marked with X says why | `doctor --fix` |
| **it is not clear which helpdesk** | More than one is installed | Add `--helpdesk` with one of the names that are shown |
| Claude says that it may not open a ticket | It is not one of your test tickets. That is on purpose | `support-agent setup`, if it is really for the test |
| Claude knows no tools for tickets | Claude was started in another folder, or you refused the server | `support-agent start`. In an IDE open the folder `workspace` and accept the server |

## 6. Removing everything

| You see | Why | What helps |
| --- | --- | --- |
| **a file is in use** | Claude or your IDE is still open | Close them, then `support-agent undo` |
| **the password store did not delete the key** | The store of your computer is locked | Unlock it (macOS: Keychain Access, Ubuntu: Passwords), then `support-agent undo` |
| **The password store of this computer is locked, so it was not searched** | The key was in a file and is deleted. An older key could still be in the store | Unlock the store and delete what is named `support-agent` |
| **this script installed nothing here** | Another folder, or the plugin was installed by hand | Check `--web-root`. By hand: Admin Panel > Manage > Plugins |
| **the plugin is not installed by this script** | `allow` and `new-code` work only with the script's own installation | `install` first |
| **osTicket did not remove the plugin**<br>**osTicket did not delete the bot account** | osTicket refused it | Remove it in the Admin Panel, then run `remove` again |
| **something is left of the plugin** | A file or a setting stayed | Run `remove` again |

Three things stay until you delete them: the program (folder `support-agent` in your user folder), the copied files on the server (folder
`support-agent-setup` of the user who signed in), and notes that the agent wrote in tickets.

## 7. Reporting an error

1. Run `support-agent doctor` and `support-agent log`. On the server: the file `setup.log` next to `setup.php`.
2. Open an [issue](https://github.com/JMartynov/support-agent-osticket-installer/issues/new/choose) and fill in the form: what you did, what you
   saw, what you expected, your system, and the versions of osTicket and PHP.
3. **Look through the text before you send it.** The logs hold no key, but what you copy from the screen can. Never send:
   the connection code, a key, a password, your server's address, or the text of a real ticket.

A connection code was sent by mistake? Make it worthless at once: `sudo php setup.php new-code --yes`.

**A security problem never goes into an issue.** Use
[a private report](https://github.com/JMartynov/support-agent-osticket-installer/security/advisories/new).
