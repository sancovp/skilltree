"""Materialize a SkillTree as nested dirs wired by Read-breadcrumbs.

The auto-loader only ever loads the ROOT (it won't descend a nested `.claude`).
So each node's SKILL.md body carries the breadcrumbs that tell you which child to
Read — the Read tool loads that child's layer. The tree is nested dirs; traversal is
a Read along the breadcrumbs. Layout for a node N with children C1..Ck:

    <N_dir>/.claude/skills/<N>/SKILL.md          # N's skill + a Read breadcrumb to each child
    <N_dir>/<C1>/.claude/skills/<C1>/SKILL.md     # child dir is a SIBLING of N's .claude
    <N_dir>/<C2>/...

The root node's dir IS the tree root; root skill at <root>/.claude/skills/<root>/.
Leaves carry the actual skill content (from skill_src); no further breadcrumbs.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
import re
from typing import NamedTuple
import warnings

from .model import (PORTABLE_NOTE, TREE_FILE, ManifestError, Placed, Refused, SkillTree, TreeNode, assign_coords, compose_summary,
                    crumb_path, newest, node_skills_dir, pathless_rows, placed, rows_tables, skill_name)
from .wrote import (CHANGED, KEPT, LEAF as _LEAF, UNKNOWN, WROTE, described, digest, entry, key_of, note, only_folded, said, set_aside, standing, Standing,
                    write as write_record)
from .skill import Skill, _read_scalar, _yaml_scalar   # the scalar rules live with the type; named here for importers

# A breadcrumb line is parseable by validate.py: `- <name> (<kind>): Read `<path>`` — the path
# portable (relative to the node's folder) or localized (absolute); see model.crumb_path.
# The verb is **Read** (the Read tool), NOT `cat`: only the Read tool injects a dir's
# .claude layer — a Bash `cat` reads the bytes but loads nothing (observed in the runtime).
_CRUMB = "- {name} ({kind}): Read `{path}`"
_CRUMB_LINE = re.compile(r"- (.+?) \(([^()]*)\): Read `([^`]+/SKILL\.md)`\s*")
# the same line with a shell's `cat` in the place of the Read, in the three ways a hand writes it: it loads nothing, so it is no edge
CAT_LINE = re.compile(r"(- (.+?) \([^()]*\): )(?:`?cat`? `([^`]+/SKILL\.md)`|`cat ([^`]+/SKILL\.md)`)\s*")
WRITING = ".skilltree-writing.json"      # while a tree is written in place: every file of it, the old tree's and the new's


def node_skill_md(node_dir: Path, node_name: str) -> Path:
    return node_skills_dir(node_dir) / node_name / "SKILL.md"


def _front(name: str, description: str, body: str, version: int | None = None) -> str:
    """A new skill's `SKILL.md` text — `name`, `description`, `version` for a versioned skill, then the body — written
    by the skill type (`Skill.new`), under the name programs built on SkillTree import."""
    return Skill.new(name, description, body, version=version).text()


class Crumb(NamedTuple):
    """One breadcrumb: the identity of the node it leads to, that node's kind, and its `SKILL.md`, absolute."""
    name: str
    kind: str
    path: Path


def crumbs(skill_folder: str | Path) -> list[Crumb]:
    """The breadcrumbs of a skill folder's `SKILL.md`, in the order written: each line of the form a branch's skill ends
    with, its path made absolute from the node's folder, whether or not a file is there. A line inside a fenced block is
    no breadcrumb."""
    from .cohere import _sections
    here = Path(os.path.abspath(skill_folder))
    holder = here.parent.parent if here.parent.name == "skills" else None         # the `.claude` the skill sits in
    if holder is None or holder.name != ".claude":
        base = here                                       # a skill in no `.claude`, as a packed tree's root is
    else:                                                 # a tree rooted at a `.claude` folder itself, or in one's folder
        base = holder if (holder / TREE_FILE).is_file() else holder.parent
    out = []
    for _, lines in _sections(Skill.read(here, errors="replace").body, fenced=False):
        for line in lines:
            if (m := _CRUMB_LINE.fullmatch(line)):
                path = m[3].replace("${CLAUDE_SKILL_DIR}", str(here))
                out.append(Crumb(m[1], m[2], Path(os.path.normpath(base / path))))
    return out


def _page(place: Placed, localize: bool = False) -> Skill:
    """A node's page: its own skill, then what SkillTree writes at its end."""
    node, node_dir = place.node, place.folder
    sname = skill_name(node)                      # coord-prefixed identity (or plain name)

    # the node's own skill (from src), read whole so every field it carries is kept, or a stub
    if node.skill_src and (Path(node.skill_src) / "SKILL.md").exists():
        skill = Skill.read(node.skill_src)
        base = skill.content
        desc = node.description or f"{node.kind} node {node.name}"
    else:
        skill = Skill()
        base = f"SkillTree {node.kind} node `{node.name}`."
        desc = node.description or f"{node.kind} node {node.name} in a SkillTree."
    if node.children:
        # index (branch) node: a deterministic subtree summary makes it retrievable
        # by any descendant's terms (the RAPTOR win, no LLM).
        if not node.description:
            desc = compose_summary(node, full=False)
        summary = compose_summary(node, full=True)
        leads = [_CRUMB.format(name=skill_name(c), kind=c.kind,
                               path=crumb_path(node_skill_md(node_dir / c.name, skill_name(c)),
                                               node_dir, localize=localize))
                 for c in node.children]
        body = (f"{base}\n\n## Index summary\n{summary}\n\n"
                f"## Descend — the next layer ({len(node.children)})\n"
                "Only this layer is loaded now. To descend, use the **Read tool** on a child "
                "below — that injects the child's layer (its persona + skills). A Bash `cat` "
                "reads the bytes but loads nothing; you must use the Read tool."
                + ("" if localize else f" {PORTABLE_NOTE}") + "\n\n"
                + "\n".join(leads))
    else:
        body = f"{base}\n\n{_LEAF}"

    # the node's row tables, one per kind: generated LAST from the model rows, so cohere's in-place
    # rewrite (which regenerates from the first generated heading to EOF) re-emits them instead of
    # wiping them. See model.rows_tables / rows.add_row.
    tables = rows_tables(node)
    if tables:
        body += f"\n\n{tables}"

    if node.coord:
        desc = f"[{node.coord}] {desc}"

    skill.name, skill.description = sname, desc
    if node.versions:                      # SkillTree's number only where it versions; an author's field kept elsewhere
        skill.version = newest(node)
    skill.content = body
    return skill


def _folders(tree: SkillTree, root: Path) -> list[Placed]:
    """Where each node stands as a folder of a tree at `root`, for a mask too: never where a mask's skills live."""
    return placed(SkillTree(tree.root), root)


def _by_name(keep) -> list[str]:
    """The names `keep` gives, each a path below the tree's folder, written with `/`."""
    out = []
    for name in [keep] if isinstance(keep, (str, Path)) else keep:
        rel = os.path.normpath(name)
        if os.path.isabs(rel) or rel.split(os.sep)[0] in (os.curdir, os.pardir):
            raise ValueError(f"keep names {str(name)!r}: give a path below the tree's folder")
        out.append(Path(rel).as_posix())
    return out


def _under(rel: str, names) -> bool:
    """True when the path is one of the names or lies beneath one, in whatever capitals: many a disk tells none apart."""
    parts = Path(rel.casefold()).parts
    return any(parts[:len(p)] == p for p in (Path(n.casefold()).parts for n in names))


def _standing(root: Path) -> set[str]:
    """Every file SkillTree wrote for the tree standing at `root`, each a path below it: its nodes' pages, its maps, its
    journals and its manifest, and what a writing in place that was broken off had named."""
    from .cohere import JOURNAL, _stacked
    from .position import MAP_MARK, is_map_dir
    found: set[str] = set()
    note = root / WRITING
    if note.is_file():
        try:
            named = json.loads(note.read_text(encoding="utf-8"))["files"]
            found |= {Path(f).as_posix() for f in named if not os.path.isabs(f) and os.pardir not in Path(f).parts}
        except (ValueError, KeyError, TypeError):
            raise ManifestError(note, "not the note of a tree being written: put it right or delete it") from None
    if (root / TREE_FILE).is_file():
        for p in _folders(SkillTree.load_written(root / TREE_FILE), root):
            found.add((p.skill_folder / "SKILL.md").relative_to(root).as_posix())
            beside = p.skill_folder.parent
            for d in beside.iterdir() if beside.is_dir() else ():
                if is_map_dir(d):
                    found |= {(d / f).relative_to(root).as_posix() for f in ("SKILL.md", MAP_MARK)}
        found |= {j.relative_to(root).as_posix() for j in [root / JOURNAL, root / WROTE, *_stacked(root)] if j.is_file()} | {TREE_FILE}
    return found


def _strangers(root: Path, ours: set[str]) -> list[str]:
    """What stands at `root` that SkillTree did not write: each file, link and folder by its path below `root`, a folder
    that holds nothing of SkillTree's by its own name alone. No link is followed, and the file a Mac's Finder leaves in
    a folder it showed is nobody's."""
    from .forest import LEDGER
    own = {i for rel in ours | {LEDGER, WRITING} if (i := _file_id(root / rel))}
    parts = {i for rel in ours if (i := _file_id(_part(root / rel)))}
    ways = {_file_id(root / d) for rel in ours for d in Path(rel).parents}
    out: list[str] = []

    def look(folder: Path) -> None:
        for at in sorted(folder.iterdir()):
            if at == root / KEPT:                         # what was kept for someone, which no writing touches
                continue
            if at.is_symlink() or not at.is_dir():
                if at.is_symlink() or (at.name != ".DS_Store" and _file_id(at) not in own | parts):
                    out.append(at.relative_to(root).as_posix())
            elif _file_id(at) in ways:
                look(at)
            elif [p.name for p in at.iterdir()] != [".DS_Store"]:
                out.append(f"{at.relative_to(root).as_posix()}/")
    look(root)
    return out


def _changed_there(root: Path, ours: set[str], pages: dict[str, str], manifest: str, beside: bool) -> tuple[list[str], list[Path]]:
    """What someone changed in the tree standing at `root` that the new tree would not hold: a line for each that stops the
    writing, and the files to copy aside before it — those of a tree an older SkillTree wrote, whose maker nothing tells,
    each map somebody wrote in, which goes with the old tree, and, with `beside`, each changed page."""
    from .position import is_map_dir, map_changed
    if not (root / TREE_FILE).is_file():
        return [], []
    now = standing(root, also=_broken_off(root))
    own = {i for rel in ours if (i := _file_id(root / rel))}
    refused, changed = [], False
    aside = [root / rel for rel in sorted(ours) if rel.endswith("/SKILL.md") and is_map_dir((root / rel).parent) and map_changed((root / rel).parent)]
    for p in _folders(SkillTree.load_written(root / TREE_FILE), root):
        md, how = p.skill_folder / "SKILL.md", now.pages.get(key_of(p, root))
        if not md.is_file():
            continue
        page = Skill.read(p.skill_folder, errors="replace")
        words = said(page, p.node)
        new = pages.get(md.relative_to(root).as_posix())
        if new is not None and md.read_bytes() == new.encode("utf-8"):
            continue
        src = Path(p.node.skill_src) / "SKILL.md" if p.node.skill_src else None
        if how != CHANGED and new is not None and (words, described(page)) == (
                said(Skill.parse(new), p.node), described(Skill.parse(new))):
            continue                                      # the new page says it too
        if words and src is not None and (not src.is_file() or _file_id(src) in own):
            refused.append(f"{md} may be the only place its words stand: move it away, or give the tree a new folder")
        elif how == CHANGED:
            if beside:
                aside.append(md)
                continue
            refused.append(f"{md} was changed by hand: take the change over into " + (
                f"{src}" if src else "a skill of its own, or its description into the manifest") + ", then delete that page")
            changed = True
        elif how == UNKNOWN:
            aside.append(md)
    if now.manifest and json.loads((root / TREE_FILE).read_text(encoding="utf-8")) != json.loads(manifest):
        if now.manifest == CHANGED and not beside:
            changed = True
            refused.append(f"{root / TREE_FILE} was changed by hand: take the change over into the manifest the tree is made "
                           "from, or give the tree a new folder")
        else:
            aside.append(root / TREE_FILE)
    if changed:
        refused.append("this may also be the work of an older SkillTree, one before 1.7.1, in this tree: nothing tells it from "
                       "yours. To go on with all of it kept, `skilltree build` with --keep-mine-beside, or `materialize` with "
                       f"`keep_changed=True`, copies each changed file into {root / KEPT} first and names it")
    return refused, aside


def _broken_off(root: Path) -> list[str]:
    """The sums of what a writing broken off had begun to write."""
    try:
        return list(json.loads((root / WRITING).read_text(encoding="utf-8")).get("sums") or ())
    except (OSError, ValueError, AttributeError):
        return []


def _ask(tree: SkillTree, root: Path, overwrite: bool, localize: bool, beside: bool) -> tuple[list[Path], list[str]]:
    """Refuse, before anything is changed, to write a tree where something of a person's would be lost by it; else give
    what is to be copied aside first, and the rows a `fold` put there that the new tree does not hold, which only the manifest
    standing there tells of."""
    root = Path(os.path.abspath(root))
    if root.is_symlink():
        raise Refused(f"{root} is a link to {os.readlink(root)}: name the folder itself, and nothing was changed")
    if not root.is_dir():
        if root.exists():
            raise Refused(f"{root} is not a folder")
        return [], []
    ours = _standing(root)
    if overwrite and (theirs := _strangers(root, ours)):
        named = ", ".join(theirs[:5]) + (f" and {len(theirs) - 5} more" if len(theirs) > 5 else "")
        raise Refused(f"the tree is not written at {root}, and nothing there was changed: it holds {named}, which SkillTree "
                      "did not write. Give the tree a new folder, or move them away; from Python, `in_place=True` writes "
                      "the tree among them")
    pages = {(p.skill_folder / "SKILL.md").relative_to(root).as_posix(): _page(p, localize).text()
             for p in _folders(tree, root)}
    refused, aside = _changed_there(root, ours, pages, json.dumps(tree.to_manifest(relative_to=root)), beside)
    if not refused:                               # asked again by the writer; here before anything is copied aside
        refused = _in_the_way(root, {**pages, TREE_FILE: ""} if TREE_FILE not in ours else pages, ours, [], tree)
    if refused:
        raise Refused(f"the tree is not written at {root}, and nothing there was changed: " + "; ".join(refused))
    return aside, only_folded(root, standing(root, also=_broken_off(root)), tree) if (root / TREE_FILE).is_file() else []


def _link_on(root: Path, rel: str) -> Path | None:
    """The first link on the way from `root` to a file below it, the file itself among them."""
    at = root
    for part in Path(rel).parts:
        at = at / part
        if at.is_symlink():
            return at
    return None


def _file_id(path: Path) -> tuple[int, int] | None:
    try:
        st = os.lstat(path)
    except OSError:
        return None
    return st.st_dev, st.st_ino


def _in_the_way(root: Path, pages: dict[str, str], ours: set[str], keep: list[str], tree: SkillTree) -> list[str]:
    """Why the tree cannot be written over what stands at `root`, a line for each reason; empty when it can."""
    from .cohere import JOURNAL, _stacked
    out = []
    own = {i for rel in ours if (i := _file_id(root / rel))}
    for rel, text in pages.items():
        path = root / rel
        if _under(rel, keep):
            out.append(f"{rel} lies under a name `keep` gives")
        elif (link := _link_on(root, rel)):
            out.append(f"{link} is a link, and nothing is written through one")
        elif (stop := next((d for d in path.relative_to(root).parents if (root / d).exists() and not (root / d).is_dir()), None)):
            out.append(f"{root / stop} is a file where the tree has a folder")
        elif path.is_dir():
            out.append(f"{path} is a folder where the tree has a file")
        elif path.exists() and rel not in ours and _file_id(path) not in own and path.read_bytes() != text.encode("utf-8"):
            out.append(f"{path} is not this tree's: move it away, or give the node another name")
    for n in tree.root.walk():
        if n.skill_src and _file_id(Path(n.skill_src) / "SKILL.md") in own:
            out.append(f"the node {skill_name(n)!r} is made from {n.skill_src}, a page of the tree standing there: "
                       "`emit` writes a tree again from its own pages")
    for j in [root / JOURNAL, *_stacked(root)]:
        try:
            moved = j.is_file() and any(e.get("op") in ("move", "desymlink") for e in json.loads(j.read_text(encoding="utf-8")))
        except (ValueError, AttributeError, TypeError):
            moved = True
        if moved:
            out.append(f"{j} says that skills were moved into this tree, so its pages may be the only ones: `skilltree "
                       "unemit` moves them back, or delete that file when their sources stand elsewhere")
    return out


def _part(path: Path) -> Path:
    """Where a file is written before it is moved to its place."""
    return path.with_name(f"{path.name}.skilltree-part")


def _put(path: Path, text: str) -> None:
    """Write a file whole: beside its place first, then moved there, so a run broken off leaves the old one or the new."""
    path.parent.mkdir(parents=True, exist_ok=True)
    part = _part(path)
    with open(part, "w", encoding="utf-8", newline="") as fh:
        fh.write(text)
    os.replace(part, path)


def _rewrite(tree: SkillTree, root: Path, keep, localize: bool, record: bool) -> None:
    """Write the tree over the one standing at `root`: every folder that remains stays the folder it was, and only what
    SkillTree wrote is replaced or taken away. Everything is asked before anything is changed; the new pages are written,
    then the manifest, and what is gone goes last, so a run broken off at any point is finished by the next. `record` says
    whether what was written is recorded (`wrote.py`); a record standing there is always kept true."""
    root = Path(os.path.abspath(root))
    if root.exists() and not root.is_dir():
        raise Refused(f"{root} is not a folder")
    keep = _by_name(keep)
    pages = {(p.skill_folder / "SKILL.md").relative_to(root).as_posix(): _page(p, localize).text()
             for p in _folders(tree, root)}
    ours = _standing(root)
    refused = _in_the_way(root, {**pages, TREE_FILE: ""} if TREE_FILE not in ours else pages, ours, keep, tree)
    if refused:
        raise Refused(f"the tree is not written at {root}, and nothing there was changed: " + "; ".join(refused))
    manifest = json.dumps(tree.to_manifest(relative_to=root), indent=2)
    record = record or (root / WROTE).is_file()
    _put(root / WRITING, json.dumps({"files": sorted(ours | set(pages) | {TREE_FILE}), "sums": sorted(
        digest(text.encode("utf-8")) for text in [*pages.values(), manifest])}, indent=2) + "\n")
    for rel, text in pages.items():
        _put(root / rel, text)
    _put(root / TREE_FILE, manifest)
    if record:
        write_record(root, {key_of(p, root): entry((p.skill_folder / "SKILL.md").read_bytes()) for p in _folders(tree, root)},
                     digest(manifest.encode("utf-8")))
    new = {_file_id(root / rel) for rel in [*pages, TREE_FILE, WROTE]}
    for rel in sorted(ours):
        path = root / rel
        if _under(rel, keep) or _link_on(root, rel):
            continue
        _part(path).unlink(missing_ok=True)               # what a writing broken off left beside a page
        if path.is_file() and _file_id(path) not in new:
            path.unlink()
        if path.exists() or not path.parent.is_dir():
            continue
        for d in path.parents:
            if d == root or _under(d.relative_to(root).as_posix(), keep) or any(d.iterdir()):
                break
            d.rmdir()
    (root / WRITING).unlink()


def materialize(tree: SkillTree, root: str | Path, *, overwrite: bool = True, coords: bool = False, base: str = "0",
                localize: bool = False, in_place: bool = False, keep=(), keep_changed: bool = False) -> Path:
    """Write the tree as nested dirs. Breadcrumbs are PORTABLE by default (relative to each
    node's folder — no machine's path in any file); `localize=True` writes them absolute.

    `root` is a folder that is new or empty, or that holds a tree SkillTree wrote and nothing else: that tree is replaced
    (`overwrite`; without it the pages it had beyond the new tree's stay). A folder that holds anything SkillTree did not
    write, a page or a manifest changed by hand since, a page whose words stand nowhere else, and a link in the folder's
    place are refused with a `ValueError` that names them, before anything changes: no call empties a folder of a person's.
    A tree an older SkillTree wrote does not say what was changed in it: what may be someone's is copied into its
    `.skilltree-kept` first, and a warning names it; so is the tree's own manifest where a `fold` put a row there that the new
    tree does not hold. With `keep_changed=True` so is each page and manifest changed by hand, in
    place of the refusal; every other refusal stands.

    With `in_place=True` the tree is written among whatever stands there: each page is written again from its node's
    skill, whole. One somebody changed, and a map somebody wrote in, is written over or taken away with no copy and no word.
    That is meant so: this form is for a program that keeps the skills itself, and such a program asks `written(root)` first,
    which names every page changed since. What is taken away, last, is only what SkillTree wrote for the tree that stood there.
    A file it did not write stays; under a name in `keep` — paths below `root` — nothing is written or taken away. A tree that would
    need a place such a file has is refused with a `ValueError` before anything changes.

    Either way every folder the tree still has stays the same folder."""
    root = Path(root)
    if keep and not in_place:
        raise ValueError("keep goes with in_place=True: without it a folder that holds anything to keep is refused")
    if keep_changed and in_place:
        raise ValueError("keep_changed goes without in_place: written in place, a tree is not asked about")
    if coords:
        assign_coords(tree.root, base)            # address every node before writing
    pathless = pathless_rows(tree)
    if pathless:                                  # refused before the folder is removed or anything is written
        raise ValueError(f"{'; '.join(pathless)} — holds no `skill_path`; give each row the path it points at, or "
                         "remove it from the manifest")
    aside, folded = ([], []) if in_place else _ask(tree, root, overwrite, localize, keep_changed)
    manifest = Path(os.path.abspath(root)) / TREE_FILE
    if (into := set_aside(root, aside + ([manifest] if folded and manifest not in aside else []))):
        from .position import is_map_dir
        rel = lambda files: ", ".join(Path(os.path.relpath(a, root)).as_posix() for a in files)
        if (maps := [a for a in aside if is_map_dir(a.parent)]):
            warnings.warn(f"someone wrote in a map of the tree at {root}, and the maps go with the old tree: {rel(maps)} kept in {into}", stacklevel=2)
        if (pages := [a for a in aside if a not in maps]):
            warnings.warn(("" if keep_changed else f"an older SkillTree wrote the tree at {root}, so nothing tells what of it "
                           "someone changed: ") + f"{rel(pages)} kept in {into}", stacklevel=2)
        if folded:
            warnings.warn(f"not in the manifest this tree is written from, though the tree held it: {', '.join(folded)}. The tree's "
                          f"own manifest, which has it, is kept in {into / TREE_FILE}; `fold` it again, or copy it into the manifest you build "
                          "from, to have it in the tree", stacklevel=2)
    if in_place or overwrite:                     # one writer: what is taken away is taken file by file, each SkillTree's
        _rewrite(tree, root, keep, localize, record=not in_place)
        return root
    root.mkdir(parents=True, exist_ok=True)
    for place in _folders(tree, root):            # root node's dir IS the tree root; a child's stands beside its .claude
        _page(place, localize).write(place.skill_folder)
    tree.save(root / TREE_FILE)
    note(root, tree, Standing(record={"folded": []}))
    return root
