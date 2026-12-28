"""Adapters — the same tree walked under coding agents that load skills differently.

Claude Code loads a folder's skills when its Read tool reads a file there, so a tree is walked by Read alone. Other
agents load skills their own way, and each needs its own emulation of the edge its platform omits: an adapter writes
the layer of the node the agent stands at — that node's skill and each child's, flattened, with their summaries — into
the `.agents/skills/` folder the agent reads, and says in every skill it writes how to descend under that agent. The
tree is never linked in: only the layer is written, and the adapter removes only what it wrote before.
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

from ..model import MASK_FILE, SkillTree, TreeNode, compose_summary, find_node, is_row_name, node_skills_dir, skill_name
from ..skill import Skill

SKILLS_DIR = Path(".agents") / "skills"           # the portable folder every adapter writes
MARKER = ".skilltree-layer.json"                    # what the adapter wrote last, so it removes only its own

# the generated descend block a materialized node carries for Claude Code's Read tool
_DESCEND = re.compile(r"\n+## Descend — the next layer \(\d+\).*?(?=\n## |\Z)", re.S)


def _node_dir(root: Path, path: list[str]) -> Path:
    d = root
    for name in path[1:]:
        d = d / name
    return d


def load(tree_root: str | Path, node: str | None = None) -> tuple[SkillTree, TreeNode, list[str]]:
    """The tree at `tree_root` — its `skilltree.json`, else its mask — the node named or addressed by `node` (the root
    when None), and its path of names."""
    root = Path(tree_root)
    manifest = root / "skilltree.json"
    if not manifest.is_file() and (root / MASK_FILE).is_file():
        from ..mask import load_mask
        tree = load_mask(root)
    elif not manifest.is_file():
        raise ValueError(f"no skilltree.json manifest at {root}")
    else:
        tree = SkillTree.load_written(manifest)
    hit = find_node(tree.root, node) if node else (tree.root, [tree.root.name])
    if hit is None:
        raise ValueError(f"no node {node!r} in the tree at {root}")
    return tree, hit[0], hit[1]


def layer(tree_root: str | Path, node: str | None, descend_line) -> list[tuple[str, str]]:
    """The layer of a node, each skill as `(identity, SKILL.md text)`: the node's own skill first, then each child's,
    then the node's positional map.

    Every skill keeps its body, its index summary and its tables; Claude Code's Read-descend block is replaced by
    `descend_line(child)` for each child of the node the skill belongs to, the way this agent descends.
    """
    root = Path(tree_root)
    tree, here, path = load(root, node)
    out: list[tuple[str, str]] = []
    for member, member_path in [(here, path)] + [(c, path + [c.name]) for c in here.children]:
        if tree.is_mask:                            # a mask's node: its skill read where it lives; a grouping, a stub
            md = Path(member.skill_src) / "SKILL.md" if member.skill_src else None
        else:
            md = node_skills_dir(_node_dir(root, member_path)) / skill_name(member) / "SKILL.md"
        if md is None:
            skill = Skill.new(skill_name(member), member.description or compose_summary(member),
                              f"SkillTree {member.kind} node `{member.name}`, a grouping in a mask.")
        elif not md.is_file():
            raise ValueError(f"the tree has no SKILL.md for {skill_name(member)} at {md}")
        else:
            skill = Skill.read(md.parent)           # read whole: every field the node's skill carries travels with it
        body = _DESCEND.sub("", skill.content).rstrip()
        if tree.is_mask:
            from ..model import rows_tables
            tables = rows_tables(member)            # a mask's rows live in the mask, shown with the node
            if tables:
                body += f"\n\n{tables}"
        if member.children:
            lines = "\n".join(descend_line(c) for c in member.children)
            body += f"\n\n## Descend — the next layer ({len(member.children)})\n{lines}"
        skill.name, skill.description = skill_name(member), skill.description or ""
        skill.content = body
        out.append((skill_name(member), skill.text()))
    # the node's positional map travels with its layer, its paths absolute, since the agent reads it from elsewhere
    from ..position import _path_to, map_identity, map_text
    trail = _path_to(tree.root, here.coord or here.name)
    out.append((map_identity(here), map_text(root, tree, trail, localize=True)))
    return out


def _digest(page: Path) -> str:
    return hashlib.sha256(page.read_bytes()).hexdigest()


def write_layer(target: str | Path, skills: list[tuple[str, str]]) -> dict:
    """Put a layer into `<target>/.agents/skills/`: first remove every skill the last layer wrote there (named in the
    marker), never another skill, then write each skill of this layer and record them. A skill or a link standing
    under a name this layer writes that no layer before it wrote is someone's own: refused, naming it, before anything
    is removed or written; so is a skill of the last layer changed since by hand, and a marker that cannot be read, since
    what it named is then not known. Only the page a layer wrote is taken away: a file put beside it stays. The marker of an
    older SkillTree holds no sums, so nothing tells whether someone wrote in its pages: each that is not the very page of
    this layer is kept beside its place, once, and named under `kept`."""
    folder = Path(target) / SKILLS_DIR
    folder.mkdir(parents=True, exist_ok=True)
    marker = folder / MARKER
    ours: list[str] = []
    sums: dict[str, str] = {}
    if marker.is_file():
        try:
            last = json.loads(marker.read_text(encoding="utf-8"))
            ours, sums = [n for n in last["skills"] if is_row_name(n)], dict(last.get("sums") or {})
        except (ValueError, KeyError, TypeError, AttributeError):
            raise ValueError(f"{marker} cannot be read, so which skills of {folder} the last layer wrote is not known — "
                             "remove it and those skills, then write the layer again") from None
    for name, _ in skills:
        there = folder / name
        if there.is_symlink() or (name not in ours and there.exists()
                                  and (not there.is_dir() or (there / "SKILL.md").exists())):
            raise ValueError(f"{there} is not a skill this adapter wrote, and the layer has one of that name — move it "
                             "away, or write the layer elsewhere")
    pages = [folder / n / "SKILL.md" for n in ours if not (folder / n).is_symlink() and (folder / n / "SKILL.md").is_file()]
    for page in pages:
        if sums.get(page.parent.name, _digest(page)) != _digest(page):
            raise ValueError(f"{page} was changed since the last layer was written: take the change over into the tree's own "
                             "skill, then delete that file")
    new, kept = dict(skills), []
    for page in pages:
        name = page.parent.name
        if name not in sums and page.read_text(encoding="utf-8", errors="replace") != new.get(name):
            to = next(p for n in range(1, 10**6) if not (p := page.with_name(f"SKILL-before-{n}.md")).exists())
            page.rename(to)
            kept.append(str(to))
            continue
        page.unlink()
        if not any(page.parent.iterdir()):
            page.parent.rmdir()
    for name, text in skills:
        (folder / name).mkdir(parents=True, exist_ok=True)
        Skill.parse(text).write(folder / name)
    marker.write_text(json.dumps({"skills": [n for n, _ in skills],
                                  "sums": {n: _digest(folder / n / "SKILL.md") for n, _ in skills}}, indent=2), encoding="utf-8")
    return {"ok": True, "folder": str(folder), "skills": [n for n, _ in skills], "kept": kept}


def adapter(name: str):
    """The adapter module for an agent, by its name."""
    from . import codex, gemini
    found = {"codex": codex, "gemini": gemini}.get(name)
    if found is None:
        raise ValueError(f"no adapter for {name!r}; adapters: codex, gemini")
    return found


ADAPTERS = ("codex", "gemini")
