"""claude_plugin.py — the detector SkillTree ships: a Claude Code plugin, read through Claude Code's own validator.

A Claude Code plugin is the platform's own unit of distribution, and the programs built on SkillTree ship as plugins,
so SkillTree recognizes a plugin itself and every program above it reads plugins through this detector. A folder
holding `.claude-plugin/plugin.json` is one, of the kind `claude-code-plugin`. Its parts are read from
`claude plugin validate <folder> --json`, under `provides`; this module never finds a part itself, so it stays true as
the platform adds kinds of part. The report names neither the plugin nor its version, so both are read from
`plugin.json`. Its check is the validator's errors and warnings for the manifest and for each file it read; the
report's `directory` findings, which judge a submission to Claude Code's plugin directory, are left out.

Registered under the entry-point group `skilltree.detectors` by SkillTree's own build file, so `detectors()` finds
it the way it finds every other.
"""
from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

from .detect import Detector, Problem
from .model import is_row_name, node_skills_dir, row_path

KIND = "claude-code-plugin"
MANIFEST = Path(".claude-plugin") / "plugin.json"
TIMEOUT = 60                                   # seconds one validator run may take before the plugin counts as unread
INSTALL = "install Claude Code and put its `claude` command on the PATH (https://claude.com/claude-code)"
UPDATE = ("update Claude Code (`claude update`) to a version whose `claude plugin validate --json` names a plugin's "
          "parts under `provides`")

# how one part of each kind is called in the line that counts them; a kind not named here is called by its key
_PART = {"skills": "skill", "commands": "command", "agents": "agent", "hooks": "hook", "mcpServers": "MCP server",
         "lspServers": "LSP server", "outputStyles": "output style", "themes": "theme", "monitors": "monitor",
         "workflows": "workflow", "bin": "bin entry", "modules": "module"}


def is_plugin(folder: str | Path) -> bool:
    """True when the folder holds a Claude Code plugin's manifest."""
    return (Path(folder) / MANIFEST).is_file()


def holds_skills(folder: str | Path) -> bool:
    """True when the folder keeps skills of its own in `.claude/skills`: nodes of a tree, which the detector leaves to
    the tree rather than claim the folder as a row."""
    sk = node_skills_dir(Path(folder))
    return sk.is_dir() and any((d / "SKILL.md").is_file() for d in sk.iterdir() if d.is_dir())


def _manifest(folder: Path) -> dict:
    """`plugin.json` as written, or nothing when it does not parse."""
    try:
        data = json.loads((folder / MANIFEST).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def validate_report(folder: str | Path) -> tuple[dict | None, str]:
    """Run `claude plugin validate <folder> --json`: the report, or None and why it could not be had."""
    claude = shutil.which("claude")
    if claude is None:
        return None, "Claude Code's `claude` command is not on the PATH"
    try:
        run = subprocess.run([claude, "plugin", "validate", str(folder), "--json"], capture_output=True, text=True,
                             timeout=TIMEOUT)
    except subprocess.TimeoutExpired:
        return None, f"`claude plugin validate` ran past {TIMEOUT} seconds"
    except OSError as exc:
        return None, f"`claude` could not be run: {exc}"
    try:
        report = json.loads(run.stdout)
    except ValueError:
        tail = (run.stderr or run.stdout).strip().splitlines()[-1:] or ["no output"]
        return None, f"`claude plugin validate` gave no JSON report ({tail[0]})"
    return (report, "") if isinstance(report, dict) else (None, "`claude plugin validate` gave no JSON report")


def _text(value) -> str:
    """A value of the validator's report as text: a text as it is, any other value as its JSON."""
    return value if isinstance(value, str) else json.dumps(value)


def _listed(value) -> list:
    """A value of the validator's report that should be a list: the list, or nothing when it is any other value."""
    return value if isinstance(value, list) else []


def part_name(item) -> str:
    """How one part is named in the line naming its kind's parts: a text as it is; a mapping by its `name`, `path` or
    `event`, the first that holds a value; any other value, or a mapping holding none of the three, by its JSON."""
    if isinstance(item, dict):
        named = next((item[k] for k in ("name", "path", "event") if item.get(k)), None)
        if named is not None:
            return _text(named)
    return _text(item)


def holds(parts: dict) -> str:
    """One line counting a plugin's parts of each kind — the kinds named above in their order, then any other the
    report gives — such as `1 skill · 1 hook · 1 module`."""
    out = []
    keys = [k for k in _PART if k in parts] + [k for k in parts if k not in _PART]
    for key in keys:
        value = parts[key]
        n = len(value) if isinstance(value, (list, dict)) else 0
        word = _PART.get(key)
        if n and word is None:              # a kind not named above: its key, as the report gives it
            out.append(f"{n} {key}")
        elif n:
            many = word[:-1] + "ies" if word.endswith("y") and word[-2] not in "aeiou" else word + "s"
            out.append(f"{n} {word if n == 1 else many}")
    return " · ".join(out) or "no parts"


def row_for(folder: str | Path, report: dict | None) -> dict:
    """A plugin's row: its name and version from `plugin.json`, its description when it is text, its folder made absolute, and — when the report carries
    `provides` — its parts by kind kept whole under `parts` and the line counting them under `holds`."""
    folder = Path(folder).resolve()
    data = _manifest(folder)
    name = data.get("name") if is_row_name(data.get("name")) else folder.name
    version, desc = data.get("version"), data.get("description")
    row = {"name": name, "what_for": desc if isinstance(desc, str) else "", "skill_path": str(folder),
           "version": "" if version is None else str(version)}
    parts = (report or {}).get("provides")
    if isinstance(parts, dict):
        row["parts"] = parts
        row["holds"] = holds(parts)
    return row


def findings(report: dict | None, why_unread: str = "") -> list[Problem]:
    """The validator's verdict as findings: each error and warning under `manifest` and under each entry of
    `contents`, at its level, every field taken as text and every value not of its shape passed over; nothing from
    `directory`; one warning when there is no report, or when it names no parts and gives no error to say why."""
    if report is None:
        return [Problem(kind="plugin-not-read", level="warning",
                        detail=f"the plugin's parts could not be read: {why_unread}",
                        why="its parts are read by Claude Code's own validator, which did not answer — what it holds "
                            "is unknown, not wrong", fix=INSTALL)]
    out: list[Problem] = []
    for entry in [report.get("manifest")] + _listed(report.get("contents")):
        if not isinstance(entry, dict):
            continue
        for level, key in (("error", "errors"), ("warning", "warnings")):
            for item in _listed(entry.get(key)):
                if not isinstance(item, dict):
                    continue
                where, said, code, file = item.get("path"), item.get("message"), item.get("code"), entry.get("file")
                text = _text(said) if said else "the validator gave no message"
                out.append(Problem(kind=code if isinstance(code, str) and code else "plugin-manifest", level=level,
                                   detail=f"{_text(where)}: {text}" if where else text,
                                   file=_text(file) if file is not None else None,
                                   why="Claude Code's own validator refuses it" if level == "error"
                                   else "Claude Code's own validator warns of it"))
    if not isinstance(report.get("provides"), dict) and not any(p.level == "error" for p in out):
        out.append(Problem(kind="plugin-not-read", level="warning",
                           detail="the plugin's parts could not be read: the validator's report names none",
                           why="its report gives no `provides` and no error to say why — what it holds is unknown, "
                               "not wrong", fix=UPDATE))
    return out


def read_plugin(folder: str | Path) -> dict:
    """Read one Claude Code plugin with no tree: `{"ok", "row", "findings"}` — `row` None and one error when the
    folder holds no `plugin.json`; `ok` when there is a row and no finding is an error."""
    folder = Path(folder)
    if not is_plugin(folder):
        return {"ok": False, "row": None, "findings": [Problem(
            kind="not-a-plugin", detail=f"{folder} holds no {MANIFEST.as_posix()}",
            why="a Claude Code plugin is a folder holding that file", fix="point at the plugin's own folder")]}
    report, why = validate_report(folder)
    found = findings(report, why)
    return {"ok": not any(p.level == "error" for p in found), "row": row_for(folder, report), "findings": found}


class PluginDetector(Detector):
    """The kind `claude-code-plugin`: a folder holding `.claude-plugin/plugin.json` and no skills of its own in
    `.claude/skills`, its row and its check read through Claude Code's own validator."""

    def __init__(self):
        super().__init__(kind=KIND, heading="Claude Code plugins", columns=("version", "holds"), name=KIND)

    def detect(self, folder: Path) -> dict | None:
        if not is_plugin(folder) or holds_skills(folder):   # a folder of the tree's own skills stays a node
            return None
        report, _ = validate_report(folder)
        return row_for(folder, report)

    def check(self, row: dict, node_dir: Path) -> list[Problem]:
        target = Path(row_path(row) or "")
        if not target.is_absolute():
            target = Path(node_dir) / target
        if not is_plugin(target):
            return [Problem(kind="not-a-plugin", detail=f"{target} holds no {MANIFEST.as_posix()}",
                            why="the row points at a folder that is no Claude Code plugin",
                            fix="point the row at the plugin's own folder")]
        report, why = validate_report(target)
        return findings(report, why)
