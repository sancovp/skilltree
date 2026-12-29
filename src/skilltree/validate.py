"""Validate a materialized SkillTree (the Read-breadcrumb tree).

The auto-loader only loads the root and never follows the breadcrumbs, so nothing
guarantees the tree is traversable — this validator is that guarantee. It checks
the things the filesystem won't:

  - every node has a loadable SKILL.md (name + description frontmatter)
  - every non-leaf node's body has a Read breadcrumb for EACH of its children
  - every breadcrumb path actually resolves to a file (no dead ends)
  - sibling names are unique (their dirs collide otherwise)
  - row tables round-trip: a node that holds rows carries one table per kind, every
    manifest row appears in its table, and every row's target resolves (an undeclared
    table row is a warning — the manifest is the source of truth)
  - each kind's detectors: every check of every detector of a kind runs on each of its rows;
    rows whose detector is not installed are kept and reported once
  - a versioned node: its newest says its version, and every older version it records is on disk
    (a warning when not — the tree is still walked through the newest)

A non-empty error list is a kill-criterion: someone walking the tree hits a dead
end the platform would never warn about.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import re
import shlex

from .detect import check_row, for_kind
from .skill import Skill
from .model import (KINDS, MASK_FILE, PLAIN, ManifestError, SkillTree, TreeNode, is_row_name, kind_heading, table_cell,
                    kind_headings, newest, node_skills_dir, row_kinds, row_path, skill_name, version_identity)

# a breadcrumb is `- <name> (<kind>): Read `<path>`` — match the backticked SKILL.md path;
# the path is relative to the node's folder (portable) or absolute (localized)
# (verb-agnostic, so it survives wording tweaks, but for a line that says `cat`, which loads nothing and is no edge: `cohere.cats`)
_CRUMB_RE = re.compile(r"`([^`]+/SKILL\.md)`")
# a table line's first cell: `| name | … |`
_ROW_RE = re.compile(r"^\|\s*((?:\\\||[^|])+?)\s*\|")        # a table's first cell; a bar escaped is a bar of the name


@dataclass
class Violation:
    severity: str        # "error" | "warning"
    where: str
    message: str


def _has_frontmatter(skill_md: Path) -> bool:
    """True when the skill loads: its frontmatter holds a `name` and a `description` (`Skill.problems()` is empty)."""
    return skill_md.is_file() and not Skill.read(skill_md.parent, errors="replace").problems()


def _why_not(skill_md: Path) -> str:
    """What keeps the skill from loading, in the skill type's words."""
    return "; ".join(Skill.read(skill_md.parent, errors="replace").problems())


def _twice(node: TreeNode, kind: str) -> list[str]:
    """The names more than one row of this kind on the node holds: a flat projection links only one of them."""
    names = [r["name"] for r in node.rows[kind] if is_row_name(r.get("name"))]
    return sorted({n for n in names if names.count(n) > 1})


def _skill_md(node_dir: Path, name: str) -> Path:
    return node_skills_dir(node_dir) / name / "SKILL.md"


def _walk(node: TreeNode, node_dir: Path, out: list[Violation], relink) -> None:
    skill_md = _skill_md(node_dir, skill_name(node))
    if node.kind not in KINDS:
        out.append(Violation("warning", node.name, f"unknown kind {node.kind!r}"))
    if not skill_md.is_file():
        out.append(Violation("error", node.name, f"missing SKILL.md at {skill_md}"))
        return
    if not _has_frontmatter(skill_md):
        out.append(Violation("error", node.name, "SKILL.md lacks name/description frontmatter (won't auto-load): "
                                                  f"{_why_not(skill_md)}"))
    if node.versions:
        # the newest carries its number; every older version recorded stays on disk, reachable by its identity
        if Skill.read(skill_md.parent, errors="replace").version != newest(node):
            out.append(Violation("warning", node.name, f"the newest version's SKILL.md does not say version: {newest(node)}"))
        for v in node.versions:
            if v != newest(node) and not _has_frontmatter(_skill_md(node_dir, version_identity(node, v))):
                out.append(Violation("warning", node.name,
                    f"version {v} is recorded in the manifest but not on disk as a loadable "
                    f"{version_identity(node, v)}/SKILL.md"))

    child_names = [c.name for c in node.children]
    for d in {n for n in child_names if child_names.count(n) > 1}:
        out.append(Violation("error", node.name, f"duplicate child name {d!r} (sibling dirs collide)"))

    if node.children:
        from .cohere import cats
        text, catted = cats(Skill.read(skill_md.parent).body, node, node_dir)
        # a portable breadcrumb is relative to the node's folder; a localized one is absolute
        found = {(Path(m) if Path(m).is_absolute() else node_dir / m).resolve()
                 for m in _CRUMB_RE.findall(text)}
        expected = {_skill_md(node_dir / c.name, skill_name(c)).resolve() for c in node.children}
        for to, child in catted.values():
            for_it = child and _skill_md(node_dir / child.name, skill_name(child)).resolve()
            if for_it and for_it not in found:
                expected.discard(for_it)
                out.append(Violation("error", node.name, f"the breadcrumb to {skill_name(child)} says `cat`, which loads nothing, so it leads "
                                                         f"nowhere: `{relink()}` makes it a Read, and keeps every word of yours"))
            elif not for_it:
                found.add(to)
        for missing in expected - found:
            out.append(Violation("error", node.name, f"no Read breadcrumb for child → {missing}"))
        for p in found:
            if not Path(p).is_file():
                out.append(Violation("error", node.name, f"dead breadcrumb: `{p}` does not resolve"))
            elif p not in expected:
                out.append(Violation("warning", node.name, f"breadcrumb `{p}` is not a declared child"))
        from .materialize import crumbs
        for crumb in crumbs(skill_md.parent):
            if crumb.path.resolve() in expected and crumb.name != crumb.path.parent.name:
                out.append(Violation("warning", node.name, f"the breadcrumb called {crumb.name} leads to {crumb.path.parent.name}; `emit` writes it again"))

    for kind in row_kinds(node):
        _check_rows(node, kind, skill_md, node_dir, out)

    for child in node.children:
        _walk(child, node_dir / child.name, out, relink)


def _check_rows(node: TreeNode, kind: str, skill_md: Path, node_dir: Path, out: list[Violation]) -> None:
    """One kind's table round-trip, then its detectors' checks. The manifest rows are the source of
    truth; the table in SKILL.md must carry every one, and every row's target must resolve. An
    undeclared table row is only a warning (fix by adding it or re-emitting); a row refused for its name is declared,
    so its line in the table is no second finding."""
    text = Skill.read(skill_md.parent).body
    heading = kind_heading(node, kind)
    found = re.search(rf"^## {re.escape(heading)}[ \t]*$", text, re.M)
    rows = [r for r in node.rows[kind] if is_row_name(r.get("name"))]
    for r in node.rows[kind]:
        if not is_row_name(r.get("name")):
            out.append(Violation("error", node.name,
                f"row {r.get('name')!r} ({kind}): a row's name is one path segment"))
    for name in _twice(node, kind):
        out.append(Violation("error", node.name, f"two rows of kind {kind} are named {name!r}: a flat projection links "
                                                 "only one — rename one in the manifest"))
    if not found:
        out.append(Violation("error", node.name,
            f"{kind} rows declared but no ## {heading} table in SKILL.md (re-emit the node)"))
        return
    for stale in kind_headings(node, kind)[1:]:
        if re.search(rf"^## {re.escape(stale)}[ \t]*$", text, re.M):
            out.append(Violation("error", node.name,
                f"{kind} rows: a second table stands under ## {stale} beside ## {heading} (re-emit the node)"))
    section = re.split(r"\n#{1,6} ", text[found.end():])[0]
    lines = [l for l in section.splitlines() if l.startswith("|")]
    in_table = {m.group(1) for l in lines[2:] if (m := _ROW_RE.match(l))}      # past the header and separator
    for row in rows:
        if table_cell(row["name"]) not in in_table:
            out.append(Violation("error", node.name,
                f"row {row['name']!r} ({kind}) declared in the manifest but missing from the ## {heading} table"))
        if not row_path(row):
            out.append(Violation("error", node.name, f"row {row['name']!r} ({kind}): holds no `skill_path` as text — "
                                                     "give it the path it points at, or remove it from the manifest"))
            continue
        target = Path(row_path(row))
        if not target.is_absolute():          # relative rows resolve against the holder dir
            target = skill_md.parent / target
        if not (target.is_file() if kind == PLAIN else target.exists()):   # a plain row names a skill's file
            out.append(Violation("error", node.name,
                f"row {row['name']!r} ({kind}): target does not resolve ({target})"))
    drawn = {m.group(1) for r in node.rows[kind]                               # each name as its table draws it
             if (m := _ROW_RE.match(f"| {table_cell(r.get('name'))} |"))}
    for extra in sorted(in_table - {table_cell(r["name"]) for r in rows} - drawn):
        out.append(Violation("warning", node.name,
            f"table row {extra!r} is not declared in the manifest"))
    if kind == PLAIN:
        return
    if not for_kind(kind):
        out.append(Violation("warning", node.name,
            f"rows of kind {kind!r}: no detector for it is installed — kept and shown, not checked"))
        return
    for row in rows:
        for p in check_row(kind, row, skill_md.parent):
            out.append(Violation(p.level, node.name, f"row {row['name']!r} ({kind}): {p}"))


def _walk_mask(node: TreeNode, mask_dir: Path, out: list[Violation]) -> None:
    """A mask's node: its pointer reaches a skill that loads, no two of its children share a name, and every row
    resolves and passes its detectors' checks — each handed the row, its path absolute, and the folder the node
    stands for."""
    from .mask import stands_for
    if node.kind not in KINDS:
        out.append(Violation("warning", node.name, f"unknown kind {node.kind!r}"))
    if node.skill_src:
        md = Path(node.skill_src) / "SKILL.md"
        if not md.is_file():
            out.append(Violation("error", node.name, f"the mask points at no skill: {md} does not exist"))
        elif not _has_frontmatter(md):
            out.append(Violation("error", node.name, "the skill the mask points at lacks name/description frontmatter "
                                                     f"(won't load): {_why_not(md)}"))
    for v, src in sorted(node.version_srcs.items()):
        if v != newest(node) and not _has_frontmatter(Path(src) / "SKILL.md"):
            out.append(Violation("warning", node.name, f"version {v} is recorded in the mask but no loadable skill "
                                                       f"is where it points ({src})"))
    child_names = [c.name for c in node.children]
    for d in {n for n in child_names if child_names.count(n) > 1}:
        out.append(Violation("error", node.name, f"duplicate child name {d!r}"))
    folder = stands_for(node, mask_dir)
    for kind in row_kinds(node):
        checked: list[tuple[dict, Path]] = []
        for name in _twice(node, kind):
            out.append(Violation("error", node.name, f"two rows of kind {kind} are named {name!r} — rename one in the mask"))
        for r in node.rows[kind]:
            if not is_row_name(r.get("name")):
                out.append(Violation("error", node.name, f"row {r.get('name')!r} ({kind}): a row's name is one path "
                                                         "segment"))
                continue
            if not row_path(r):
                out.append(Violation("error", node.name, f"row {r['name']!r} ({kind}): holds no `skill_path` as text — "
                                                         "give it the path it points at, or remove it from the mask"))
                continue
            target = Path(row_path(r))
            if not target.is_absolute():
                target = mask_dir / target
            if not (target.is_file() if kind == PLAIN else target.exists()):
                out.append(Violation("error", node.name, f"row {r['name']!r} ({kind}): target does not resolve "
                                                         f"({target})"))
            checked.append((r, target))
        if kind == PLAIN:
            continue
        if not for_kind(kind):
            out.append(Violation("warning", node.name, f"rows of kind {kind!r}: no detector for it is installed — "
                                                       "kept and shown, not checked"))
            continue
        for r, target in checked:
            for p in check_row(kind, {**r, "skill_path": str(target.resolve())}, folder):
                out.append(Violation(p.level, node.name, f"row {r['name']!r} ({kind}): {p}"))
    for child in node.children:
        _walk_mask(child, mask_dir, out)


def validate(root: str | Path, tree: SkillTree | None = None) -> list[Violation]:
    """What is wrong with a tree: what `walkable` finds, and no more. Whether a skill stands where it belongs, no program sees;
    a yes says that the tree can be walked."""
    return walkable(root, tree)


def walkable(root: str | Path, tree: SkillTree | None = None) -> list[Violation]:
    """Can a model walk the tree: does every node load, and does every breadcrumb, pointer and row lead somewhere."""
    root = Path(root)
    if tree is None:
        manifest = root / "skilltree.json"
        mask = root / MASK_FILE
        if not manifest.is_file() and not mask.is_file():
            return [Violation("error", str(root), "no skilltree.json manifest found")]
        try:
            tree = SkillTree.load(manifest if manifest.is_file() else mask)
        except ManifestError as e:
            return [Violation("error", e.path, e.reason)]
    out: list[Violation] = []
    if not tree.root.name:                       # rooted from inside the folder by a version that named it nothing
        out.append(Violation("error", str(root), "the root has no name — run `skilltree unemit` on this folder, then "
                                                 "`skilltree emit --root-forest`, which names it by its folder"))
    if tree.is_mask:
        _walk_mask(tree.root, root, out)
    else:
        from .cohere import is_localized
        _walk(tree.root, root, out,          # root node's dir IS the tree root
              lambda: f"skilltree relink {shlex.quote(str(root))}{' --localize' if is_localized(root, tree) else ''}")
    return out


def is_valid(root: str | Path, tree: SkillTree | None = None) -> bool:
    return not any(v.severity == "error" for v in validate(root, tree))
