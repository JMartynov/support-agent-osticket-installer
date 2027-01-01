# Licences in this package

| Part | Licence | Text |
| --- | --- | --- |
| Folder `server`: the plugin for osTicket and its setup | GPL-2.0-only | [server/LICENSE](server/LICENSE) |
| Everything else in this package | MIT | [LICENSE](LICENSE) |

The two parts are separate programs. In daily use they talk over HTTP; the setup can copy the folder `server` to the osTicket
server and start its script there over SSH. The source code of the plugin is the PHP code in `server`.

The setup downloads the program uv, Python and the packages named in `third-party.txt`. They are not part of this package and have licences
of their own.
