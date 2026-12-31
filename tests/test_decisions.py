"""The decision records are complete, linked in both directions, and each check exists."""

from __future__ import annotations

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
FOLDER = ROOT / "docs" / "decisions"
RECORDS = {file.stem: file for file in sorted(FOLDER.glob("D-*.md"))}
NEEDED = ("title", "status", "date", "owner", "why", "rejected", "price", "reopen when")


def fields(name: str) -> dict[str, str]:
    text = RECORDS[name].read_text(encoding="utf-8")
    return dict(re.findall(r"^- \*\*([a-z ]+):\*\* (.+)$", text, re.MULTILINE))


@pytest.mark.parametrize("name", RECORDS)
def test_a_record_is_complete(name: str) -> None:
    record = fields(name)

    assert [field for field in NEEDED if not record.get(field)] == []
    assert record["status"] in ("accepted", "proposed", "replaced")
    assert ("check" in record) != ("check missing" in record)
    if "check" in record:
        link = re.search(r"\]\((.+)\)", record["check"])
        assert link and (FOLDER / link[1]).is_file(), f"the check of {name} is gone"


@pytest.mark.parametrize("name", RECORDS)
def test_a_replaced_record_is_linked_in_both_directions(name: str) -> None:
    record = fields(name)
    assert (record["status"] == "replaced") == ("replaced by" in record)
    if new := record.get("replaced by"):
        assert fields(new)["replaces"] == name
    if old := record.get("replaces"):
        assert fields(old)["replaced by"] == name


def test_the_table_says_the_same_as_the_records() -> None:
    table = (FOLDER / "README.md").read_text(encoding="utf-8")
    rows = re.findall(r"^\| \[(D-\d+)\]\((D-\d+)\.md\) \| (.+) \| (\w+) \|$", table, re.MULTILINE)

    assert [(a, b) for a, b, _, _ in rows] == [(name, name) for name in RECORDS]
    for name, _, title, status in rows:
        assert (title, status) == (fields(name)["title"], fields(name)["status"])


def test_other_texts_name_only_decisions_that_are_in_force() -> None:
    texts = [ROOT / "AGENTS.md", ROOT / "docs/ARCHITECTURE.md", *ROOT.glob(".claude/skills/*/*.md")]
    named = {name for file in texts for name in re.findall(r"D-\d{3}", file.read_text("utf-8"))}

    assert named
    assert [name for name in sorted(named) if fields(name)["status"] == "replaced"] == []


@pytest.mark.parametrize(
    "role", ["architect", "developer", "engineer", "reviewer", "security-reviewer"]
)
def test_each_role_has_its_skill(role: str) -> None:
    text = (ROOT / ".claude" / "skills" / role / "SKILL.md").read_text(encoding="utf-8")
    assert text.startswith(f"---\nname: {role}\ndescription: ")
