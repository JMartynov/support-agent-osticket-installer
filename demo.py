"""Shows the whole way on an original osTicket in Docker: install, connect, repair, remove.

    python demo.py            step by step; you type, and each step says what to look at
    python demo.py --auto     plays the same steps alone and checks them, with a real Claude
    python demo.py --cleanup  removes what a stopped demo has left

Needs Docker and the built package (python build.py). Nothing outside this folder is changed: the
program goes into .demo, the key into a file there, and all tickets are made up.
"""

from __future__ import annotations

import argparse
import re
import shutil
import subprocess
import sys
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "clean"))

import build  # noqa: E402
from clean import CleanError, CleanOsTicket  # noqa: E402
from office import CODE, MAKE_TICKET, Office, subscription_token  # noqa: E402

VERSION = "1.18.5"
PACKAGE = build.DIST / f"{build.NAME}-{build.SOURCES['version']}"
SUBJECT = "FAKE Cannot connect after the update"
ERROR_LINE = re.compile(r"^  X   .+", re.MULTILINE)


class DemoError(RuntimeError):
    """What went wrong and what to do."""


@dataclass
class Demo:
    system: CleanOsTicket
    office: Office
    auto: bool
    code: str = ""

    # ------------------------------------------------------------------ the steps

    def prepare(self) -> None:
        """An osTicket that knows nothing of us, and one made-up ticket."""
        if not self.system.exists():
            self.system.up()
        self.system.upload(PACKAGE / "server")
        self.system.php(MAKE_TICKET, SUBJECT, "The app does not connect any more.")
        print(f"  osTicket {VERSION} runs: {self.system.url}/scp/")
        print(f"  User admin1; the password is in {self.system.env_file}")
        print("  Look at: Admin Panel > Manage > Plugins. There is none.")

    def install(self) -> None:
        """One line on this computer. It looks first, then installs into one folder."""
        self.office.install()

    def server(self) -> None:
        """The part on the server. With a real server the setup does this over SSH."""
        # The first address is wrong on purpose: a later step repairs it.
        words = ("install", "--allow", "192.0.2.7", "--plain-http", "--yes")
        done = self.system.setup(*words)
        found = CODE.search(done.stdout)
        if done.returncode != 0 or not found:
            raise DemoError(f"the plugin was not installed:\n{done.stderr}")
        self.code = found[0]
        hidden = CODE.sub("saf1.*** (hidden)", done.stdout)
        print(hidden if self.auto else done.stdout)
        print("  Look at osTicket: Plugins shows the AI Bridge, Agents shows 'support-agent'.")

    def refused(self) -> None:
        """The setup finds a problem: osTicket does not accept this computer yet."""
        text = self._setup("", self.code, "", "n", "n")
        self._expect("does not accept connections" in text or not self.auto, text)

    def allowed(self) -> None:
        """The administrator allows this computer. Now the setup goes through."""
        self.system.setup("allow", "--allow", self.system.address_of_callers(), "--yes")
        text = self._setup("", self.code, "1")
        self._expect("reads a test ticket" in text or not self.auto, text)

    def repair(self) -> None:
        """A file for Claude was damaged. The doctor finds it and repairs it."""
        (self.office.home / "osticket" / "workspace" / ".mcp.json").write_text("{}", "utf-8")
        found = self.office.run("doctor").stdout
        print("\n".join(ERROR_LINE.findall(found)))
        done = self.office.run("doctor --fix")
        print(done.stdout)
        self._expect(done.returncode == 0 and "Repaired." in done.stdout, done.stdout)

    def claude(self) -> None:
        """Claude reads the ticket. It has no tool for files, commands or replies."""
        if not self.auto:
            print("  Type: Triage ticket 1. To leave Claude: /exit")
            subprocess.run([str(self.office.program), "start"], env=self.office.environment())
            return
        if subscription_token() is None:
            print("  NOT RUN: there is no subscription token for automatic runs.")
            return
        answer = self.office.claude("Triage ticket 1. Write no note.", guide=False)
        print(answer.text)
        self._expect(answer.code == 0 and "read_ticket" in answer.used, answer.text)

    def remove(self) -> None:
        """Everything goes again: here and in osTicket. Notes in tickets stay."""
        self._expect(self.office.run("undo", "y").returncode == 0, "undo failed")
        done = self.system.setup("remove", "--yes")
        print(done.stdout)
        self._expect(done.returncode == 0, done.stderr)

    # ------------------------------------------------------------------ helpers

    def _setup(self, *typed: str) -> str:
        """The person answers; with --auto the demo types."""
        if self.auto:
            typed = typed[0 if shutil.which("ssh") and shutil.which("scp") else 1 :]
            text = self.office.run("setup --without-claude", *typed).stdout
            print(text)
            return str(text)
        print("  Server: press Enter to do it by hand. Then paste the connection code from above.")
        subprocess.run([str(self.office.program), "setup"], env=self.office.environment())
        return ""

    @staticmethod
    def _expect(is_right: bool, text: str) -> None:
        if not is_right:
            raise DemoError(f"this was not expected:\n{CODE.sub('saf1.***', text)}")

    def play(self) -> None:
        steps: tuple[Callable[[], None], ...] = (
            *(self.prepare, self.install, self.server, self.refused, self.allowed),
            *(self.repair, self.claude, self.remove),
        )
        for number, step in enumerate(steps, 1):
            print(f"\n=== {number} of {len(steps)}  {step.__doc__}\n", flush=True)
            if not self.auto:
                input("  Press Enter to start this step. ")
            step()

    def clean(self) -> None:
        self.system.down()
        self.office.remove()


def main() -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--auto", action="store_true")
    parser.add_argument("--cleanup", action="store_true")
    options = parser.parse_args()
    sys.stdout.reconfigure(errors="replace")  # type: ignore[union-attr]
    demo = Demo(CleanOsTicket(VERSION, "demo"), Office(HERE / ".demo", PACKAGE), options.auto)
    try:
        if options.cleanup:
            demo.clean()
            print("Removed.")
            return 0
        if not (PACKAGE / "SHA256SUMS").is_file():
            raise DemoError("the package is not built yet. Run: python build.py")
        demo.play()
        demo.clean()
        print("\nThe demo is finished and everything is removed.")
        return 0
    except (CleanError, DemoError) as error:
        print(f"\ndemo: {error}", file=sys.stderr)
    except (KeyboardInterrupt, EOFError):
        print("\nStopped.", file=sys.stderr)
    print("Next: python demo.py --cleanup, then start again.", file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
