"""cohere.py — the FRONT half of skilltree: discover → cohere → emit (in place).

`materialize` only goes one way (tree → disk, destructively). This module is the
missing inverse + the drift gate the rest of the system needs to *use itself*:

  discover(root)  →  read the LIVE filesystem and reconstruct the tree that is
                     actually there (reality), independent of any manifest.
  cohere(root)    →  diff reality against the ENGINEERED shape (skilltree.json,
                     the canonical tree). Decoherence = the breadcrumbs/coords on
                     disk no longer match the tree's real shape. This is what a
                     cron runs: "you decohered X — look at the tree shape."
  emit(root)      →  rewrite each node's coord + Read-breadcrumbs + index summary
                     IN PLACE (no rmtree), so reality matches the engineered shape
                     again — and, for a bare forest, ROOT it (the forest→tree fix).

The law (no bare forest — every set of skills is rooted): `cohere` finds a bare forest;
`emit` roots it.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shlex
import shutil
from dataclasses import dataclass, field
from pathlib import Path

from .wrote import WROTE, description_of, note, own_versions, set_aside, standing, take_in
from .skill import Skill                                     # every SKILL.md is read and written through the type
from .detect import detect_found, heading_of
from .position import MAP_MARK, MAP_SUFFIX, installed, is_map_dir, keep_changed, map_changed, map_identity, stale_maps, write_map
from .model import (MASK_FILE, TREE_FILE, ManifestError, Refused, PLAIN_HEADING, PORTABLE_NOTE, SkillTree, TreeNode,
                    assign_coords, compose_summary, base_identity, crumb_path, find_node, folder_identity, is_row_name,
                    kind_headings, newest, node_skills_dir, own_name, parse_identity, parse_version, pathless_rows,
                    row_path, rows_tables,
                    set_kind_meta, skill_name, version_identity)


def refuse_mask(root: str | Path) -> str | None:
    """The one line a command that writes folders gives a mask, or None when `root` holds none."""
    root = Path(root)
    if (root / MASK_FILE).is_file() and not (root / TREE_FILE).is_file():
        return (f"{root} holds a mask: a mask is shown by the plugin where its skills are and shipped as folders by "
                f"`skilltree export {root} <target>`, never written as folders in place")
    return None

# dirs that are never tree nodes
_SKIP = {".claude", "kb", "__pycache__", ".git", "node_modules", ".aios.src"}
# Generated sections, in emit order: Index summary → Descend (branches), then one table per kind of
# row the node holds. What SkillTree wrote in each is written again; every other line is someone's, and is kept.
_HEADING = re.compile(r"## (.*?)\s*\Z")
_FENCE = re.compile(r" {0,3}(`{3,}|~{3,})(.*)\Z")
_DESCEND = re.compile(r"Descend — the next layer \(\d+\)\Z")
_CRUMB_LINE = re.compile(r"- .+ \([^)]*\): (?:(?:Read|`?cat`?) `[^`]+`|`cat [^`]+`)\s*\Z")
_ROW_HEAD = re.compile(r"\| (?:Framework \| What it's for \| Framework skill|Name \| What it's for \|(?:.*\|)? Path) \|\s*\Z")
_ROW_LINE = re.compile(r"\| ((?:\\\||[^|])*?) \|.*\| \1 \((?:\\\||[^|])*\) \|\s*\Z")


def _sections(body: str, *, fenced: bool = True) -> list[tuple[str | None, list[str]]]:
    """A body cut at its `## ` headings: each heading's text (None for what stands before the first) and its lines, the
    heading's own first. A line inside a fenced block is no heading, and is left out when `fenced` is False."""
    out: list[tuple[str | None, list[str]]] = [(None, [])]
    fence = ""
    for line in body.split("\n"):
        mark = _FENCE.match(line)
        if fence:
            if mark and mark[1][0] == fence[0] and len(mark[1]) >= len(fence) and not mark[2].strip():
                fence = ""
            if not fenced:
                continue
        elif mark:
            fence = mark[1]
        elif (head := _HEADING.match(line)):
            out.append((head[1], []))
        out[-1][1].append(line)
    return out


def _own_lines(title: str, lines: list[str], tables: list[str]) -> list[str]:
    """What someone wrote in one section: all of it, its heading too, where SkillTree wrote none of it; else the lines
    that are not SkillTree's — the summary, the instruction and the breadcrumbs, or the table of rows."""
    rest = lines[1:]
    first = next((i for i, ln in enumerate(rest) if ln.strip()), None)
    if first is None:                                    # a heading over nothing
        return [] if title == "Index summary" or _DESCEND.match(title) or title in tables else lines
    if title == "Index summary" and rest[first].startswith("[") and " index node; opens to " in rest[first]:
        return rest[first + 1:]
    if _DESCEND.match(title):
        end = first
        while end < len(rest) and rest[end].strip() and not _CRUMB_LINE.match(rest[end]):
            end += 1                                     # the instruction, one paragraph
        return [ln for ln in rest[end:] if not _CRUMB_LINE.match(ln)]
    if _ROW_HEAD.match(rest[first]):
        end = first
        while end < len(rest) and rest[end].startswith("|"):
            end += 1
        if title in tables or all(_ROW_LINE.match(ln) for ln in rest[first + 2:end]):
            return rest[end:]
    return lines


def _strip_generated(body: str, node: TreeNode) -> str:
    """A SKILL.md body with what SkillTree writes at its end taken out — the index summary, the descend block, a table of
    rows of any kind — and every other line kept in its order: a line written beneath a list of children, a part under a
    heading of its own, a fenced block whatever stands in it."""
    tables = [PLAIN_HEADING] + [h for k in node.rows for h in kind_headings(node, k)]
    out = ""
    for title, lines in _sections(body):
        kept = lines if title is None else _own_lines(title, lines, tables)
        whole = kept is lines
        text = "\n".join(kept) if whole else "\n".join(kept).strip("\n")
        if title is None:
            out = text
        elif text.strip():
            out = f"{out}\n{text}" if whole and out.endswith("\n") else f"{out.rstrip(chr(10))}\n\n{text}"
    return out.rstrip("\n")


_CRUMB_RE = re.compile(r"`([^`]+?)/SKILL\.md`")     # the path-before-SKILL.md, verb-agnostic
_CRUMB = "- {name} ({kind}): Read `{path}`"          # the verb is the Read TOOL, never `cat`

_parse_ident = parse_identity
_skills_dir = node_skills_dir


def _skill_dirs_in(node_dir: Path) -> list[Path]:
    """The skill folders in a node's skills folder, its positional map excepted (it is the node's, not a node)."""
    cs = _skills_dir(node_dir)
    if not cs.exists():
        return []
    return sorted(d for d in cs.iterdir() if d.is_dir() and (d / "SKILL.md").exists() and not is_map_dir(d))


def _is_tree_child(d: Path, *, detect: bool = False, nodes: frozenset[Path] = frozenset()) -> bool:
    """True when plain subdir `d` is a child node of THIS tree (carries skills under `.claude/skills`, has no
    standalone `skilltree.json`, and is not an uncoordinated folder claimed by an installed detector, unless it is one of
    `nodes`, the folders the tree's manifest names)."""
    if not (d / ".claude" / "skills").is_dir() or (d / "skilltree.json").is_file():
        return False
    sdirs = _skill_dirs_in(d)
    if not sdirs and not _child_dirs(d, detect=detect, nodes=nodes):
        return False
    if detect and sdirs and d not in nodes and not any(parse_identity(s.name)[0] for s in sdirs) and detect_found(d):
        return False
    return True


def _child_dirs(node_dir: Path, *, detect: bool = False, nodes: frozenset[Path] = frozenset()) -> list[Path]:
    """Plain sub-dirs that are themselves tree nodes of this tree."""
    return sorted(d for d in node_dir.iterdir()
                  if d.is_dir() and d.name not in _SKIP and not d.name.startswith(".")
                  and _is_tree_child(d, detect=detect, nodes=nodes))


# ── discover: live filesystem → SkillTree (reality) ──────────────────────────
def _attach_rows(node: TreeNode, node_dir: Path, *, skip_names: set[str] | frozenset[str] = frozenset()) -> None:
    """Ask every detector about each folder beside this node's `.claude` that is not a child node of this tree, handing
    it the folder absolute, and put what each returns on the node. A row's path is absolute here (a relative one is read
    from that folder); a tree-making `emit` stores it relative to the node's skill folder. Two things of one kind and
    one name keep a row each: the second takes its folder's name after its own."""
    for sub in sorted(d for d in node_dir.iterdir()
                      if d.is_dir() and d.name not in _SKIP and not d.name.startswith(".")
                      and d.name not in skip_names):
        sub = sub.resolve()
        for kind, (row, first) in detect_found(sub).items():
            p = Path(row_path(row) or sub)
            row["skill_path"] = str((p if p.is_absolute() else sub / p).resolve())
            row.setdefault("what_for", "")
            held = node.rows.setdefault(kind, [])
            row["name"] = _free_name(row["name"], sub.name, {r.get("name") for r in held})
            held.append(row)
            set_kind_meta(node, kind, heading_of(first), first.columns)


def _free_name(name: str, folder: str, taken: set) -> str:
    """A row's name no other row of its kind on the node holds: its own, else its folder's name after it, else a number."""
    if name not in taken:
        return name
    tries = [f"{name}-{folder}"] + [f"{name}-{folder}-{n}" for n in range(2, len(taken) + 3)]
    return next(t for t in tries if t not in taken)


def _discover_node(node_dir: Path, detect: bool = False,
                   nodes: frozenset[Path] = frozenset()) -> tuple[list[TreeNode], list[str]]:
    """Reconstruct the node(s) rooted at `node_dir`. Returns (nodes, strays):
    `strays` = names of extra skills sharing a node's .claude/skills (a decoherence
    smell — a proper node owns exactly one skill in its own root). With `detect`, each node that
    owns its folder also takes the rows the installed detectors find beside it."""
    sdirs = _skill_dirs_in(node_dir)
    strays: list[str] = []

    # children come from the plain sub-dirs that are nodes
    children: list[TreeNode] = []
    child_dirs = _child_dirs(node_dir, detect=detect, nodes=nodes)
    for cd in child_dirs:
        kids, kstray = _discover_node(cd, detect, nodes)
        children.extend(kids)
        strays.extend(kstray)

    if not sdirs:
        return children, strays           # a plain container dir (e.g. the discover root)

    # the versions of one skill (`<identity>-v<N>` folders) are one skill: group the folders by identity
    groups: dict[str, list[Path]] = {}
    ident = {d: folder_identity(d) for d in sdirs}
    for d in sdirs:
        groups.setdefault(parse_version(d.name)[0] if ident[d][2] is not None else d.name, []).append(d)

    def _head(group: list[Path]) -> Path:
        """The newest version in a group of folders of one skill."""
        return max(group, key=lambda d: (ident[d][2] or 0, d.name))

    # an UNCOORDINATED skill ranks LAST (it can't be the root of a coordinated subtree).
    def _key(group: list[Path]):
        c = ident[_head(group)][0]
        return (c.count(".") if c else 999, c or "~", _head(group).name)

    def _leaf(group: list[Path]) -> TreeNode:
        sd = _head(group)
        coord, name, _ = ident[sd]
        desc = re.sub(r"^\[[\d.]+\]\s*", "", Skill.read(sd).description or "")
        versions = sorted(v for d in group if (v := ident[d][2]) is not None)
        # skill_src = the CURRENT on-disk location of the newest version (so emit can relocate it)
        return TreeNode(name=name, kind="skill", description=desc or None,
                        coord=coord, skill_src=str(sd), versions=versions)

    # A node OWNS its subtree only when there's real NESTING (child node-dirs) or it is
    # a lone skill. A pile of many skills with no nesting is a FLAT FOREST — even if a few
    # carry leftover coord prefixes (those are just oddly-named flat skills, not a root).
    if children or len(groups) == 1:
        own = sorted(groups.values(), key=_key)[0]
        strays.extend(d.name for d in sdirs if d not in own)
        node = _leaf(own)
        node.children = children
        if detect:
            _attach_rows(node, node_dir, skip_names={cd.name for cd in child_dirs})
        return [node], strays
    return [_leaf(g) for g in sorted(groups.values(), key=lambda g: _head(g).name)] + children, strays


def discover(root: str | Path, *, forest_name: str | None = None, nodes: frozenset[Path] = frozenset()) -> SkillTree:
    """Read the live filesystem from `root` down and reconstruct the tree as it
    ACTUALLY is. A bare forest (many roots, no single parent) is wrapped in a
    SYNTHESIZED root so the result is always a tree (the thing it should become). A folder in `nodes` is a node of the
    tree, by the word of its manifest, whatever an installed detector takes it for."""
    root = Path(root)
    found, _ = _discover_node(root, detect=True, nodes=nodes)
    if len(found) == 1:
        return SkillTree(found[0])
    top = TreeNode(
        name=forest_name or Path(os.path.abspath(root)).name, kind="sc",
        description=f"(synthesized root over a bare forest of {len(found)})",
        children=found)
    _attach_rows(top, root, skip_names={cd.name for cd in _child_dirs(root, detect=True, nodes=nodes)})
    return SkillTree(top)


# ── cohere: reality vs the engineered shape → drift findings ─────────────────
@dataclass
class Finding:
    kind: str           # one of `_SEVERITY`'s keys
    coord: str | None
    name: str
    detail: str

    def __str__(self) -> str:
        at = f"[{self.coord}] " if self.coord else ""
        return f"{self.kind}: {at}{self.name} — {self.detail}"


def _node_dir(root: Path, path: list[str]) -> Path:
    """Tree-path dir for a node reached by plain names from the root (root = root dir)."""
    d = root
    for nm in path[1:]:
        d = d / nm
    return d


_WALK_SKIP = {".git", "node_modules", "__pycache__", ".venv", "venv"}


def _skill_folders_under(root: Path, *, stop_at_trees: bool = True):
    """Every folder under `root` whose skills folder holds a skill, with those skills (its positional maps excepted):
    `(folder, [skill folders])`. Hidden folders and build output are not entered; with `stop_at_trees`, neither is a
    folder below `root` that holds a tree or a mask of its own."""
    from .mask import _skills_in
    for here, dirs, _ in os.walk(root):
        hp = Path(here)
        dirs[:] = sorted(d for d in dirs if not d.startswith(".") and d not in _WALK_SKIP
                         and not (stop_at_trees and ((hp / d / TREE_FILE).is_file() or (hp / d / MASK_FILE).is_file())))
        skills = _skills_in(hp)
        if skills:
            yield hp, skills


def _rows_beside(node: TreeNode, folder: Path) -> list[tuple[str, dict]]:
    """What the installed detectors find beside a masked node that none of its rows points at, each with its kind."""
    known = set()
    for held in node.rows.values():
        for r in held:
            if row_path(r):
                target = Path(row_path(r)).resolve()
                known.add(target.parent if target.is_file() else target)
    seen = {d.name for d in _child_dirs(folder, detect=True)} | {d.name for d in folder.iterdir() if d.resolve() in known}
    found = TreeNode(node.name)
    _attach_rows(found, folder, skip_names=seen)
    return [(kind, r) for kind, held in found.rows.items() for r in held if Path(r["skill_path"]).resolve() not in known]


def _cohere_mask(root: Path) -> list[Finding]:
    """A mask's drift: a pointer whose skill moved, was renamed or is gone (`missing_node`), a skill in the masked
    folder, or in a skills folder the mask takes in beside it, no node points at (`unmasked_skill`), two skills of one
    folder with one name (`same_name`), a skill that describes itself otherwise than when its node was made and than the
    node does (`stale_description`), a thing a detector finds beside a node that no row points at (`unlisted_row`), and a
    mask that is not in the mask form's shape (`not_a_mask`)."""
    from .mask import SAYS, listed_name, load_mask, pointers, says_sum, skills_of, stands_for
    try:
        tree = load_mask(root)
    except (ManifestError, ValueError, KeyError, TypeError) as exc:
        return [Finding("not_a_mask", None, MASK_FILE, f"{root / MASK_FILE} is not in the mask form's shape ({exc})")]
    findings: list[Finding] = []
    pointed: set[Path] = set()
    for node, sdir, version in pointers(tree):
        pointed.add(sdir.resolve())
        if not (sdir / "SKILL.md").is_file():
            which = f"version {version} of its skill" if version is not None and version != newest(node) else "its skill"
            findings.append(Finding("missing_node", node.coord, node.name,
                f"{which} is not where the mask points ({sdir}): moved, renamed or gone — moved or renamed, give the node its new "
                "folder and name; gone for good, take the node out in Python, `above.children.remove(node)`, and save the mask"))
    named: dict[tuple[Path, str], set[Path]] = {}
    for node, sdir, version in pointers(tree):
        if (sdir / "SKILL.md").is_file() and version in (None, newest(node)):
            named.setdefault((sdir.resolve().parent, listed_name(sdir)), set()).add(sdir.resolve())
            now = node.extra.get(SAYS) and says_sum(sdir)
            if now and now not in (node.extra[SAYS], says_sum(node.description)):
                findings.append(Finding("stale_description", node.coord, node.name,
                    f"its skill describes itself otherwise now, and the list still shows the mask's own copy: "
                    f"{' '.join((Skill.read(sdir, errors='replace').description or '(nothing)').split())!r} — give the node's "
                    "`description` these words in Python and save the mask"))
    for (_, name), folders in named.items():
        if len(folders) > 1:
            findings.append(Finding("same_name", None, name,
                f"{len(folders)} skills of one folder are named `{name}` ({', '.join(str(f) for f in sorted(folders))}): Claude Code "
                "tells them apart by the name alone, and one stays outside the tree — give each its own `name`"))
    taken_in = [("the masked folder", skills) for _, skills in _skill_folders_under(root)]
    taken_in += [("a skills folder the mask takes in", skills_of(Path(d))) for d in tree.skills]
    for where, skills in taken_in:
        for s in skills:
            if s.resolve() not in pointed:
                findings.append(Finding("unmasked_skill", None, s.name,
                    f"a skill in {where} no node points at ({s}) — "
                    f"`skilltree place {s} --into <node> --tree {root}` puts it under a node"))
    asked: set[Path] = set()
    for node in tree.root.walk():                  # a folder several nodes stand for is asked about once, for the first
        folder = stands_for(node, root)
        if folder in asked or not folder.is_dir() or (node.skill_src and folder == Path(node.skill_src).resolve()):
            continue
        asked.add(folder)
        for kind, r in _rows_beside(node, folder):
            findings.append(Finding("unlisted_row", node.coord, r["name"],
                f"a {kind} beside the node that no row points at ({r['skill_path']}) — `skilltree fold {r['skill_path']} "
                f"--into {node.coord} --tree {root} --kind {kind}` gives it one"))
    return findings


def unmasked_folders(every: str | Path, *, extra=()) -> list[tuple[Path, int]]:
    """Every folder under `every` whose skills folder holds a skill and no tree covers: no `skilltree.json` in it or
    above it, and none of its skills pointed at by a mask — one found under `every`, above it, or named in `extra`."""
    from .mask import load_mask, masks_over, pointers
    every = Path(every)
    found: list[Path] = []
    for here, dirs, files in os.walk(every):
        dirs[:] = [d for d in dirs if not d.startswith(".") and d not in _WALK_SKIP]
        if MASK_FILE in files:
            found.append(Path(here) / MASK_FILE)
    pointed: set[Path] = set()
    for mp in found + masks_over(every, extra=extra):
        try:
            pointed |= {p.resolve() for _, p, _ in pointers(load_mask(mp))}
        except (ManifestError, ValueError, KeyError, TypeError):
            continue
    out: list[tuple[Path, int]] = []
    for folder, skills in _skill_folders_under(every, stop_at_trees=False):
        if any((d / TREE_FILE).is_file() for d in [folder, *folder.parents]):
            continue
        if any(s.resolve() in pointed for s in skills):
            continue
        out.append((folder, len(skills)))
    return out


def cohere(root: str | Path) -> list[Finding]:
    """Decoherence report: how the on-disk tree has drifted from its engineered
    shape. With a `skilltree.json` it diffs reality against that canon; with a mask it reports the mask's drift; with
    neither, a dir whose skills have no single root is a bare forest (the no-bare-forest law)."""
    root = Path(root)
    findings: list[Finding] = []
    manifest = root / "skilltree.json"

    if not manifest.exists() and (root / MASK_FILE).exists():
        return _cohere_mask(root)
    if not manifest.exists():
        live = discover(root)
        kids = live.root.children
        if live.root.description and "synthesized root" in live.root.description:
            from .mask import holder_of, remedy_line
            findings.append(Finding("bare_forest", None, live.root.name,
                f"no tree; {len(kids)} top skills with no root — run `{remedy_line(root)}` to lay a tree over them "
                "where they are" if kids else
                f"no tree, and this is a skills folder, not the folder it belongs to — run `{remedy_line(holder_of(root))}` "
                "to lay a tree over its skills where they are" if holder_of(root) != root else
                "no tree, and no skill found: a folder's skills are read from its `.claude/skills`"))
        if any(c.coord is None for c in live.nodes()):
            findings.append(Finding("uncoordinated", None, live.root.name,
                "nodes have no coordinates (never materialized with coords)"))
        for m in stale_maps(root):
            findings.append(Finding("stale_map", None, m.name,
                f"a positional map with no tree to belong to ({m}) — `emit` removes it"))
        return findings

    canon = SkillTree.load(manifest)
    assign_coords(canon.root)                      # what the coords SHOULD be

    # walk canon with tree-path; check disk reality at each node
    def walk(node: TreeNode, path: list[str]) -> None:
        ndir = _node_dir(root, path)
        sdir = _skills_dir(ndir)
        sname = skill_name(node)
        smd = sdir / sname / "SKILL.md"
        # 1. node present on disk at its canonical coord?
        if not smd.exists():
            # maybe present under a DIFFERENT coord (coord drift) or missing entirely
            alt = sorted(sdir.glob("*")) if sdir.exists() else []
            alt_named = [a.name for a in alt if folder_identity(a)[1] == node.name]
            if alt_named:
                findings.append(Finding("coord_drift", node.coord, node.name,
                    f"on disk as {alt_named[0]!r}, canon says {sname!r}"))
            else:
                findings.append(Finding("missing_node", node.coord, node.name,
                    f"declared in manifest, absent on disk ({smd})"))
        else:
            # 2. branch breadcrumbs match the real children?
            if node.children:
                body = Skill.read(smd.parent).body
                # compare by PLAIN name (the coord prefix and the version left out); coord drift is its own finding
                want = {c.name for c in node.children}
                by_name = {c.name: c for c in node.children}
                crumbs = [_crumb_target(Path(p).name, node.children) for p in _CRUMB_RE.findall(body)]
                have = {name for name, _ in crumbs}
                for name, version in crumbs:
                    child = by_name.get(name)
                    if child is not None and version != newest(child):
                        findings.append(Finding("stale_version", child.coord, child.name,
                            f"breadcrumb leads to {'version ' + str(version) if version else 'the unversioned skill'}, "
                            f"the newest is {'version ' + str(newest(child)) if newest(child) else 'unversioned'}"))
                missing = want - have
                extra = have - want
                if missing or extra:
                    findings.append(Finding("stale_breadcrumb", node.coord, node.name,
                        f"breadcrumbs {'missing ' + ','.join(sorted(missing)) if missing else ''}"
                        f"{' / ' if missing and extra else ''}"
                        f"{'dangling ' + ','.join(sorted(extra)) if extra else ''}".strip()))
                astray = _astray(smd.parent, node, ndir)
                if astray:
                    findings.append(Finding("stale_breadcrumb", node.coord, node.name,
                        f"breadcrumbs leading astray: {', '.join(f'{c.name} to {c.path}' for c in astray)} — `emit` writes them again"))
            # 3. extra strays sharing this node's root
            _, strays = _discover_node(ndir)
            for s in strays:
                findings.append(Finding("stray_skill", node.coord, node.name,
                    f"extra skill {s!r} sits in this node's root (not in the tree)"))
        # 4. node folders on disk under ndir that the manifest does not declare
        if ndir.is_dir():
            want_children = {c.name for c in node.children}
            holder = sdir / sname
            row_dirs: set[Path] = set()
            for held in node.rows.values():
                for r in held:
                    rp = Path(row_path(r) or holder)
                    if not rp.is_absolute():
                        rp = holder / rp
                    target = rp.resolve()
                    row_dirs.add(target.parent if target.is_file() else target)
            for cd in _child_dirs(ndir):
                if cd.name not in want_children and cd.resolve() not in row_dirs:
                    findings.append(Finding("extra_node", node.coord, cd.name,
                        f"node folder on disk ({cd}) not declared in manifest"))
        for c in node.children:
            walk(c, path + [c.name])

    walk(canon.root, [canon.root.name])
    for m in stale_maps(root, canon):
        findings.append(Finding("stale_map", None, m.name,
            f"a positional map no node of the tree holds, left by a node removed, moved or readdressed ({m}) — "
            "`emit` removes it"))
    from .forest import missing_placements
    try:
        placed = missing_placements(root)
    except ManifestError as exc:
        placed = []
        findings.append(Finding("unreadable_ledger", None, Path(exc.path).name, str(exc)))
    for gone in placed:
        if gone["node_gone"]:
            findings.append(Finding("stale_placement", None, str(gone["node"]),
                f"placed flat into {gone['target']} by `project`, and no node of the tree is it now — `emit` removes the "
                "links it left and retires the place"))
            continue
        for name in gone["missing"]:
            findings.append(Finding("missing_placement", None, name,
                f"placed into {gone['target']} by `project` ({gone['policy']}), absent, dangling or pointing "
                "elsewhere — `emit` restores it"))
        for name in gone["stale"]:
            findings.append(Finding("stale_placement", None, name,
                f"linked into {gone['target']} by an earlier shape of the tree, which no longer projects it — "
                "`emit` removes it and makes what the tree projects now"))
        for name in gone["taken"]:
            findings.append(Finding("placement_conflict", None, name,
                f"its place in {gone['target']} holds what this tree did not put there — left as it is; `unproject` the "
                "other tree from that place, or move away what stands there"))
    return findings


def _astray(skill_folder: Path, node: TreeNode, node_dir: Path) -> list:
    """The breadcrumbs of a branch's page to a child of its that would not bring a reader there: their path leads to no file
    while the child stands in its folder. One that only names another address than its path is `validate`'s to tell."""
    from .materialize import crumbs
    names = {c.name for c in node.children}
    out = []
    for crumb in crumbs(skill_folder):
        child, there = _crumb_target(crumb.path.parent.name, node.children)[0], crumb.path.is_file()
        if child in names and not there and _skill_dirs_in(node_dir / child):
            out.append(crumb)
    return out


def _crumb_target(ident: str, children: list[TreeNode]) -> tuple[str, int | None]:
    """The child a breadcrumb's identity names, and the version it leads to: the child of that very identity, else one
    whose own name it is, ending in `-v<N>` or not; for any other, that ending is the version."""
    exact = next((c for c in children if skill_name(c) == ident), None)
    if exact is not None:
        return exact.name, newest(exact)
    name = parse_identity(ident)[1]
    if any(c.name == name for c in children):
        return name, None
    return parse_version(name)


# ── emit: rewrite coords + breadcrumbs + index IN PLACE (non-destructive) ─────
def _tail(node: TreeNode, node_dir: Path, localize: bool = False) -> str:
    """What SkillTree writes at the end of a node's page: the index summary, the instruction and the breadcrumbs, and each
    table of rows."""
    if node.children:
        crumbs = [_CRUMB.format(
            name=skill_name(c), kind=c.kind,
            path=crumb_path(_skills_dir(node_dir / c.name) / skill_name(c) / "SKILL.md",
                            node_dir, localize=localize))
            for c in node.children]
        tail = (f"\n\n## Index summary\n{compose_summary(node, full=True)}\n\n"
                f"## Descend — the next layer ({len(node.children)})\n"
                "Only this layer is loaded now. To descend, use the **Read tool** on a child "
                "below — that injects the child's layer. A Bash `cat` reads the bytes but loads "
                "nothing; you must use the Read tool."
                + ("" if localize else f" {PORTABLE_NOTE}") + "\n\n" + "\n".join(crumbs))
    else:
        tail = ""
    tables = rows_tables(node)             # regenerate every row table from the model rows
    if tables:
        tail += f"\n\n{tables}"
    return tail


def _rewrite_node_md(smd: Path, node: TreeNode, node_dir: Path, localize: bool = False) -> None:
    """Refresh ONLY the coord prefix + Index/Descend sections of an existing
    SKILL.md, preserving the hand-written body above them. Creates the file (a
    stub) if absent (e.g. a freshly synthesized forest root)."""
    sname = skill_name(node)

    src_md = Path(node.skill_src) / "SKILL.md" if node.skill_src else None
    if smd.exists():                                   # in-place re-cohere: keep existing body and fields
        skill = Skill.read(smd.parent)
        base = _strip_generated(skill.body, node).strip()
    elif src_md and src_md.exists():                   # relocation: carry the body and fields from skill_src
        skill = Skill.read(src_md.parent)
        base = _strip_generated(skill.body, node).strip()
    else:                                              # fresh stub (e.g. a synthesized root)
        skill = Skill()
        base = f"SkillTree {node.kind} node `{node.name}`."

    desc = node.description or compose_summary(node, full=False)
    desc = re.sub(r"^\[[\d.]+\]\s*", "", desc)
    if node.coord:
        desc = f"[{node.coord}] {desc}"

    tail = _tail(node, node_dir, localize)
    skill.name, skill.description = sname, desc
    if node.versions:                      # SkillTree's number only where it versions; an author's field kept elsewhere
        skill.version = newest(node)
    skill.content = f"{base}{tail}"
    skill.write(smd.parent)


def _rewrite_version_md(smd: Path, node: TreeNode, version: int) -> None:
    """Give an older version's SKILL.md the frontmatter of its identity — `<coord>-<name>-v<N>`, its coordinate in
    the description, `version: N` — keeping everything below the frontmatter as it is."""
    if not smd.is_file():
        return
    skill = Skill.read(smd.parent)
    desc = re.sub(r"^\[[\d.]+\]\s*", "", skill.description or f"{node.kind} node {node.name}")
    if node.coord:
        desc = f"[{node.coord}] {desc}"
    skill.name, skill.description, skill.version = version_identity(node, version), desc, version
    skill.content = skill.content          # the body kept, laid out as SkillTree writes every body
    skill.write()


def is_localized(root: str | Path, tree: SkillTree) -> bool:
    """True when the tree's paths are written absolute: it is installed, or its first breadcrumb is."""
    root = Path(root)
    if installed(root):
        return True

    def walk(node: TreeNode, node_dir: Path) -> bool | None:
        smd = _skills_dir(node_dir) / skill_name(node) / "SKILL.md"
        if node.children and smd.is_file():
            found = re.search(r"^- .+ \([^)]*\): (?:Read `|`?cat`? `|`cat )([^`]+)`", Skill.read(smd.parent).body, re.M)
            if found:
                return os.path.isabs(found.group(1))
        for c in node.children:
            got = walk(c, node_dir / c.name)
            if got is not None:
                return got
        return None
    return bool(walk(tree.root, root))


def names_this_computer(root: str | Path) -> str | None:
    """What whoever wrote a tree with whole paths is told before it leaves this computer: its pages name this computer's
    folders, the `relink` that takes them out, and the files that go on naming them, which are for this computer alone. None
    for a tree whose pages name none."""
    from .forest import LEDGER
    root = Path(root)
    here = {os.path.abspath(root), os.path.realpath(root), *([str(root)] if root.is_absolute() else [])}
    names = re.compile("Read `(?:" + "|".join(map(re.escape, here)) + ")/")          # a breadcrumb's path, or a map's
    if not any(names.search(md.read_text(encoding="utf-8", errors="replace")) for md in root.rglob("SKILL.md")):
        return None
    beside = [p.name for p in (root / JOURNAL, *_stacked(root), root / LEDGER)
              if p.is_file() and any(json.dumps(h)[1:-1] in p.read_text(encoding="utf-8") for h in here)]
    return (f"Its pages name this computer's folders: run `skilltree relink {shlex.quote(str(root))}` before it goes to GitHub or to anybody."
            + (f" Leave out {', '.join(f'`{n}`' for n in beside)} too, for this computer alone." if beside else ""))


def _relinked(section: str, node: TreeNode, node_dir: Path, localize: bool) -> str:
    """A node's descend section with its breadcrumbs' paths, and the note that says what they are relative to, in the form
    asked."""
    for c in node.children:
        child_md = _skills_dir(node_dir / c.name) / skill_name(c) / "SKILL.md"
        pat = re.compile(r"^(- " + re.escape(skill_name(c)) + r" \(" + re.escape(c.kind) + r"\): Read `)[^`]+(`)", re.M)
        path = crumb_path(child_md, node_dir, localize=localize)
        section = pat.sub(lambda m: m.group(1) + path + m.group(2), section)
    lines = section.split("\n")
    at = next((i for i, ln in enumerate(lines) if ln.startswith("Only this layer is loaded now.")), None)
    if at is not None:                                   # the instruction, one line; a sentence beside it is the author's
        said = lines[at].replace(" " + PORTABLE_NOTE, "").replace("you must use the Read tool:", "you must use the Read tool.")
        lines[at] = said if localize else said.replace("you must use the Read tool.", "you must use the Read tool. " + PORTABLE_NOTE, 1)
    return "\n".join(lines)


def cats(body: str, node: TreeNode, node_dir: Path) -> tuple[str, dict[int, tuple[Path, TreeNode | None]]]:
    """A page's body without the breadcrumbs that say `cat`, which are no edges, and those lines by their number: where each
    leads, and the node's child it is for, by the name on it or else by its path. A line inside a fenced block is none."""
    from .materialize import CAT_LINE
    out: dict[int, tuple[Path, TreeNode | None]] = {}
    lines, fence = body.split("\n"), ""
    for i, line in enumerate(lines):
        mark = _FENCE.match(line)
        if fence:
            if mark and mark[1][0] == fence[0] and len(mark[1]) >= len(fence) and not mark[2].strip():
                fence = ""
        elif mark:
            fence = mark[1]
        elif (m := CAT_LINE.fullmatch(line)):
            to = (node_dir / (m[3] or m[4])).resolve()
            here = lambda c: (_skills_dir(node_dir / c.name) / skill_name(c) / "SKILL.md").resolve()
            out[i] = to, next((c for c in node.children if skill_name(c) == m[2]), next((c for c in node.children if here(c) == to), None))
    return "\n".join(ln for i, ln in enumerate(lines) if i not in out), out


def _read_for_cat(body: str, node: TreeNode, node_dir: Path, localize: bool) -> str:
    """A page's body with each breadcrumb that says `cat` made the Read it stands for, where its child has no Read yet."""
    from .materialize import CAT_LINE
    (rest, found), lines = cats(body, node, node_dir), body.split("\n")
    for i, (_, child) in found.items():
        if child is not None and f"- {skill_name(child)} ({child.kind}): Read `" not in rest:
            path = crumb_path(_skills_dir(node_dir / child.name) / skill_name(child) / "SKILL.md", node_dir, localize=localize)
            lines[i] = f"{CAT_LINE.fullmatch(lines[i])[1]}Read `{path}`"
    return "\n".join(lines)


def relink(root: str | Path, *, localize: bool = False) -> dict:
    """Rewrite ONLY the breadcrumbs of a materialized tree, in place: their paths PORTABLE (relative
    to each node's folder — the shipped form) or LOCALIZED (absolute for this machine — the
    install-time step), and a `cat` in one, which loads nothing, made the Read it stands for. Coords, names, bodies and row
    tables are untouched."""
    root = Path(root)
    if (refused := refuse_mask(root)):
        return {"ok": False, "error": refused}
    manifest = root / "skilltree.json"
    if not manifest.is_file():
        return {"ok": False, "error": f"no skilltree.json manifest at {root}"}
    tree = SkillTree.load(manifest)
    was = standing(root)
    n = 0

    def walk(node: TreeNode, node_dir: Path) -> None:
        nonlocal n
        smd = _skills_dir(node_dir) / skill_name(node) / "SKILL.md"
        if node.children and smd.is_file():
            skill = Skill.read(smd.parent)
            sections = [("\n".join(lines), title) for title, lines in _sections(skill.body)]
            text = "\n".join(_relinked(part, node, node_dir, localize) if title and _DESCEND.match(title) else part
                             for part, title in sections)      # every other section is the author's, and stands
            skill.body = _read_for_cat(text, node, node_dir, localize)
            skill.write()
            n += 1
        for c in node.children:
            walk(c, node_dir / c.name)

    walk(tree.root, root)

    def maps(node: TreeNode, node_dir: Path) -> None:   # a map the tree has takes the breadcrumbs' form; none is made
        if (_skills_dir(node_dir) / map_identity(node) / "SKILL.md").is_file():
            write_map(root, node.coord or node.name, tree=tree, localize=localize)
        for c in node.children:
            maps(c, node_dir / c.name)
    maps(tree.root, root)
    written = SkillTree.load_written(manifest)
    taken, aside = take_in(root, written, was) if was.record is None else ([], [])
    if taken:
        written.save(manifest)
    note(root, written, was)
    return {"ok": True, "nodes": n, "localized": localize, "taken": taken, "kept": aside}


JOURNAL = ".emit-journal.json"   # the reversibility receipt written by a tree-ifying emit


def emit(root: str | Path, *, root_forest: bool = False,
         forest_name: str | None = None, localize: bool = False) -> dict:
    """Re-cohere the tree IN PLACE: assign coords + rewrite every node's
    breadcrumbs/index from the canonical shape, without destroying content.

    No skilltree.json + `root_forest=True` → discover the bare forest, synthesize
    a root, and **tree-ify it**: each flat leaf is MOVED WHOLESALE into its nested
    node-dir (all its files preserved — *not* a body-only re-render), so it stops
    auto-loading. Every move is JOURNALED to `.emit-journal.json` so `unemit` can
    reverse it exactly (a move is only lossless when it is recorded).

    Breadcrumbs keep the form the tree has, PORTABLE (relative to each node's folder) in a new one; `localize=True`
    writes them absolute for the place the tree stands in."""
    root = Path(root)
    if (refused := refuse_mask(root)):
        return {"ok": False, "error": refused}
    manifest = root / "skilltree.json"
    from .forest import placements
    try:
        placements(root)
    except ManifestError as exc:               # refused before anything is written: the places it holds are not known
        return {"ok": False, "error": str(exc)}
    synthesized = False                  # the tree was read from a bare forest and is being tree-ified
    made_root = False                    # a root was made over the forest's skills
    prior_manifest: str | None = None
    if manifest.exists():
        prior_manifest = manifest.read_text(encoding="utf-8")
        tree = SkillTree.load(manifest)
    else:
        if not root_forest:
            return {"ok": False, "error": "no skilltree.json; pass root_forest=True to tree-ify a bare forest"}
        tree = discover(root, forest_name=forest_name)
        from .mask import holder_of
        if not any(n.skill_src or any(n.rows.values()) for n in tree.root.walk()):      # a tree of nothing is no tree
            holder = holder_of(root)
            return {"ok": False, "error": f"{root} is the skills folder itself, so no skill is found in it — `skilltree "
                                          f"emit {holder} --root-forest` roots the folder it belongs to" if holder != root else
                                          f"no skill is found in {root}: a folder's skills are read from its `.claude/skills`, and "
                                          f"from the `.claude/skills` of the folders inside it"}
        synthesized = True
        made_root = not tree.root.skill_src     # a folder of one skill is a tree of one, rooted at that skill

    assign_coords(tree.root)
    pathless = pathless_rows(tree)
    if pathless:                  # refused before anything is written: a row with no path cannot be drawn
        return {"ok": False, "error": f"{manifest}: {'; '.join(pathless)} — holds no `skill_path`; give each row the "
                                      "path it points at, or remove it from the manifest"}
    was = standing(root)
    recorded = _recorded(root)
    taken, aside = ([], []) if synthesized else take_in(root, tree, was)
    localize = localize or is_localized(root, tree)      # a tree keeps the form of its paths: `relink` changes it
    journal: list[dict] = []      # populated whenever emit moves or creates folders
    n = 0

    def walk(node: TreeNode, node_dir: Path) -> None:
        nonlocal n
        target_dir = _skills_dir(node_dir) / skill_name(node)
        old_src = Path(node.skill_src) if node.skill_src else None
        if synthesized:                     # rows a detector found: stored relative to the node's skill folder
            for held in node.rows.values():
                for row in held:
                    if os.path.isabs(row_path(row) or ""):
                        row["skill_path"] = Path(os.path.relpath(os.path.realpath(row["skill_path"]),
                                                                os.path.realpath(target_dir))).as_posix()
        if synthesized and old_src and old_src.exists() \
                and old_src.resolve() != target_dir.resolve():
            # LOSSLESS relocation into the nested node-dir, journaled for unemit: the newest version, then each
            # older version beside it.
            _relocate(old_src, target_dir, journal)
            older = parse_version(old_src.name)[0]
            for v in node.versions:
                if v != newest(node):
                    _relocate(old_src.parent / f"{older}-v{v}",
                              _skills_dir(node_dir) / version_identity(node, v), journal)
            _rewrite_node_md(target_dir / "SKILL.md", node, node_dir, localize)
        elif not synthesized:
            # giving an uncoordinated or drifted node its canonical identity: move each version's folder in place
            for v in (node.versions or [None]):
                want = target_dir if v == newest(node) else _skills_dir(node_dir) / version_identity(node, v)
                if want.exists():
                    continue
                same = [d for d in _skill_dirs_in(node_dir)
                        if folder_identity(d)[1:] == (node.name, v) and d.resolve() != want.resolve()]
                if same:
                    _relocate(same[0], want, journal)
            for v in node.versions:
                if v != newest(node):
                    _rewrite_version_md(_skills_dir(node_dir) / version_identity(node, v) / "SKILL.md", node, v)
            _rewrite_node_md(target_dir / "SKILL.md", node, node_dir, localize)
        else:
            existed = (target_dir / "SKILL.md").exists()
            _rewrite_node_md(target_dir / "SKILL.md", node, node_dir, localize)
            if synthesized and not existed:        # a freshly-created node (the synth root)
                journal.append({"op": "create", "path": str(target_dir)})
        n += 1
        for c in node.children:
            walk(c, node_dir / c.name)

    walk(tree.root, root)
    tree.save(manifest)
    note(root, tree, was)
    if synthesized or journal:
        journal.append(recorded)
    kept = aside + _refresh_maps(root, tree, journal if (synthesized or journal) else None, localize)
    from .forest import restore_placements
    restored = restore_placements(root)
    wrote_journal = False
    if synthesized:
        journal.append({"op": "manifest", "path": str(manifest)})
        _write_journal(root, journal)
        wrote_journal = True
    elif journal:
        if prior_manifest is not None:
            journal.append({"op": "restore_manifest", "path": str(manifest), "content": prior_manifest})
        _write_journal(root, journal)
        wrote_journal = True
    return {"ok": True, "nodes": n, "synthesized_root": made_root,
            "root": skill_name(tree.root),
            "moves": sum(1 for e in journal if e["op"] in ("move", "desymlink")),
            "restored": len(restored), "localized": localize, "kept": kept, "taken": taken,
            "journal": str(root / JOURNAL) if wrote_journal else None}


def _file_text(path: Path) -> str:
    """A file's text exactly as it is on disk, its line endings included: the journal's copy of a file, which `unemit`
    puts back byte for byte. A copy, never a reading of the skill."""
    with open(path, encoding="utf-8", newline="") as fh:
        return fh.read()


def _put_file_text(path: Path, text: str) -> None:
    """Write a journaled copy back exactly as it was kept, with no line ending translated."""
    with open(path, "w", encoding="utf-8", newline="") as fh:
        fh.write(text)


def _take_map(folder: Path) -> Path | None:
    """Take a map no node holds away: its mark and its page, and the folder when nothing else is in it. A page that is no
    map by its folder's name nor by its own is someone's skill, and stays; so does a page someone wrote in, whose new
    place is given back."""
    kept = keep_changed(folder)
    (folder / MAP_MARK).unlink()
    page = folder / "SKILL.md"
    if page.is_file() and any(n.endswith(MAP_SUFFIX) for n in (folder.name, Skill.read(folder, errors="replace").name or "")):
        page.unlink()
    if not any(folder.iterdir()):
        folder.rmdir()
    return kept


def _refresh_maps(root: Path, tree: SkillTree, journal: list[dict] | None, localize: bool = False) -> list[str]:
    """Write every node's positional map, in the tree's form, and remove every map no node of the tree holds. When the
    step is journaled, a map made new is a `create`, a map rewritten keeps its former text as a `restore_file`, and a
    map removed keeps its files as `restore_file`s, so `unemit` returns every map as it was. Gives back where each map
    someone wrote in is kept."""
    kept: list[Path | None] = []
    for stale in stale_maps(root, tree):
        if journal is not None:
            for f in (stale / MAP_MARK, stale / "SKILL.md"):
                if f.is_file():
                    journal.append({"op": "restore_file", "path": str(f), "content": _file_text(f)})
        kept.append(_take_map(stale))
    def walk(node: TreeNode, node_dir: Path) -> None:
        folder = _skills_dir(node_dir) / map_identity(node)
        md = folder / "SKILL.md"
        if journal is not None:
            if md.is_file():                          # the page, and the mark that holds its sum
                journal.extend({"op": "restore_file", "path": str(f), "content": _file_text(f)}
                               for f in (md, folder / MAP_MARK) if f.is_file())
            elif not folder.exists():
                journal.append({"op": "create", "path": str(folder)})
        kept.append(keep_changed(folder))
        write_map(root, node.coord or node.name, tree=tree, localize=localize)
        for c in node.children:
            walk(c, node_dir / c.name)
    walk(tree.root, root)
    return [str(p) for p in kept if p]


def _relocate(src: Path, dst: Path, journal: list[dict]) -> None:
    """Move one skill folder whole to `dst`, journaled so `unemit` puts it back exactly. A symlinked skill is copied
    from what it points at and the link removed, so its new home is writable; the journal recreates the link."""
    if not (src.exists() or src.is_symlink()) or src.resolve() == dst.resolve():
        return
    dst.parent.mkdir(parents=True, exist_ok=True)
    if src.is_symlink():
        journal.append({"op": "desymlink", "symlink": str(src), "link": os.readlink(src), "to": str(dst)})
        shutil.copytree(src.resolve(), dst, symlinks=False)
        src.unlink()
    else:
        orig = _file_text(src / "SKILL.md") if (src / "SKILL.md").exists() else ""
        journal.append({"op": "move", "from": str(src), "to": str(dst), "skill_md": orig})
        shutil.move(str(src), str(dst))


def _stacked(root: Path) -> list[Path]:
    """The earlier journals kept under the current one, oldest first."""
    found = [(int(m.group(1)), p) for p in root.glob(".emit-journal.*.json")
             if (m := re.fullmatch(r"\.emit-journal\.(\d+)\.json", p.name))]
    return [p for _, p in sorted(found)]


def _recorded(root: Path) -> dict:
    """The journal's entry that puts the tree's record of what SkillTree wrote back as it is now."""
    at = root / WROTE
    return {"op": "restore_file", "path": str(at), "content": _file_text(at)} if at.is_file() else {"op": "drop", "path": str(at)}


def _write_journal(root: Path, entries: list[dict]) -> None:
    """Write a new journal, keeping the one it replaces beneath it, so each `unemit` undoes one step and the step
    before it stays undoable."""
    for e in entries:                               # what the step made, so `unemit` knows what came after it
        if e["op"] in ("create", "desymlink"):
            made = Path(e.get("to") or e["path"])
            e["made"] = {rel: _sum(made / rel) for rel in _held(made)}
        elif e["op"] in ("manifest", "restore_manifest"):
            e["made"] = _sum(Path(e["path"]))
    current = root / JOURNAL
    if current.exists():
        below = _stacked(root)
        nxt = (int(re.fullmatch(r"\.emit-journal\.(\d+)\.json", below[-1].name).group(1)) + 1) if below else 1
        current.rename(root / f".emit-journal.{nxt}.json")
    current.write_text(json.dumps(entries, indent=2), encoding="utf-8")


def place(skill_dir: str | Path, *, into: str, tree_root: str | Path, name: str | None = None,
          kind: str = "skill", description: str | None = None, localize: bool = False) -> dict:
    """Place a skill folder in a tree as a child of the node `into` (a name or a coordinate).

    A name the node has no child of becomes a new child, the folder copied whole into its node. A name it has becomes
    a new VERSION of that child: the child's skill folder so far is kept as `<identity>-v<N>`, the placed one is
    written as the next version, the manifest records every version and the newest, and the parent's breadcrumb leads
    to the newest. The source folder is copied, never moved. The tree keeps the form it is in, its paths absolute where
    it is installed or was localized, and its addresses: a tree written with no coordinates gets none. A placement
    that cannot be made is refused before anything is changed. Every change is journaled, so `unemit` undoes the
    placement exactly."""
    root = Path(tree_root)
    manifest = root / "skilltree.json"
    src = Path(skill_dir)
    if not manifest.is_file() and (root / MASK_FILE).is_file():     # in a mask, a pointer is recorded and nothing copied
        from .mask import place_pointer
        return place_pointer(src, into=into, tree_root=root, name=name, kind=kind, description=description)
    if not manifest.is_file():
        return {"ok": False, "error": f"no skilltree.json manifest at {root}"}
    if not (src / "SKILL.md").is_file():
        return {"ok": False, "error": f"{src} holds no SKILL.md"}
    prior_manifest = manifest.read_text(encoding="utf-8")
    tree = SkillTree.load_written(manifest)
    localize = localize or is_localized(root, tree)
    hit = find_node(tree.root, into)
    if hit is None:
        return {"ok": False, "error": f"no node {into!r} in the tree at {root}"}
    parent, path = hit
    front = Skill.read(src)
    nm = name or own_name(front, src)
    if not is_row_name(nm):
        return {"ok": False, "error": f"{nm!r} is not a folder name a node can have"}
    desc = description or re.sub(r"^\[[\d.]+\]\s*", "", front.description or "") or None

    was = standing(root)
    recorded = _recorded(root)
    parent_dir = _node_dir(root, path)
    parent_md = _skills_dir(parent_dir) / skill_name(parent) / "SKILL.md"
    journal: list[dict] = []
    if parent_md.is_file():
        journal.append({"op": "restore_file", "path": str(parent_md),
                        "content": _file_text(parent_md)})
    child = next((c for c in parent.children if c.name == nm), None)
    child_dir = parent_dir / nm
    if child is None:
        child = TreeNode(nm, kind, description=desc)
        parent.children.append(child)
        if tree.root.coord:
            assign_coords(tree.root)
        target = _skills_dir(child_dir) / skill_name(child)
        if target.exists():
            return {"ok": False, "error": f"{target} already exists"}
        # a folder of that name already there is not the step's to remove: only the skill put into it is
        journal.append({"op": "create", "path": str(child_dir)} if not child_dir.exists() else
                       {"op": "create", "path": str(target), "keep": str(child_dir)})
        taken, aside = take_in(root, tree, was, only=parent)
        version = None
    else:
        version = max(child.versions or [1]) + 1
        target = _skills_dir(child_dir) / version_identity(child, version)
        blocked = [target] + ([] if child.versions else [_skills_dir(child_dir) / version_identity(child, 1)])
        for there in blocked:                 # refused before the skill placed so far is renamed or rewritten
            if there.exists():
                return {"ok": False, "error": f"{there} already exists"}
        # kept before anything is moved; the skill placed so far loses its author's version when it is numbered 1
        taken, aside = take_in(root, tree, was, only=parent, also=own_versions(child_dir, child.name, not child.versions))
        if not child.versions:            # the skill placed so far becomes version 1
            child.versions = [1]
            first = _skills_dir(child_dir) / version_identity(child, 1)
            _relocate(_skills_dir(child_dir) / base_identity(child), first, journal)
            _rewrite_version_md(first / "SKILL.md", child, 1)
        child.versions.append(version)
        if desc:
            child.description = desc
        journal.append({"op": "create", "path": str(target)})
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(src, target, symlinks=False)
    child.skill_src = str(target)
    _rewrite_node_md(target / "SKILL.md", child, child_dir, localize)
    _rewrite_node_md(parent_md, parent, parent_dir, localize)
    tree.save(manifest)
    was.pages.pop(Path(os.path.relpath(child_dir, root)).as_posix(), None)       # the child's page is the skill placed now
    note(root, tree, was)
    journal.append(recorded)
    kept = aside + _refresh_maps(root, tree, journal, localize)  # a new node changes the branches and siblings every map shows
    journal.append({"op": "restore_manifest", "path": str(manifest), "content": prior_manifest})
    _write_journal(root, journal)
    return {"ok": True, "node": skill_name(child), "parent": skill_name(parent), "version": version,
            "path": str(target), "journal": str(root / JOURNAL), "kept": kept, "taken": taken}


def _prune_empty(d: Path, stop: Path) -> None:
    """Remove `d` and its now-empty parents, up to (not including) `stop`."""
    d = Path(d)
    stop = Path(stop).resolve()
    while d.resolve() != stop and d.is_dir() and not any(d.iterdir()):
        d.rmdir()
        d = d.parent


def _held(folder: Path) -> list[str]:
    """Every file and link below a folder, each a path below it, but a positional map's files, unless someone wrote in the
    map, and Finder's own; no link is followed."""
    out = []
    for here, dirs, files in os.walk(folder):
        at = Path(here)
        for name in files + [d for d in dirs if (at / d).is_symlink()]:
            ours = is_map_dir(at) and (name == MAP_MARK or (name == "SKILL.md" and not map_changed(at)))
            if name != ".DS_Store" and not ours:
                out.append((at / name).relative_to(folder).as_posix())
    return sorted(out)


def _words(text: str) -> str:
    from .wrote import said
    return said(Skill.parse(text), TreeNode(""))


def _sum(path: Path) -> str:
    """What a file holds, as a checksum: a page's by what someone wrote in it, since SkillTree writes the rest again at
    will; a link's by where it leads."""
    if path.is_symlink():
        data = b"link " + os.fsencode(os.readlink(path))
    elif path.name == "SKILL.md":
        data = _words(path.read_text(encoding="utf-8", errors="replace")).encode("utf-8")
    else:
        data = path.read_bytes()
    return hashlib.sha256(data).hexdigest()


def _since(journal: list[dict], when: int) -> list[Path]:
    """What an undo of `journal` would take away or write over that the step did not make: a file put into a folder it
    made or changed there, words written into a page it moved or rewrote, a manifest arranged since, and whatever stands
    now where a moved skill stood. In a journal that does not say what its step made, a file touched after `when`, the
    time the journal was written, counts."""
    out: list[Path] = []
    for e in journal:
        op = e["op"]
        at = Path(e.get("to") or e["path"])
        if op in ("create", "desymlink") and at.is_dir():
            made = e.get("made")
            out += [at / rel for rel in _held(at)
                    if (os.lstat(at / rel).st_ctime_ns > when if made is None else made.get(rel) != _sum(at / rel))]
        elif op in ("manifest", "restore_manifest") and at.is_file() and e.get("made") not in (None, _sum(at)):
            out.append(at)
        elif op == "restore_file" and at.name == "SKILL.md" and at.is_file() and (
                map_changed(at.parent) if is_map_dir(at.parent) else
                _sum(at) != hashlib.sha256(_words(e["content"]).encode("utf-8")).hexdigest()):
            out.append(at)
        elif op == "move" and at.exists():
            page, was = at / "SKILL.md", Path(e["from"])
            if e.get("skill_md") and page.is_file() and \
                    _sum(page) != hashlib.sha256(_words(e["skill_md"]).encode("utf-8")).hexdigest():
                out.append(page)
            if was.exists() or was.is_symlink():
                out.append(was)
    return list(dict.fromkeys(out))


def _set_aside(root: Path, journal: list[dict], when: int) -> tuple[Path | None, list[str]]:
    """Before an undo, put what was done since the step into a new folder below `root`'s `.skilltree-kept`, each at the
    path it had: copied, and moved where a moved skill has to come back to its place."""
    since = _since(journal, when)
    into = set_aside(root, since, moved={Path(e["from"]) for e in journal if e["op"] == "move"})
    return into, [Path(os.path.relpath(p, root)).as_posix() for p in since]


def _put_back(folder: Path, before: str, *, changed: bool) -> None:
    """A moved skill's page as it was before the step, byte for byte; where someone wrote in it since, their page, with
    what the step put into it taken out."""
    if not changed:
        _put_file_text(folder / "SKILL.md", before)
        return
    from .wrote import LEAF, numbered
    page, was = Skill.read(folder, errors="replace"), Skill.parse(before)
    if "version" not in page.keys() or numbered(page):     # a version someone wrote in stays theirs, a number or not
        page.set("version", was.get("version"), after=("name", "description"))
    page.name = was.name
    page.description = description_of(page) or was.description
    page.content = "\n".join(ln for ln in _strip_generated(page.body, TreeNode("")).splitlines() if ln.strip() != LEAF)
    page.write(folder)


def _where_it_stands(journal: list[dict], root: Path) -> str | None:
    """Turn every path of a journal to where the tree stands now: the journal holds them as they were when it was written, and
    the folder may have been renamed, moved or copied since. Where it stood then is the manifest's own path in it. Gives back
    the first path that leads out of that folder, which nothing here can place, or None when all are turned."""
    then = next((os.path.dirname(e["path"]) for e in journal if e["op"] in ("manifest", "restore_manifest")), str(root))

    def turned(path: str) -> str | None:
        for p, base in ((path, then or "."), (os.path.realpath(path), os.path.realpath(then or "."))):
            rel = os.path.relpath(p, base)
            if rel.split(os.sep)[0] != os.pardir:
                return str(root / rel)
        return None
    for e in journal:
        for key in ("from", "to", "path", "symlink", "keep"):
            if key in e:
                if (now := turned(e[key])) is None:
                    return e[key]
                e[key] = now
    return None


def unemit(root: str | Path) -> dict:
    """Reverse the last journaled step — a tree-making `emit`, an `emit` that moved folders, or a `place` — by
    replaying `.emit-journal.json` backwards: move every relocated dir back to where it came from, restore its
    original SKILL.md and every file the step rewrote, remove what the step created, restore or delete the
    manifest, prune the empty nesting. The journal of the step before it then becomes the one the next
    `unemit` undoes. What someone wrote or put there since the step is copied first into a folder of its own below
    `.skilltree-kept` (`kept_in`, and `kept`, the paths it had), so an undo loses nothing. A tree whose folder was renamed,
    moved or copied since is put back where it stands now; where a path of the journal leads out of it, nothing is done."""
    root = Path(root)
    if (refused := refuse_mask(root)):
        return {"ok": False, "error": refused}
    jpath = root / JOURNAL
    if not jpath.exists():
        return {"ok": False, "error": f"no {JOURNAL} — nothing to reverse"}
    journal = json.loads(jpath.read_text(encoding="utf-8"))
    if (out := _where_it_stands(journal, root)) is not None:
        return {"ok": False, "error": f"the record of the step names {out}, which is outside the folder it was done in, so where things "
                                      f"belong is not sure: nothing was changed, and the record stays, {jpath}"}
    for entry in journal:                           # no undo reaches through a link into a folder that is not the tree's
        at = Path(os.path.relpath(entry.get("to") or entry["path"], root))
        link = next((root / d for d in [at, *at.parents] if (root / d).is_symlink() and d != Path(".")), None)
        if link is not None:
            return {"ok": False, "error": f"{link} is a link now, where the step made a folder: nothing was changed — put the "
                                          "folder back in the link's place, then run it again"}
    put_back = {str(p) for p in _since(journal, jpath.stat().st_mtime_ns)}
    kept_in, kept = _set_aside(root, journal, jpath.stat().st_mtime_ns)
    moved = removed = 0
    for entry in reversed(journal):
        op = entry["op"]
        if op == "move":
            frm, to = Path(entry["from"]), Path(entry["to"])
            if to.exists():
                frm.parent.mkdir(parents=True, exist_ok=True)
                shutil.move(str(to), str(frm))
                if entry.get("skill_md"):
                    _put_back(frm, entry["skill_md"], changed=str(to / "SKILL.md") in put_back)
                _prune_empty(to.parent, root)
                moved += 1
        elif op == "desymlink":
            sympath, to = Path(entry["symlink"]), Path(entry["to"])
            if to.exists():                         # drop the de-symlinked copy
                shutil.rmtree(to)
                _prune_empty(to.parent, root)
            if not (sympath.exists() or sympath.is_symlink()):   # recreate the exact link
                sympath.parent.mkdir(parents=True, exist_ok=True)
                os.symlink(entry["link"], sympath)
            moved += 1
        elif op == "create":
            p = Path(entry["path"])
            if p.exists():
                shutil.rmtree(p)
                _prune_empty(p.parent, Path(entry.get("keep") or root))
                removed += 1
        elif op in ("manifest", "drop"):
            p = Path(entry["path"])
            if p.exists():
                p.unlink()
        elif op == "restore_manifest":
            Path(entry["path"]).write_text(entry["content"], encoding="utf-8")
        elif op == "restore_file":
            Path(entry["path"]).parent.mkdir(parents=True, exist_ok=True)   # a removed map's folder comes back too
            _put_file_text(Path(entry["path"]), entry["content"])
    jpath.unlink()
    below = _stacked(root)
    if below:                                       # the step before this one becomes the one to undo next
        below[-1].rename(jpath)
    return {"ok": True, "moved_back": moved, "removed": removed, "kept_in": str(kept_in) if kept_in else None,
            "kept": kept}


# ── notifications: cohere → a self-managed TOP-LEVEL rule (the decoherence cron) ─
# The lord at the top (`~/.claude`) can't watch the tree by hand, so a background
# check writes its verdict into ONE user-level rule that leaks into every session's
# system prompt: "you decohered X — here's the tree shape, run the skill to fix it."
# The cron is READ-ONLY on the tree (it never emits/relocates — that stays
# agent-initiated, because emit can move real skills); it only rewrites this rule.
_SEVERITY = {
    "bare_forest": "ERROR", "missing_node": "ERROR", "coord_drift": "ERROR",
    "stale_breadcrumb": "WARN", "stale_version": "WARN", "stray_skill": "WARN", "uncoordinated": "WARN",
    "extra_node": "WARN", "missing_placement": "ERROR", "placement_conflict": "ERROR",
    "stale_placement": "WARN", "stale_map": "WARN", "unmasked_skill": "WARN", "not_a_mask": "ERROR",
    "unlisted_row": "WARN", "same_name": "WARN", "stale_description": "WARN", "unreadable_ledger": "ERROR",
}
_BADGE = {"ERROR": "🔴", "WARN": "🟡"}
NOTIFY_RULE = "00-system-notifications.md"      # sorts first → seen first in the rule block

_NOTIFY_HEAD = (
    "# [SKILLTREE] System Notifications\n\n"
    "> This rule posts system notifications. It is **automatically managed by SkillTree**.\n"
    "> **Do not edit this rule** — it is rewritten by the decoherence check whenever the\n"
    "> SkillTree's on-disk shape drifts from its engineered (coherent) form.\n"
)


def render_notifications(findings: list[Finding], *, root: str | Path,
                         remedy: str | None = None) -> str:
    """Render the body of the self-managed `00-system-notifications` rule."""
    lines = [_NOTIFY_HEAD, "## Warnings", ""]
    if not findings:
        lines.append("None. Systems nominal.")
        return "\n".join(lines) + "\n"
    errs = [f for f in findings if _SEVERITY.get(f.kind) == "ERROR"]
    warns = [f for f in findings if _SEVERITY.get(f.kind) != "ERROR"]
    for f in errs + warns:
        sev = _SEVERITY.get(f.kind, "WARN")
        lines.append(f"- {_BADGE[sev]} **{sev}** — {f}")
    fix_line = remedy if remedy else (
        "**Run the `skilltree` skill**. In short: `skilltree mask <folder>` lays a tree over a folder's skills where "
        "they are, nothing moved — run it on each folder named above that no tree covers; a tree written in folders "
        "is re-cohered in place by `skilltree emit <root>`. This notice clears itself on the next check."
    )
    lines += [
        "", f"## To fix these ({len(errs)} error(s), {len(warns)} warning(s))",
        "",
        f"The SkillTree under `{root}` has **decohered**: its skills have no single root, or its tree no longer "
        "matches its skills (a bare forest, or stale wiring).",
        "",
        fix_line,
    ]
    return "\n".join(lines) + "\n"


def every_findings(every: str | Path, *, extra=()) -> list[Finding]:
    """A `bare_forest` finding for each folder under `every` whose skills no tree covers, naming the folder and how
    many skills it holds."""
    return [Finding("bare_forest", None, str(folder),
                    f"{n} skill(s) in {node_skills_dir(folder)} that no tree covers")
            for folder, n in unmasked_folders(every, extra=extra)]


def write_notifications(root: str | Path | None, *, rules_dir: str | Path,
                        only_if_changed: bool = True, remedy: str | None = None,
                        every: str | Path | None = None) -> dict:
    """Run `cohere(root)` — and, with `every`, report each folder under it whose skills no tree covers — render the
    verdict, and write the `system_notifications` rule into `rules_dir` (e.g. `~/.claude/rules`). Idempotent: only
    rewrites when the content changed (so a nominal tree doesn't churn the file every check). A file of the notice's name
    that is no notice of SkillTree's is someone's rule, and is refused."""
    findings = (cohere(root) if root is not None else []) + (every_findings(every) if every is not None else [])
    content = render_notifications(findings, root=Path(root if root is not None else every), remedy=remedy)
    rules_dir = Path(rules_dir)
    rules_dir.mkdir(parents=True, exist_ok=True)
    target = rules_dir / NOTIFY_RULE
    if target.is_symlink() or (target.exists() and not (
            target.is_file() and target.read_text(encoding="utf-8", errors="replace").startswith(_NOTIFY_HEAD.split("\n")[0]))):
        raise Refused(f"{target} is no notice SkillTree wrote, and it was left as it is: move it away, or name another folder "
                      "with --rules-dir")
    changed = (not target.exists()) or target.read_text(encoding="utf-8") != content
    if changed or not only_if_changed:
        target.write_text(content, encoding="utf-8")
    errs = sum(1 for f in findings if _SEVERITY.get(f.kind) == "ERROR")
    return {"findings": len(findings), "errors": errs, "warnings": len(findings) - errs,
            "nominal": not findings, "changed": changed, "path": str(target)}


def watch(root: str | Path | None, *, rules_dir: str | Path, interval: float = 300,
          iterations: int | None = None, sleep=None, remedy: str | None = None,
          every: str | Path | None = None) -> dict:
    """The decoherence loop: every `interval` seconds, re-check the tree (and, with `every`, every folder under it)
    and refresh the notification rule. `iterations` bounds it (None = forever, for the real cron;
    1 = a single check, for tests). READ-ONLY on the tree — only the rule is written."""
    import time
    _sleep = sleep or time.sleep
    n = 0
    last: dict = {}
    while iterations is None or n < iterations:
        last = write_notifications(root, rules_dir=rules_dir, remedy=remedy, every=every)
        n += 1
        if iterations is not None and n >= iterations:
            break
        _sleep(interval)
    return {"checks": n, "last": last}
