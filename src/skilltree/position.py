"""position.py — the positional map: wherever an agent stands in a tree, the map of where it is.

A branch's skill says what lies below it. The positional map says what lies around and above: the node's address, the
path down to it, every top-level branch, and the siblings at each level of that path. It is a generated skill kept in
the node's own skills folder, so Reading into a node loads its map with it — the same injection that loads the node.
`emit` writes every node's map and removes every map no node holds; the position hook, run after each Read, hands the
agent the map of the node just entered and rewrites it where it can.

A map skill folder carries a marker file, so nothing that reads a tree's nodes takes it for one. A layer built on
SkillTree adds a section of its own to every map by plugging a section into the entry-point group
`skilltree.map_sections`; SkillTree ships none and names none. The installed sections are read once per process and
held, as the detectors are; `refresh_sections` drops what is held.
"""
from __future__ import annotations

import hashlib
import json
import re
import os
import sys
from importlib.metadata import entry_points
from pathlib import Path

from .model import (MASK_FILE, TREE_FILE, ManifestError, SkillTree, TreeNode, base_identity, compose_summary,
                    crumb_path, node_skills_dir, skill_name, version_identity)
from .skill import Skill

MAP_SUFFIX = "where-you-are"
MAP_MARK = ".skilltree-map"            # inside a map skill folder: it is the map, never a node
GROUP = "skilltree.map_sections"
NAME_LIMIT = 64                        # the longest skill name a platform takes
FULL_BRANCHES = 30                     # past this many top-level branches, the map names them without descriptions

_registered: list = []
_held: list | None = None                 # the sections the entry points gave, read once per process
_held_errors: list[str] = []             # the failures of that read
_load_errors: list[str] = []             # the failures of the held read and of the last map's sections


def is_map_dir(d: Path) -> bool:
    """True when the skill folder `d` is a positional map SkillTree wrote."""
    return (Path(d) / MAP_MARK).is_file()


# every line SkillTree itself writes in a map's page, for a map whose mark holds no sum: an older SkillTree's
_MAP_LINE = re.compile(r"\s*$|You are at \*\*|Every (node|path) below |## (The path down to here|The top-level branches|"
                       r"Around you at each level|Below you)$|- (\S+ \([^)]*\)|under \S+: |\()")


def map_changed(folder: Path) -> bool:
    """True when someone wrote in a map's page: it is not the one SkillTree wrote last, by the sum its mark holds; where the
    mark of an older SkillTree holds none, a line of it before any section a package adds is none SkillTree writes."""
    md, held = Path(folder) / "SKILL.md", (Path(folder) / MAP_MARK).read_text(encoding="utf-8", errors="replace")
    if not md.is_file():
        return False
    if "\nsum: " in held:
        return held.rsplit("\nsum: ", 1)[1].strip() != _page_sum(md)
    lines = Skill.read(folder, errors="replace").content.splitlines()
    if not lines or not lines[0].startswith("You are at **"):
        return False                                     # no page of this kind: a mark put on something else
    return not all(_MAP_LINE.match(ln) for ln in lines) and not sections()


def _page_sum(md: Path) -> str:
    return hashlib.sha256(md.read_bytes()).hexdigest()


def keep_changed(folder: Path) -> Path | None:
    """Before a map's page is written again or taken away: the page someone wrote in stays beside it, under a name nothing
    writes over; that file, or None when nobody wrote in it."""
    if not is_map_dir(folder) or not map_changed(folder):
        return None
    to = next(p for n in range(1, 10**6) if not (p := Path(folder) / f"changed-by-hand-{n}.md").exists())
    os.replace(Path(folder) / "SKILL.md", to)
    return to


def map_identity(node: TreeNode) -> str:
    """The map skill's identity for a node: `<coord>-<name>-where-you-are`, or `<coord>-where-you-are` when that
    would pass the platform's limit on a skill name (the coordinate alone is unique in its tree)."""
    full = f"{base_identity(node)}-{MAP_SUFFIX}"
    if len(full) <= NAME_LIMIT:
        return full
    return f"{node.coord or node.name[:NAME_LIMIT - len(MAP_SUFFIX) - 1]}-{MAP_SUFFIX}"


# ── the plug-in point: sections a layer above adds to every map ──────────────
def register_section(section) -> None:
    """Add a map section in a running program (an installed package uses the entry-point group instead). A
    section is a callable `(tree_root, node, path) -> (heading, body) | None`, `path` the nodes from the root to
    `node`."""
    if section not in _registered:
        _registered.append(section)


def unregister_section(section) -> None:
    if section in _registered:
        _registered.remove(section)


def sections() -> list:
    """Every map section installed (by entry point, in name order, read the first time and held) and then every one
    registered here. Each call starts the record of the map's failures from the held read's."""
    global _held
    if _held is None:
        out: list = []
        errors: list[str] = []
        for ep in sorted(entry_points(group=GROUP), key=lambda e: e.name):
            try:
                out.append(ep.load())
            except Exception as exc:             # a broken plug-in never stops the map
                errors.append(f"{ep.name}: {exc}")
        _held, _held_errors[:] = out, errors
    _load_errors[:] = list(_held_errors)
    return list(_held) + list(_registered)


def refresh_sections() -> None:
    """Drop the sections held from the entry points, so the next map reads them again — after a package that adds one
    is installed or removed while the program runs."""
    global _held
    _held = None
    _held_errors.clear()
    _load_errors.clear()


def section_errors() -> list[str]:
    """The map sections that failed to load or to run at the last map written, each with its reason."""
    return list(_load_errors)


# ── the map ───────────────────────────────────────────────────────────────────
def _desc(node: TreeNode) -> str:
    return " ".join((node.description or compose_summary(node, full=False)).split())     # one line of a map


def _node_dir(root: Path, path: list[TreeNode]) -> Path:
    d = root
    for n in path[1:]:
        d = d / n.name
    return d


def _path_to(root_node: TreeNode, selector: str | None) -> list[TreeNode] | None:
    """The nodes from the root down to the node a name, coordinate or identity selects (the root when None)."""
    def walk(n: TreeNode, trail: list[TreeNode]):
        trail = trail + [n]
        if selector is None or n.name == selector or n.coord == selector or skill_name(n) == selector:
            return trail
        for c in n.children:
            hit = walk(c, trail)
            if hit:
                return hit
        return None
    return walk(root_node, [])


def _ident(n: TreeNode, here: TreeNode | None, version: int | None) -> str:
    """A node's identity in the map: the version the agent entered, for the node it stands at; else the newest."""
    return version_identity(n, version) if n is here and version is not None else skill_name(n)


def _desc_at(n: TreeNode, here: TreeNode | None, version: int | None) -> str:
    """A node's description in the map: for the node the agent stands at, entered at one version of a mask's skill,
    that version's own description where its skill reads; else the node's."""
    src = n.version_srcs.get(version) if n is here and version is not None else None
    try:
        own = Skill.read(src).description if src else ""
    except (OSError, ValueError):
        own = ""
    return " ".join((own or "").split()) or _desc(n)


def how_to_enter(tool: str | None, tree_root: str | Path) -> str:
    """How an agent enters a node of a mask: by the tool of its program that answers for one, or, with none, by the
    command line."""
    return (f"calling the {tool} tool with its identity" if tool else
            f"running `skilltree enter <identity> --shell --tree {tree_root}`")


def _line(n: TreeNode, here: TreeNode | None, root: Path, trail: list[TreeNode], at: Path, localize: bool,
          brief: bool = False, mask: bool = False, version: int | None = None, tool: str | None = "Skill") -> str:
    mark = " ← you are here" if n is here else ""
    what = "" if brief else f": {_desc_at(n, here, version)}"
    ident = _ident(n, here, version)
    if mask:                               # a mask's node is entered by its identity, or by a Read where its skill lives
        src = n.version_srcs.get(version) if n is here and version is not None else None
        src = src or n.skill_src
        ways = ([f"{tool} `{ident}`"] if tool else []) + ([f"Read `{(Path(src) / 'SKILL.md').resolve()}`"] if src else [])
        return f"- {ident} ({n.kind}){what}{' — ' if ways else ''}{' · '.join(ways)}{mark}"
    md = node_skills_dir(_node_dir(root, trail)) / ident / "SKILL.md"
    return f"- {ident} ({n.kind}){what} — Read `{crumb_path(md, at, localize=localize)}`{mark}"


def render(tree_root: str | Path, tree: SkillTree, path: list[TreeNode], *, localize: bool = False,
           version: int | None = None, tool: str | None = "Skill") -> str:
    """The map body for the node at the end of `path`: where it is, the path down, the top-level branches, the
    siblings at each level of the path, what lies below, then each installed section. Paths are relative to the
    node's folder, or absolute with `localize` — the form of a tree read through a link. In a mask each node is
    named by its identity, the Skill call that enters it, and the absolute path of its skill where it lives; each
    section is handed the mask's folder as the tree's root. `version` names one version of the node's skill as where
    the agent is, in place of its newest, in every line that names the node — its own, the path's and its level's — with
    that version's own description; `tool` the tool that enters a mask's node, None for the command line."""
    root = Path(tree_root)
    node = path[-1]
    at = _node_dir(root, path)
    mask = tree.is_mask
    localize = localize or mask
    where = (f"Every node below is entered by {how_to_enter(tool, root)}, or by a Read of its skill "
             "where it lives; every path is absolute." if mask else
             "Every path below is absolute." if localize else
             "Every path below is relative to this node's folder, the folder that holds this file's `.claude/`.")
    here = _ident(node, node, version)
    out = [f"You are at **{here}** ({node.kind}), address `{node.coord or '-'}`: {_desc_at(node, node, version)}",
           "", where, "", "## The path down to here"]
    out += [_line(n, node, root, path[:i + 1], at, localize, mask=mask, version=version, tool=tool)
            for i, n in enumerate(path)]
    out += ["", "## The top-level branches"]
    top = path[1] if len(path) > 1 else None
    brief = len(path[0].children) > FULL_BRANCHES
    for c in path[0].children:
        line = _line(c, node, root, [path[0], c], at, localize, brief=brief and c is not top, mask=mask,
                     version=version, tool=tool)
        out.append(line + (" ← your branch" if c is top and c is not node else ""))
    if not path[0].children:
        out.append("- (the tree has no branches)")
    out += ["", "## Around you at each level"]
    for depth in range(1, len(path)):
        parent, mine = path[depth - 1], path[depth]
        others = [c for c in parent.children if c is not mine]
        names = ", ".join(skill_name(c) for c in others) or "(none)"
        out.append(f"- under {skill_name(parent)}: {_ident(mine, node, version)}, beside it {names}")
    if len(path) == 1:
        out.append("- (you are at the root)")
    out += ["", "## Below you"]
    out += ([_line(c, None, root, path + [c], at, localize, mask=mask, tool=tool) for c in node.children]
            or ["- (a leaf — nothing below)"])
    for section in sections():
        try:
            got = section(root, node, list(path))
        except Exception as exc:
            _load_errors.append(f"{getattr(section, '__name__', section)}: {exc}")
            continue
        if got:
            heading, body = got
            out += ["", f"## {heading}", body.rstrip()]
    return "\n".join(out) + "\n"


def map_text(tree_root: str | Path, tree: SkillTree, path: list[TreeNode], *, localize: bool = False) -> str:
    """A node's whole map skill: its frontmatter (the map's identity, a coordinate-prefixed description) and body."""
    here = path[-1]
    desc = (f"[{here.coord}] " if here.coord else "") + \
        f"Where you are in the tree: {skill_name(here)}, the path down to it and the branches around it."
    return Skill.new(map_identity(here), desc, render(tree_root, tree, path, localize=localize)).text()


def _load(tree_root: Path) -> SkillTree:
    """The tree at `tree_root`: its `skilltree.json`, else its mask."""
    manifest = tree_root / TREE_FILE
    if not manifest.is_file():
        if (tree_root / MASK_FILE).is_file():
            from .mask import load_mask
            return load_mask(tree_root)
        raise ValueError(f"no skilltree.json manifest at {tree_root}")
    return SkillTree.load_written(manifest)


def write_map(tree_root: str | Path, node: str | None = None, *, tree: SkillTree | None = None,
              localize: bool = False) -> Path:
    """Write the map of one node (the root when None) into its own skills folder; returns the map's SKILL.md. A mask's
    map is rendered when a node is entered and never written, so a mask is refused."""
    root = Path(tree_root)
    tree = tree or _load(root)
    if tree.is_mask:
        raise ValueError(f"{root} holds a mask: its map is rendered when a node is entered, never written")
    path = _path_to(tree.root, node)
    if path is None:
        raise ValueError(f"no node {node!r} in the tree at {root}")
    folder = node_skills_dir(_node_dir(root, path)) / map_identity(path[-1])
    folder.mkdir(parents=True, exist_ok=True)
    keep_changed(folder)
    md = Skill.parse(map_text(root, tree, path, localize=localize)).write(folder)
    (folder / MAP_MARK).write_text("SkillTree's positional map for this node; rewritten by emit and the position hook, and a "
                                   f"page someone wrote in kept beside it.\nsum: {_page_sum(md)}\n", encoding="utf-8")
    return md


def write_maps(tree_root: str | Path, *, tree: SkillTree | None = None, localize: bool = False) -> list[Path]:
    """Write the map of every node of the tree; returns the map folders that did not exist before."""
    root = Path(tree_root)
    tree = tree or _load(root)
    made: list[Path] = []

    def walk(n: TreeNode, trail: list[TreeNode]) -> None:
        trail = trail + [n]
        folder = node_skills_dir(_node_dir(root, trail)) / map_identity(n)
        existed = folder.exists()
        write_map(root, n.coord or n.name, tree=tree, localize=localize)
        if not existed:
            made.append(folder)
        for c in n.children:
            walk(c, trail)
    walk(tree.root, [])
    return made


def expected_maps(tree_root: str | Path, tree: SkillTree) -> set[Path]:
    """The map folder every node of the tree should have, and no other."""
    root = Path(tree_root)
    out: set[Path] = set()

    def walk(n: TreeNode, trail: list[TreeNode]) -> None:
        trail = trail + [n]
        out.add((node_skills_dir(_node_dir(root, trail)) / map_identity(n)).resolve())
        for c in n.children:
            walk(c, trail)
    walk(tree.root, [])
    return out


def stale_maps(tree_root: str | Path, tree: SkillTree | None = None) -> list[Path]:
    """Every map folder under the tree that is not the map of one of its nodes — left by a node removed, moved or
    readdressed, or copied in from elsewhere. A nested tree with a manifest of its own keeps its own maps and is not
    entered. With no tree, every map under the folder is stale."""
    root = Path(tree_root)
    want = expected_maps(root, tree) if tree is not None else set()
    found: list[Path] = []
    for here, dirs, files in os.walk(root):
        hp = Path(here)
        if hp != root and (hp / "skilltree.json").is_file():
            dirs[:] = []
            continue
        dirs[:] = [d for d in dirs if d not in (".git", "node_modules", "__pycache__")]
        if MAP_MARK in files and hp.resolve() not in want:
            found.append(hp)
    return sorted(found)


def installed(tree_root: str | Path) -> bool:
    """True when the tree has a place recorded in its ledger: it is installed, and its paths are written absolute. A
    ledger that cannot be read was written for a place, so its tree is installed too."""
    from .forest import placements
    try:
        return bool(placements(tree_root))
    except ManifestError:
        return True


def tree_of(path: str | Path, cwd: str | Path | None = None) -> tuple[Path, str] | None:
    """For a node's `SKILL.md`, the tree root above it and the node's identity — or, for a skill a mask points at
    where it lives, the mask's folder and that node's identity, the masks found by walking up from the file and from
    the session's folder `cwd`; None for any other file."""
    p = Path(path).resolve()
    if p.name != "SKILL.md" or is_map_dir(p.parent):
        return None
    if p.parent.parent.name == "skills":
        for d in [p.parent, *p.parents]:
            if (d / TREE_FILE).is_file():
                return d, p.parent.name
    from .mask import load_mask, masks_over, pointers
    for mp in masks_over(p.parent, also=[cwd] if cwd else ()):
        try:
            tree = load_mask(mp)
        except (ValueError, KeyError, TypeError):
            continue
        for node, sdir, version in pointers(tree):
            if sdir.resolve() == p.parent:
                ident = skill_name(node) if version in (None, max(node.versions or [0])) else \
                    f"{node.coord}-{node.name}-v{version}"
                return mp.parent, ident
    return None


def hook(stdin=None, stdout=None) -> int:
    """The position hook: read a PostToolUse event; when the agent Read a node's `SKILL.md`, hand it that node's map as
    added context, naming the node's folder so every relative path resolves, and rewrite the map on disk where the
    tree can be written. Anything else, or any fault, passes silently: a hook never blocks."""
    stdin, stdout = stdin or sys.stdin, stdout or sys.stdout
    try:
        event = json.load(stdin)
        if event.get("tool_name") != "Read":
            return 0
        found = tree_of((event.get("tool_input") or {}).get("file_path", ""), event.get("cwd"))
        if not found:
            return 0
        root, ident = found
        tree = _load(root)
        if tree.is_mask:                         # a mask's map is rendered, never written
            from .mask import node_path
            hit = node_path(tree, ident)
            if hit is None:
                return 0
            body = render(root, tree, hit[0], localize=True, version=hit[1])
            json.dump({"hookSpecificOutput": {"hookEventName": "PostToolUse",
                                              "additionalContext": f"[SkillTree positional map — the mask at "
                                                                   f"{root.resolve()}]\n{body}"}}, stdout)
            return 0
        path = _path_to(tree.root, ident)
        if path is None:
            return 0
        form = installed(root)
        body = render(root, tree, path, localize=form)
        try:
            write_map(root, ident, tree=tree, localize=form)
        except OSError:
            pass                                 # a tree that cannot be written still shows the agent its map
        folder = _node_dir(root, path).resolve()
        json.dump({"hookSpecificOutput": {"hookEventName": "PostToolUse",
                                          "additionalContext": f"[SkillTree positional map — this node's folder is "
                                                               f"{folder}]\n{body}"}}, stdout)
    except Exception:
        return 0
    return 0
