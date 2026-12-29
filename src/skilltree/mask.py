"""mask.py — the mask: a tree laid over a folder's skills where they are.

A mask is a file of its own, `skilltree-mask.json`, beside a folder's `.claude`: the manifest of a tree with
`"form": "mask"` beside its `skilltree` key, every node a pointer to a skill where it lives. Nothing is moved, copied,
linked or written into any skill. The plugin's mod shows a mask to Claude Code — the list of skills masked, a Skill
call for a node answered — and takes every text it shows from this module, through the command line (`view`, `enter`).
Any other program that shows an agent its skills hands them to `listing`, and shows what it gives back.
`export` writes a mask as a tree of folders, the form a reader with no mod walks.
"""
from __future__ import annotations

import copy
import hashlib
import os
import re
import shutil
from pathlib import Path

from .model import (MASK_FILE, MASK_FORM, TREE_FILE, ManifestError, SkillTree, TreeNode, assign_coords,
                    compose_summary, folder_identity, newest, node_skills_dir, own_name, parse_version, row_path,
                    rows_tables, skill_name, version_identity)
from .skill import Skill

DEFAULT_REMEDY = "skilltree mask {folder}"
SAYS = "skill_says"            # on a node: the sum of what its skill said of itself when the node was given its words


def remedy_line(folder: str | Path, remedy: str | None = None) -> str:
    """The line that tells how to bring a folder's skills under a tree: the installation's own, or `skilltree mask`."""
    return (remedy or DEFAULT_REMEDY).replace("{folder}", str(folder))


def holder_of(folder: str | Path) -> Path:
    """The folder whose skills a skills folder holds, which is what a mask is laid over: `<it>/.claude/skills` gives it,
    and the user's own skills folder gives `~/.claude`, never the whole home. Any other folder gives itself."""
    p = Path(folder)
    here = Path(os.path.abspath(p))
    if here.name != "skills" or here.parent.name != ".claude":
        return p
    return here.parent if here.parent.parent == Path.home() else here.parent.parent


# ── the mask on disk ──────────────────────────────────────────────────────────
def mask_path(folder: str | Path) -> Path:
    """A folder's mask file, or the file itself when `folder` names one."""
    p = Path(folder)
    return p if p.name == MASK_FILE or p.is_file() else p / MASK_FILE


def is_masked(folder: str | Path) -> bool:
    """True when the folder holds a mask and no tree in folders."""
    p = Path(folder)
    return (p / MASK_FILE).is_file() and not (p / TREE_FILE).is_file()


def load_mask(folder: str | Path) -> SkillTree:
    """Read a mask, every pointer made absolute and every node given its coordinate. A file that is no mask — JSON
    with no `skilltree` key, or a manifest without `"form": "mask"` — is refused with a `ManifestError` naming it."""
    p = mask_path(folder)
    tree = SkillTree.load(p)
    if not tree.is_mask:
        raise ManifestError(p, f'not a mask: it holds no `"form": "{MASK_FORM}"`')
    assign_coords(tree.root)
    return tree


def save_mask(tree: SkillTree, folder: str | Path) -> Path:
    """Write a mask, every node given its coordinate and every path stored relative to the mask's folder."""
    tree.form = MASK_FORM
    assign_coords(tree.root)
    return tree.save(mask_path(folder))


def pointers(tree: SkillTree) -> list[tuple[TreeNode, Path, int | None]]:
    """Every skill a mask points at: (node, skill folder, version — None for a node placed once)."""
    out: list[tuple[TreeNode, Path, int | None]] = []
    for n in tree.root.walk():
        if n.version_srcs:
            out += [(n, Path(s), v) for v, s in sorted(n.version_srcs.items())]
        elif n.skill_src:
            out.append((n, Path(n.skill_src), None))
    return out


def says_sum(what: str | Path | None) -> str:
    """The sum of a description, given as text or as the skill folder that holds it, its line breaks and its address left out."""
    text = Skill.read(what, errors="replace").description if isinstance(what, Path) else what
    return hashlib.sha256(" ".join(re.sub(r"^\[[\d.]+\]\s*", "", text or "").split()).encode("utf-8")).hexdigest()[:16]


def stands_for(node: TreeNode, mask_folder: str | Path) -> Path:
    """The folder a node stands for: the folder holding its skill folder's `.claude` — the folder a node of a tree in
    folders is written as — or its skill folder when that sits in no `.claude/skills`, or, for a grouping node, the
    mask's folder."""
    if not node.skill_src:
        return Path(mask_folder).resolve()
    sdir = Path(node.skill_src).resolve()
    if sdir.parent.name == "skills" and sdir.parent.parent.name == ".claude":
        return sdir.parent.parent.parent
    return sdir


def node_path(tree: SkillTree, selector: str) -> tuple[list[TreeNode], int | None] | None:
    """The nodes from the root down to the node an identity (`<coord>-<name>`, or `<coord>-<name>-v<N>` for one
    version), a coordinate or a name selects, and the version selected (None for the newest)."""
    base, version = parse_version(selector)

    def walk(n: TreeNode, trail: list[TreeNode]):
        trail = trail + [n]
        if selector in (skill_name(n), n.coord, n.name):
            return trail, None
        if version is not None and version in n.version_srcs and base == f"{n.coord}-{n.name}":
            return trail, version
        for c in n.children:
            hit = walk(c, trail)
            if hit:
                return hit
        return None
    return walk(tree.root, [])


# ── making, arranging and removing a mask ─────────────────────────────────────
def mask(folder: str | Path, *, name: str | None = None, skills=(), write: bool = True) -> dict:
    """Write the starting mask over a folder's skills, `<folder>/skilltree-mask.json`: the folder read as `discover`
    reads it — its `.claude/skills` and the folders below it that hold skills of their own, each of their skills a
    branch of the root, and a skill whose folder holds folders of skills keeping them beneath it — every other skill a
    branch of one root numbered in name order, every node pointing at its skill where it is. Where the folder's own
    skills sit beside folders of skills, one root is made over them all, named by the folder or `name`, its own skills
    linked from elsewhere or not. A folder of one skill is a mask of one node. `skills` names skills folders kept
    anywhere else, for an agent that reads its skills from there: each skill of theirs is a branch of the root too, and
    the mask remembers the folders, so `cohere` tells of a skill put there later. With `write=False` nothing is
    written, and the report holds the `tree` the mask would be. A folder already masked, or one a tree in folders
    covers, is refused."""
    from .cohere import discover
    folder = Path(os.path.abspath(folder))         # every pointer absolute, so the mask stores it relative to itself
    target = folder / MASK_FILE
    beside = [target, folder / ".claude" / MASK_FILE] + ([folder.parent / MASK_FILE] if folder.name == ".claude" else [])
    if any(p.exists() for p in beside):            # a mask in the folder, in its `.claude`, or beside a `.claude`
        return {"ok": False, "error": f"{folder} is already masked — `skilltree view {folder}` shows its mask"}
    if (covering := _folder_tree_over(folder)) is not None:   # a tree in folders covers it: read, never masked
        return {"ok": False, "error": f"{folder} is under a tree in folders, {covering / TREE_FILE} — "
                                      f"`skilltree tree {covering}` shows that tree"}
    beyond = [Path(os.path.abspath(Path(s).expanduser())) for s in skills]
    for d in beyond:
        if not skills_of(d):
            return {"ok": False, "error": f"{d} holds no skill: a skills folder holds a folder with a SKILL.md for each"}
    tree = discover(folder, forest_name=name)
    if not beyond and not any(n.skill_src for n in tree.root.walk()):
        holder = holder_of(folder)
        return {"ok": False, "error": f"{folder} holds no skill to mask" + (
            f" — it is the skills folder itself: `{remedy_line(holder)}` masks the folder it belongs to"
            if holder != folder else " — a folder's skills are read from its `.claude/skills`")}
    made = False
    first = tree.root
    # the skill's folder is compared where it sits, never where a link leads, so skills linked into the folder count
    if first.skill_src and first.children and Path(first.skill_src).parent.resolve() == node_skills_dir(folder).resolve():
        # the folder's own skills sit beside folders of skills below it: one root made over all of them, named by the
        # folder or `--name`, standing for the folder and so holding the rows found beside its `.claude`
        tree = SkillTree(TreeNode(name or folder.name, "sc", children=first.children, rows=first.rows,
                                  row_meta=first.row_meta))
        first.children, first.rows, first.row_meta = [], {}, {}
        tree.root.children.insert(0, first)
        made = True
    if beyond and tree.root.skill_src:             # the folder's one skill heads none of the skills kept elsewhere
        tree = SkillTree(TreeNode(name or folder.name, "sc", children=[tree.root]))
        made = True
    tree.skills = [str(d) for d in beyond]
    if not tree.root.skill_src:                    # a grouping root: shown from its name, kind and its children
        tree.root.description = None
    for n in tree.root.walk():
        if n.versions and n.skill_src:
            src = Path(n.skill_src)
            base = parse_version(src.name)[0]
            n.version_srcs = {v: str(src.parent / f"{base}-v{v}") for v in n.versions
                              if (src.parent / f"{base}-v{v}" / "SKILL.md").is_file()}
    # a skill `discover` leaves beside a node's own (a second skill in a folder that also nests one) is a branch of
    # the root, so every skill of the folder is pointed at
    from .cohere import _skill_folders_under
    pointed = {p.resolve() for _, p, _ in pointers(tree)}
    rest = [s for _, found in _skill_folders_under(folder) for s in found] + [s for d in beyond for s in skills_of(d)]
    for s in sorted(rest, key=lambda s: s.name):
        if s.resolve() in pointed:                 # one skill reached twice is one branch
            continue
        pointed.add(s.resolve())
        front = Skill.read(s, errors="replace")
        desc = re.sub(r"^\[[\d.]+\]\s*", "", front.description or "") or None
        tree.root.children.append(TreeNode(folder_identity(s)[1], "skill", skill_src=str(s), description=desc))
    if made or beyond:                             # the root made here numbers every branch in name order
        tree.root.children.sort(key=lambda n: n.name)
    for n, sdir, version in pointers(tree):        # so that `cohere` can tell a skill's new words from the mask's own
        if version in (None, newest(n)):
            n.extra[SAYS] = says_sum(sdir)
    if write:
        save_mask(tree, folder)
    else:
        tree.form = MASK_FORM
        assign_coords(tree.root)
    return {"ok": True, "path": str(target), "nodes": len(tree.nodes()), "root": skill_name(tree.root),
            "skills": len(pointers(tree)), "written": write, "tree": tree}


def unmask(folder: str | Path) -> dict:
    """Remove a folder's mask; nothing else was written, so nothing else is removed. A file of that name that is no mask is
    someone's, and stays."""
    target = Path(folder) / MASK_FILE
    if not target.is_file():
        return {"ok": False, "error": f"{folder} holds no mask"}
    try:
        load_mask(target)
    except (ManifestError, ValueError, KeyError, TypeError) as exc:
        return {"ok": False, "error": f"{target} is not in a mask's shape ({exc}), and was left as it is: delete it yourself "
                                      "if it is a mask gone wrong"}
    target.unlink()
    return {"ok": True, "path": str(target)}


def place_pointer(skill_dir: str | Path, *, into: str, tree_root: str | Path, name: str | None = None,
                  kind: str = "skill", description: str | None = None) -> dict:
    """`place` in a mask: record a pointer to `skill_dir` under the node `into` — a new child, or the next version of
    the child of that name — and copy nothing."""
    src = Path(skill_dir).resolve()
    if not (src / "SKILL.md").is_file():
        return {"ok": False, "error": f"{src} holds no SKILL.md"}
    tree = load_mask(tree_root)
    hit = node_path(tree, into)
    if hit is None:
        return {"ok": False, "error": f"no node {into!r} in the mask at {tree_root}"}
    parent = hit[0][-1]
    front = Skill.read(src)
    nm = name or own_name(front, src)
    desc = description or re.sub(r"^\[[\d.]+\]\s*", "", front.description or "") or None
    child = next((c for c in parent.children if c.name == nm), None)
    version = None
    if child is None:
        child = TreeNode(nm, kind, skill_src=str(src), description=desc)
        parent.children.append(child)
    else:
        if not child.versions:                     # the skill pointed at so far becomes version 1
            child.versions = [1]
            child.version_srcs = {1: child.skill_src} if child.skill_src else {}
        version = max(child.versions) + 1
        child.versions.append(version)
        child.version_srcs[version] = str(src)
        child.skill_src = str(src)
        if desc:
            child.description = desc
    child.extra[SAYS] = says_sum(src)
    save_mask(tree, tree_root)
    return {"ok": True, "node": skill_name(child), "parent": skill_name(parent), "version": version,
            "path": str(src), "journal": None}


# ── where the masks come from ─────────────────────────────────────────────────
def masks_over(folder: str | Path, *, extra=(), also=()) -> list[Path]:
    """The masks over a session standing at `folder`: a `skilltree-mask.json` in that folder or an ancestor, or inside
    one's `.claude`, in each folder whose skills Claude Code adds (`also`, and the user's own `.claude`) or an ancestor
    of it, then the masks the plugin's settings name (`extra`), each once, nearest first."""
    starts = [Path(folder)] + [Path(a) for a in also] + [Path.home() / ".claude"]
    out: list[Path] = []
    seen: set[Path] = set()

    def add(p: Path) -> None:
        r = p.resolve()
        if r not in seen and p.is_file():
            seen.add(r)
            out.append(p)
    for s in starts:
        s = s.expanduser()
        for d in [s, *s.parents] if s.exists() else []:
            add(d / MASK_FILE)
            add(d / ".claude" / MASK_FILE)
    for e in extra:
        if str(e).strip():
            add(mask_path(Path(str(e).strip()).expanduser()))
    return out


def covered(folder: str | Path, *, extra=(), also=()) -> set[Path]:
    """The skill folders the masks over a folder point at."""
    out: set[Path] = set()
    for mp in masks_over(folder, extra=extra, also=also):
        try:
            out |= {p.resolve() for _, p, _ in pointers(load_mask(mp))}
        except (ManifestError, ValueError, KeyError, TypeError):
            continue
    return out


def listed_name(skill_dir: Path) -> str:
    """The name a skill's own page gives it, else its folder's."""
    try:
        return Skill.read(skill_dir, errors="replace").name or skill_dir.name
    except OSError:
        return skill_dir.name


def listed_names(skill_dir: str | Path, session: str | Path) -> list[str]:
    """The names Claude Code may list a skill under: its frontmatter `name`, with the prefix Claude Code adds to a
    plugin's skill (`<plugin>:`) or to a skill of a folder below the session's (`<folder>:`)."""
    sdir = Path(skill_dir)
    name = listed_name(sdir)
    names = [name]
    holder = sdir.parent.parent
    manifest = holder / ".claude-plugin" / "plugin.json"
    if manifest.is_file():
        import json
        try:
            names.append(f"{json.loads(manifest.read_text(encoding='utf-8')).get('name', holder.name)}:{name}")
        except (OSError, ValueError):
            pass
    elif holder.name == ".claude":
        owner, here = holder.parent.resolve(), Path(session).resolve()
        if owner != here and here in owner.parents:
            rel = owner.relative_to(here).as_posix()
            names += [f"{rel}:{name}", f"{owner.name}:{name}"]
    return list(dict.fromkeys(names))


def skills_of(skills_dir: Path) -> list[Path]:
    """The skill folders a skills folder holds, its positional maps excepted."""
    from .position import is_map_dir
    if not skills_dir.is_dir():
        return []
    return sorted(d for d in skills_dir.iterdir() if d.is_dir() and (d / "SKILL.md").is_file() and not is_map_dir(d))


def _skills_in(folder: Path) -> list[Path]:
    """The skill folders of a folder's own skills folder."""
    return skills_of(node_skills_dir(folder))


def _folder_tree_over(folder: Path) -> Path | None:
    """The folder of the tree in folders that covers `folder` — the nearest holding a `skilltree.json`, it or an
    ancestor — or None."""
    return next((d for d in [folder, *folder.parents] if (d / TREE_FILE).is_file()), None)


def _under_folder_tree(folder: Path) -> bool:
    """True when a tree in folders covers the folder: a `skilltree.json` in it or an ancestor."""
    return _folder_tree_over(folder) is not None


# ── what the mod shows ────────────────────────────────────────────────────────
def _description(node: TreeNode) -> str:
    """A node's description on one line, a list giving each skill one."""
    return " ".join((node.description or compose_summary(node, full=False)).split())


def top_layer(tree: SkillTree) -> list[TreeNode]:
    """The nodes a mask puts on a list of skills: its root and the root's children. A node whose skill is gone and that
    leads to nothing is left out, since entering it would give nothing."""
    return [n for n in [tree.root, *tree.root.children]
            if n.children or not n.skill_src or (Path(n.skill_src) / "SKILL.md").is_file()]


def list_line(node: TreeNode) -> str:
    """One line of Claude Code's list of skills for a node: `- <identity>: (<kind>) <description>`."""
    return f"- {skill_name(node)}: ({node.kind}) {_description(node)}"


def view(folder: str | Path, *, extra=(), also=(), remedy: str | None = None) -> dict:
    """The list's text for a session standing at `folder`: every covering mask's top layer (its root and its
    children, each by its identity, kind and description), the names the masks cover as Claude Code lists them, and,
    for each folder whose skills the list carries and no tree covers, the line that says so with the remedy."""
    session = Path(folder).resolve()
    masks = masks_over(session, extra=extra, also=also)
    layers: list[dict] = []
    names: set[str] = set()
    pointed: set[Path] = set()
    for mp in masks:
        try:
            tree = load_mask(mp)
        except (ManifestError, ValueError, KeyError, TypeError) as exc:
            layers.append({"mask": str(mp), "error": str(exc), "lines": []})
            continue
        lines = [list_line(n) for n in top_layer(tree)]
        layers.append({"mask": str(mp), "lines": lines})
        for _, sdir, _ in pointers(tree):
            pointed.add(sdir.resolve())
            names.update(listed_names(sdir, session))
    # the folders whose skills feed the list: the session's and those above it, each folder entered, the user's own
    home = Path.home().resolve()
    feeds = [home / ".claude" if f == home else f
             for f in [session, *session.parents] + [Path(a).resolve() for a in also] + [home / ".claude"]]
    unmasked: list[dict] = []
    seen: set[Path] = set()
    for f in feeds:
        sk = node_skills_dir(f).resolve()
        if sk in seen:
            continue
        seen.add(sk)
        skills = _skills_in(f)
        if not skills or _under_folder_tree(f) or any(s.resolve() in pointed for s in skills):
            continue
        where = f.parent if f.name == ".claude" else f
        unmasked.append({"folder": str(f), "skills": sorted({n for s in skills for n in listed_names(s, session)}),
                         "line": f"  ⚠ SkillTree: the {len(skills)} skill(s) of {where} are not under a tree — "
                                 f"{remedy_line(f, remedy)}"})
    text = "\n".join(line for layer in layers for line in layer["lines"])
    return {"text": text, "covered": sorted(names), "masks": [str(m) for m in masks], "layers": layers,
            "unmasked": unmasked}


def _skill_folder(path: str | Path) -> Path:
    """The skill a path names: its folder when the path is its `SKILL.md`, else the path itself — a folder, or a file a
    program reads as a skill."""
    p = Path(path)
    return (p.parent if p.name == "SKILL.md" else p).resolve()


def _untreed(skills_dir: Path, count: int, remedy: str | None) -> str:
    """The line for a skills folder none of whose listed skills a tree covers, with what brings them under one."""
    holder = skills_dir.parent.parent
    folder = holder / ".claude" if holder == Path.home().resolve() else holder
    masked = next((d for d in (holder, holder / ".claude") if (d / MASK_FILE).is_file()), None)
    if masked is not None:
        how = f"skilltree place <skill> --into <node> --tree {masked}, for each"
    elif remedy or skills_dir == node_skills_dir(folder):
        how = remedy_line(folder, remedy)
    else:
        how = f"{remedy_line(folder)} --skills {skills_dir}"
    return f"⚠ SkillTree: the {count} skill(s) of {skills_dir} are not under a tree — {how}"


def listing(skills, folder: str | Path, *, extra=(), also=(), remedy: str | None = None) -> dict:
    """The list of skills a program shows an agent, seen through the masks: for any program that draws such a list.

    `skills` is what the program would show, in its order, each a mapping with at least a `name`, and a `path` — the
    skill's folder or its `SKILL.md` — where it knows one; `folder` is where the agent stands, from which the masks are
    found by walking up, as `view` finds them (`extra` and `also` as `view` takes them).

    Gives `entries`, to be drawn in order, each as the program draws its skills: a skill no mask covers, the very
    mapping handed in; in place of the first skill a mask covers, that mask's top layer, each node a mapping with `name`
    (its identity, what `enter` takes), `kind`, `description` on one line, `path` (its `SKILL.md` where it lives, None
    for a grouping), `mask` and `node` True; and, after the last skill of a skills folder no tree covers, a mapping
    holding only `note`, the line that says so with its remedy. A mask none of whose skills the program shows gives
    nothing, unless `extra` names it. Also gives `masks`, the masks shown, and `errors`, a line for each that could not
    be read, whose skills stay as they were."""
    session = Path(folder).resolve()
    given = [(s, _skill_folder(s["path"]) if s.get("path") else None) for s in skills]
    named = {mask_path(Path(str(e).strip()).expanduser()).resolve() for e in extra if str(e).strip()}
    trees: list[tuple[Path, SkillTree, set[Path], set[str]]] = []
    errors: list[str] = []
    for mp in masks_over(session, extra=extra, also=also):
        try:
            tree = load_mask(mp)
        except (ManifestError, ValueError, KeyError, TypeError) as exc:
            errors.append(str(exc))
            continue
        at = [d for _, d, _ in pointers(tree)]
        trees.append((mp, tree, {d.resolve() for d in at}, {n for d in at for n in listed_names(d, session)}))

    def nodes(mp: Path, tree: SkillTree) -> list[dict]:
        return [{"name": skill_name(n), "kind": n.kind, "description": _description(n),
                 "path": str((Path(n.skill_src) / "SKILL.md").resolve()) if n.skill_src else None,
                 "mask": str(mp), "node": True} for n in top_layer(tree)]
    entries: list[dict] = []
    shown: list[Path] = []
    bare: dict[Path, list] = {}                    # a skills folder no tree covers → [its skills listed, the last's place]
    treed: set[Path] = set()                       # the skills folders some skill of which a mask covers
    for s, d in given:
        over = next(((mp, tree) for mp, tree, at, names in trees if (d in at if d is not None else s.get("name") in names)),
                    None)
        if over is not None:
            if d is not None:
                treed.add(d.parent)
            if over[0] not in shown:
                shown.append(over[0])
                entries += nodes(*over)
            continue
        entries.append(s)
        if d is not None and d.parent.name == "skills" and d.parent.parent.name.startswith("."):
            bare.setdefault(d.parent, [0, 0])[0] += 1
            bare[d.parent][1] = len(entries)
    for mp, tree, _, _ in trees:
        if mp not in shown and mp.resolve() in named:
            shown.append(mp)
            entries += nodes(mp, tree)
    for sk, (count, after) in sorted(bare.items(), key=lambda b: -b[1][1]):      # from the last, so no place moves
        if sk not in treed and not _under_folder_tree(sk):
            entries.insert(after, {"note": _untreed(sk, count, remedy)})
    return {"entries": entries, "masks": [str(m) for m in shown], "errors": errors}


def enter(node: str, *, tree: str | Path, extra=(), also=(), tool: str | None = "Skill") -> str | None:
    """The page for entering a node: its own skill — its body, read where it lives — then its rows, one table per
    kind, then its children, each by its identity, kind and description, then its positional map. `tree` is the
    mask's folder, or a session's folder whose masks are found by walking up. `tool` is the tool by which the agent
    reading the page enters a node, named in it — Claude Code's `Skill`, another program's by its own name, or None for
    an agent that enters by running `skilltree enter` in a shell. None is given back when no mask holds the node."""
    from .position import how_to_enter, render
    t = Path(tree)
    masks = [t / MASK_FILE] if (t / MASK_FILE).is_file() else masks_over(t, extra=extra, also=also)
    for mp in masks:
        try:
            mt = load_mask(mp)
        except (ManifestError, ValueError, KeyError, TypeError):
            continue
        hit = node_path(mt, node)
        if hit is None:
            continue
        path, version = hit
        here = path[-1]
        ident = version_identity(here, version) if version is not None else skill_name(here)
        src = Path(here.version_srcs[version]) if version is not None else (
            Path(here.skill_src) if here.skill_src else None)
        out = [f"# {ident} ({here.kind})", ""]
        if src is not None and (src / "SKILL.md").is_file():
            out.append(Skill.read(src, errors="replace").content.strip())
            out += ["", f"_(the files that lie beside it are in `{src.resolve()}`)_"]
        else:
            out.append(_description(here))
        tables = rows_tables(here)
        if tables:
            out += ["", tables]
        if here.children:
            out += ["", f"## Its children ({len(here.children)}) — enter one by {how_to_enter(tool, mp.parent)}"]
            out += [f"- {skill_name(c)} ({c.kind}): {_description(c)}" for c in here.children]
        deeper = [d.name for d in here.walk() if d is not here]
        if len(deeper) > len(here.children):       # as an index summary in folders does; the next step is shown above
            out += ["", f"Reachable below: {', '.join(deeper)}."]
        out += ["", "## Where you are in the tree", "", render(mp.parent, mt, path, localize=True, version=version, tool=tool).rstrip()]
        return "\n".join(out) + "\n"
    return None


# ── the folder form, written from a mask ──────────────────────────────────────
def row_copies(plan: list[tuple[TreeNode, Path]], home_of) -> list[tuple[Path, Path]]:
    """Where a tree written elsewhere holds a copy of each row's target: for each row whose path is absolute, the target
    and the place in its node's new folder where it stood in its node's folder (`home_of(node)`), or under its own name
    when it stood outside it, never onto a child's folder or the node's `.claude`. `plan` is each node with its new
    folder; each such row is pointed at the copy, from the node's skill folder. A row that points at a skill's `SKILL.md`
    points at the skill, so its whole folder is copied."""
    copies: list[tuple[Path, Path]] = []
    for n, d in plan:
        holder = node_skills_dir(d) / skill_name(n)
        home = home_of(n)
        taken = {c.name for c in n.children} | {".claude"}
        for held in n.rows.values():
            for r in held:
                if not os.path.isabs(row_path(r) or ""):
                    continue
                src = Path(r["skill_path"])
                page = src.name if src.name == "SKILL.md" and src.is_file() and src.resolve().parent != home else ""
                src = src.parent if page else src
                try:
                    rel = src.resolve().relative_to(home)
                except ValueError:                      # a target outside its node's folder: under its own name
                    rel = Path(src.name)
                head = rel.parts[0]
                while head in taken:
                    head += "-row"
                rel = Path(head, *rel.parts[1:])
                copies.append((src, d / rel))
                r["skill_path"] = Path(os.path.relpath(d / rel / page, holder)).as_posix()
    return copies


def export(folder: str | Path, target: str | Path, *, localize: bool = True) -> dict:
    """Write a mask as a tree of folders in `target`: every skill copied whole, every row's target copied into its
    node's folder and the row pointed at the copy, every breadcrumb and positional map written, the result checked by
    `validate` — the form a reader with no mod walks. Every path a page tells to Read is whole, so that no reader has to put
    one together; with `localize=False`, or after `relink`, they are relative to each node's folder, for a tree that ships by
    copy. A tree with whole paths names this computer's folders on its pages, so the report's `before_sharing` holds the
    sentence that says so and the `relink` to run before the tree goes to GitHub or to anybody; None where no page does.
    `target` must not hold anything."""
    from .cohere import _rewrite_version_md, names_this_computer
    from .materialize import materialize
    from .position import write_maps
    from .validate import validate
    target = Path(target)
    if target.exists() and any(target.iterdir()):
        return {"ok": False, "error": f"{target} is not empty — export writes into an empty or new folder"}
    mt = load_mask(folder)
    tree = SkillTree(copy.deepcopy(mt.root))           # the folder form: no `form`, no version pointers

    def dirs(n: TreeNode, d: Path):
        yield n, d
        for c in n.children:
            yield from dirs(c, d / c.name)
    plan = list(dirs(tree.root, target))
    masked = mask_path(folder).resolve().parent
    copies = row_copies(plan, lambda n: stands_for(n, masked))
    srcs = {id(n): (Path(n.skill_src) if n.skill_src else None, dict(n.version_srcs)) for n, _ in plan}
    for n, _ in plan:
        n.version_srcs = {}
        n.extra.pop(SAYS, None)
    try:
        materialize(tree, target, coords=True, localize=localize)
    except ValueError as exc:                           # a row no table can draw
        return {"ok": False, "error": f"{mask_path(folder)}: {exc}"}
    for n, d in plan:
        src, versions = srcs[id(n)]
        if src is not None and src.is_dir():           # the rest of the skill's folder, beside its SKILL.md
            shutil.copytree(src, node_skills_dir(d) / skill_name(n), dirs_exist_ok=True,
                            ignore=lambda where, names, top=src: ["SKILL.md"] if Path(where) == top else [])
        for v, vsrc in versions.items():
            if v != newest(n) and Path(vsrc).is_dir():
                dst = node_skills_dir(d) / version_identity(n, v)
                shutil.copytree(vsrc, dst, dirs_exist_ok=True)
                _rewrite_version_md(dst / "SKILL.md", n, v)
    for src, dst in copies:
        if src.is_dir():
            shutil.copytree(src, dst, dirs_exist_ok=True)
        elif src.is_file():
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
    write_maps(target, localize=localize)
    issues = validate(target)
    errors = [str(v.message) for v in issues if v.severity == "error"]
    return {"ok": not errors, "target": str(target), "nodes": len(plan), "before_sharing": names_this_computer(target),
            "violations": [f"{v.severity}: [{v.where}] {v.message}" for v in issues]}
