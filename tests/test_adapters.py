"""0.8.0 — adapters: the same tree walked under coding agents that load skills differently.

Each agent's reader is recorded here as what that agent loads: Codex reads `.agents/skills/<name>/SKILL.md` one level
deep in the folder it starts in; Gemini reads every `SKILL.md` under `.agents/skills`, at any depth. The proof is the
design's: for each agent, the adapter's output for a node is exactly that node's layer and its summaries, and descending
changes it to the child's.
"""
from __future__ import annotations

from pathlib import Path

from click.testing import CliRunner

from skilltree import SkillTree, TreeNode, cohere, materialize, validate
from skilltree.adapters import MARKER, SKILLS_DIR, adapter, codex, gemini
from skilltree.cli import main


def codex_reads(start: Path) -> dict[str, str]:
    """What Codex loads when started in `start`: each skill folder one level under `.agents/skills`."""
    folder = start / SKILLS_DIR
    if not folder.is_dir():
        return {}
    return {d.name: (d / "SKILL.md").read_text() for d in sorted(folder.iterdir())
            if d.is_dir() and (d / "SKILL.md").is_file()}


def gemini_reads(folder: Path) -> dict[str, str]:
    """What Gemini loads from `folder`: every SKILL.md under `.agents/skills`, however deep."""
    base = folder / SKILLS_DIR
    return {p.parent.name: p.read_text() for p in sorted(base.rglob("SKILL.md"))} if base.is_dir() else {}


def _tree(tmp: Path) -> Path:
    tree = SkillTree(TreeNode("root", "sc", description="the root", children=[
        TreeNode("debug", "cor", description="how to debug", children=[
            TreeNode("bisect", "ac", description="halve the range"),
            TreeNode("trace", "ac", description="read the trace first"),
        ]),
        TreeNode("explain", "cor", description="how to explain"),
    ]))
    return materialize(tree, tmp / "tree", coords=True)


ROOT_LAYER = {"0-root", "0.1-debug", "0.2-explain", "0-root-where-you-are"}
DEBUG_LAYER = {"0.1-debug", "0.1.1-bisect", "0.1.2-trace", "0.1-debug-where-you-are"}


def test_codex_reads_exactly_the_root_layer_and_descends_by_restarting_at_the_child(tmp_path):
    root = _tree(tmp_path)
    rep = codex.write(root)
    assert rep["ok"] and Path(rep["start_in"]) == root.resolve()
    seen = codex_reads(root)
    assert set(seen) == ROOT_LAYER
    # the summaries travel with the layer: the branch's own index summary names its children
    assert "bisect" in seen["0.1-debug"]
    # descent is told the Codex way, never by the Read tool
    assert "skilltree adapt codex" in seen["0-root"] and "start Codex again" in seen["0-root"]
    assert "use the **Read tool**" not in seen["0-root"]

    down = codex.descend(root, "0.1")
    assert Path(down["start_in"]) == (root / "debug").resolve()
    assert set(codex_reads(root / "debug")) == DEBUG_LAYER
    # the leaves carry no descend block
    assert "## Descend" not in codex_reads(root / "debug")["0.1.1-bisect"]


def test_gemini_holds_one_layer_at_a_time_in_one_folder(tmp_path):
    root = _tree(tmp_path)
    target = tmp_path / "gemini"
    gemini.write(root, target)
    seen = gemini_reads(target)
    assert set(seen) == ROOT_LAYER
    assert "skilltree adapt gemini" in seen["0-root"] and "reload skills" in seen["0-root"]
    # the eager load sees nothing below the layer: no leaf of the tree is in the folder
    assert not any(n.endswith(("bisect", "trace")) for n in seen)

    gemini.descend(root, target, "debug")
    seen = gemini_reads(target)
    assert set(seen) == DEBUG_LAYER
    assert "0.2-explain" not in seen and "0-root" not in seen


def test_an_adapter_removes_only_what_it_wrote(tmp_path):
    root = _tree(tmp_path)
    target = tmp_path / "gemini"
    own = target / SKILLS_DIR / "my-own-skill"
    own.mkdir(parents=True)
    (own / "SKILL.md").write_text("---\nname: my-own-skill\ndescription: not the tree's\n---\n\nmine\n")
    gemini.write(root, target)
    gemini.descend(root, target, "0.1")
    assert set(gemini_reads(target)) == DEBUG_LAYER | {"my-own-skill"}
    assert (target / SKILLS_DIR / MARKER).is_file()


def test_the_tree_itself_is_never_changed_by_an_adapter(tmp_path):
    root = _tree(tmp_path)
    before = {str(p.relative_to(root)): p.read_bytes() for p in root.rglob("*") if p.is_file()}
    gemini.write(root, tmp_path / "gemini", "0.1")
    codex.write(root, None, "0.1")
    after = {str(p.relative_to(root)): p.read_bytes() for p in root.rglob("*")
             if p.is_file() and ".agents" not in p.parts}
    assert before == after
    assert cohere(root) == [] and validate(root) == []


def test_an_unknown_node_or_agent_is_refused(tmp_path):
    root = _tree(tmp_path)
    try:
        codex.write(root, None, "nowhere")
    except ValueError as exc:
        assert "nowhere" in str(exc)
    else:
        raise AssertionError("an unknown node was accepted")
    try:
        adapter("cursor")
    except ValueError as exc:
        assert "codex, gemini" in str(exc)
    else:
        raise AssertionError("an unknown agent was accepted")


def test_the_command_line_adapts_and_descends(tmp_path):
    root = _tree(tmp_path)
    runner = CliRunner()
    out = runner.invoke(main, ["adapt", "codex", str(root)])
    assert out.exit_code == 0, out.output
    assert "start Codex in" in out.output and set(codex_reads(root)) == ROOT_LAYER
    target = tmp_path / "g"
    out = runner.invoke(main, ["adapt", "gemini", str(root), str(target), "--node", "0.1"])
    assert out.exit_code == 0, out.output
    assert set(gemini_reads(target)) == DEBUG_LAYER
    out = runner.invoke(main, ["adapt", "gemini", str(root)])
    assert out.exit_code == 1 and "needs TARGET" in out.output
