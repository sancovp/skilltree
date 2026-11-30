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

import re
from pathlib import Path
import shutil

from .model import (PORTABLE_NOTE, SkillTree, TreeNode, assign_coords, compose_summary, crumb_path,
                    newest, node_skills_dir, rows_tables, skill_name)

# A breadcrumb line is parseable by validate.py: `- <name> (<kind>): Read `<path>`` — the path
# portable (relative to the node's folder) or localized (absolute); see model.crumb_path.
# The verb is **Read** (the Read tool), NOT `cat`: only the Read tool injects a dir's
# .claude layer — a Bash `cat` reads the bytes but loads nothing (observed in the runtime).
_CRUMB = "- {name} ({kind}): Read `{path}`"


def node_skill_md(node_dir: Path, node_name: str) -> Path:
    return node_skills_dir(node_dir) / node_name / "SKILL.md"


def _yaml_scalar(v: str) -> str:
    """Quote a frontmatter value when bare YAML would misparse it — e.g. a
    coord-prefixed description `[0.8.4] …` reads as a flow sequence and
    strict parsers reject the whole file (issue #1). json.dumps yields a
    valid YAML double-quoted scalar."""
    import json as _json
    if re.match(r"[\[\{&*!|>%@`'\"]", v) or ": " in v or v.startswith("- "):
        return _json.dumps(v)
    return v


def _read_scalar(v: str) -> str:
    """The inverse of `_yaml_scalar` for a frontmatter value read back: a double-quoted scalar as its text — through
    JSON, whose escapes `_yaml_scalar` writes, and as the text between the quotes when the value holds an escape only
    YAML has (another author's `C:\\Users`) — a single-quoted one with its doubled quotes undone, anything else as it is."""
    import json as _json
    v = v.strip()
    if len(v) >= 2 and v[0] == v[-1] == '"':
        try:
            return _json.loads(v)
        except ValueError:
            return v[1:-1]
    if len(v) >= 2 and v[0] == v[-1] == "'":
        return v[1:-1].replace("''", "'")
    return v


def _front(name: str, description: str, body: str, version: int | None = None) -> str:
    """The one frontmatter writer: `name`, `description` and, for a versioned skill, `version`."""
    ver = f"version: {int(version)}\n" if version is not None else ""
    return (f"---\nname: {_yaml_scalar(name)}\n"
            f"description: {_yaml_scalar(description)}\n{ver}---\n\n"
            f"{body.rstrip()}\n")


def _write_node(node: TreeNode, node_dir: Path, root: Path, localize: bool = False) -> None:
    sname = skill_name(node)                      # coord-prefixed identity (or plain name)
    skill_md = node_skill_md(node_dir, sname)
    skill_md.parent.mkdir(parents=True, exist_ok=True)

    # base body: the node's own skill content (from src) or a stub
    if node.skill_src and (Path(node.skill_src) / "SKILL.md").exists():
        src = (Path(node.skill_src) / "SKILL.md").read_text(encoding="utf-8")
        # strip frontmatter from the source body; we re-emit our own
        base = src.split("---", 2)[-1].strip() if src.lstrip().startswith("---") else src.strip()
        desc = node.description or f"{node.kind} node {node.name}"
    else:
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

    skill_md.write_text(_front(sname, desc, body, newest(node)), encoding="utf-8")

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
