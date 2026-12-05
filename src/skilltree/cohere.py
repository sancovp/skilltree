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

import json
import os
import re
import shutil
from dataclasses import dataclass, field
from pathlib import Path

from .skill import Skill                                     # every SKILL.md is read and written through the type
from .detect import detect_found, heading_of
from .position import MAP_MARK, installed, is_map_dir, map_identity, stale_maps, write_map
from .model import (MASK_FILE, TREE_FILE, ManifestError, PLAIN_HEADING, PORTABLE_NOTE, SkillTree, TreeNode,
                    assign_coords, compose_summary, base_identity, crumb_path, find_node, is_row_name, kind_headings,
                    logical_name, newest, node_skills_dir, parse_full, parse_identity, parse_version, pathless_rows,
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
# row the node holds. Everything from the first of those headings to EOF is regenerated.
def _strip_generated(body: str, node: TreeNode) -> str:
    """A SKILL.md body with its generated tail removed: from the leftmost generated heading to EOF."""
    heads = ["Index summary", PLAIN_HEADING] + [h for k in node.rows for h in kind_headings(node, k)]
    alts = "|".join(re.escape(h) for h in dict.fromkeys(heads))
    return re.sub(rf"\n+## (?:{alts})(?=[ \t]*(?:\n|\Z)).*\Z", "", body, flags=re.S)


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


def _is_tree_child(d: Path, *, detect: bool = False) -> bool:
    """True when plain subdir `d` is a child node of THIS tree (carries skills under `.claude/skills`, has no
    standalone `skilltree.json`, and is not an uncoordinated folder claimed by an installed detector)."""
    if not (d / ".claude" / "skills").is_dir() or (d / "skilltree.json").is_file():
        return False
    sdirs = _skill_dirs_in(d)
    if not sdirs and not _child_dirs(d, detect=detect):
        return False
    if detect and sdirs and not any(parse_identity(s.name)[0] for s in sdirs) and detect_found(d):
        return False
    return True


def _child_dirs(node_dir: Path, *, detect: bool = False) -> list[Path]:
    """Plain sub-dirs that are themselves tree nodes of this tree."""
    return sorted(d for d in node_dir.iterdir()
                  if d.is_dir() and d.name not in _SKIP and not d.name.startswith(".")
                  and _is_tree_child(d, detect=detect))


# ── discover: live filesystem → SkillTree (reality) ──────────────────────────
def _attach_rows(node: TreeNode, node_dir: Path, *, skip_names: set[str] | frozenset[str] = frozenset()) -> None:
    """Ask every detector about each folder beside this node's `.claude` that is not a child node of this tree, handing
    it the folder absolute, and put what each returns on the node. A row's path is absolute here (a relative one is read
    from that folder); a tree-making `emit` stores it relative to the node's skill folder."""
    for sub in sorted(d for d in node_dir.iterdir()
                      if d.is_dir() and d.name not in _SKIP and not d.name.startswith(".")
                      and d.name not in skip_names):
        sub = sub.resolve()
        for kind, (row, first) in detect_found(sub).items():
            p = Path(row_path(row) or sub)
            row["skill_path"] = str((p if p.is_absolute() else sub / p).resolve())
            row.setdefault("what_for", "")
            node.rows.setdefault(kind, []).append(row)
            set_kind_meta(node, kind, heading_of(first), first.columns)


def _discover_node(node_dir: Path, detect: bool = False) -> tuple[list[TreeNode], list[str]]:
    """Reconstruct the node(s) rooted at `node_dir`. Returns (nodes, strays):
    `strays` = names of extra skills sharing a node's .claude/skills (a decoherence
    smell — a proper node owns exactly one skill in its own root). With `detect`, each node that
    owns its folder also takes the rows the installed detectors find beside it."""
    sdirs = _skill_dirs_in(node_dir)
    strays: list[str] = []

    # children come from the plain sub-dirs that are nodes
    children: list[TreeNode] = []
    child_dirs = _child_dirs(node_dir, detect=detect)
    for cd in child_dirs:
        kids, kstray = _discover_node(cd, detect)
        children.extend(kids)
        strays.extend(kstray)

    if not sdirs:
        return children, strays           # a plain container dir (e.g. the discover root)

    # the versions of one skill (`<identity>-v<N>` folders) are one skill: group the folders by identity
    groups: dict[str, list[Path]] = {}
    for d in sdirs:
        groups.setdefault(parse_version(d.name)[0], []).append(d)

    def _head(group: list[Path]) -> Path:
        """The newest version in a group of folders of one skill."""
        return max(group, key=lambda d: (parse_version(d.name)[1] or 0, d.name))

    # an UNCOORDINATED skill ranks LAST (it can't be the root of a coordinated subtree).
    def _key(group: list[Path]):
        c, _ = parse_identity(parse_version(_head(group).name)[0])
        return (c.count(".") if c else 999, c or "~", _head(group).name)

    def _leaf(group: list[Path]) -> TreeNode:
        sd = _head(group)
        coord, name, _ = parse_full(sd.name)
        desc = re.sub(r"^\[[\d.]+\]\s*", "", Skill.read(sd).description or "")
        versions = sorted(v for d in group if (v := parse_version(d.name)[1]) is not None)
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


def discover(root: str | Path, *, forest_name: str | None = None) -> SkillTree:
    """Read the live filesystem from `root` down and reconstruct the tree as it
    ACTUALLY is. A bare forest (many roots, no single parent) is wrapped in a
    SYNTHESIZED root so the result is always a tree (the thing it should become)."""
    root = Path(root)
    nodes, _ = _discover_node(root, detect=True)
    if len(nodes) == 1:
        return SkillTree(nodes[0])
    top = TreeNode(
        name=forest_name or root.name, kind="sc",
        description=f"(synthesized root over a bare forest of {len(nodes)})",
        children=nodes)
    _attach_rows(top, root, skip_names={cd.name for cd in _child_dirs(root, detect=True)})
    return SkillTree(top)


# ── cohere: reality vs the engineered shape → drift findings ─────────────────
@dataclass
class Finding:
    kind: str           # bare_forest | uncoordinated | coord_drift | stale_breadcrumb | stale_version | stray_skill | missing_node | extra_node | missing_placement | unmasked_skill | not_a_mask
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


def _cohere_mask(root: Path) -> list[Finding]:
    """A mask's drift: a pointer whose skill moved, was renamed or is gone (`missing_node`), a skill in the masked
    folder no node points at (`unmasked_skill`), and a mask that is not in the mask form's shape (`not_a_mask`)."""
    from .mask import load_mask, pointers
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
                f"{which} is not where the mask points ({sdir}): moved, renamed or gone"))
    for _, skills in _skill_folders_under(root):
        for s in skills:
            if s.resolve() not in pointed:
                findings.append(Finding("unmasked_skill", None, s.name,
                    f"a skill in the masked folder no node points at ({s}) — "
                    f"`skilltree place {s} --into <node> --tree {root}` puts it under a node"))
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
            findings.append(Finding("bare_forest", None, live.root.name,
                f"no tree; {len(kids)} top skills with no root — run `skilltree mask {root}` to lay a tree over them "
                "where they are"))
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
            alt_named = [a.name for a in alt if logical_name(a.name) == node.name]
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
                # compare by PLAIN name (strip the coord prefix and the version); coord drift is its own finding
                crumbs = [parse_full(Path(p).name) for p in _CRUMB_RE.findall(body)]
                have = {name for _, name, _ in crumbs}
                want = {c.name for c in node.children}
                by_name = {c.name: c for c in node.children}
                for _, name, version in crumbs:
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
    for gone in missing_placements(root):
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
                f"its place in {gone['target']} holds another tree's link — left as it is; `unproject` one of the "
                "two trees from that place"))
    return findings


# ── emit: rewrite coords + breadcrumbs + index IN PLACE (non-destructive) ─────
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


def relink(root: str | Path, *, localize: bool = False) -> dict:
    """Rewrite ONLY the breadcrumb paths of a materialized tree, in place: PORTABLE (relative
    to each node's folder — the shipped form) or LOCALIZED (absolute for this machine — the
    install-time step). Coords, names, bodies and row tables are untouched."""
    root = Path(root)
    if (refused := refuse_mask(root)):
        return {"ok": False, "error": refused}
    manifest = root / "skilltree.json"
    if not manifest.is_file():
        return {"ok": False, "error": f"no skilltree.json manifest at {root}"}
    tree = SkillTree.load(manifest)
    n = 0

    def walk(node: TreeNode, node_dir: Path) -> None:
        nonlocal n
        smd = _skills_dir(node_dir) / skill_name(node) / "SKILL.md"
        if node.children and smd.is_file():
            skill = Skill.read(smd.parent)
            text = skill.body
            for c in node.children:
                child_md = _skills_dir(node_dir / c.name) / skill_name(c) / "SKILL.md"
                pat = re.compile(r"^(- " + re.escape(skill_name(c)) + r" \(" + re.escape(c.kind)
                                 + r"\): Read `)[^`]+(`)", re.M)
                path = crumb_path(child_md, node_dir, localize=localize)
                text = pat.sub(lambda m: m.group(1) + path + m.group(2), text)
            text = text.replace("you must use the Read tool:", "you must use the Read tool.")
            text = text.replace(" " + PORTABLE_NOTE, "")
            if not localize:
                text = text.replace("you must use the Read tool.",
                                    "you must use the Read tool. " + PORTABLE_NOTE, 1)
            skill.body = text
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
    return {"ok": True, "nodes": n, "localized": localize}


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

    Breadcrumbs are written PORTABLE (relative to each node's folder) unless `localize=True`,
    which writes them absolute for the place the tree is installed — the install-time step."""
    root = Path(root)
    if (refused := refuse_mask(root)):
        return {"ok": False, "error": refused}
    manifest = root / "skilltree.json"
    localize = localize or installed(root)     # a tree with places recorded is installed, and stays localized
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
        synthesized = True
        made_root = not tree.root.skill_src     # a folder of one skill is a tree of one, rooted at that skill

    assign_coords(tree.root)
    pathless = pathless_rows(tree)
    if pathless:                  # refused before anything is written: a row with no path cannot be drawn
        return {"ok": False, "error": f"{manifest}: {'; '.join(pathless)} — holds no `skill_path`; give each row the "
                                      "path it points at, or remove it from the manifest"}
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
                        if parse_full(d.name)[1:] == (node.name, v) and d.resolve() != want.resolve()]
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
    _refresh_maps(root, tree, journal if (synthesized or journal) else None, localize)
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
            "restored": len(restored), "localized": localize,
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


def _refresh_maps(root: Path, tree: SkillTree, journal: list[dict] | None, localize: bool = False) -> None:
    """Write every node's positional map, in the tree's form, and remove every map no node of the tree holds. When the
    step is journaled, a map made new is a `create`, a map rewritten keeps its former text as a `restore_file`, and a
    map removed keeps its files as `restore_file`s, so `unemit` returns every map as it was."""
    for stale in stale_maps(root, tree):
        if journal is not None:
            for f in (stale / MAP_MARK, stale / "SKILL.md"):
                if f.is_file():
                    journal.append({"op": "restore_file", "path": str(f), "content": _file_text(f)})
        shutil.rmtree(stale)
    def walk(node: TreeNode, node_dir: Path) -> None:
        folder = _skills_dir(node_dir) / map_identity(node)
        md = folder / "SKILL.md"
        if journal is not None:
            if md.is_file():
                journal.append({"op": "restore_file", "path": str(md), "content": _file_text(md)})
            elif not folder.exists():
                journal.append({"op": "create", "path": str(folder)})
        write_map(root, node.coord or node.name, tree=tree, localize=localize)
        for c in node.children:
            walk(c, node_dir / c.name)
    walk(tree.root, root)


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


def _write_journal(root: Path, entries: list[dict]) -> None:
    """Write a new journal, keeping the one it replaces beneath it, so each `unemit` undoes one step and the step
    before it stays undoable."""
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
    to the newest. The source folder is copied, never moved. Every change is journaled, so `unemit` undoes the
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
    tree = SkillTree.load(manifest)
    assign_coords(tree.root)
    hit = find_node(tree.root, into)
    if hit is None:
        return {"ok": False, "error": f"no node {into!r} in the tree at {root}"}
    parent, path = hit
    front = Skill.read(src)
    nm = name or logical_name(front.name or src.name)
    if not is_row_name(nm):
        return {"ok": False, "error": f"{nm!r} is not a folder name a node can have"}
    desc = description or re.sub(r"^\[[\d.]+\]\s*", "", front.description or "") or None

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
        assign_coords(tree.root)
        if not child_dir.exists():
            journal.append({"op": "create", "path": str(child_dir)})
        version = None
    else:
        if not child.versions:            # the skill placed so far becomes version 1
            child.versions = [1]
            first = _skills_dir(child_dir) / version_identity(child, 1)
            _relocate(_skills_dir(child_dir) / base_identity(child), first, journal)
            _rewrite_version_md(first / "SKILL.md", child, 1)
        version = max(child.versions) + 1
        child.versions.append(version)
        if desc:
            child.description = desc
    target = _skills_dir(child_dir) / skill_name(child)
    if target.exists():
        return {"ok": False, "error": f"{target} already exists"}
    if version is not None:
        journal.append({"op": "create", "path": str(target)})
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(src, target, symlinks=False)
    child.skill_src = str(target)
    _rewrite_node_md(target / "SKILL.md", child, child_dir, localize)
    _rewrite_node_md(parent_md, parent, parent_dir, localize)
    tree.save(manifest)
    _refresh_maps(root, tree, journal)            # a new node changes the branches and siblings every map shows
    journal.append({"op": "restore_manifest", "path": str(manifest), "content": prior_manifest})
    _write_journal(root, journal)
    return {"ok": True, "node": skill_name(child), "parent": skill_name(parent), "version": version,
            "path": str(target), "journal": str(root / JOURNAL)}


def _prune_empty(d: Path, stop: Path) -> None:
    """Remove `d` and its now-empty parents, up to (not including) `stop`."""
    d = Path(d)
    stop = Path(stop).resolve()
    while d.resolve() != stop and d.is_dir() and not any(d.iterdir()):
        d.rmdir()
        d = d.parent


def unemit(root: str | Path) -> dict:
    """Reverse the last journaled step — a tree-making `emit`, an `emit` that moved folders, or a `place` — by
    replaying `.emit-journal.json` backwards: move every relocated dir back to where it came from, restore its
    original SKILL.md and every file the step rewrote, remove what the step created, restore or delete the
    manifest, prune the empty nesting. The journal of the step before it then becomes the one the next
    `unemit` undoes. A clean, lossless undo — nothing was destroyed, only moved-with-a-receipt."""
    root = Path(root)
    if (refused := refuse_mask(root)):
        return {"ok": False, "error": refused}
    jpath = root / JOURNAL
    if not jpath.exists():
        return {"ok": False, "error": f"no {JOURNAL} — nothing to reverse"}
    journal = json.loads(jpath.read_text(encoding="utf-8"))
    moved = removed = 0
    for entry in reversed(journal):
        op = entry["op"]
        if op == "move":
            frm, to = Path(entry["from"]), Path(entry["to"])
            if to.exists():
                frm.parent.mkdir(parents=True, exist_ok=True)
                shutil.move(str(to), str(frm))
                if entry.get("skill_md"):
                    _put_file_text(frm / "SKILL.md", entry["skill_md"])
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
                _prune_empty(p.parent, root)
                removed += 1
        elif op == "manifest":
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
    return {"ok": True, "moved_back": moved, "removed": removed}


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
    rewrites when the content changed (so a nominal tree doesn't churn the file every check)."""
    findings = (cohere(root) if root is not None else []) + (every_findings(every) if every is not None else [])
    content = render_notifications(findings, root=Path(root if root is not None else every), remedy=remedy)
    rules_dir = Path(rules_dir)
    rules_dir.mkdir(parents=True, exist_ok=True)
    target = rules_dir / NOTIFY_RULE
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
