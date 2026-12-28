"""Make a SkillTree (or a forest of them) visible from the TOP — `~/.claude/skills`.

The top-level user `.claude/skills` is scanned in every session, but the scan is
non-recursive WITHIN a `.claude/skills` (a skill can't contain auto-loadable
sub-skills). So to surface a tree from the top you SYMLINK its entry skill dirs
into `~/.claude/skills`, and the Read-breadcrumbs carry you down from there.

ONE projector, two policies (`project`):
  - **progressive** → symlink the root (and its first-layer branches) up; deeper
    levels stay behind Read-breadcrumbs (progressive disclosure). `link_tree` is
    the thin compatibility wrapper.
  - **flat** → project a node's rows (every kind) + the holder node itself as
    top-level skill dirs, so a platform finds each one directly (the organized tree
    stays the source of truth; the flat dir is only symlinks — edits propagate,
    nothing duplicates).
  - many trees → `build_forest`: one forest-root skill that breadcrumbs to each
    tree's root, symlinked up — a forest view over the top.
"""
from __future__ import annotations

import json
import os
from pathlib import Path

from .model import TREE_FILE, ManifestError, Refused, SkillTree, find_node, is_row_name, node_skills_dir, row_kinds, row_path, skill_name

_CRUMB = "- {name} ({kind}): Read `{path}`"     # the Read TOOL injects the layer, not `cat`


def _skill_dir(node_dir: Path, name: str) -> Path:
    return node_skills_dir(node_dir) / name


def _symlink(link: Path, target: Path, *, relative: bool = False) -> Path | None:
    """Idempotently (re)create `link` → `target` (a dir). Self-clobber guard: if the
    link path IS the target (same path, symlinks not followed), do nothing and return
    None — never unlink the source onto itself. Only a link is replaced: a file or a folder
    of that name is someone's, and is refused. `relative` makes the pair portable when moved together."""
    target_abs = Path(os.path.abspath(target))
    if Path(os.path.abspath(link)) == target_abs:
        return None
    link.parent.mkdir(parents=True, exist_ok=True)
    if link.is_symlink():
        link.unlink()
    elif link.exists():
        raise Refused(f"{link} is no link, and a tree is projected as links: move it away, or project into another folder")
    dst = os.path.relpath(target_abs, os.path.abspath(link.parent)) if relative else target_abs
    link.symlink_to(dst, target_is_directory=True)
    return link


def _plan(tree_dir: Path, tree: SkillTree, target: Path, *, policy: str, node: str | None,
          include_root: bool = True, branches: bool = True) -> dict[str, Path]:
    """What a projection of the tree into `target` links, as the tree is now: link name → the folder it points at."""
    plan: dict[str, Path] = {}
    if policy == "progressive":
        if include_root:
            rn = skill_name(tree.root)
            plan[rn] = _skill_dir(tree_dir, rn)
        if branches:
            for child in tree.root.children:
                plan[skill_name(child)] = _skill_dir(tree_dir / child.name, skill_name(child))
        return plan
    if policy != "flat":
        raise ValueError(f"unknown policy {policy!r} (use 'flat' or 'progressive')")
    hit = find_node(tree.root, node or tree.root.name)
    if hit is None:
        raise ValueError(f"no node named/coord {node!r} in the tree")
    vol, path = hit
    node_dir = tree_dir
    for nm in path[1:]:
        node_dir = node_dir / nm
    holder = _skill_dir(node_dir, skill_name(vol))
    for kind in row_kinds(vol):             # every row of every kind, flat
        for row in vol.rows[kind]:
            if not is_row_name(row.get("name")) or not row_path(row):    # never a link outside the target or to nothing
                continue
            rp = Path(row_path(row))
            if not rp.is_absolute():        # relative rows resolve against the holder dir
                rp = holder / rp
            plan[row["name"]] = rp if rp.is_dir() else rp.parent
    # the holder itself — never when the target sits inside the holder's own dir (that would be a symlink loop)
    if not os.path.abspath(target).startswith(os.path.abspath(node_dir) + os.sep):
        plan[skill_name(vol)] = holder
    return plan


def project(tree_dir: str | Path, target: str | Path, *,
            policy: str = "progressive", link: str = "absolute",
            node: str | None = None, manifest: str | Path | None = None,
            include_root: bool = True, branches: bool = True, spare: frozenset[str] = frozenset()) -> list[Path]:
    """Project a tree into a skills dir — the ONE deployment op.

    policy="progressive"  surface the root (+ first-layer branches) as symlinks;
                          deeper levels stay behind Read-breadcrumbs.
    policy="flat"         project the selected node's rows, of every kind (what each
                          points at) + the holder node itself, flat — each is found
                          as a top-level skill. `node` selects the node by name or
                          coord (default: the root).
    link="absolute"|"relative"  symlink form (relative = portable-if-moved-together).

    The tree stays the source of truth; the target holds only symlinks. Re-running
    overwrites cleanly (idempotent), and a link another tree was projected as gives way. A
    file, a folder or any other link of that name is refused before anything is changed. Self-clobber-guarded skips return no link. The
    projection is recorded in the tree's ledger of placements. `spare` names links not
    to make (a restore spares a link another tree holds).
    """
    tree_dir = Path(tree_dir)
    first = SkillTree.load(manifest or tree_dir / "skilltree.json")
    names = _plan(tree_dir, first, Path(target), policy=policy, node=node, include_root=include_root, branches=branches)
    theirs = [n for n in _not_ours(tree_dir, Path(target), names, _ledger(tree_dir))
              if n not in spare and not _projected(Path(target) / n)]
    if theirs:
        raise Refused(f"{', '.join(theirs)} in {target} is not this tree's, and nothing there was changed: move it away, or "
                      "project into another folder")
    # A projected tree is read THROUGH a symlink, where only an absolute breadcrumb resolves —
    # so projecting is an install: the tree's breadcrumbs and maps are localized for this machine first.
    if (tree_dir / "skilltree.json").is_file():
        from .cohere import relink
        relink(tree_dir, localize=True)
    tree = SkillTree.load(manifest or tree_dir / "skilltree.json")
    target = Path(target)
    rel = link == "relative"
    links: list[Path] = []
    for name, to in _plan(tree_dir, tree, target, policy=policy, node=node,
                          include_root=include_root, branches=branches).items():
        if name in spare:
            continue
        p = _symlink(target / name, to, relative=rel)
        if p:
            links.append(p)
    _record(tree_dir, target, policy=policy, link=link, node=node, links=links,
            include_root=include_root, branches=branches)
    return links


# ── the ledger of placements: every place a tree is projected into, so a place gone missing is seen and restored ──
LEDGER = ".skilltree-placements.json"     # beside the manifest; this machine's places, written by `project`


def _ledger(tree_dir: Path) -> list[dict]:
    """The entries of a tree's ledger. A file that is no ledger — cut short, or another shape — is refused with a
    `ManifestError` naming it and what to do."""
    p = Path(tree_dir) / LEDGER
    if not p.is_file():
        return []
    try:
        entries = json.loads(p.read_text(encoding="utf-8"))
    except ValueError:
        entries = None
    if not isinstance(entries, list) or not all(
            isinstance(e, dict) and isinstance(e.get("target"), str) and e.get("policy") in ("progressive", "flat")
            and isinstance(e.get("links"), dict) for e in entries):
        raise ManifestError(p, "the ledger of the places this tree is projected into cannot be read — delete it, then "
                               "`skilltree project` the tree again into each place")
    return entries


def _save_ledger(tree_dir: Path, entries: list[dict]) -> None:
    p = Path(tree_dir) / LEDGER
    if entries:                            # written beside it and put in its place, so a write cut short leaves the old one
        new = p.with_name(p.name + ".new")
        new.write_text(json.dumps(entries, indent=2) + "\n", encoding="utf-8")
        os.replace(new, p)
    elif p.exists():
        p.unlink()


def _record(tree_dir: Path, target: Path, *, policy: str, link: str, node: str | None, links: list[Path],
            include_root: bool = True, branches: bool = True) -> None:
    """Record one placement: where the tree was projected, how, and each link with what it points at. A placement
    of the same tree into the same place by the same policy and node replaces the one before."""
    key = (str(Path(os.path.abspath(target))), policy, node)
    entries = [e for e in _ledger(tree_dir) if (e["target"], e["policy"], e.get("node")) != key]
    entries.append({"target": key[0], "policy": policy, "link": link, "node": node,
                    "include_root": include_root, "branches": branches,
                    "links": {p.name: os.path.realpath(p) for p in links}})
    _save_ledger(tree_dir, entries)


def placements(tree_dir: str | Path) -> list[dict]:
    """Every placement of the tree recorded in its ledger."""
    return _ledger(Path(tree_dir))


def _inside(path: str, folder: Path) -> bool:
    """True when what `path` resolves to — a dangling link's target too — lies inside `folder`."""
    return os.path.realpath(path).startswith(os.path.realpath(folder) + os.sep)


def _projected(link: Path) -> bool:
    """True when a link leads into a tree in folders: it is some tree's projection, made again by projecting that tree."""
    return link.is_symlink() and any((d / TREE_FILE).is_file() for d in Path(os.path.realpath(link)).parents)


def _not_ours(tree_dir: Path, target: Path, plan: dict[str, Path], entries: list[dict]) -> list[str]:
    """The names of a projection whose place in `target` holds something this tree did not put there: a file, a folder, or
    a link that leads neither where the tree would lead it, nor into the tree, nor where its ledger says it led."""
    led = {(name, to) for e in entries if e["target"] == str(Path(os.path.abspath(target))) for name, to in e["links"].items()}
    out = []
    for name, to in plan.items():
        ln = target / name
        if Path(os.path.abspath(ln)) == Path(os.path.abspath(to)) or not (ln.is_symlink() or ln.exists()):
            continue                                   # the very folder it would point at, which is never replaced; or free
        at = os.path.realpath(ln)
        if not ln.is_symlink() or not (at == os.path.realpath(to) or _inside(str(ln), tree_dir) or (name, at) in led):
            out.append(name)
    return out


def missing_placements(tree_dir: str | Path) -> list[dict]:
    """Each recorded placement measured against what the tree projects NOW: `missing`, the links it should have that
    are absent, dangling or point elsewhere in the tree; `stale`, the links it made before that the tree no longer
    projects (a node removed or readdressed), still there; `taken`, the names whose place holds what is not this
    tree's; `node_gone`, True for a node placed flat that the tree no longer holds, every link it left then stale. Only
    placements with any of the four are returned."""
    tree_dir = Path(tree_dir)
    out: list[dict] = []
    entries = _ledger(tree_dir)
    if not entries:
        return out
    tree = SkillTree.load(tree_dir / "skilltree.json")
    for e in entries:
        target = Path(e["target"])
        gone = e["policy"] == "flat" and find_node(tree.root, e.get("node") or tree.root.name) is None
        plan = {} if gone else _plan(tree_dir, tree, target, policy=e["policy"], node=e.get("node"),
                                     include_root=e.get("include_root", True), branches=e.get("branches", True))
        taken = _not_ours(tree_dir, target, plan, entries)
        missing = [name for name, to in plan.items() if name not in taken
                   and not ((ln := target / name).is_symlink() and ln.exists() and os.path.realpath(ln) == os.path.realpath(to))]
        stale = [name for name in e["links"]
                 if name not in plan and (target / name).is_symlink() and _inside(str(target / name), tree_dir)]
        if missing or stale or taken or gone:
            out.append({"target": e["target"], "policy": e["policy"], "node": e.get("node"),
                        "missing": missing, "stale": stale, "taken": taken, "node_gone": gone})
    return out


def restore_placements(tree_dir: str | Path) -> list[Path]:
    """Make every recorded placement what the tree projects now: its stale links removed, its missing links made,
    what is not this tree's left as it is, and the place of a node the tree no longer holds retired; returns the links
    made."""
    tree_dir = Path(tree_dir)
    made: list[Path] = []
    gone = {(g["target"], g["policy"], g["node"]): g for g in missing_placements(tree_dir)}
    for e in _ledger(tree_dir):
        g = gone.get((e["target"], e["policy"], e.get("node")))
        if not g or not (g["missing"] or g["stale"] or g["node_gone"]):
            continue
        unlink(e["target"], *g["stale"])
        if g["node_gone"]:
            _save_ledger(tree_dir, [k for k in _ledger(tree_dir) if k != e])
            continue
        made += project(tree_dir, e["target"], policy=e["policy"], link=e.get("link", "absolute"),
                        node=e.get("node"), include_root=e.get("include_root", True),
                        branches=e.get("branches", True), spare=frozenset(g["taken"]))
    return made


def unproject(tree_dir: str | Path, target: str | Path) -> list[str]:
    """Retire every placement of the tree into `target`: remove its links that point into this tree (only links,
    never a real folder, never another tree's) and its ledger entries, so `cohere` no longer asks for it back."""
    tree_dir, key = Path(tree_dir), str(Path(os.path.abspath(target)))
    removed: list[str] = []
    keep: list[dict] = []
    for e in _ledger(tree_dir):
        if e["target"] != key:
            keep.append(e)
            continue
        ours = [n for n in e["links"]
                if (Path(e["target"]) / n).is_symlink() and _inside(str(Path(e["target"]) / n), tree_dir)]
        removed += unlink(e["target"], *ours)
    _save_ledger(tree_dir, keep)
    return removed


def link_tree(tree_dir: str | Path, *, user_skills_dir: str | Path,
              manifest: str | Path | None = None,
              include_root: bool = True, branches: bool = True) -> list[Path]:
    """Symlink a single tree's entry points into the top-level user skills dir.
    (Thin wrapper over `project(policy="progressive", link="absolute")`.)"""
    return project(tree_dir, user_skills_dir, policy="progressive", link="absolute",
                   manifest=manifest, include_root=include_root, branches=branches)


def build_forest(name: str, members: list[str | Path], *, user_skills_dir: str | Path,
                 forest_dir: str | Path, description: str | None = None) -> Path:
    """Build a forest-root skill over several trees and symlink it to the top.

    `members` = tree dirs (each with a skilltree.json). The forest root's body
    breadcrumbs to each tree's root; one top-level entry, progressive descent.
    """
    fdir = _skill_dir(Path(forest_dir), name)
    from .skill import Skill
    if (fdir / "SKILL.md").exists() and not Skill.read(fdir, errors="replace").content.startswith(f"Forest **{name}** — "):
        raise Refused(f"{fdir / 'SKILL.md'} is no forest's page, and nothing was changed: give the forest another name")
    fdir.mkdir(parents=True, exist_ok=True)
    crumbs, roots = [], []
    for tdir in members:
        tdir = Path(tdir)
        tree = SkillTree.load(tdir / "skilltree.json")
        rn = skill_name(tree.root)
        md = _skill_dir(tdir, rn) / "SKILL.md"
        crumbs.append(_CRUMB.format(name=rn, kind=tree.root.kind, path=md.resolve()))
        roots.append(rn)
    desc = description or f"Forest of {len(members)} skill tree(s): {', '.join(roots)}."
    body = (f"Forest **{name}** — {len(members)} skill tree(s). "
            "Pick one and **Read** (the Read tool) into its root to load it, then follow its "
            "breadcrumbs down (`cat` won't load it — only the Read tool does):\n\n" + "\n".join(crumbs))
    Skill.new(name, desc, body).write(fdir)
    return _symlink(Path(user_skills_dir) / name, fdir)


def list_links(user_skills_dir: str | Path) -> list[dict]:
    """List symlinks in the user skills dir and whether they still resolve."""
    user = Path(user_skills_dir)
    out: list[dict] = []
    if user.exists():
        for p in sorted(user.iterdir()):
            if p.is_symlink():
                out.append({"name": p.name, "target": str(p.readlink()), "resolves": p.exists()})
    return out


def unlink(user_skills_dir: str | Path, *names: str) -> list[str]:
    """Remove named symlinks (only if they are symlinks — never deletes real dirs)."""
    user = Path(user_skills_dir)
    removed: list[str] = []
    for n in names:
        p = user / n
        if p.is_symlink():
            p.unlink()
            removed.append(n)
    return removed
