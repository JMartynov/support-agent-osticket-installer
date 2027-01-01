"""The documents name every option, variable and source value of the code, and their links work."""

from __future__ import annotations

import re
import tomllib
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent.parent
#: Files that lie next to install/README.md only in the built package.
IN_PACKAGE = {
    "ERRORS.md": "docs/ERRORS.md",
    "LICENSE": "LICENSE",
    "LICENSES.md": "install/LICENSES.md",
}
LINK = re.compile(r"\]\((?!https?:)([^)\s]+)\)")


def read(name: str) -> str:
    return (HERE / name).read_text(encoding="utf-8")


def missing(names: set[str], page: str) -> list[str]:
    assert names, "nothing was found in the source"
    return sorted(name for name in names if not re.search(rf"{re.escape(name)}(?![\w-])", page))


def options() -> set[str]:
    shell = re.findall(
        r"case \"\$mode\" in '' \| ([a-z -]+(?:\| [a-z-]+)*)\)", read("install/install.sh")
    )
    windows = re.findall(r"\[switch\]\$(\w+)", read("install/install.ps1"))
    found = {word for line in shell for word in line.split(" | ")} | {f"-{w}" for w in windows}
    for script in ("build.py", "demo.py", "clean/clean.py"):
        names = re.findall(r"add_argument\(\"(--[a-z-]+)\"", read(script))
        assert names, script
        found |= set(names)
    return found


def variables() -> set[str]:
    text = read("install/install.sh") + read("install/install.ps1")
    return set(re.findall(r"\b(?:SUPPORT_AGENT_[A-Z_]+|HTTPS_PROXY|SSL_CERT_FILE)\b", text))


def source_values() -> set[str]:
    data = tomllib.loads(read("sources.toml"))
    return {f"`{name}`" for name in (*data, *data["uv"]) if name not in ("projects", "uv")}


def prose(name: Path) -> str:
    """The page without its blocks of code."""
    return re.sub(r"^```.*?^```", "", name.read_text(encoding="utf-8"), flags=re.S | re.M)


def headings(text: str) -> set[str]:
    titles = re.findall(r"^#+ (.+)$", text, re.M)
    return {re.sub(r"[^\w\- ]", "", title.lower()).replace(" ", "-") for title in titles}


def test_every_option_is_described() -> None:
    assert len(options()) >= 8
    assert missing(options(), read("docs/cli.md")) == []


def test_every_variable_and_source_value_is_described() -> None:
    page = read("docs/configuration.md")
    assert missing(variables(), page) == []
    assert missing(source_values(), page) == []


def test_a_missing_name_is_noticed() -> None:
    assert missing({"--new", "--old"}, "only --old and --newer") == ["--new"]


@pytest.mark.parametrize(
    "file", ["README.md", "install/README.md", *(f"docs/{p.name}" for p in HERE.glob("docs/*.md"))]
)
def test_links_lead_somewhere(file: str) -> None:
    for link in LINK.findall(prose(HERE / file)):
        name, _, anchor = link.partition("#")
        if file == "install/README.md" and name in IN_PACKAGE:
            name = "../" + IN_PACKAGE[name]
        target = (HERE / file).parent / name if name else HERE / file
        assert target.exists(), link
        assert not anchor or anchor in headings(prose(target)), link
