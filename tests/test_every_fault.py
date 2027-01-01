"""Nobody adds a new problem without a test that causes it.

The built package is searched for everything that the installers can report. Each report must be
named by a test, or stand below with the reason why it cannot be caused.
"""

from __future__ import annotations

import re
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
TESTS = "\n".join(file.read_text(encoding="utf-8") for file in sorted(HERE.glob("test_*.py")))
#: Guards against something that the step before has already made sure of, or a race.
NOT_CAUSED = {
    "could not make": "the folder was looked at a moment before",
    "could not write @": "the folder was looked at a moment before",
    "could not delete": "the script works as administrator",
    "something is left of the plugin": "a guard after a removal that reported success",
    "the settings were refused": "the setup sends only values that it has checked",
    "osTicket did not store the settings": "a guard after a success",
    "osTicket did not take the plugin": "a guard after a success",
    "osTicket did not remove the plugin": "a guard inside osTicket",
    "osTicket did not delete the bot account": "a guard inside osTicket",
}


def literals(source: str, call: str) -> list[str]:
    """The first text of each call, without the values that are put in."""
    found = re.findall(call + r"""\(\s*(["'])(.+?)(?<!\\)\1""", source, re.DOTALL)
    return [
        re.sub(r"\{\$[^}]+\}|\$this->\w+|\$\w+", "@", text).replace('\\"', '"') for _, text in found
    ]


def is_named(text: str) -> bool:
    """A test expects fourteen letters of its longest part that holds no value."""
    longest = max((part.strip(' ":') for part in text.split("@")), key=len)
    size = min(14, len(longest))
    pieces = (longest[start : start + size] for start in range(len(longest) - size + 1))
    places = (TESTS, *NOT_CAUSED)
    return any(piece in place for piece in pieces for place in places)


def test_each_problem_on_the_server_is_caused(package: Path) -> None:
    source = (package / "server/program.php").read_text(encoding="utf-8")
    reports = literals(source, r"new SetupError") + literals(source, r"->problem")

    assert len(reports) > 25
    assert [text for text in reports if not is_named(text)] == []


def test_each_problem_of_the_install_scripts_is_caused(package: Path) -> None:
    unix = (package / "install.sh").read_text(encoding="utf-8")
    windows = (package / "install.ps1").read_text(encoding="utf-8")
    codes = set(re.findall(r"\bproblem ([a-z]+) \"", unix))
    codes |= set(re.findall(r"Write-Problem '([a-z]+)'", windows))

    assert len(codes) > 8
    assert [code for code in codes if f'"{code}"' not in TESTS and code != "running"] == []


def test_each_problem_of_the_program_is_caused(package: Path) -> None:
    source = ""
    for wheel in (package / "packages").glob("*.whl"):
        with zipfile.ZipFile(wheel) as packed:
            wanted = [
                n
                for n in packed.namelist()
                if re.search(r"saf_setup/\w+\.py|osticket/setup\.py", n)
            ]
            source += "".join(packed.read(name).decode() for name in wanted)
    codes = set(re.findall(r'"problem",\s*"(\w+)"', source))
    codes |= set(re.findall(r'^    "(\w+)": \(\n? *"[A-Z].*?(?:True|False)', source, re.M | re.S))
    codes |= set(re.findall(r'_problem\("(\w+)"\)', source))
    texts = {code: re.search(rf'"{code}": \(\s*"([^"]+)"', source) for code in codes}

    def is_caused(code: str) -> bool:
        text = texts[code]
        words = text[1].rstrip(".") if text else ""
        parts = re.findall(r'"([^"\n]{8,})"', TESTS)
        return f'"{code}"' in TESTS or any(part in words for part in parts)

    assert len(codes) > 12
    assert [code for code in sorted(codes) if not is_caused(code)] == []


#: These are caused in the tests of the projects that the package is built from.
TESTED_THERE = {
    "ticket_not_read": "support-agent-core, packages/setup/tests",
    "tools_missing": "support-agent-core, packages/setup/tests",
    "server_silent": "support-agent-core, packages/setup/tests",
    "server_error": "support-agent-core, packages/setup/tests",
    "server_stopped": "support-agent-core, packages/setup/tests",
}


def test_the_problems_of_the_server_for_claude_are_known(package: Path) -> None:
    source = program_files(package, r"saf_setup/doctor\.py")
    block = source.split("SERVER_PROBLEMS = {")[1].split("\n}")[0]

    assert set(re.findall(r'^    "(\w+)": \(', block, re.M)) == set(TESTED_THERE)


def program_files(package: Path, wanted: str) -> str:
    found = []
    for wheel in (package / "packages").glob("*.whl"):
        with zipfile.ZipFile(wheel) as packed:
            names = [name for name in packed.namelist() if re.search(wanted, name)]
            found += [packed.read(name).decode() for name in names]
    return "\n".join(found)


def test_each_problem_is_explained_in_the_guide(package: Path) -> None:
    """docs/ERRORS.md is for people; nobody should search it in vain."""
    guide = " ".join((HERE.parent / "docs/ERRORS.md").read_text(encoding="utf-8").split())
    server = (package / "server/program.php").read_text(encoding="utf-8")
    program = program_files(package, r"saf_setup/\w+\.py|osticket/(server_)?setup\.py")
    program = re.sub(r'"\n\s+"', "", program)  # a text over two lines
    reports = literals(server, r"new SetupError") + literals(server, r"->problem")
    reports += literals(program, r"SetupError") + literals(program, r"_missing")
    reports += re.findall(r'"(?:problem|warning)",\s*"\w+",\s*"([^"]+)"', program)
    reports += re.findall(r'^    "\w+": \(\n? *"([A-Z][^"]+)"', program, re.M)

    def is_explained(text: str) -> bool:
        """Its first words count: the ends of two messages can be the same."""
        parts = [part.strip(" \":.'") for part in re.split(r"@|\{[^}]*\}", text)]
        return next((part for part in parts if len(part) > 6), parts[0])[:24].rstrip() in guide

    assert len(reports) > 70
    unknown = [text for text in reports if not is_explained(text)]
    assert not unknown, "\n".join(unknown)


def test_each_warning_is_caused(package: Path) -> None:
    """Warnings count as well: a wrong one frightens people, a missing one harms them."""
    server = (package / "server/program.php").read_text(encoding="utf-8")
    warnings = literals(server, r"->warning")
    assert len(warnings) > 7
    assert [text for text in warnings if not is_named(text)] == []

    program = program_files(package, r"saf_setup/\w+\.py|osticket/setup\.py")
    codes = set(re.findall(r'"warning",\s*"(\w+)"', program))
    block = program.split("WARNINGS: Mapping")[1].split("\n}")[0]
    texts = re.findall(r'^    "\w+": \(\s*"([^"]+)"', block, re.M)
    assert len(texts) > 6
    assert [text for text in texts if not is_named(text)] == []

    assert len(codes) > 3
    assert [code for code in sorted(codes) if code not in TESTS] == []
