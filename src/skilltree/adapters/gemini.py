"""The Gemini adapter. Gemini loads every skill under the folder it reads, all at once, and hides nothing.

So only the current layer is written into the `.agents/skills/` of the folder Gemini reads, and as the agent descends
the adapter replaces it with the child's layer in the same folder — the gate on the eager load the platform does not
ship. The rest of the tree stays out of the folder.
"""
from __future__ import annotations

from pathlib import Path

from . import layer, load, write_layer
from ..model import TreeNode, skill_name

NAME = "gemini"


def _line(tree_root: Path, target: Path):
    def descend(child: TreeNode) -> str:
        return (f"- {skill_name(child)} ({child.kind}): run `skilltree adapt gemini {tree_root} {target} "
                f"--node {child.coord or child.name}`, then reload skills")
    return descend


def write(tree_root: str | Path, target: str | Path, node: str | None = None) -> dict:
    """Write the layer of `node` (the root when None) into `<target>/.agents/skills/`, replacing the layer before."""
    root, target = Path(tree_root).resolve(), Path(target)
    _, here, _ = load(root, node)
    rep = write_layer(target, layer(root, node, _line(root, target)))
    return {**rep, "agent": NAME, "node": skill_name(here)}


def descend(tree_root: str | Path, target: str | Path, child: str) -> dict:
    """Stand at `child`: its layer replaces the current one in the folder Gemini reads."""
    return write(tree_root, target, child)
