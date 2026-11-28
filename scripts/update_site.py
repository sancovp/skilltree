#!/usr/bin/env python3
"""Regenerate the site's data from the design, the board and the changelog.

  DESIGN.md (## ITS VERSIONS)                          ─┐
  .claude/rules/skilltree_dev_states.md (THE VERSIONS) ├─►  site/data.json   (what the site renders)
  CHANGELOG.md (each release's entry)                  ─┘

The design's ITS VERSIONS is the one roadmap: the README is written from it, and the site shows it the same way,
each version marked released, next or planned from the board's RELEASED column. Run after a version moves:

    python3 scripts/update_site.py
"""
from __future__ import annotations

import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent.parent
DESIGN = ROOT / "DESIGN.md"
BOARD = ROOT / ".claude" / "rules" / "skilltree_dev_states.md"
CHANGELOG = ROOT / "CHANGELOG.md"
DATA_OUT = ROOT / "site" / "data.json"

PROJECT = "skilltree"
TAGLINE = "A navigable tree over flat skill dirs."
VERSION_ITEM = re.compile(r"^\s*[-*]\s+\*\*(?P<v>[^*]+)\*\*\s*(?:—|–|-|:)\s*(?P<text>.+)$")
RELEASE_ENTRY = re.compile(r"^##\s+(?P<date>\d{4}-\d{2}-\d{2})\s+—\s+(?P<v>\d+\.\d+\.\d+):\s*(?P<title>.+?)\s*$")
EARLIER_RELEASE = re.compile(r"^###\s+v?(?P<v>\d+\.\d+\.\d+)\s+—\s+(?P<date>\d{4}-\d{2}-\d{2})\s*$")


def section(text: str, heading: str) -> str:
    """The body of the design's `## <heading>` section, code blocks not read for headings."""
    out, inside, fence = [], False, False
    for line in text.splitlines():
        if line.startswith("```"):
            fence = not fence
        if not fence and line.startswith("## "):
            if inside:
                break
            inside = line[3:].strip().upper() == heading
            continue
        if inside:
            out.append(line)
    return "\n".join(out)


def design_versions(design_text: str) -> list[tuple[str, str]]:
    """Every version the design's ITS VERSIONS lists, in order, as (version, what it holds)."""
    joined: list[str] = []
    for line in section(design_text, "ITS VERSIONS").splitlines():
        if joined and line.startswith((" ", "\t")) and line.strip() and not VERSION_ITEM.match(line):
            joined[-1] += " " + line.strip()
        else:
            joined.append(line)
    return [(m.group("v").strip(), m.group("text").strip()) for m in map(VERSION_ITEM.match, joined) if m]


def released(board_text: str) -> dict[str, bool]:
    """The board's THE VERSIONS table: each version and whether its RELEASED cell is marked."""
    rows, head, inside = {}, None, False
    for line in board_text.splitlines():
        if line.startswith("## "):
            if inside:
                break
            inside = line[3:].strip().upper() == "THE VERSIONS"
            continue
        if not inside or not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if head is None:
            head = [c.upper() for c in cells]
            continue
        if all(re.fullmatch(r":?-+:?", c) for c in cells):
            continue
        rows[cells[0].strip("`* ")] = "●" in cells[head.index("RELEASED")]
    return rows


def phases(versions: list[tuple[str, str]], reached: dict[str, bool]) -> list[dict]:
    """The roadmap the site renders: released versions done, the first unreleased one next, the rest planned."""
    out, next_found = [], False
    for v, text in versions:
        title, _, blurb = text.rstrip(".").partition(":")
        if reached.get(v):
            status = "done"
        elif not next_found:
            status, next_found = "in_progress", True
        else:
            status = "planned"
        out.append({"id": v, "title": title.strip(), "status": status, "blurb": blurb.strip(), "items": []})
    return out


def changelog(changelog_text: str) -> list[dict]:
    """Every release the changelog records, newest first: a release's own entry, and the earlier releases it carries."""
    entries, collecting = [], False   # collecting: the first bullet of an earlier release, across its wrapped lines
    for line in changelog_text.splitlines():
        m = RELEASE_ENTRY.match(line)
        if m:
            entries.append({"version": f"v{m.group('v')}", "date": m.group("date"), "changes": [m.group("title")]})
            collecting = False
            continue
        m = EARLIER_RELEASE.match(line)
        if m:
            entries.append({"version": f"v{m.group('v')}", "date": m.group("date"), "changes": []})
            collecting = False
        elif entries and not entries[-1]["changes"] and re.match(r"^\s*-\s+", line):
            entries[-1]["changes"].append(re.sub(r"^\s*-\s+", "", line).strip())
            collecting = True
        elif collecting and line.startswith("  ") and line.strip():
            entries[-1]["changes"][0] += " " + line.strip()
        else:
            collecting = False

    def key(e: dict) -> tuple[int, ...]:
        return tuple(int(x) for x in e["version"].lstrip("v").split("."))
    return sorted({e["version"]: e for e in entries}.values(), key=key, reverse=True)


def main() -> int:
    versions = design_versions(DESIGN.read_text(encoding="utf-8"))
    reached = released(BOARD.read_text(encoding="utf-8"))
    missing = [v for v, _ in versions if v not in reached]
    if missing:
        print(f"✗ the board's THE VERSIONS table has no row for {', '.join(missing)}")
        return 1
    log = changelog(CHANGELOG.read_text(encoding="utf-8"))
    data = {"project": PROJECT, "tagline": TAGLINE, "updated": log[0]["date"] if log else "",
            "phases": phases(versions, reached), "changelog": log}
    DATA_OUT.parent.mkdir(parents=True, exist_ok=True)
    DATA_OUT.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    print(f"✓ wrote {DATA_OUT.relative_to(ROOT)} ({len(versions)} versions, {len(log)} changelog entries)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
