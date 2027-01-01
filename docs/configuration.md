# Configuration

You need none of this for a normal installation: the setup asks for everything and writes the files. This page says what they
contain and what you can change.

## Environment variables

Set them in the terminal before you start the install script.

| Variable | Meaning | Default |
| --- | --- | --- |
| `SUPPORT_AGENT_HOME` | Folder for the program, its settings and its log. Needs 600 MB | `support-agent` in your user folder |
| `HTTPS_PROXY` | The proxy of your company, for the downloads only. osTicket is called directly and through no proxy. Such as `http://proxy.example.com:8080` | None |
| `SSL_CERT_FILE` | File with the certificate of your company, if it checks HTTPS traffic. Ubuntu and macOS | The certificates of the system |
| `SUPPORT_AGENT_ALLOW_ROOT` | `install.sh` only: allows the installation as root. For tests in containers; leave it alone otherwise | Root is refused |

```powershell
$env:SUPPORT_AGENT_HOME = "D:\support-agent"
```

```bash
export SUPPORT_AGENT_HOME=/other/folder
```

The start file `support-agent` remembers its folder, so later you do not need `SUPPORT_AGENT_HOME` any more. It sets
`SUPPORT_AGENT_COMMAND` (how the program is called) and `SUPPORT_AGENT_SERVER_FILES` (the files for the server) itself, and the program
sets `SUPPORT_AGENT_HELPDESK`. Do not set these three.

## Files on your computer

All of them are below `support-agent` in your user folder.

| File | What it is | May I change it? |
| --- | --- | --- |
| `app/` | The program with its own Python | No |
| `support-agent` or `support-agent.cmd` | The start file | No |
| `install.log` | What the install script did | Only to read |
| `osticket/settings/saf.yaml` | [The settings](#safyaml) | Yes |
| `osticket/settings/saf.yaml.before` | The settings before the last setup | Only to read |
| `osticket/settings/policy.yaml` | [The rules](#policyyaml) | Yes, you should |
| `osticket/settings/kill_switch.yaml` | [The switch for everything](#kill_switchyaml) | Yes |
| `osticket/settings/keys.json` | The key. Only if the computer has no password store | No |
| `osticket/data/saf_mcp.sqlite` | The agent's own records | No |
| `osticket/log/setup.log` | The log, without keys, addresses and ticket text | Only to read |
| `osticket/installed.json` | What the setup made, for `doctor` and `undo` | No |
| `osticket/workspace/` | The folder to open in Claude Code or an IDE | No: `doctor` reports changes, and `doctor --fix` takes them back |
| `osticket/guide/` | The same for a setup that Claude guides | No |

**The key** is in the password store of the system, for example the Credential Manager of Windows or the Keychain of macOS. It is never in
`saf.yaml`.

**When a change works:** `saf.yaml` and `policy.yaml` are read when Claude starts the server. Close Claude and start it again. Then run
`support-agent doctor`.

### saf.yaml

Written by `support-agent setup`. A new setup writes it again and keeps the file before as `saf.yaml.before`.

```yaml
adapter:
  plugin: osticket
  settings:
    mode: live
    bridge_url: https://helpdesk.example.com/api/ai-bridge/v1
    reading_key_env: OSTICKET_READING_KEY
    installation_id: 5f0c1b7a9e2d4c38
core:
  knowledge_visibility: internal
  policy_files: [/home/you/support-agent/osticket/settings/policy.yaml]
  kill_switch_file: /home/you/support-agent/osticket/settings/kill_switch.yaml
mcp:
  tenant_id: osticket_test
  acl_scopes: [support, all, osticket-internal]
  staff_ref: engineer_1
  database: /home/you/support-agent/osticket/data/saf_mcp.sqlite
  test_ticket_allowlist: ['104']
  ticket_search:
    enabled: true
```

| Setting | Meaning |
| --- | --- |
| `adapter.plugin` | The helpdesk: `osticket` |
| `adapter.settings.mode` | `live`: the connected osTicket, no emulator |
| `adapter.settings.bridge_url` | Address of the plugin |
| `adapter.settings.reading_key_env` | **Name** of the variable with the key. The program fills it from the password store |
| `adapter.settings.installation_id` | The one osTicket that is connected. If the address leads to another one, the program stops |
| `adapter.settings.ca_file` | Only if you named a certificate of your company |
| `core.knowledge_visibility` | `internal`: Claude may also read internal articles |
| `core.policy_files`, `core.kill_switch_file` | Where the next two files are |
| `mcp.tenant_id`, `mcp.staff_ref` | Names for the agent's records. They mean nothing outside |
| `mcp.acl_scopes` | Which groups of articles may be read |
| `mcp.database` | The agent's own records |
| `mcp.test_ticket_allowlist` | **The tickets that Claude may open.** Better changed with `support-agent setup` |
| `mcp.ticket_search.enabled` | Whether Claude may list tickets |

There are more settings. They belong to the
[core](https://github.com/JMartynov/support-agent-core/blob/main/docs/configuration.md) and to
[adapter-osticket](https://github.com/JMartynov/adapter-osticket/blob/main/docs/configuration.md). Replies to customers and changes of
tickets are
not in this file, so they are off.

### policy.yaml

Rules that the program applies to every ticket. Claude cannot change them. **They are examples:** go through them with the person who is
responsible for support. A new setup keeps your file.

| Part | Meaning |
| --- | --- |
| `version` | `1` |
| `topics` | The topics, each with the risk `LOW` or `HIGH` |
| `stop_topics_high` | A ticket about one of these goes to a person, and no draft is written |
| `topic_keywords` | Words that show a topic, as regular expressions in single quotes |

### kill_switch.yaml

```yaml
default:
  ai_enabled: true
```

`false` stops the agent: it writes nothing more, without a restart.

## On the server

`setup.php` writes the settings of the plugin. You change them in the Admin Panel of osTicket:
[configuration of the plugin](https://github.com/JMartynov/osticket-ai-bridge/blob/main/docs/configuration.md).

## For developers

### sources.toml

What `build.py` puts into the package. Change it on purpose: the commits were tested together.

| Key | Meaning |
| --- | --- |
| `version` | Version of the package, part of its name |
| `python` | The Python that the install scripts load |
| `helpdesk` | `osticket` |
| `[projects]` | Repository = commit. One line for each source |
| `[uv]` `version` | The version of uv that the scripts load |
| `SUM_LINUX_X64`, `SUM_LINUX_ARM`, `SUM_MAC_ARM`, `SUM_MAC_X64`, `SUM_WINDOWS` | Its checksum for each system. A file with another one is not unpacked |

`third-party.txt` lists all packages of others with version and checksums. Do not edit it: `python build.py --lock` writes it.

### Tests with a real Claude

`pytest -m claude` and `demo.py --auto` need `CLAUDE_CODE_OAUTH_TOKEN`, the token of a Claude **subscription**. A paid key is not used
([D-017](decisions/D-017.md)).

