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

from pathlib import Path
import shutil

from .model import (PORTABLE_NOTE, SkillTree, TreeNode, assign_coords, compose_summary, crumb_path,
                    newest, node_skills_dir, pathless_rows, rows_tables, skill_name)
from .skill import Skill, _read_scalar, _yaml_scalar   # the scalar rules live with the type; named here for importers

# A breadcrumb line is parseable by validate.py: `- <name> (<kind>): Read `<path>`` — the path
# portable (relative to the node's folder) or localized (absolute); see model.crumb_path.
# The verb is **Read** (the Read tool), NOT `cat`: only the Read tool injects a dir's
# .claude layer — a Bash `cat` reads the bytes but loads nothing (observed in the runtime).
_CRUMB = "- {name} ({kind}): Read `{path}`"


def node_skill_md(node_dir: Path, node_name: str) -> Path:
    return node_skills_dir(node_dir) / node_name / "SKILL.md"


def _front(name: str, description: str, body: str, version: int | None = None) -> str:
    """A new skill's `SKILL.md` text — `name`, `description`, `version` for a versioned skill, then the body — written
    by the skill type (`Skill.new`), under the name programs built on SkillTree import."""
    return Skill.new(name, description, body, version=version).text()


def _write_node(node: TreeNode, node_dir: Path, root: Path, localize: bool = False) -> None:
    sname = skill_name(node)                      # coord-prefixed identity (or plain name)
    skill_md = node_skill_md(node_dir, sname)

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
        crumbs = [_CRUMB.format(name=skill_name(c), kind=c.kind,
                                path=crumb_path(node_skill_md(node_dir / c.name, skill_name(c)),
                                                node_dir, localize=localize))
                  for c in node.children]
        body = (f"{base}\n\n## Index summary\n{summary}\n\n"
                f"## Descend — the next layer ({len(node.children)})\n"
                "Only this layer is loaded now. To descend, use the **Read tool** on a child "
                "below — that injects the child's layer (its persona + skills). A Bash `cat` "
                "reads the bytes but loads nothing; you must use the Read tool."
                + ("" if localize else f" {PORTABLE_NOTE}") + "\n\n"
                + "\n".join(crumbs))
    else:
        body = base + "\n\n_(leaf — this is an actual skill.)_"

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
    skill.write(skill_md.parent)

    # recurse: each child's dir is a sibling of this node's .claude (tree-path uses plain name)
    for child in node.children:
        _write_node(child, node_dir / child.name, root, localize)


def materialize(tree: SkillTree, root: str | Path, *, overwrite: bool = True,
                coords: bool = False, base: str = "0", localize: bool = False) -> Path:
    """Write the tree as nested dirs. Breadcrumbs are PORTABLE by default (relative to each
    node's folder — no machine's path in any file); `localize=True` writes them absolute."""
    root = Path(root)
    if coords:
        assign_coords(tree.root, base)            # address every node before writing
    pathless = pathless_rows(tree)
    if pathless:                                  # refused before the folder is removed or anything is written
        raise ValueError(f"{'; '.join(pathless)} — holds no `skill_path`; give each row the path it points at, or "
                         "remove it from the manifest")
    ledger = root / ".skilltree-placements.json"  # the places the tree is projected into outlive a rebuild of it
    kept = ledger.read_text(encoding="utf-8") if ledger.is_file() else None
    if overwrite and root.exists():
        shutil.rmtree(root)
    root.mkdir(parents=True, exist_ok=True)
    _write_node(tree.root, root, root, localize)  # root node's dir IS the tree root
    tree.save(root / "skilltree.json")
    if kept is not None:
        ledger.write_text(kept, encoding="utf-8")
    return root
