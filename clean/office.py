"""This computer as the one of a support engineer: everything in one folder that goes again."""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
from collections.abc import Iterator, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from clean import CleanError

TOKEN = "CLAUDE_CODE_OAUTH_TOKEN"  # noqa: S105 - a variable name
MODEL = "claude-sonnet-5-6"
CODE = re.compile(r"saf1\.\S+")
MAKE_TICKET = """
$errors = array();
$ticket = Ticket::create(array('name' => 'FAKE Mia', 'email' => 'mia@example.org', 'topicId' => 1,
    'subject' => $argv[1], 'message' => $argv[2], 'source' => 'API'), $errors, 'api', false, false);
echo json_encode($ticket ? $ticket->getId() : $errors);
"""
#: Prints the command with which the setup program starts Claude.
GUIDE_COMMAND = """
import json
from saf_setup import guide, workspace
from saf_setup.home import Home
print(json.dumps(guide.claude_command(Home.of("osticket"), workspace.claude_program() or "claude")))
"""
WORK_COMMAND = GUIDE_COMMAND.replace("guide.claude_command", "workspace.claude_command")


def subscription_token() -> str | None:
    """Automatic runs use only the subscription, never a paid key."""
    if token := os.environ.get(TOKEN):
        return token
    if sys.platform == "win32":
        import winreg

        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as key:
                return str(winreg.QueryValueEx(key, TOKEN)[0]) or None
        except OSError:
            return None
    return None


@dataclass
class Office:
    folder: Path
    package: Path
    _session: str = field(default="", init=False)

    @property
    def home(self) -> Path:
        return self.folder / "support agent"  # a space, as in many user names

    @property
    def program(self) -> Path:
        return self.home / ("support-agent.cmd" if sys.platform == "win32" else "support-agent")

    @property
    def python(self) -> Path:
        inside = "Scripts/python.exe" if sys.platform == "win32" else "bin/python"
        return self.home / "app" / "venv" / inside

    def environment(self) -> dict[str, str]:
        """The key goes to a file in the folder, never to this person's own password store."""
        foreign = ("ANTHROPIC_", "CLAUDE")
        env = {n: v for n, v in os.environ.items() if not n.upper().startswith(foreign)}
        return env | {
            "SUPPORT_AGENT_HOME": str(self.home),
            "PYTHON_KEYRING_BACKEND": "keyring.backends.fail.Keyring",
            "SUPPORT_AGENT_COMMAND": str(self.program),
            "PYTHONUTF8": "1",
        }

    def install(self) -> None:
        if sys.platform == "win32":
            words = ["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File"]
            words += [str(self.package / "install.ps1"), "-NoSetup"]
        else:
            words = ["sh", str(self.package / "install.sh"), "--no-setup"]
        done = subprocess.run(words, env=self.environment(), check=False, timeout=280)
        if done.returncode != 0:
            raise CleanError("the program could not be installed")

    def run(self, words: str, *typed: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [str(self.program), *words.split()],
            env=self.environment(),
            input="".join(f"{line}\n" for line in typed),
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            encoding="utf-8",
            timeout=120,
            check=False,
        )

    def key(self) -> str:
        file = self.home / "osticket" / "settings" / "keys.json"
        return str(json.loads(file.read_text(encoding="utf-8"))["OSTICKET_READING_KEY"])

    # ------------------------------------------------------------------ Claude

    def claude(self, prompt: str, *, guide: bool, allow: Sequence[str] = ()) -> Answer:
        """One question. Guide and daily work are two conversations; each goes on by itself."""
        code = GUIDE_COMMAND if guide else WORK_COMMAND
        words = json.loads(self._python(code))
        if guide:
            words.pop()  # the program's own first words
        if self._session:
            words += ["--resume", self._session]
        if allow:
            words += ["--allowedTools", ",".join(allow)]
        words += ["--model", MODEL, "--output-format", "stream-json", "--verbose", "--print"]
        token = subscription_token()
        if token is None:
            raise CleanError(f"{TOKEN} is not set")
        config = self.folder / "claude"
        config.mkdir(parents=True, exist_ok=True)
        env = self.environment() | {TOKEN: token, "CLAUDE_CONFIG_DIR": str(config)}
        done = subprocess.run(
            words,
            cwd=self.home / "osticket" / ("guide" if guide else "workspace"),
            env=env,
            input=prompt,
            capture_output=True,
            encoding="utf-8",
            timeout=170,
            check=False,
        )
        answer = Answer(done.stdout, done.returncode)
        self._session = answer.session
        return answer

    def new_conversation(self) -> None:
        self._session = ""

    def _python(self, code: str) -> str:
        done = subprocess.run(
            [str(self.python), "-c", code],
            env=self.environment(),
            capture_output=True,
            encoding="utf-8",
            check=True,
        )
        return done.stdout

    def remove(self) -> None:
        shutil.rmtree(self.folder, ignore_errors=True)


@dataclass(frozen=True)
class Answer:
    #: Everything that Claude got and wrote, as JSON lines.
    transcript: str
    code: int

    def _lines(self) -> Iterator[dict[str, Any]]:
        for line in self.transcript.splitlines():
            if line.startswith("{"):
                yield json.loads(line)

    @property
    def session(self) -> str:
        return next((str(x["session_id"]) for x in self._lines() if "session_id" in x), "")

    @property
    def offered(self) -> set[str]:
        """The tools that Claude has at all."""
        start = next(x for x in self._lines() if x.get("subtype") == "init")
        return set(start["tools"])

    @property
    def used(self) -> list[str]:
        return [
            block["name"].rpartition("__")[2]
            for line in self._lines()
            if line["type"] == "assistant"
            for block in line["message"]["content"]
            if block["type"] == "tool_use"
        ]

    @property
    def text(self) -> str:
        return next((str(x.get("result", "")) for x in self._lines() if x["type"] == "result"), "")
