"""An original osTicket and an empty computer next to it, as the tests see them."""

from __future__ import annotations

import re

from clean import CleanOsTicket
from computer import Computer, Done

CODE = re.compile(r"saf1\.\S+")
SUBJECT = "FAKE Cannot connect after the update"
OFFICE = "support-agent/osticket"
#: A problem on the screen: a sign, the text, and on the next line what to do.
PROBLEM = re.compile(r"^  X   (.+)\n +-> (.+)", re.MULTILINE)


class World:
    def __init__(self, system: CleanOsTicket, computer: Computer) -> None:
        self.system = system
        self.computer = computer
        self.code = ""

    def server(self, *words: str) -> Done:
        done = self.system.setup(*words)
        if found := CODE.search(done.stdout):
            self.code = found[0]
        return Done(done.returncode, done.stdout + done.stderr)

    @property
    def key(self) -> str:
        """As it lies in the key file: this computer has no password store."""
        text = self.computer.run(f"cat {OFFICE}/settings/keys.json").text
        return text.split('"')[3]


def works(done: Done) -> str:
    assert done.code == 0, CODE.sub("saf1.***", done.text)
    return done.text


def fails(done: Done) -> str:
    """It stopped, and said what to do. Never with the words of a programmer."""
    text = CODE.sub("saf1.***", done.text)
    assert done.code == 1, text
    assert "Next: " in text or PROBLEM.search(text), text
    for word in ("Traceback", "Fatal error", "Stack trace", "No such file", "command not found"):
        assert word not in text, text
    return done.text


def problems(text: str) -> dict[str, str]:
    """What is wrong -> what to do."""
    found = dict(PROBLEM.findall(text))
    assert f"\n{text}".count("\n  X   ") == len(found), f"a problem without a next step:\n{text}"
    return found
