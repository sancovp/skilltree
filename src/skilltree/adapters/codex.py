"""The Codex adapter. Codex reads its skills once, from the folder it starts in, and hides everything else.

So the layer of the node the agent stands at is written, flattened, into the `.agents/skills/` of the folder Codex
starts from, and to descend Codex is started again at the child's folder, where the child's layer is written.
"""
from __future__ import annotations

from pathlib import Path

from . import _node_dir, layer, load, write_layer
from ..model import TreeNode, find_node, skill_name

NAME = "codex"


def _folder(tree_root: Path, tree, node: TreeNode, path: list[str]) -> Path:
    """The folder Codex is started in to stand at a node: the node's own folder in the tree, or, in a mask, the
    folder the node stands for."""
    if tree.is_mask:
        from ..mask import stands_for
        return stands_for(node, tree_root)
    return _node_dir(tree_root, path)


def _line(tree_root: Path):
    def descend(child: TreeNode) -> str:
        tree, top, _ = load(tree_root)
        hit = find_node(top, child.coord or child.name)
        where = _folder(tree_root, tree, hit[0], hit[1]) if hit else tree_root / child.name
        return (f"- {skill_name(child)} ({child.kind}): run `skilltree adapt codex {tree_root} {where} "
                f"--node {child.coord or child.name}`, then start Codex again in `{where}`")
    return descend


def write(tree_root: str | Path, target: str | Path | None = None, node: str | None = None) -> dict:
    """Write the layer of `node` (the root when None) into `<target>/.agents/skills/`; the target defaults to the
    node's own folder in the tree, the folder Codex is started in to stand at that node."""
    root = Path(tree_root).resolve()
    tree, here, path = load(root, node)
    target = Path(target) if target else _folder(root, tree, here, path)
    rep = write_layer(target, layer(root, node, _line(root)))
    return {**rep, "agent": NAME, "node": skill_name(here), "start_in": str(target)}


def descend(tree_root: str | Path, child: str) -> dict:
    """Stand at `child`: its layer written into its own folder, which is where Codex is started next."""
    return write(tree_root, None, child)
