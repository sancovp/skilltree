"""What SkillTree wrote in a tree in folders, and what someone changed there since.

A tree holds `.skilltree-wrote.json`: for each node, by its folder, the sum of its page as SkillTree wrote it and the
description it gave it, and the sum of the manifest. So a page or a manifest someone changed is known by itself, whatever
became of the skill it was made from. It names each row a `fold` put on a node, which the manifest the tree is built from
does not know of. A step that keeps a changed page's words leaves the page marked as changed. A tree an
older SkillTree wrote has no such file: what differs from what this version would write there may be someone's, so it is
never the ground for stopping a step, and it is copied aside before it is written over.

A program asks all this with one call, `written(root)`.
"""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
from typing import NamedTuple

from .model import TREE_FILE, Placed, SkillTree, TreeNode, compose_summary, node_skills_dir, placed, row_path, skill_name
from .skill import Skill

WROTE = ".skilltree-wrote.json"
KEPT = ".skilltree-kept"          # what is copied out of the way before SkillTree writes over it or takes it away
CHANGED, UNKNOWN = "changed by hand", "not known"      # in place of a sum: someone's since; an older SkillTree's

LEAF = "_(leaf — this is an actual skill.)_"
_STUB = re.compile(r"SkillTree \S+ node `[^`]*`\.")
# the form of a description SkillTree composes from a node's children, whole; one word more and it is someone's
_COMPOSED = re.compile(r"opens to \d+ branch\(es\): (\(none\)|[^()]+ \(\w+\)(, [^()]+ \(\w+\))*)|"
                       r"\(synthesized root over a bare forest of \d+\)")


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def described(skill: Skill) -> str:
    """A page's description without its node's address, on one line."""
    return " ".join(re.sub(r"^\[[\d.]+\]\s*", "", skill.description or "").split())


def _ours(node: TreeNode) -> tuple[str, ...]:
    """Every description SkillTree itself gives this very node when its manifest gives it none."""
    return compose_summary(node), f"{node.kind} node {node.name}", f"{node.kind} node {node.name} in a SkillTree."


def description_of(skill: Skill, node: TreeNode | None = None) -> str:
    """A page's description, empty for one in the form SkillTree composes from a node's children and, with the node given,
    for the words it has for that very node."""
    text = described(skill)
    return "" if (node is not None and text in _ours(node)) or _COMPOSED.fullmatch(text) else text


def numbered(skill: Skill) -> bool:
    """Whether a page's version is the one SkillTree numbered it with, which its name ends in."""
    return skill.version is not None and (skill.name or "").endswith(f"-v{skill.version}")


def said(skill: Skill, node: TreeNode) -> str:
    """What someone wrote in a page: its description, its other fields but the name and SkillTree's version, the remarks in
    its head, and its body without what SkillTree puts into one. Empty for a page SkillTree wrote whole."""
    from .cohere import _strip_generated
    body = "\n".join(ln for ln in _strip_generated(skill.body, node).splitlines() if ln.strip() != LEAF).strip()
    ours = ("name", "description") + (("version",) if numbered(skill) else ())
    fields = "".join(skill.raw(k) or "" for k in skill.keys() if k not in ours) + skill.remarks()
    return "\n".join([description_of(skill, node), fields, "" if _STUB.fullmatch(body) else body]).strip()


def read(root: Path) -> dict | None:
    """What the tree's own record says; None where it has none that can be read."""
    try:
        rec = json.loads((root / WROTE).read_text(encoding="utf-8"))
        return rec if isinstance(rec["pages"], dict) and all(isinstance(e, dict) for e in rec["pages"].values()) else None
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return None


@dataclass
class Standing:
    """A tree as it stands: its record, and each page and the manifest that is not as SkillTree wrote it, with whether that
    is known (`CHANGED`) or only possible (`UNKNOWN`)."""
    record: dict | None = None
    pages: dict[str, str] = field(default_factory=dict)
    manifest: str | None = None
    also: frozenset[str] = frozenset()                   # sums a writing broken off had named as its own


def key_of(place: Placed, root: Path) -> str:
    return Path(os.path.relpath(place.folder, root)).as_posix()


def standing(root: str | Path, also=()) -> Standing:
    """What of the tree at `root` is not as SkillTree wrote it."""
    root = Path(root)
    now = Standing(record=read(root), also=frozenset(also))
    if not (root / TREE_FILE).is_file():
        return now
    rec = now.record or {}
    held = rec.get("manifest")
    if digest((root / TREE_FILE).read_bytes()) not in {held, *now.also}:
        now.manifest = CHANGED if held not in (None, UNKNOWN) else UNKNOWN
    for p in placed(SkillTree.load_written(root / TREE_FILE), root):
        md = p.skill_folder / "SKILL.md"
        if not md.is_file():
            continue
        key = key_of(p, root)
        held = rec.get("pages", {}).get(key, {}).get("sum") if now.record else UNKNOWN
        if held == UNKNOWN:
            if not _as_made(p):
                now.pages[key] = UNKNOWN
        elif digest(md.read_bytes()) not in {held, *now.also}:
            now.pages[key] = CHANGED
    return now


def _as_made(place: Placed) -> bool:
    """Whether a page says what this version would write there: its skill's words, under its node's description or the very
    one SkillTree composes for it now. A summary of other children than it has may be someone's."""
    from .materialize import _page
    page, node = Skill.read(place.skill_folder, errors="replace"), place.node
    given = {" ".join((node.description or "").split())} if node.description else set(_ours(node))
    return said(page, node) == said(_page(place), node) and described(page) in given


def entry(text: bytes) -> dict:
    """A page's part of the record: its sum, and the description SkillTree gave it."""
    return {"sum": digest(text), "description": described(Skill.parse(text.decode("utf-8", "replace")))}


def note(root: str | Path, tree: SkillTree, was: Standing, row: tuple[str, str, str] | None = None) -> None:
    """Record the tree as a step left it. A page or a manifest that was not as SkillTree wrote it before the step holds
    someone's words still, and stays marked so; with it stays the description SkillTree had given the page, none where that is
    not known, until the one someone wrote stands in the node: so a later step still sees that it is theirs. `row` is the row the
    step put on a node: the node's folder, the row's kind and its name."""
    root, before = Path(root), (was.record or {}).get("pages", {})
    pages = {}
    for p in placed(SkillTree(tree.root), root):
        md, key = p.skill_folder / "SKILL.md", key_of(p, root)
        if not md.is_file():
            continue
        pages[key] = entry(md.read_bytes())
        if key in was.pages:
            pages[key]["sum"] = was.pages[key]
            if pages[key]["description"] != " ".join((p.node.description or "").split()):
                pages[key]["description"] = before.get(key, {}).get("description")
    folded = folded_in(was.record)
    if row is not None and folded is not None and list(row) not in folded:
        folded = [*folded, list(row)]
    write(root, pages, was.manifest or digest((root / TREE_FILE).read_bytes()), folded)


def write(root: Path, pages: dict[str, dict], manifest: str, folded: list | None = ()) -> None:
    """Write the record. `folded` names the rows put on a node since the tree was written; None, where an older SkillTree's
    record did not say, is left unsaid."""
    new = root / (WROTE + ".new")
    said_so = {} if folded is None else {"folded": list(folded)}
    new.write_text(json.dumps({"pages": pages, "manifest": manifest, **said_so}, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    os.replace(new, root / WROTE)


def folded_in(record: dict | None) -> list | None:
    """The rows a record names as put on a node by a `fold`; None where it does not say, an older SkillTree's."""
    named = (record or {}).get("folded")
    return named if isinstance(named, list) else None


def only_folded(root: Path, now: Standing, new: SkillTree) -> list[str]:
    """The rows a `fold` put on a node of the tree at `root` that `new` does not hold as they are, a few words for each. Where
    the record does not say which rows those are, every row that `new` does not hold counts."""
    if now.record is None:
        return []
    named = folded_in(now.record)

    def rows(tree: SkillTree) -> dict[tuple[str, str, str], tuple[str, dict]]:
        return {(key_of(p, root), kind, str(r.get("name"))): (skill_name(p.node), {
                    **r, "skill_path": os.path.realpath(p.skill_folder / (row_path(r) or ""))})
                for p in placed(SkillTree(tree.root), root) for kind, held in p.node.rows.items() for r in held}
    there, then = rows(SkillTree.load_written(root / TREE_FILE)), rows(new)
    return [f"the row {at[2]!r} on {node!r}" for at, (node, r) in there.items()
            if (named is None or list(at) in named) and then.get(at, (None, None))[1] != r]


def free_place(root: str | Path) -> Path:
    """The next folder below `root`'s `.skilltree-kept` that is not there yet."""
    return next(d for n in range(1, 10**6) if not (d := Path(root) / KEPT / str(n)).exists())


def set_aside(root: str | Path, paths, moved=frozenset()) -> Path | None:
    """Put each path into a new folder below `root`'s `.skilltree-kept`, at the path it had: copied, or moved when it is
    one of `moved`. That folder, or None for nothing to keep."""
    root, paths = Path(root), list(dict.fromkeys(paths))
    if not paths:
        return None
    into = free_place(root)
    for p in paths:
        to = into / os.path.relpath(p, root)
        to.parent.mkdir(parents=True, exist_ok=True)
        if p in moved:
            shutil.move(str(p), str(to))
        else:
            shutil.copy2(p, to, follow_symlinks=False)
    return into


def own_versions(folder: Path, name: str, versioned: bool = True) -> list[Path]:
    """The pages of a node's skill, in all its versions, whose `version` somebody wrote and SkillTree's number is about to
    take the place of. `folder` is the node's, `name` its name; a node with no versions keeps an author's own."""
    from .cohere import _skill_dirs_in, folder_identity
    if not versioned or not node_skills_dir(folder).is_dir():
        return []
    pages = [(d, Skill.read(d, errors="replace")) for d in _skill_dirs_in(folder) if folder_identity(d)[1] == name]
    return [d / "SKILL.md" for d, page in pages if "version" in page.keys() and not numbered(page)]


def _written_among(at: Path, stood: Placed, how: str) -> bool:
    """Whether somebody's line stands among those SkillTree writes at a page's end, where writing them again drops it: any
    line that is not SkillTree's own on a page known to be changed; on one that only may be, a breadcrumb or a row under a
    name the node does not have."""
    from .cohere import _CRUMB_LINE, _strip_generated, _tail
    from .materialize import _page
    body = Skill.read(at, errors="replace").body
    dropped = Counter(ln for ln in body.splitlines() if ln.strip() and ln.strip() != LEAF)
    dropped -= Counter(_strip_generated(body, stood.node).splitlines())
    ours = {ln for form in (False, True) for text in (_page(stood, form).body, _tail(stood.node, stood.folder, form)) for ln in text.splitlines()}
    theirs = [ln for ln in dropped if ln not in ours]
    if how == CHANGED:
        return bool(theirs)

    def name(ln: str) -> str | None:
        return ln[2:].split(" (")[0] if _CRUMB_LINE.match(ln) else ln.split("|")[1].strip() if ln.startswith("| ") else None
    return any(name(ln) not in {None, *map(name, ours)} for ln in theirs)


def take_in(root: str | Path, tree: SkillTree, was: Standing, only: TreeNode | None = None, also=()) -> tuple[list[str], list[str]]:
    """Before pages are written again: a description someone changed in a page is taken into its node, so it stands in the
    manifest and in every page written after. Where the manifest's was changed too, the manifest's is written and the page
    copied aside; so is a page whose name was changed, since the name is its node's address, one whose version somebody wrote
    over SkillTree's number, and one with a line of somebody's among those SkillTree writes. `also` names more to copy, `only` the one node a step writes; in
    a tree with no record every node is asked, since the step begins the record and after it nothing tells which of a page
    and the manifest is the newer. Gives back the pages whose description was taken in, and the copies."""
    from .cohere import _skill_dirs_in, folder_identity
    root, taken, aside = Path(root), [], list(also)
    there = {key_of(p, root): p for p in placed(SkillTree.load_written(root / TREE_FILE), root)}
    for p in placed(SkillTree(tree.root), root):
        if (only is not None and was.record is not None and p.node is not only) or not node_skills_dir(p.folder).is_dir():
            continue
        at = p.skill_folder if (p.skill_folder / "SKILL.md").is_file() else next(
            (d for d in _skill_dirs_in(p.folder) if folder_identity(d)[1] == p.node.name), None)
        if at is None:
            continue
        page = Skill.read(at, errors="replace")
        aside += own_versions(p.folder, p.node.name, bool(p.node.versions)) if only is None else [
            md for md in own_versions(p.folder, p.node.name, bool(p.node.versions)) if md.parent == at]
        before, how = there.get(key_of(p, root)), was.pages.get(key_of(p, root), UNKNOWN if was.record is None else None)
        if page.name and page.name != at.name or how and before and _written_among(at, before, how):
            aside.append(at / "SKILL.md")
        given = (was.record or {}).get("pages", {}).get(key_of(p, root), {}).get("description")
        new, now, stood_node = described(page), " ".join((p.node.description or "").split()), before.node if before else p.node
        if not new or new == now or new == given:
            continue
        if given is None and not description_of(page, stood_node):
            if new not in _ours(stood_node):                  # a summary in our form, and not this node's
                aside.append(at / "SKILL.md")
            continue
        if given is not None and now and now != given:
            aside.append(at / "SKILL.md")                 # changed in both places
            continue
        if given is None and now:                         # an older tree: which of the two is newer is all there is
            if (at / "SKILL.md").stat().st_mtime_ns <= (root / TREE_FILE).stat().st_mtime_ns:
                aside.append(at / "SKILL.md")
                continue
            aside.append(root / TREE_FILE)
        p.node.description = new
        taken.append(str(at / "SKILL.md"))
    into = set_aside(root, aside)
    return taken, [str(into / os.path.relpath(a, root)) for a in dict.fromkeys(aside)]


class Written(NamedTuple):
    """One file SkillTree wrote in a tree, as it stands now."""
    path: Path
    how: str                          # AS_WRITTEN; CHANGED, by hand or by an older SkillTree; UNKNOWN, where no record tells
    node: str | None                  # the node's folder below the tree's, `.` for the root; None for the manifest
    given: str | None = None          # the description SkillTree gave the page, None where that is not known
    description: str | None = None    # the one the page holds now


AS_WRITTEN = "as written"


def written(root: str | Path) -> list[Written]:
    """What SkillTree wrote in the tree at `root`, and what somebody changed since: its manifest, then each node's page, the
    root's first. Empty where no tree in folders stands. An older SkillTree, one before 1.7.1, at work in the tree leaves the
    record as it was, so what it wrote counts as changed too."""
    root = Path(root)
    if not (root / TREE_FILE).is_file():
        return []
    now = standing(root)
    told = (now.record or {}).get("pages", {})
    out = [Written(root / TREE_FILE, now.manifest or AS_WRITTEN, None)]
    for p in placed(SkillTree.load_written(root / TREE_FILE), root):
        md, key = p.skill_folder / "SKILL.md", key_of(p, root)
        if md.is_file():
            out.append(Written(md, now.pages.get(key, AS_WRITTEN), key, told.get(key, {}).get("description"),
                               described(Skill.read(p.skill_folder, errors="replace"))))
    return out
