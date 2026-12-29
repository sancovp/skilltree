"""rows.py — pointer rows on a node: the one operation that adds a row by hand.

A node can hold pointer rows, by kind (model.TreeNode.rows). A row of the plain kind is a pointer
SkillTree stores, shows and checks for a path that resolves, and gives no meaning; a row of any other
kind belongs to a detector (detect.py), which says what its table shows and what a row must pass.

`add_row(target, into=..., kind=...)` adds ONE row to a node. Idempotent — one row per name; adding
the same name again updates its row in place. The manifest is the source of truth; the node's SKILL.md
tables are regenerated from it surgically (only that node is rewritten — never a destructive
re-materialize). `fold` is `add_row` with the plain kind.

The flat deployment of a node's rows is `forest.project(policy="flat")`.
"""
from __future__ import annotations

import os
from pathlib import Path

from .detect import detect_found, for_kind, heading_of
from .model import (MASK_FILE, PLAIN, SkillTree, find_node, is_row_name, node_skills_dir, placed, row_path, set_kind_meta,
                    skill_name)


def add_row(target: str | Path, *, into: str, tree_root: str | Path, kind: str = PLAIN,
            what_for: str | None = None, name: str | None = None,
            relative: bool = True, **extra) -> dict:
    """Add one pointer row to a node's table of `kind` — idempotent by row name. Returns a report
    dict ({"ok": False, "error": ...} on a bad target — no partial writes happen in that case).

    target     what the row points at: a folder (its SKILL.md when it has one) or a file. A row of
               the plain kind points at a skill folder, so its target must hold a SKILL.md
    into       the node that holds the row, by name or coordinate — in a mask, by its identity too, as `place`
               selects one
    tree_root  the materialized tree root (holds skilltree.json)
    kind       the row's kind: the plain kind, or the kind a detector speaks for
    what_for   the row's purpose text (default: the target skill's description)
    name       the row name (default: the target skill's frontmatter name, else its folder's name —
               for a file, the folder that holds it)
    relative   store the row's path RELATIVE to the node's own skill folder (the default: the
               tree then validates and projects from any place it is copied to); False stores
               it absolute, for this machine only
    extra      any further keys of the row, which its detector's columns show

    A row of a kind a detector speaks for is the row that detector gives for the target, as `discover` would hold it,
    with whatever is named here in place of its own.
    """
    from .cohere import _rewrite_node_md, is_localized   # the surgical rewrite of the node's SKILL.md
    from .skill import Skill

    tree_root = Path(tree_root)
    manifest = tree_root / "skilltree.json"
    in_mask = not manifest.is_file() and (tree_root / MASK_FILE).is_file()
    if not manifest.is_file() and not in_mask:
        return {"ok": False, "error": f"no skilltree.json manifest at {tree_root}"}
    tdir = Path(target)
    smd = tdir / "SKILL.md"
    if kind == PLAIN and not smd.is_file():
        return {"ok": False, "error": f"target has no SKILL.md: {tdir}"}
    if not tdir.exists():
        return {"ok": False, "error": f"target does not exist: {tdir}"}
    points_at = smd if smd.is_file() else tdir

    if in_mask:                            # a mask keeps its rows itself, each path stored relative to the mask
        from .mask import load_mask, node_path
        tree = load_mask(tree_root)
        found = node_path(tree, into)      # a mask's node by its identity, coordinate or name, as `place` selects it
        hit = (found[0][-1], [n.name for n in found[0]]) if found else None
    else:
        tree = SkillTree.load(manifest)
        hit = find_node(tree.root, into)
    if hit is None:
        return {"ok": False, "error": f"no node named/coord {into!r} in {tree_root}"}
    node, path = hit

    node_dir = tree_root
    for nm in path[1:]:
        node_dir = node_dir / nm
    holder_dir = node_skills_dir(node_dir) / skill_name(node)

    front = Skill.read(tdir) if smd.is_file() else Skill()
    own: dict = {}                         # what the kind's detector says of the target
    if kind != PLAIN and tdir.is_dir():
        own = dict(detect_found(tdir.resolve()).get(kind, ({}, None))[0])
        at = Path(row_path(own) or tdir)
        points_at = at if at.is_absolute() else tdir / at
        if not row_path(own) and smd.is_file():
            points_at = smd
    row_name = name or own.get("name") or front.name or (tdir.parent.name if tdir.is_file() else tdir.name)
    if not is_row_name(row_name):
        return {"ok": False, "error": f"a row's name is one path segment, got {row_name!r}"}
    skill_path = (str(points_at.resolve()) if in_mask or not relative
                  else Path(os.path.relpath(points_at.resolve(), holder_dir.resolve())).as_posix())
    row = {**own, "name": row_name,
           "what_for": what_for or own.get("what_for") or front.description or "",
           "skill_path": skill_path, **extra}
    if kind != PLAIN:
        speakers = for_kind(kind)
        if speakers:
            set_kind_meta(node, kind, heading_of(speakers[0]), speakers[0].columns)
        else:
            set_kind_meta(node, kind, "", sorted(set(extra) - set(node.row_meta.get(kind, {}).get("columns", []))))
    held = node.rows.setdefault(kind, [])
    updated = False
    for i, r in enumerate(held):
        if r.get("name") == row_name:       # idempotent: one row per name
            held[i] = row
            updated = True
            break
    if not updated:
        held.append(row)

    if in_mask:                            # nothing is written into a masked skill: the row is shown when it is entered
        from .mask import save_mask
        save_mask(tree, tree_root)
        return {"ok": True, "node": node.name, "coord": node.coord, "kind": kind, "row": row,
                "updated": updated, "rows": len(held)}
    # Surgical in-place rewrite of ONLY this node's SKILL.md (regenerates its generated tail — tables included — from
    # the model; hand-written body preserved), and only then the manifest: a page that cannot be written leaves the
    # manifest as it was.
    from .wrote import note, standing, take_in
    was = standing(tree_root)
    try:
        taken, aside = take_in(tree_root, tree, was, only=node)
        _rewrite_node_md(holder_dir / "SKILL.md", node, node_dir, is_localized(tree_root, tree))
    except ValueError as exc:
        return {"ok": False, "error": f"{manifest}: {exc}"}
    tree.save(manifest)
    note(tree_root, SkillTree.load_written(manifest), was, row=(node_dir.relative_to(tree_root).as_posix(), kind, row_name))

    return {"ok": True, "node": node.name, "coord": node.coord, "kind": kind, "row": row,
            "updated": updated, "rows": len(held), "kept": aside, "taken": taken}


def fold(target: str | Path, *, into: str, tree_root: str | Path,
         what_for: str | None = None, name: str | None = None, relative: bool = True) -> dict:
    """`add_row` with the plain kind: point a node at one skill folder."""
    return add_row(target, into=into, tree_root=tree_root, what_for=what_for, name=name,
                   relative=relative)


def lead_on(tree: SkillTree, was: str | Path, root: str | Path) -> None:
    """Before a tree read from the manifest of the tree at `was` is written at `root`: a row's path is relative to its node's
    folder, so a row that would lead nowhere from there, and leads to something from where the manifest stands, is given the
    path to that same thing. Every other row stays as it is."""
    was, root = Path(os.path.abspath(was)), Path(os.path.abspath(root))
    for old, new in zip(placed(SkillTree(tree.root), was), placed(SkillTree(tree.root), root)):
        for r in (r for held in new.node.rows.values() for r in held):
            path = row_path(r)
            if not path or os.path.isabs(path) or os.path.exists(os.path.normpath(new.skill_folder / path)):
                continue
            target = os.path.normpath(old.skill_folder / path)
            if os.path.exists(target):
                r["skill_path"] = Path(os.path.relpath(target, new.skill_folder)).as_posix()
