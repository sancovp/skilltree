"""1.0.0 — the positional map, and the ledger of placements.

The design's proof: an agent moved through a tree is shown, at each step, the branches above and around it; a placement
removed by hand is reported and restored.
"""
from __future__ import annotations

import io
import json
from pathlib import Path

from click.testing import CliRunner

from skilltree import (SkillTree, TreeNode, cohere, discover, emit, materialize, place, project, search_tree, unemit,
                       validate)
from skilltree.cli import main
from skilltree.forest import LEDGER, missing_placements, placements, unproject
from skilltree.position import (MAP_MARK, hook, is_map_dir, register_section, unregister_section, write_map,
                                write_maps)


def _tree(tmp: Path) -> Path:
    tree = SkillTree(TreeNode("root", "sc", description="the root", children=[
        TreeNode("debug", "cor", description="how to debug", children=[
            TreeNode("bisect", "ac", description="halve the range"),
            TreeNode("trace", "ac", description="read the trace first"),
        ]),
        TreeNode("explain", "cor", description="how to explain", children=[
            TreeNode("simplify", "ac", description="the simplest form"),
        ]),
        TreeNode("deploy", "cor", description="how to ship"),
    ]))
    root = materialize(tree, tmp / "tree", coords=True)
    emit(root)
    return root


def _map(root: Path, *path: str) -> str:
    d = root.joinpath(*path[:-1]) if len(path) > 1 else root
    md = next((d / ".claude" / "skills").glob(f"{path[-1]}-where-you-are/SKILL.md"))
    return md.read_text()


def test_an_agent_moved_through_the_tree_is_shown_the_branches_above_and_around_it_at_each_step(tmp_path):
    root = _tree(tmp_path)
    at_root = _map(root, "0-root")
    assert "You are at **0-root**" in at_root
    for branch in ("0.1-debug", "0.2-explain", "0.3-deploy"):
        assert branch in at_root.split("## The top-level branches")[1].split("##")[0]

    at_debug = _map(root, "debug", "0.1-debug")
    path = at_debug.split("## The path down to here")[1].split("##")[0]
    assert "0-root" in path and "0.1-debug" in path and "← you are here" in path
    around = at_debug.split("## Around you at each level")[1].split("##")[0]
    assert "under 0-root: 0.1-debug, beside it 0.2-explain, 0.3-deploy" in around
    assert "0.1.1-bisect" in at_debug.split("## Below you")[1]

    at_leaf = _map(root, "debug", "bisect", "0.1.1-bisect")
    around = at_leaf.split("## Around you at each level")[1].split("##")[0]
    assert "under 0-root: 0.1-debug, beside it 0.2-explain, 0.3-deploy" in around
    assert "under 0.1-debug: 0.1.1-bisect, beside it 0.1.2-trace" in around
    top = at_leaf.split("## The top-level branches")[1].split("##")[0]
    assert "0.1-debug" in top and "← your branch" in top and "0.2-explain" in top
    assert "a leaf — nothing below" in at_leaf
    # every path the map names resolves from the node's own folder
    leaf_dir = root / "debug" / "bisect"
    for rel in [l.split("Read `")[1].split("`")[0] for l in at_leaf.splitlines() if "Read `" in l]:
        assert (leaf_dir / rel).is_file(), rel


def test_the_maps_are_never_taken_for_nodes(tmp_path):
    root = _tree(tmp_path)
    maps = [d for d in root.rglob("*-where-you-are") if is_map_dir(d)]
    assert len(maps) == 7 and all((d / MAP_MARK).is_file() for d in maps)
    assert cohere(root) == [] and validate(root) == []
    assert len(discover(root).nodes()) == 7
    hits = search_tree(root, "where you are tree path branches")
    assert not any("where-you-are" in h["name"] for h in hits)


def test_the_position_hook_rewrites_and_hands_over_the_map_of_the_node_just_read(tmp_path):
    root = _tree(tmp_path)
    md = root / "explain" / ".claude" / "skills" / "0.2-explain" / "SKILL.md"
    mapmd = root / "explain" / ".claude" / "skills" / "0.2-explain-where-you-are" / "SKILL.md"
    mapmd.write_text("stale")
    out = io.StringIO()
    assert hook(io.StringIO(json.dumps({"tool_name": "Read", "tool_input": {"file_path": str(md)}})), out) == 0
    ctx = json.loads(out.getvalue())["hookSpecificOutput"]
    assert ctx["hookEventName"] == "PostToolUse" and "You are at **0.2-explain**" in ctx["additionalContext"]
    assert "You are at **0.2-explain**" in mapmd.read_text()
    for event in ({"tool_name": "Bash", "tool_input": {"command": "ls"}},
                  {"tool_name": "Read", "tool_input": {"file_path": str(root / "skilltree.json")}},
                  {"tool_name": "Read", "tool_input": {"file_path": str(mapmd)}}):
        out = io.StringIO()
        assert hook(io.StringIO(json.dumps(event)), out) == 0 and out.getvalue() == ""
    assert hook(io.StringIO("not json"), io.StringIO()) == 0


def test_a_layer_above_adds_its_own_section_and_skilltree_names_none(tmp_path):
    root = _tree(tmp_path)
    assert "## Zones" not in _map(root, "0-root")

    def zones(tree_root, node, path):
        return ("Zones", f"- the zone that holds {node.name}")

    def broken(tree_root, node, path):
        raise RuntimeError("boom")
    register_section(zones)
    register_section(broken)
    try:
        text = write_map(root, "0.1").read_text()
    finally:
        unregister_section(zones)
        unregister_section(broken)
    assert "## Zones\n- the zone that holds debug" in text
    assert "boom" not in text


def test_placing_a_skill_redraws_every_map_and_unemit_undoes_it(tmp_path):
    root = _tree(tmp_path)
    src = tmp_path / "incoming" / "review"
    src.mkdir(parents=True)
    (src / "SKILL.md").write_text("---\nname: review\ndescription: how to review\n---\n\nRead the diff whole.\n")
    before = _map(root, "debug", "bisect", "0.1.1-bisect")
    assert place(src, into="root", tree_root=root)["ok"]
    after = _map(root, "debug", "bisect", "0.1.1-bisect")
    assert "0.4-review" in after and "0.4-review" not in before
    unemit(root)
    assert _map(root, "debug", "bisect", "0.1.1-bisect") == before


def test_a_placement_removed_by_hand_is_reported_and_restored(tmp_path):
    root = _tree(tmp_path)
    target = tmp_path / "home" / ".claude" / "skills"
    links = project(root, target)
    assert {p.name for p in links} == {"0-root", "0.1-debug", "0.2-explain", "0.3-deploy"}
    assert (root / LEDGER).is_file() and placements(root)[0]["policy"] == "progressive"
    assert cohere(root) == []
    (target / "0.2-explain").unlink()
    found = [f for f in cohere(root) if f.kind == "missing_placement"]
    assert [f.name for f in found] == ["0.2-explain"]
    rep = emit(root)
    assert rep["restored"] == 4 and (target / "0.2-explain").is_symlink()
    assert cohere(root) == [] and missing_placements(root) == []
    assert sorted(unproject(root, target)) == ["0-root", "0.1-debug", "0.2-explain", "0.3-deploy"]
    assert not (root / LEDGER).exists() and not any(target.iterdir())


def test_the_command_line_shows_writes_and_hooks(tmp_path):
    root = _tree(tmp_path)
    runner = CliRunner()
    out = runner.invoke(main, ["position", str(root), "--node", "0.1.2"])
    assert out.exit_code == 0 and "You are at **0.1.2-trace**" in out.output
    out = runner.invoke(main, ["position", str(root), "--all"])
    assert out.exit_code == 0 and "0 new" in out.output
    md = root / "deploy" / ".claude" / "skills" / "0.3-deploy" / "SKILL.md"
    out = runner.invoke(main, ["position", "--hook"],
                        input=json.dumps({"tool_name": "Read", "tool_input": {"file_path": str(md)}}))
    assert out.exit_code == 0 and "0.3-deploy" in json.loads(out.output)["hookSpecificOutput"]["additionalContext"]
    assert runner.invoke(main, ["position"]).exit_code == 1
    assert runner.invoke(main, ["position", str(root), "--node", "nowhere"]).exit_code == 1
    target = tmp_path / "t"
    project(root, target)
    out = runner.invoke(main, ["unproject", str(root), str(target)])
    assert out.exit_code == 0 and "retired 4" in out.output
    assert write_maps(root) == []


# ── what the review of 1.0.0 found: each test below fails on the first build of 1.0.0 ──────────────────────────────
def _readdress(root: Path) -> None:
    """Put a new branch first, so every other branch's coordinate moves."""
    tree = SkillTree.load(root / "skilltree.json")
    tree.root.children.insert(0, TreeNode("alpha", "cor", description="first now"))
    tree.save(root / "skilltree.json")


def _maps(root: Path) -> list[Path]:
    return sorted(d for d in root.rglob("*-where-you-are") if is_map_dir(d))


def test_a_map_whose_node_moved_or_left_is_reported_and_removed(tmp_path):
    root = _tree(tmp_path)
    _readdress(root)
    emit(root)
    maps = _maps(root)
    assert len(maps) == len(discover(root).nodes()) == 8
    for d in maps:                                  # every map's address is its own node's
        coord = d.name.split("-")[0]
        assert f"address `{coord}`" in (d / "SKILL.md").read_text()
    assert not (root / "debug" / ".claude" / "skills" / "0.1-debug-where-you-are").exists()
    stray = root / "explain" / ".claude" / "skills" / "9.9-old-where-you-are"
    stray.mkdir()
    (stray / MAP_MARK).write_text("x")
    (stray / "SKILL.md").write_text("---\nname: old\ndescription: old\n---\n")
    assert [f.kind for f in cohere(root)] == ["stale_map"]
    emit(root)
    assert not stray.exists() and cohere(root) == []


def test_a_projection_follows_the_tree_when_its_coordinates_move(tmp_path):
    root = _tree(tmp_path)
    target = tmp_path / "skills"
    project(root, target)
    _readdress(root)
    assert any(f.kind in ("missing_placement", "stale_placement") for f in cohere(root))
    emit(root)
    names = sorted(p.name for p in target.iterdir())
    assert names == ["0-root", "0.1-alpha", "0.2-debug", "0.3-explain", "0.4-deploy"]
    assert all((target / n).exists() for n in names)            # none dangling
    assert cohere(root) == []


def test_a_projected_tree_keeps_its_installed_form_and_its_maps_resolve(tmp_path):
    root = _tree(tmp_path)
    target = tmp_path / "skills"
    project(root, target)
    crumbs = lambda: (root / ".claude" / "skills" / "0-root" / "SKILL.md").read_text()
    assert str(root.resolve()) in crumbs()                       # installed: absolute
    emit(root)                                                   # no link missing
    assert str(root.resolve()) in crumbs()
    (target / "0.2-explain").unlink()
    rep = emit(root)                                             # a link missing: the same form
    assert rep["localized"] and str(root.resolve()) in crumbs()
    via_link = target / "0.1-debug" / "SKILL.md"
    out = io.StringIO()
    hook(io.StringIO(json.dumps({"tool_name": "Read", "tool_input": {"file_path": str(via_link)}})), out)
    ctx = json.loads(out.getvalue())["hookSpecificOutput"]["additionalContext"]
    assert f"this node's folder is {(root / 'debug').resolve()}" in ctx
    for rel in [l.split("Read `")[1].split("`")[0] for l in ctx.splitlines() if "Read `" in l]:
        assert Path(rel).is_absolute() and Path(rel).is_file(), rel


def test_the_hook_shows_the_map_in_a_tree_it_cannot_write(tmp_path):
    root = _tree(tmp_path)
    md = root / "deploy" / ".claude" / "skills" / "0.3-deploy" / "SKILL.md"
    mapdir = root / "deploy" / ".claude" / "skills" / "0.3-deploy-where-you-are"
    for f in mapdir.iterdir():
        f.chmod(0o444)
    mapdir.chmod(0o555)
    try:
        out = io.StringIO()
        hook(io.StringIO(json.dumps({"tool_name": "Read", "tool_input": {"file_path": str(md)}})), out)
    finally:
        mapdir.chmod(0o755)
        for f in mapdir.iterdir():
            f.chmod(0o644)
    assert "You are at **0.3-deploy**" in json.loads(out.getvalue())["hookSpecificOutput"]["additionalContext"]


def test_two_trees_in_one_place_never_overwrite_each_other(tmp_path):
    a, b = _tree(tmp_path / "a"), _tree(tmp_path / "b")
    target = tmp_path / "skills"
    project(a, target)
    project(b, target)
    kinds = {f.kind for f in cohere(a)}
    assert kinds == {"placement_conflict"} and cohere(b) == []
    emit(a)
    assert str(b.resolve()) in str((target / "0.1-debug").resolve())   # B's link left as it is
    assert cohere(b) == []
    unproject(a, target)
    assert sorted(p.name for p in target.iterdir()) == ["0-root", "0.1-debug", "0.2-explain", "0.3-deploy"]
    assert all(str(b.resolve()) in str((target / n).resolve()) for n in ("0-root", "0.3-deploy"))


def test_a_rebuilt_tree_keeps_its_ledger(tmp_path):
    root = _tree(tmp_path)
    project(root, tmp_path / "skills")
    tree = SkillTree.load(root / "skilltree.json")
    materialize(tree, root)
    assert placements(root) and (root / LEDGER).is_file()


def test_a_map_name_never_passes_the_platform_limit(tmp_path):
    long = "x" * 58
    tree = SkillTree(TreeNode("root", "sc", description="r", children=[TreeNode(long, "cor", description="d")]))
    root = materialize(tree, tmp_path / "tree", coords=True)
    emit(root)
    assert all(len(d.name) <= 64 for d in _maps(root))
    assert (root / long / ".claude" / "skills" / "0.1-where-you-are").is_dir()
    assert cohere(root) == []


def test_no_reader_takes_a_map_and_a_map_left_in_a_flat_folder_goes(tmp_path):
    root = _tree(tmp_path)
    from skilltree import search_folder
    hits = search_folder(root / "debug" / ".claude" / "skills", "where you are", exts=(".md",))
    assert not any("where-you-are" in h["path"] for h in hits)
    flat = tmp_path / "flat"
    for s in ("alpha", "beta"):
        d = flat / ".claude" / "skills" / s
        d.mkdir(parents=True)
        (d / "SKILL.md").write_text(f"---\nname: {s}\ndescription: {s}\n---\n\n{s}\n")
    left = flat / ".claude" / "skills" / "0.1-old-where-you-are"
    left.mkdir()
    (left / MAP_MARK).write_text("x")
    (left / "SKILL.md").write_text("---\nname: 0.1-old-where-you-are\ndescription: old\n---\n")
    assert "stale_map" in {f.kind for f in cohere(flat)}
    before = {str(p.relative_to(flat)): p.read_bytes() for p in flat.rglob("*") if p.is_file()}
    emit(flat, root_forest=True, forest_name="flat")
    assert not left.exists() and cohere(flat) == []
    unemit(flat)
    assert {str(p.relative_to(flat)): p.read_bytes() for p in flat.rglob("*") if p.is_file()} == before


def test_a_wide_tree_names_its_far_branches_briefly(tmp_path):
    kids = [TreeNode(f"b{i:03d}", "cor", description=f"branch number {i} described at length") for i in range(40)]
    root = materialize(SkillTree(TreeNode("root", "sc", description="r", children=kids)), tmp_path / "t", coords=True)
    emit(root)
    text = _map(root, "b007", "0.8-b007")
    top = text.split("## The top-level branches")[1].split("##")[0]
    assert "branch number 7 described" in top and "branch number 8 described" not in top


def test_the_map_sections_are_read_once_across_every_map_and_again_after_refresh(tmp_path: Path, monkeypatch):
    from skilltree import position as pos
    from skilltree.position import refresh_sections
    reads: list[str] = []
    real = pos.entry_points
    monkeypatch.setattr(pos, "entry_points", lambda **kw: reads.append(kw.get("group")) or real(**kw))
    refresh_sections()
    root = _tree(tmp_path)                                         # emit writes every node's map
    write_maps(root)
    assert reads == ["skilltree.map_sections"]                     # one read for every map
    refresh_sections()
    write_map(root, "0.1")
    assert reads == ["skilltree.map_sections", "skilltree.map_sections"]
