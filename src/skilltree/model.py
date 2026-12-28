"""SkillTree model — a tree of skill dirs wired by Read-breadcrumbs.

Every node is a skill dir (`<name>/SKILL.md`) of any kind (ac/cor/sc/skill), kept
in its OWN folder's `.claude/skills/`; a child's folder sits beside its parent's
`.claude`. Auto-load reaches only the top layer — a nested `.claude` never loads —
so an edge is a breadcrumb in the parent's SKILL.md naming the child's SKILL.md,
and descending is a Read of it, which loads the child's layer.

Because the platform won't traverse this, the tree's integrity is not guaranteed
by the filesystem — it must be validated programmatically (see validate.py).
"""
from __future__ import annotations

import copy
from dataclasses import dataclass, field
import json
import os
from pathlib import Path
import re
from typing import NamedTuple

from .skill import Skill

KINDS = ("ac", "cor", "sc", "skill")
TREE_FILE = "skilltree.json"             # a tree written in folders, rooted at the folder that holds it
MASK_FILE = "skilltree-mask.json"        # a mask: a tree laid over a folder's skills where they are
MASK_FORM = "mask"                       # the manifest's `form` in a mask's file; a tree in folders carries none
PLAIN = "frameworks"                     # the kind of a row no detector speaks for; also its manifest field
PLAIN_HEADING = "Frameworks"             # its table's heading, a stable format since 0.3.0
_COORD_RE = re.compile(r"^(\d+(?:\.\d+)*)-(.+)$")
_VERSION_RE = re.compile(r"^(.+)-v(\d+)$")


class ManifestError(ValueError):
    """A file read as a tree's manifest that is not one: it names the file and what is wrong with it, so a command
    refuses in a line instead of a traceback."""

    def __init__(self, path: str | Path, reason: str):
        self.path, self.reason = str(path), reason
        super().__init__(f"{path}: {reason}")


class Refused(ValueError):
    """What a step would write over or take away is someone's: the step is not taken, nothing has changed, and the message
    names what stands there and what to do, so a command refuses in a line instead of a traceback."""


@dataclass
class TreeNode:
    name: str                       # slug; also the tree-path dir name
    kind: str = "skill"             # ac | cor | sc | skill
    skill_src: str | None = None    # existing `<name>/SKILL.md` dir to carry as content (else a stub)
    description: str | None = None   # SKILL.md description (so it auto-loads / is searchable)
    coord: str | None = None         # hierarchical address (e.g. "0.1.2"); set by assign_coords
    children: list["TreeNode"] = field(default_factory=list)
    # pointer rows this node holds, by kind: each row {"name", "what_for", "skill_path", …} points at a
    # folder or a file. The plain kind (PLAIN) has no detector; any other kind is a detector's (detect.py).
    rows: dict[str, list[dict]] = field(default_factory=dict)
    # how each kind's table is drawn — {"heading", "columns"} — kept with the rows so a table is
    # rendered and regenerated the same way when its detector is not installed.
    row_meta: dict[str, dict] = field(default_factory=dict)
    # every version of this node's skill kept on disk, each in its own `<identity>-v<N>` folder; empty for a
    # skill placed once. The newest is the highest number, and it is the one a breadcrumb leads to.
    versions: list[int] = field(default_factory=list)
    # in a mask, where each version's skill folder lives, by number; `skill_src` is the newest's. Empty elsewhere.
    version_srcs: dict[int, str] = field(default_factory=dict)
    # the keys a manifest gives this node that are not SkillTree's: a program's own, kept and written back as given
    extra: dict = field(default_factory=dict)

    @property
    def frameworks(self) -> list[dict]:
        """The rows of the plain kind (the manifest's `frameworks` field)."""
        return self.rows.setdefault(PLAIN, [])

    @frameworks.setter
    def frameworks(self, value: list[dict]) -> None:
        self.rows[PLAIN] = value

    def walk(self):
        yield self
        for child in self.children:
            yield from child.walk()

    def edges(self):
        for child in self.children:
            yield (self.name, child.name)
            yield from child.edges()


def newest(node: "TreeNode") -> int | None:
    """The newest version of a node's skill, or None for a skill placed once."""
    return max(node.versions) if node.versions else None


def base_identity(node: "TreeNode") -> str:
    """The node's identity without a version: `<coord>-<name>`, or the plain name when uncoordinated."""
    return f"{node.coord}-{node.name}" if node.coord else node.name


def version_identity(node: "TreeNode", version: int) -> str:
    """The identity of one version of a node's skill: `<coord>-<name>-v<N>`."""
    return f"{base_identity(node)}-v{version}"


def skill_name(node: "TreeNode") -> str:
    """The skill's identity (frontmatter name + skill-dir name).

    With a coord, it is `<coord>-<name>` — so the flat skills list is coord-sorted,
    reveals the tree, and each node is addressable by its coordinate. The tree-PATH
    dir stays the plain `name`; only the skill identity carries the coord. A node with
    versions is addressed by its newest: `<coord>-<name>-v<N>`, so every breadcrumb, link and
    check that names the node reaches the newest version.
    """
    v = newest(node)
    return version_identity(node, v) if v is not None else base_identity(node)


def parse_identity(ident: str) -> tuple[str | None, str]:
    """Read `<coord>-<name>` back into `(coord, name)`, or `(None, ident)` when uncoordinated."""
    m = _COORD_RE.match(ident)
    return (m.group(1), m.group(2)) if m else (None, ident)


def parse_version(ident: str) -> tuple[str, int | None]:
    """Read `<identity>-v<N>` back into `(identity, N)`, or `(ident, None)` when it carries no version."""
    m = _VERSION_RE.match(ident)
    return (m.group(1), int(m.group(2))) if m else (ident, None)


def parse_full(ident: str) -> tuple[str | None, str, int | None]:
    """Read a skill folder's or frontmatter's identity into `(coord, name, version)`."""
    base, version = parse_version(ident)
    coord, name = parse_identity(base)
    return coord, name, version


def logical_name(ident: str) -> str:
    """A skill's name with its coordinate and its version removed — the name every version shares."""
    return parse_full(ident)[1]


def folder_identity(skill_dir: Path) -> tuple[str | None, str, int | None]:
    """A skill folder's `(coord, name, version)`. A folder named `<identity>-v<N>` is that version of a skill when the
    skill says `version: N`, as SkillTree writes it, or when another version of the same identity stands beside it — and
    never when a folder of the identity with no version stands there, since they are then two skills. Any other name
    ending in `-v<N>` is the skill's whole name."""
    d = Path(skill_dir)
    base, version = parse_version(d.name)
    if version is not None and not (d.parent / base / "SKILL.md").is_file():
        try:
            if Skill.read(d, errors="replace").version == version or any(
                    o != d and parse_version(o.name)[0] == base and (o / "SKILL.md").is_file()
                    for o in d.parent.glob("*-v*")):
                return (*parse_identity(base), version)
        except OSError:
            pass
    return (*parse_identity(d.name), None)


def own_name(skill: Skill, skill_dir: Path) -> str:
    """The name a skill is placed under: its frontmatter `name`, else its folder's, its coordinate left out, and its
    `-v<N>` too when the skill says it is that version; a `-v<N>` its author wrote stays."""
    name = parse_identity(skill.name or Path(skill_dir).name)[1]
    base, version = parse_version(name)
    return base if version is not None and skill.version == version else name


def node_skills_dir(node_dir: Path) -> Path:
    """Where a node keeps its skills: `<.claude>/skills` when `node_dir` is a `.claude` dir, else `<dir>/.claude/skills`."""
    node_dir = Path(node_dir)
    return node_dir / "skills" if node_dir.name == ".claude" else node_dir / ".claude" / "skills"


def compose_summary(node: "TreeNode", *, full: bool = False) -> str:
    """A DETERMINISTIC semantic summary of an index (branch) node — a template
    filled with its coordinate, children, and reachable descendants.

    This is the RAPTOR "internal nodes carry a summary" retrieval-win, gotten for
    free (no LLM): the branch's body becomes dense with its subtree's vocabulary,
    so a query about any descendant matches the branch that leads to it. `full`
    adds the flattened reachable-leaf list (for the indexed body); the short form
    (for the description) lists just the immediate children.
    """
    kids = ", ".join(f"{c.name} ({c.kind})" for c in node.children) or "(none)"
    short = f"opens to {len(node.children)} branch(es): {kids}"
    if not full:
        return short
    reachable = [d.name for d in node.walk() if d is not node]
    return (f"[{node.coord or '?'}] {node.name} — a {node.kind} index node; {short}. "
            f"Reachable below: {', '.join(reachable)}.")


# A breadcrumb names its child's SKILL.md one of two ways. PORTABLE (the default): relative to
# the node's folder — the folder that holds this SKILL.md's `.claude/` — so a tree carries no
# machine's path and validates wherever it is copied. LOCALIZED: absolute, for a tree that is
# installed or projected (read through a symlink, where only an absolute path resolves).
PORTABLE_NOTE = ("Each path below is relative to this node's folder — the folder that holds this "
                 "file's `.claude/` — so join it to that folder before you Read it.")


def crumb_path(child_md: Path, node_dir: Path, *, localize: bool = False) -> str:
    """The path a breadcrumb names (see PORTABLE_NOTE)."""
    if localize:
        return str(Path(child_md).resolve())
    return Path(os.path.relpath(os.path.abspath(child_md), os.path.abspath(node_dir))).as_posix()


def is_row_name(name) -> bool:
    """A row's name becomes a folder name in a flat projection, so it is one path segment: no separator,
    never `.` or `..`, never empty."""
    return (isinstance(name, str) and bool(name.strip()) and name not in (".", "..")
            and "/" not in name and os.sep not in name and "\\" not in name and "\x00" not in name)


def kind_heading(node: "TreeNode", kind: str) -> str:
    """The heading text of one kind's table on this node."""
    return PLAIN_HEADING if kind == PLAIN else (node.row_meta.get(kind, {}).get("heading") or f"Rows: {kind}")


def kind_headings(node: "TreeNode", kind: str) -> list[str]:
    """Every heading this kind's table can stand under on this node: the current one first, then the
    one it carries while no detector has named it, then each one it carried before. A writer removes
    all of them before it writes the current one, so a kind never keeps two tables."""
    if kind == PLAIN:
        return [PLAIN_HEADING]
    meta = node.row_meta.get(kind, {})
    return list(dict.fromkeys([kind_heading(node, kind), f"Rows: {kind}"] + list(meta.get("former", []))))


def set_kind_meta(node: "TreeNode", kind: str, heading: str = "", columns=()) -> None:
    """Record a kind's heading and columns on a node, keeping what it already held: columns a row was
    given earlier stay after the ones named now, and a heading that changes is remembered as a former
    one."""
    known = node.row_meta.get(kind, {})
    old = known.get("heading", "")
    new = heading or old
    former = [h for h in known.get("former", []) if h != new]
    if old and old != new and old not in former:
        former.append(old)
    cols = list(dict.fromkeys(list(columns) + list(known.get("columns", []))))
    node.row_meta[kind] = {"heading": new, "columns": cols, **({"former": former} if former else {})}


def row_kinds(node: "TreeNode") -> list[str]:
    """The kinds this node holds rows of: the plain kind first, the rest by name."""
    return [k for k in [PLAIN] + sorted(k for k in node.rows if k != PLAIN) if node.rows.get(k)]


def table_cell(value) -> str:
    """A value as one cell of a table: text on one line, a bar in it escaped so it ends no cell."""
    return " ".join(("" if value is None else str(value)).split()).replace("|", "\\|")


def rows_table(node: "TreeNode", kind: str = PLAIN) -> str:
    """Render one kind's pointer table from the model.

    The table is GENERATED — the manifest's rows are the source of truth, and both materialize and
    cohere's in-place rewrite re-emit it (so a re-cohere can never wipe or drift a row). The last
    cell is `name (<path>)`, the path relative to the node's skill folder or absolute — the shape the
    flat projector and every reader of such a table parse. The plain kind keeps its 0.3.0 header.
    """
    rows = node.rows.get(kind, [])
    for r in rows:                         # a row with no path cannot be drawn: refused, naming it and its node
        if not row_path(r):
            raise ValueError(f"the row {r.get('name')!r} of kind {kind!r} on node {skill_name(node)!r} holds no "
                             "`skill_path` — give it the path it points at, or remove it from the manifest")
    if kind == PLAIN:
        head, extra = ["Framework", "What it's for", "Framework skill"], []
    else:
        extra = list(node.row_meta.get(kind, {}).get("columns", []))
        head = ["Name", "What it's for"] + extra + ["Path"]
    lines = [f"## {kind_heading(node, kind)}", "",
             "| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    for r in rows:
        name = table_cell(r.get("name"))   # a name of any type is written; `validate` refuses one not a segment
        cells = [name, table_cell(r.get("what_for") or "")] + [table_cell(r.get(c, "")) for c in extra]
        lines.append("| " + " | ".join(cells) + f" | {name} ({table_cell(r['skill_path'])}) |")
    return "\n".join(lines)


def rows_tables(node: "TreeNode") -> str:
    """Every table this node holds, in `row_kinds` order (empty when it holds no row)."""
    return "\n\n".join(rows_table(node, k) for k in row_kinds(node))


def row_path(row: dict) -> str | None:
    """A row's `skill_path` when it is text naming a path, else None: the one reading every user of a row's path
    makes, so a path a manifest gives as null, a number or a list is a row with no path, never a traceback."""
    p = row.get("skill_path")
    return p if isinstance(p, str) and p else None


def pathless_rows(tree: "SkillTree") -> list[str]:
    """Every row of the tree that holds no `skill_path`, each named with its kind and its node: a row no table can
    draw, which every writer of a tree refuses before it removes or writes anything."""
    return [f"the row {r.get('name')!r} of kind {k!r} on node {skill_name(nd)!r}" for nd in tree.root.walk()
            for k, held in nd.rows.items() for r in held if not row_path(r)]


def find_node(root: "TreeNode", selector: str) -> tuple["TreeNode", list[str]] | None:
    """Locate a node by NAME or COORD; returns (node, tree-path names root→node)."""
    def walk(n: "TreeNode", path: list[str]):
        if n.name == selector or (n.coord and n.coord == selector):
            return n, path
        for c in n.children:
            hit = walk(c, path + [c.name])
            if hit:
                return hit
        return None
    return walk(root, [root.name])


def assign_coords(root: "TreeNode", base: str = "0") -> "TreeNode":
    """Give every node a hierarchical coordinate: root=base, child i (1-based)=parent.i."""
    def walk(n: "TreeNode", coord: str) -> None:
        n.coord = coord
        for i, child in enumerate(n.children, 1):
            walk(child, f"{coord}.{i}")
    walk(root, base)
    return root


class Placed(NamedTuple):
    """Where one node of a tree stands: the node, the node it is under (None for the root), how many steps below the root
    it is, its folder, and the folder of its skill (None for a mask's node that has none)."""
    node: TreeNode
    parent: TreeNode | None
    depth: int
    folder: Path
    skill_folder: Path | None


def placed(tree: "SkillTree", root: str | Path) -> list[Placed]:
    """Every node with its place in the tree written at `root`, the root first and each branch before what is beneath it:
    worked out from the tree alone, by the coordinates its nodes hold, so the folders need not be there. In a mask a node's
    skill folder is the one it points at, and its folder the one it stands for."""
    if tree.is_mask:
        from .mask import stands_for
    out: list[Placed] = []

    def walk(n: TreeNode, parent: TreeNode | None, depth: int, folder: Path) -> None:
        if tree.is_mask:
            out.append(Placed(n, parent, depth, stands_for(n, root), Path(n.skill_src) if n.skill_src else None))
        else:
            out.append(Placed(n, parent, depth, folder, node_skills_dir(folder) / skill_name(n)))
        for c in n.children:
            walk(c, n, depth + 1, folder / c.name)
    walk(tree.root, None, 0, Path(root))
    return out


# the keys SkillTree writes for a node, and beside the tree: any other key of a manifest is a program's own
_NODE_KEYS = frozenset({"name", "kind", "skill_src", "description", "coord", "frameworks", "rows", "versions", "newest",
                        "version_srcs", "children"})
_TREE_KEYS = frozenset({"skilltree", "form", "skills"})


def _others(d: dict, known: frozenset) -> dict:
    """The entries of a manifest's mapping under keys that are not SkillTree's, a copy of their own."""
    return copy.deepcopy({k: v for k, v in d.items() if k not in known})


def _each_path(data: dict, turn) -> None:
    """Give each path a manifest holds to `turn` and keep what it gives back: every `skill_src`, and in a mask the skills
    folders taken in, every version's path and every row's."""
    mask = data.get("form") == MASK_FORM

    def walk(d: dict) -> None:
        if d.get("skill_src"):
            d["skill_src"] = turn(d["skill_src"])
        if mask:
            if d.get("version_srcs"):
                d["version_srcs"] = {v: turn(p) for v, p in d["version_srcs"].items()}
            for r in d.get("frameworks", []) + [r for v in d.get("rows", {}).values() for r in v.get("items", [])]:
                if row_path(r):
                    r["skill_path"] = turn(r["skill_path"])
        for c in d.get("children", []):
            walk(c)
    walk(data["skilltree"])
    if data.get("skills"):
        data["skills"] = [turn(p) for p in data["skills"]]


@dataclass
class SkillTree:
    root: TreeNode
    form: str | None = None           # MASK_FORM for a mask; None for a tree written in folders
    # in a mask, the skills folders it takes in beside the `.claude/skills` it is laid over
    skills: list[str] = field(default_factory=list)
    # the keys a manifest holds beside the tree that are not SkillTree's: a program's own, kept and written back as given
    extra: dict = field(default_factory=dict)

    @property
    def is_mask(self) -> bool:
        return self.form == MASK_FORM

    # ---- manifest (source of truth for validation) ----
    def to_manifest(self, relative_to: str | Path | None = None) -> dict:
        """The tree as a manifest's data. With `relative_to`, a folder, every absolute `skill_src` — and, in a mask, every
        version's path and every row's — is given relative to it, so the data names no machine's path."""
        def enc(n: TreeNode) -> dict:
            return {"name": n.name, "kind": n.kind, "skill_src": n.skill_src,
                    "description": n.description, "coord": n.coord,
                    "frameworks": [dict(r) for r in n.rows.get(PLAIN, [])],
                    **({"rows": others} if (others := {
                        k: {"heading": n.row_meta.get(k, {}).get("heading", ""),
                            "columns": list(n.row_meta.get(k, {}).get("columns", [])),
                            **({"former": list(f)} if (f := n.row_meta.get(k, {}).get("former")) else {}),
                            "items": [dict(r) for r in v]}
                        for k, v in sorted(n.rows.items()) if k != PLAIN and v}) else {}),
                    **({"versions": sorted(n.versions), "newest": newest(n)} if n.versions else {}),
                    **({"version_srcs": {str(v): s for v, s in sorted(n.version_srcs.items())}}
                       if n.version_srcs else {}),
                    **_others(n.extra, _NODE_KEYS),
                    "children": [enc(c) for c in n.children]}
        data = {"skilltree": enc(self.root), **({"form": self.form} if self.form else {}),
                **({"skills": list(self.skills)} if self.skills else {}), **_others(self.extra, _TREE_KEYS)}
        if relative_to is not None:
            base = os.path.abspath(relative_to)
            _each_path(data, lambda s: Path(os.path.relpath(os.path.abspath(s), base)).as_posix()
                       if isinstance(s, str) and os.path.isabs(s) else s)          # a path that is not text kept as given
        return data

    @staticmethod
    def from_manifest(data: dict, base: str | Path | None = None) -> "SkillTree":
        """The tree a manifest's data holds, the data left as it is. With `base`, the folder its paths are relative to,
        every relative `skill_src` — and, in a mask, every version's path and every row's — is made absolute."""
        if base is not None:
            data, at = copy.deepcopy(data), os.path.abspath(base)
            _each_path(data, lambda s: os.path.normpath(os.path.join(at, s)))

        def dec(d: dict) -> TreeNode:
            rows = {k: [dict(r) for r in v.get("items", [])] for k, v in d.get("rows", {}).items()}
            if d.get("frameworks"):
                rows[PLAIN] = [dict(r) for r in d["frameworks"]]
            meta = {k: {"heading": v.get("heading", ""), "columns": list(v.get("columns", [])),
                        **({"former": list(v["former"])} if v.get("former") else {})}
                    for k, v in d.get("rows", {}).items()}
            return TreeNode(name=d["name"], kind=d.get("kind", "skill"),
                            skill_src=d.get("skill_src"), description=d.get("description"),
                            coord=d.get("coord"), rows=rows, row_meta=meta,
                            versions=sorted(int(v) for v in d.get("versions", [])),
                            version_srcs={int(v): s for v, s in d.get("version_srcs", {}).items()},
                            extra=_others(d, _NODE_KEYS), children=[dec(c) for c in d.get("children", [])])
        return SkillTree(dec(data["skilltree"]), form=data.get("form"), skills=list(data.get("skills") or []),
                         extra=_others(data, _TREE_KEYS))

    def save(self, path: str | Path) -> Path:
        """Write the manifest, its paths stored relative to the manifest's own folder, so a committed manifest names no
        machine's path; `load` resolves them back."""
        p = Path(path)
        p.write_text(json.dumps(self.to_manifest(relative_to=p.parent), indent=2), encoding="utf-8")
        return p

    @staticmethod
    def load(path: str | Path) -> "SkillTree":
        """Read a manifest; a relative `skill_src` — and, in a mask, every version's and row's path — resolves
        against the manifest's folder. A file that is not JSON, holds no `skilltree` key, or whose `skilltree` value is
        not a tree's node, or whose node gives a path that is not text, is refused with a `ManifestError` naming it."""
        p = Path(path)
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
        except ValueError as exc:
            raise ManifestError(p, f"not a SkillTree manifest: it is not JSON ({exc})") from None
        if not isinstance(data, dict) or "skilltree" not in data:
            raise ManifestError(p, "not a SkillTree manifest: it holds no `skilltree` key")
        if not isinstance(data["skilltree"], dict):
            raise ManifestError(p, "not a SkillTree manifest: its `skilltree` value is not a mapping")
        try:                                   # a node not in a tree's shape, or a path of it that is not text
            return SkillTree.from_manifest(data, base=p.parent)
        except (KeyError, TypeError, AttributeError, ValueError) as exc:
            raise ManifestError(p, f"not a SkillTree manifest: a node is not in a tree's shape ({exc!r})") from None

    @staticmethod
    def load_written(path: str | Path) -> "SkillTree":
        """Read the manifest of a tree in folders with each node addressed as the tree was written: by its coordinate
        where the root holds one, every coordinate given again, and by its plain name where the tree was written with none."""
        tree = SkillTree.load(path)
        if tree.root.coord:
            assign_coords(tree.root)
        return tree

    def nodes(self) -> list[TreeNode]:
        return list(self.root.walk())

    def edges(self) -> list[tuple[str, str]]:
        return list(self.root.edges())
