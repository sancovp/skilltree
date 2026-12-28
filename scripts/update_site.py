#!/usr/bin/env python3
"""Regenerate the site's data from the design, the board and the changelog.

  DESIGN.md (## ITS VERSIONS)                          ─┐
  .claude/rules/*states*.md (the board)                ├─►  site/data.json   (what the site renders)
  CHANGELOG.md (each release's entry)                  ─┘

The design's ITS VERSIONS is the one roadmap: the README is written from it, and the site shows it the same way,
each version marked released, next or planned from the board: a board of flows holds a version until it is released, and one
with a THE VERSIONS table marks it in its RELEASED column. Run after a version moves:

    python3 scripts/update_site.py

and, in the commit a version goes out from, with `--going-out`: the build file's version and every one before it read as
released, though the board holds them until they are seen to be out.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import sys
import tomllib

ROOT = Path(__file__).resolve().parent.parent
DESIGN = ROOT / "DESIGN.md"
BOARDS = ROOT / ".claude" / "rules"
BUILD = ROOT / "pyproject.toml"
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


def standing(board_text: str) -> list[str] | None:
    """Every version that stands on a board of flows, once for each cell it stands in; None when the text is no such board.

    Such a board says of one of its tables that it is `The base dev`. Each table is one flow with one row, whose cells hold
    the ids of the things that stand in that phase now: a version is `V` and its number. What a mark's act names, in
    `❌ (X: …)`, stands nowhere."""
    if not re.search(r"^\W*The base dev\b", board_text, re.M):
        return None
    found, head = [], False
    for line in board_text.splitlines():
        if not line.startswith("|"):
            head = False
            continue
        if not head:                       # a table's first line names its phases
            head = True
            continue
        while (at := line.find("(X:")) >= 0:
            depth, end = 0, len(line)
            for i in range(at, len(line)):
                depth += (line[i] == "(") - (line[i] == ")")
                if not depth:
                    end = i + 1
                    break
            line = line[:at] + line[end:]
        found += [t[1:] for t in re.split(r"[\s|,`*]+", line) if re.fullmatch(r"V\d+(?:\.\d+)+", t)]
    return found


def not_beyond(version: str, made: str) -> bool:
    """Whether a version is the one the build file states, or one before it. A version with no number is beyond it."""
    a, b = ([int(x) for x in v.split(".")] if re.fullmatch(r"\d+(?:\.\d+)*", v) else None for v in (version, made))
    return a is not None and b is not None and a <= b


def released(boards: dict[str, str], versions: list[str], made: str) -> dict[str, bool]:
    """Whether each of the design's versions is released, by the project's boards, given as {name: text}.

    A board of flows holds a version from the run that begins it until it is released, and then no more: one that stands
    there is not released; one that stands nowhere is when it is `made`, the version the build file states, or one before
    it, and else is not begun. A board with a THE VERSIONS table says it by its rows. Where the project keeps both, they
    have to say the same. What cannot be told raises a `ValueError` that says why."""
    flows = {b: there for b, text in boards.items() if (there := standing(text)) is not None}
    tables = {b: rows for b, text in boards.items() if b not in flows and (rows := table(text))}
    if len(flows) > 1 or len(tables) > 1:
        raise ValueError(f"more than one board tells the versions: {', '.join(flows if len(flows) > 1 else tables)}")
    if not flows and not tables:
        raise ValueError("no board tells the versions: none has a `## THE VERSIONS` table, and none is a board of flows "
                         "with a base dev")
    said = next(iter(tables.values()), {})
    if not flows:
        missing = [v for v in versions if v not in said]
        if missing:
            raise ValueError(f"the board's THE VERSIONS table has no row for {', '.join(missing)}")
        return {v: said[v] for v in versions}
    (board, there), = flows.items()
    twice = sorted({v for v in there if there.count(v) > 1})
    if twice:
        raise ValueError(f"{board} holds {', '.join(twice)} in more than one cell, and a version stands in one place")
    out = {v: v not in there and not_beyond(v, made) for v in versions}
    apart = [v for v in versions if v in said and said[v] != out[v]]
    if apart:
        raise ValueError(f"{board} and {', '.join(tables)} disagree on whether {', '.join(apart)} is released")
    return out


def table(board_text: str) -> dict[str, bool]:
    """The board's THE VERSIONS table: each version, its id `V` and the version, and whether its RELEASED cell holds anything."""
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
        rows[re.sub(r"^V(?=\d)", "", cells[0].strip("`* "))] = bool(cells[head.index("RELEASED")])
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


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="write site/data.json from the design, the board and the changelog")
    ap.add_argument("--going-out", action="store_true", help="the build file's version goes out with this commit")
    going_out = ap.parse_args(argv or []).going_out
    versions = design_versions(DESIGN.read_text(encoding="utf-8"))
    boards = {p.name: p.read_text(encoding="utf-8") for p in sorted(BOARDS.glob("*states*.md"))}
    made = tomllib.loads(BUILD.read_text(encoding="utf-8"))["project"]["version"]
    try:
        reached = released(boards, [v for v, _ in versions], made)
    except ValueError as exc:
        print(f"✗ {exc}", file=sys.stderr)
        return 1
    if going_out:
        reached = {v: there or not_beyond(v, made) for v, there in reached.items()}
    log = changelog(CHANGELOG.read_text(encoding="utf-8"))
    data = {"project": PROJECT, "tagline": TAGLINE, "updated": log[0]["date"] if log else "",
            "phases": phases(versions, reached), "changelog": log}
    DATA_OUT.parent.mkdir(parents=True, exist_ok=True)
    DATA_OUT.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    print(f"✓ wrote {DATA_OUT.relative_to(ROOT)} ({len(versions)} versions, {len(log)} changelog entries)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
