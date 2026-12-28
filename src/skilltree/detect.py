"""detect.py — detectors: how a package teaches SkillTree a kind of thing beyond a skill.

A tree's nodes are skill folders. A detector speaks for one other KIND: it says how to recognize
one in a folder (`detect`), what a row for it shows (`heading`, `columns`), and what a row must pass (`check`).
SkillTree then treats every kind the same way: `discover` asks each detector about each folder it reads, a node
holds the rows a detector returns, every writer of the node renders one table per kind, `validate` runs each
detector's check, and a flat projection links every row.

A package registers a detector under the entry-point group `skilltree.detectors`; a running program adds one with
`register`. The entry points are read once per process and held; `refresh_detectors` drops what is held, so the next
call reads them again. Several detectors may speak for one kind: the first says what the kind is (its heading and columns, and
which folders hold one), and every check of each runs on each row. SkillTree ships one detector, for a Claude Code
plugin (`claude_plugin.py`), registered under the same group by its own build file.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from importlib.metadata import entry_points
from pathlib import Path

GROUP = "skilltree.detectors"
LEVELS = ("error", "warning")


@dataclass
class Problem:
    """One thing a detector's check found wrong with a row — a plain record, readable with no detector installed."""
    kind: str                 # the problem's own name, e.g. "no-entry-file"
    detail: str               # exactly what is wrong, in words
    level: str = "error"      # "error" | "warning"
    file: str | None = None   # the file it is in, when there is one
    why: str = ""             # why it is wrong
    fix: str = ""             # what fixes it
    detector: str = ""        # the detector that found it (set by SkillTree)

    def __str__(self) -> str:
        at = f"{self.file}: " if self.file else ""
        tail = "".join(f" — {label}: {text}" for label, text in (("why", self.why), ("fix", self.fix)) if text)
        by = f" [{self.detector}]" if self.detector else ""
        return f"{self.kind}: {at}{self.detail}{tail}{by}"


@dataclass
class Detector:
    """A detector for one kind. Subclass it, or pass any object with the same five members."""
    kind: str                                   # the kind it speaks for; also the key its rows are kept under
    heading: str = ""                           # its table's heading text (default: the kind, capitalized)
    columns: tuple[str, ...] = field(default_factory=tuple)   # row keys shown beyond name, purpose and path
    name: str = ""                              # who this detector is, for a finding (default: the kind)

    def detect(self, folder: Path) -> dict | None:
        """A row for `folder` when it holds one of this kind — at least {"name", "skill_path"} — else None."""
        return None

    def check(self, row: dict, node_dir: Path) -> list[Problem]:
        """What is wrong with one row of this kind; `node_dir` is the node's skill folder (where relative `skill_path` resolves)."""
        return []


_registered: list = []
_held: list | None = None                       # the detectors the entry points gave, read once per process
_load_errors: list[str] = []                    # the failures of the read `_held` holds
_refused: dict[tuple[str, str], str] = {}      # (detector, folder) → a row name that was not taken
_failed: dict[tuple[str, str], str] = {}       # (detector, folder) → why its `detect` ended there


def register(detector) -> None:
    """Add a detector in a running program (an installed package uses the entry-point group instead)."""
    if detector not in _registered:
        _registered.append(detector)


def unregister(detector) -> None:
    if detector in _registered:
        _registered.remove(detector)


def _from_entry_points() -> list:
    """The detectors the entry points give: read the first time, and answered from what is held after that, so a
    program that measures many folders reads the entry points once."""
    global _held
    if _held is None:
        out: list = []
        errors: list[str] = []
        for ep in sorted(entry_points(group=GROUP), key=lambda e: e.name):
            try:
                obj = ep.load()
                out.append(obj() if isinstance(obj, type) or (callable(obj) and not hasattr(obj, "kind")) else obj)
            except Exception as exc:                   # a broken plug-in never stops the rest
                errors.append(f"{ep.name}: {exc}")
        _held, _load_errors[:] = out, errors
    return list(_held)


def refresh_detectors() -> None:
    """Drop the detectors held from the entry points, and the row names refused with them, so the next call reads
    them again — after a package that registers one is installed or removed while the program runs."""
    global _held
    _held = None
    _load_errors.clear()
    _failed.clear()
    _refused.clear()                            # a row name refused belongs to the read it was refused in


def detectors() -> list:
    """Every detector installed (by entry point, in name order, read once and held) and then every one registered
    here."""
    return _from_entry_points() + list(_registered)


def load_errors() -> list[str]:
    """The entry points that failed to load in the read `detectors()` holds, each with its reason, every row a
    detector offered under a name that is not one path segment, and every folder a detector's `detect` failed on."""
    return (list(_load_errors) + [f"{d}: row name {n!r} for {f} is not one path segment" for (d, f), n in _refused.items()]
            + [f"{d}: its detect failed on {f}: {why}" for (d, f), why in _failed.items()])


def for_kind(kind: str) -> list:
    """The detectors that speak for `kind`, the defining one first."""
    return [d for d in detectors() if d.kind == kind]


def who(detector) -> str:
    return getattr(detector, "name", "") or detector.kind


def heading_of(detector) -> str:
    return getattr(detector, "heading", "") or detector.kind.replace("-", " ").replace("_", " ").capitalize()


def detect_found(folder: Path) -> dict[str, tuple[dict, object]]:
    """Ask every detector about one folder: kind → (the row, the kind's defining detector).
    A row is found once per kind, by the first detector of that kind to return one; the detector named
    with it is the kind's defining one, the first of that kind in the same load, whose heading and
    columns the kind takes wherever a row of it is written. A row whose name is not one path segment is
    not taken, and a detector that fails on the folder finds nothing there: both are listed by `load_errors`, and
    neither stops the other detectors."""
    from .model import is_row_name
    found: dict[str, tuple[dict, object]] = {}
    defining: dict[str, object] = {}
    for d in detectors():
        defining.setdefault(d.kind, d)
        if d.kind in found:
            continue
        try:
            row = dict(d.detect(Path(folder)) or {})
            _failed.pop((who(d), str(folder)), None)
        except Exception as exc:                      # a broken plug-in never stops the rest
            _failed[(who(d), str(folder))] = f"{type(exc).__name__}: {exc}"
            continue
        if row:
            row.setdefault("name", Path(folder).name)
            if not is_row_name(row["name"]):          # a name that is not one folder name is never taken
                _refused[(who(d), str(folder))] = row["name"]
                continue
            found[d.kind] = (row, defining[d.kind])
    return found


def detect_rows(folder: Path) -> dict[str, dict]:
    """Ask every detector about one folder: kind → the row its defining detector returned."""
    return {kind: row for kind, (row, _) in detect_found(folder).items()}


def check_row(kind: str, row: dict, node_dir: Path) -> list[Problem]:
    """Every check of every detector of `kind`, run on one row; each problem names the detector it came from. A check
    that fails itself is a problem of the row: what it would have said is not known."""
    out: list[Problem] = []
    for d in for_kind(kind):
        try:
            found = list(d.check(row, Path(node_dir)) or [])
        except Exception as exc:
            found = [Problem("check-failed", f"the detector's check ended in {type(exc).__name__}: {exc}",
                             why="the row was not checked", fix="mend the detector, or the row it cannot read")]
        for p in found:
            p.detector = p.detector or who(d)
            if p.level not in LEVELS:
                p.level = "error"
            out.append(p)
    return out
