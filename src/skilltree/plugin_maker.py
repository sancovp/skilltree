"""plugin_maker.py — the base plugin maker: skills, or a tree of them, packed into a folder Claude Code installs.

`make_plugin` makes a Claude Code plugin as `claude_plugin.py` reads one. A plain skill is copied whole into
`skills/<its folder's name>/`. A tree — a mask, or a tree in folders — is packed as one skill, its root, with the tree in
folders inside that skill's own folder, so Claude Code lists the root alone and the agent goes down by Reads of the
breadcrumbs, every path beneath `${CLAUDE_SKILL_DIR}`, which Claude Code fills in where the plugin is installed. The
manifest is written at `.claude-plugin/plugin.json`. The whole is made in a folder beside the target, read there through
the plugin detector, and put in place only when Claude Code's validator refuses nothing of it.

It packs skills, and carries whatever else a layer above hands it (`parts`) without reading it, so a layer that needs a
plugin of its own wraps this one and adds its own parts. It lists and publishes nothing.
"""
from __future__ import annotations

import copy
import hashlib
import json
import os
import shutil
import tempfile
from collections.abc import Iterable, Mapping
from pathlib import Path

from .claude_plugin import MANIFEST, read_plugin
from .detect import Problem
from .model import (MASK_FILE, TREE_FILE, ManifestError, SkillTree, TreeNode, assign_coords, is_row_name, newest,
                    node_skills_dir, row_path, skill_name, version_identity)
from .skill import SKILL_FILE, Skill, _read_scalar

RECORD = ".skilltree-plugin.json"            # at the plugin's root: every file the maker wrote there, with its checksum
SKILL_DIR = "${CLAUDE_SKILL_DIR}"            # Claude Code puts the skill's own folder here when it loads the skill
_LEFT_OUT = shutil.ignore_patterns("__pycache__", "*.pyc", ".DS_Store", ".git")


class _Refused(ValueError):
    """What keeps a plugin from being made; the target was not touched."""


def make_plugin(source, out: str | Path, *, name: str, version: str, description: str, author: str | dict | None = None,
                fields: Mapping | None = None, parts: Mapping | None = None) -> dict:
    """Pack `source` into the Claude Code plugin `out`.

    source       a masked folder, a tree in folders, a folder of skills (its `.claude/skills`, or the folder holding them
                 directly), one skill's folder, or a list of any of these. A folder of skills with no tree over it is packed as
                 it is, each skill listed by itself
    author       a name, or a mapping with a `name` and, when wanted, an `email` and a `url`
    fields       any further keys of `plugin.json`, written as given
    parts        what a layer above adds: a path inside the plugin → its text, its bytes, or a `Path` whose file or folder
                 is copied there

    Gives `ok`; `plugin`, the folder; `skills`, the name of each skill Claude Code lists; `files`, every file written;
    `kept`, every file that was there and is not the maker's; `hidden`, every file of a skill or a part whose name, or a folder of it, begins with a dot, since a whole folder goes along; `findings`, what the plugin detector says; and `checked`,
    False when Claude Code's validator could not be asked (its warning is then among the findings). Refused with an
    `error`, the target left as it was: a source with no skill, or one that would not load; two skills of one name; a
    part on a path already taken or outside the plugin; a plugin Claude Code's validator refuses; and a target that
    holds a file this maker did not write, or one it wrote that was changed since, where the plugin needs its path. A
    target it made before is made again: its own files replaced or removed, every other file kept."""
    target = Path(os.path.abspath(Path(out).expanduser()))
    try:
        manifest = _manifest(name, version, description, author, fields)
        target.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(prefix=f".{target.name}-", dir=target.parent) as made_in:
            staged = Path(made_in).resolve() / target.name
            staged.mkdir()
            skills = _pack(source, staged, target)
            _write(staged / MANIFEST, json.dumps(manifest, indent=2, ensure_ascii=False) + "\n")
            _add_parts(staged, parts or {})
            files = _files(staged)
            kept, gone = _against(target, staged, files)
            for rel in kept:                             # what stays there is a part of the plugin, so it is read with it
                (staged / rel).parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(target / rel, staged / rel)
            found, checked = _read(staged, target, name, skills)
            if any(p.level == "error" for p in found):
                said = "; ".join(p.detail for p in found if p.level == "error")
                return {"ok": False, "error": f"Claude Code's validator refuses the plugin: {said}", "findings": found,
                        "checked": checked}
            _put(staged, target, files, gone)
    except (_Refused, ManifestError) as exc:
        return {"ok": False, "error": str(exc), "findings": [], "checked": False}
    return {"ok": True, "plugin": str(target), "name": name, "version": version, "skills": skills,
            "files": sorted(files), "kept": kept, "hidden": _hidden(files), "findings": found, "checked": checked}


# ── the manifest and the parts ────────────────────────────────────────────────
def _manifest(name, version, description, author, fields) -> dict:
    """`plugin.json`, its own four keys first."""
    if not is_row_name(name) or any(c.isspace() for c in name):
        raise _Refused(f"{name!r} is no plugin's name: it is one word with no slash and no space, as `my-plugin`")
    for key, value in (("version", version), ("description", description)):
        if not (isinstance(value, str) and value.strip()):
            raise _Refused(f"a plugin needs a {key}, a line of text")
    if author and not isinstance(author, (str, Mapping)):
        raise _Refused(f"the author {author!r} is neither a name nor a mapping that holds one")
    out = {"name": name, "version": version, "description": description}
    if author:
        out["author"] = {"name": author} if isinstance(author, str) else dict(author)
    twice = sorted({"name", "version", "description", "author"} & set(fields or {}))
    if twice:
        raise _Refused(f"`fields` gives {', '.join(twice)}, which the maker takes by name")
    return {**out, **(fields or {})}


def _write(path: Path, content: str | bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(content.encode("utf-8") if isinstance(content, str) else content)


def _add_parts(staged: Path, parts: Mapping) -> None:
    """Put each part a layer above hands in at its path, never outside the plugin and never over anything there."""
    for rel, given in parts.items():
        at = Path(os.path.normpath(rel))
        if at.is_absolute() or at.parts[:1] in ((), ("..",)):
            raise _Refused(f"the part {str(rel)!r} is not a path inside the plugin")
        if isinstance(given, (str, bytes)):
            made = [(at, None, given)]
        elif Path(given).is_dir():
            _closed(Path(given))
            made = [(at / f.relative_to(given), f, None) for f in _held(Path(given))]
        elif Path(given).is_file():
            made = [(at, Path(given), None)]
        else:
            raise _Refused(f"the part {str(rel)!r} is made from {given}, which does not exist")
        for to, src, content in made:
            dst = staged / to
            if to.as_posix() == RECORD or dst.exists() or any(d.is_file() for d in dst.parents):
                raise _Refused(f"the part {to.as_posix()!r} is on a path the plugin already has")
            if src is None:
                _write(dst, content)
            else:
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src, dst)


def _held(folder: Path) -> list[Path]:
    """Every file under a folder that a plugin carries: no cache of a program or a machine, no repository."""
    out = []
    for where, dirs, names in os.walk(folder, followlinks=True):
        out_of = _LEFT_OUT(where, dirs + names)
        dirs[:] = sorted(d for d in dirs if d not in out_of)
        out += [Path(where) / n for n in sorted(names) if n not in out_of]
    return out


# ── the skills ────────────────────────────────────────────────────────────────
def _pack(source, staged: Path, target: Path) -> list[str]:
    """Copy every skill of `source` into the plugin; the name of each one Claude Code will list."""
    given = [source] if isinstance(source, (str, os.PathLike)) else list(source) if isinstance(source, Iterable) else []
    if not given:
        raise _Refused("nothing to pack: name a folder of skills, a tree or a skill")
    names: list[str] = []
    for one in given:
        folder = Path(os.path.abspath(Path(one).expanduser()))
        if not folder.is_dir():
            raise _Refused(f"{folder} is not a folder")
        tree = _tree_of(folder)
        for held in ([tree] if tree is not None else _skills_from(folder)):
            for src in [d for _, d, _ in _sources(*held)] + _targets(*held) if tree is not None else [held]:
                if target == src or src in target.parents:
                    raise _Refused(f"{target} is inside {src}, which it would hold: put the plugin elsewhere")
                _closed(src)
            ident = skill_name(_addressed(held[0]).root) if tree is not None else held.name
            if ident in names:
                raise _Refused(f"two skills are named {ident!r}, and a plugin holds one folder for each name")
            names.append(ident)
            if tree is not None:
                _pack_tree(*held, staged / "skills" / ident)
            else:
                _loads(held)
                shutil.copytree(held, staged / "skills" / ident, ignore=_LEFT_OUT)
    return names


def _loads(skill: Path) -> None:
    if not (skill / SKILL_FILE).is_file():
        raise _Refused(f"{skill} holds no {SKILL_FILE}")
    problems = Skill.read(skill, errors="replace").problems()
    if problems:
        raise _Refused(f"the skill {skill} would not load: {'; '.join(problems)}")


def _left_out(rel: Path) -> bool:
    """Whether a path goes through what no copy carries."""
    return any(_LEFT_OUT("", [part]) for part in rel.parts)


def _closed(folder: Path) -> None:
    """Refuse a folder holding a link that leads out of it, or to nothing, or into what no copy carries, or to a folder
    with such a link of its own, which could lead round for ever: a copy holds what a link leads to, and a plugin is given to others."""
    top = folder.resolve()
    for where, dirs, names in os.walk(folder):
        out_of = _LEFT_OUT(where, dirs + names)
        for name in dirs + names:
            link = Path(where) / name
            if name in out_of or not link.is_symlink():
                continue
            to = link.resolve()
            if not to.exists() or top not in to.parents or _left_out(to.relative_to(top)) or (
                    to.is_dir() and any(p.is_symlink() and p.is_dir() for p in to.rglob("*"))):
                raise _Refused(f"{link} is a link to {os.readlink(link)}, and a plugin takes only what is in {folder} itself: "
                               "put the file there in the link's place, or take the link away")
        dirs[:] = [d for d in dirs if d not in out_of]


def _tree_of(folder: Path) -> tuple[SkillTree, Path] | None:
    """The tree a folder holds and the folder it stands in: its `skilltree.json`, else its mask, else None."""
    from .mask import load_mask
    if (folder / TREE_FILE).is_file():
        return SkillTree.load(folder / TREE_FILE), folder
    at = next((d for d in (folder, folder / ".claude") if (d / MASK_FILE).is_file()), None)
    return (load_mask(at), at) if at is not None else None


def _skills_from(folder: Path) -> list[Path]:
    """The skill folders a folder gives: itself, else those of its `.claude/skills`, else those it holds directly."""
    from .position import is_map_dir
    if (folder / SKILL_FILE).is_file():
        return [folder]
    for sk in (node_skills_dir(folder), folder):
        found = sorted(d for d in sk.iterdir() if (d / SKILL_FILE).is_file() and not is_map_dir(d)) if sk.is_dir() else []
        if found:
            return found
    raise _Refused(f"{folder} holds no skill to pack: a skill is a folder with a {SKILL_FILE}, in the folder's "
                   "`.claude/skills` or directly in it")


# ── a tree, packed as its root's skill ────────────────────────────────────────
def _walk(node: TreeNode, folder: Path):
    """Each node with its folder in a tree in folders standing at `folder`."""
    yield node, folder
    for c in node.children:
        yield from _walk(c, folder / c.name)


def _addressed(tree: SkillTree) -> SkillTree:
    """A copy of the tree in the folder form, every node with its coordinate, a tree written with none given them."""
    return SkillTree(assign_coords(copy.deepcopy(tree.root)))


def _sources(tree: SkillTree, at: Path) -> list[tuple[TreeNode, Path, int | None]]:
    """Every skill folder a tree holds, where it stands: (node, folder, its version, None for the one entered)."""
    from .mask import pointers
    if tree.is_mask:
        return [(n, d, v if v != newest(n) else None) for n, d, v in pointers(tree)]
    out = []
    for n, d in _walk(tree.root, at):
        sk = node_skills_dir(d)
        out.append((n, sk / skill_name(n), None))
        out += [(n, sk / version_identity(n, v), v) for v in n.versions if v != newest(n)]
    return out


def _targets(tree: SkillTree, at: Path) -> list[Path]:
    """What each row of a tree points at, where it stands, a skill's `SKILL.md` as its folder."""
    out = []
    for n, d in _walk(tree.root, at):
        for r in (r for rows in n.rows.values() for r in rows if row_path(r)):
            p = Path(os.path.normpath(node_skills_dir(d) / skill_name(n) / row_path(r)))     # an absolute path stands
            out.append(p.parent if p.name == SKILL_FILE else p)
    return [p for p in out if p.is_dir()]


def _pack_tree(tree: SkillTree, at: Path, into: Path) -> None:
    """Write the root's skill at `into` and, when the tree has more than its root, the tree in folders beneath it, its
    manifest naming no path outside it; the root's breadcrumbs and rows lead into it from the skill's own folder."""
    from .cohere import _rewrite_node_md
    from .validate import validate
    if not tree.root.children and not tree.root.rows and not tree.root.versions:   # a tree of one is a plain skill
        only = next((d for _, d, _ in _sources(tree, at)), at)
        _loads(only)
        shutil.copytree(only, into, ignore=_LEFT_OUT)
        _rewrite_node_md(into / SKILL_FILE, _addressed(tree).root, into)           # by its identity, as every node is
        return
    # asked before anything is copied: a node whose skill is gone would be written as a stub that names it
    errors = [f"[{v.where}] {v.message}" for v in validate(at) if v.severity == "error"]
    if errors:
        raise _Refused(f"the tree at {at} cannot be walked: {'; '.join(errors)}")
    for n, d, v in [] if tree.is_mask else _sources(tree, at):
        if v is not None and not (d / SKILL_FILE).is_file():
            raise _Refused(f"the tree at {at} names version {v} of {n.name} and does not hold it: pack the tree it was built from, or, to "
                           f"let that version go, take {v} out of the node's `versions` in {at / TREE_FILE}")
    with tempfile.TemporaryDirectory() as held:
        whole = Path(held).resolve() / "tree"
        if tree.is_mask:
            from .mask import export
            rep = export(at, whole, localize=False)
            if not rep["ok"]:
                raise _Refused(f"the mask at {at} gives no whole tree: "
                               f"{rep.get('error') or '; '.join(v for v in rep['violations'] if v.startswith('error'))}")
        else:
            _copy_tree(tree, at, whole)
        from .wrote import WROTE
        (whole / WROTE).unlink(missing_ok=True)          # what a plugin holds is told by the maker's own record
        packed = SkillTree.load(whole / TREE_FILE)
        for n in packed.root.walk():                     # the folders are the tree's own source now
            n.skill_src = None
        packed.save(whole / TREE_FILE)
        errors = [f"[{v.where}] {v.message}" for v in validate(whole) if v.severity == "error"]
        if errors:
            raise _Refused(f"the tree at {at} cannot be walked once packed: {'; '.join(errors)}")
        holder = node_skills_dir(whole) / skill_name(packed.root)
        shutil.copytree(holder, into, ignore=_LEFT_OUT)
        inside = next(n for n in ["tree"] + [f"tree-{i}" for i in range(2, 99)] if not (into / n).exists())
        shutil.copytree(whole, into / inside, ignore=_LEFT_OUT)
        root = copy.deepcopy(packed.root)
        for rows in root.rows.values():
            for r in rows:
                r["skill_path"] = os.path.normpath(holder / row_path(r))
        _rewrite_node_md(into / SKILL_FILE, root, whole, localize=True)
        entry = Skill.read(into)
        entry.body = entry.body.replace(str(whole), f"{SKILL_DIR}/{inside}")
        _grant(entry, f"Read(/{SKILL_DIR}/{inside}/**)")
        entry.write()


def _grant(skill: Skill, rule: str) -> None:
    """Let the skill's reader read the tree beneath it: an installed plugin stands outside the project, where Claude Code
    asks before each Read, and a session with no person to ask is refused. A tool the author allows stays allowed."""
    raw = (skill.raw("allowed-tools") or "").partition(":")[2].strip()
    if raw.startswith("["):
        items = _items(raw[1:], ",\n]")
    elif raw and skill.get("allowed-tools") is None:
        items = [i.removeprefix("-").strip() for i in _items(raw, "\n")]
    else:                                                # one text, its remark left out
        had = skill.get("allowed-tools") if raw[:1] in (">", "|") else _read_scalar("".join(_items(raw, "")))
        had = " ".join((had or "").split())
        skill.set("allowed-tools", f"{had}, {rule}" if had else rule)
        return
    skill._field("allowed-tools").raw = "allowed-tools:\n" + "".join(
        f"  - {json.dumps(i, ensure_ascii=False)}\n" for i in [_read_scalar(i) for i in items] + [rule])


def _items(text: str, ends: str) -> list[str]:
    """A YAML list's entries as written, cut at each character of `ends` that stands in no quotes and no brackets — the
    list over at a `]` when that is one — with every remark left out."""
    out, now, quote, depth, i = [], "", "", 0, 0
    while i < len(text):
        c = text[i]
        if quote:
            pair = text[i:i + 2]                         # an escaped sign, or a quote doubled, ends nothing
            if (quote == '"' and c == "\\") or (quote == "'" and pair == "''"):
                now += pair
                i += 2
                continue
            quote = "" if c == quote else quote
            now += c
            i += 1
            continue
        if c in "'\"" and not now.strip(" -"):
            quote = c
        elif c == "#" and (not now or now[-1].isspace()):
            i = text.find("\n", i)
            if i < 0:
                break
            continue
        elif c in ends and not depth:
            out.append(now)
            now = ""
            if c == "]":
                break
            i += 1
            continue
        depth += (c == "(") - (c == ")" and depth > 0)
        now += c
        i += 1
    return [e.strip() for e in out + [now] if e.strip()]


def _copy_tree(tree: SkillTree, at: Path, whole: Path) -> None:
    """Copy a tree in folders into `whole`: its nodes' skills, their versions and what its rows point at, and nothing
    else of the folder it stands in, then its pages and maps written portable, every node by its address."""
    from .cohere import _rewrite_node_md, _rewrite_version_md
    from .mask import row_copies
    from .position import write_maps
    packed = _addressed(tree)
    plan = list(_walk(packed.root, whole))
    stood: dict[int, Path] = {}                          # each node of the copy → the folder it stood in
    for (old, was), (n, d) in zip(_walk(tree.root, at), plan):
        stood[id(n)] = was.resolve()
        sk, to = node_skills_dir(was), node_skills_dir(d)
        shutil.copytree(sk / skill_name(old), to / skill_name(n), ignore=_LEFT_OUT)
        for v in n.versions:
            if v != newest(n):
                shutil.copytree(sk / version_identity(old, v), to / version_identity(n, v), ignore=_LEFT_OUT)
                _rewrite_version_md(to / version_identity(n, v) / SKILL_FILE, n, v)
        for rows in n.rows.values():                     # each row's path absolute, as a mask holds it
            for r in rows:
                r["skill_path"] = os.path.normpath(sk / skill_name(old) / row_path(r))
    for src, dst in row_copies(plan, lambda n: stood[id(n)]):
        if src.is_dir():
            shutil.copytree(src, dst, dirs_exist_ok=True, ignore=_LEFT_OUT)
        else:
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
    for n, d in plan:
        _rewrite_node_md(node_skills_dir(d) / skill_name(n) / SKILL_FILE, n, d)
    packed.save(whole / TREE_FILE)
    write_maps(whole)


# ── the target ────────────────────────────────────────────────────────────────
def _files(folder: Path) -> dict[str, str]:
    """Every file under a folder, those of a repository there excepted, each with its checksum."""
    return {p.relative_to(folder).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(folder.rglob("*")) if p.is_file() and p.relative_to(folder).parts[0] != ".git"}


def _hidden(files) -> list[str]:
    """The files a person may not have meant to give away: each under a name that begins with a dot, the plugin's own
    manifest and what a tree is written with excepted."""
    from .position import MAP_MARK
    own = {".claude", ".claude-plugin", ".mcp.json", ".lsp.json", MAP_MARK}
    return sorted(rel for rel in files if any(p.startswith(".") and p not in own for p in Path(rel).parts))


def _against(target: Path, staged: Path, files: dict[str, str]) -> tuple[list[str], list[str]]:
    """What the target holds against the plugin made: the files to keep, which are not the maker's, and those it wrote
    before that are no longer in the plugin. Refused where a file it did not write, or one changed since it wrote it,
    stands in the way."""
    if target.is_symlink() or (target.exists() and not target.is_dir()):
        raise _Refused(f"{target} is not a folder")
    if not target.is_dir() or not any(target.iterdir()):
        return [], []
    try:
        record = json.loads((target / RECORD).read_text(encoding="utf-8"))
        wrote = {}                                       # a run stopped half-way left files of both the runs it names
        for rel, digest in [*record["files"].items(), *record.get("before", [])]:
            wrote.setdefault(rel, set()).add(digest)
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        raise _Refused(f"{target} already holds something this maker did not make: give the plugin a folder of its own"
                       ) from None
    there = {rel: digest for rel, digest in _files(target).items() if rel != RECORD}
    changed = sorted(rel for rel, digest in there.items() if rel in wrote and digest not in wrote[rel])
    if changed:
        raise _Refused(f"{', '.join(changed)} in {target} changed since the plugin was made: move the change into what "
                       "the plugin is made from, then delete the file and make the plugin again")
    kept = sorted(rel for rel in there if rel not in wrote)
    needed = {n.casefold() for n in set(files) | {p.as_posix() for rel in files for p in Path(rel).parents} - {"."}}
    ours = {rel.casefold() for rel in files}             # many a disk takes two names that differ in capitals for one
    links = [p.relative_to(target).as_posix() for p in target.rglob("*") if p.is_symlink()]
    blocked = sorted({rel for rel in kept if rel.casefold() in needed
                      or any(p.as_posix().casefold() in ours for p in Path(rel).parents)}
                     | {rel for rel in links if rel.casefold() in needed}             # never written through a link
                     | {rel for rel in files if (target / rel).is_dir()})
    if blocked:
        raise _Refused(f"{', '.join(blocked)} in {target} stands where the plugin has a file of its own: move it away")
    return kept, sorted(rel for rel in there if rel in wrote and rel not in files)


def _read(staged: Path, target: Path, name: str, skills: list[str]) -> tuple[list[Problem], bool]:
    """What the plugin detector says of the plugin made, each path as it will stand at the target, and whether the
    validator read its parts; a skill packed that the validator does not list is an error."""
    rep = read_plugin(staged)
    found = rep["findings"]
    for p in found:
        for key in ("detail", "file"):
            value = getattr(p, key)
            if isinstance(value, str):
                setattr(p, key, value.replace(str(staged), str(target)))
    parts = (rep["row"] or {}).get("parts")
    if isinstance(parts, dict) and isinstance(parts.get("skills"), list):
        unlisted = [s for s in skills if f"{name}:{s}" not in parts["skills"]]
        if unlisted:
            found.append(Problem(kind="skill-not-listed", detail=f"Claude Code does not list {', '.join(unlisted)} among "
                                                                 "the plugin's skills",
                                 why="a skill packed and not listed is one no session can call"))
    return found, isinstance(parts, dict)


def _put(staged: Path, target: Path, files: dict[str, str], gone: list[str]) -> None:
    """Put the plugin made in place: the maker's files of before that it no longer has taken away with the folders they
    leave empty, then each of its files moved there whole. The record names both sets until all of it is done, so a run
    stopped half-way is made again, never taken for a person's change."""
    from . import __version__

    def record(**held) -> None:
        part = staged / RECORD
        _write(part, json.dumps({"by": f"skilltree {__version__}", "files": files, **held}, indent=2) + "\n")
        os.replace(part, target / RECORD)
    target.mkdir(exist_ok=True)
    last = json.loads((target / RECORD).read_text(encoding="utf-8")) if (target / RECORD).is_file() else {"files": {}}
    record(before=[*last["files"].items(), *last.get("before", [])])
    for rel in gone:
        (target / rel).unlink()
        for d in (target / rel).parents:
            if d == target or any(d.iterdir()):
                break
            d.rmdir()
    for rel in files:
        (target / rel).parent.mkdir(parents=True, exist_ok=True)
        os.replace(staged / rel, target / rel)
    record()
