"""0.7.0 — versioned skills: a skill placed again keeps the earlier as a version; descent and search go to the newest."""
from __future__ import annotations

import json
from pathlib import Path

from click.testing import CliRunner

from skilltree import (SkillTree, TreeNode, cohere, discover, emit, materialize, parse_version, place, search_tree,
                       unemit, validate)
from skilltree.cli import main
from skilltree.model import logical_name


def _skill(folder: Path, name: str, desc: str, body: str, extra: dict[str, str] | None = None) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "SKILL.md").write_text(f"---\nname: {name}\ndescription: {desc}\n---\n\n{body}\n", encoding="utf-8")
    for rel, text in (extra or {}).items():
        (folder / rel).write_text(text, encoding="utf-8")
    return folder


def _tree(tmp: Path) -> Path:
    src = _skill(tmp / "src" / "debug", "debug", "how to debug", "Debug by bisecting.")
    tree = SkillTree(TreeNode("root", "sc", description="the root", children=[
        TreeNode("debug", "cor", skill_src=str(src)),
        TreeNode("explain", "cor", description="how to explain"),
    ]))
    return materialize(tree, tmp / "tree", coords=True)


def _snapshot(root: Path) -> dict[str, bytes | str]:
    out: dict[str, bytes | str] = {}
    for p in sorted(root.rglob("*")):
        rel = str(p.relative_to(root))
        if p.is_symlink():
            out[rel] = "->" + str(p.readlink())
        elif p.is_file():
            out[rel] = p.read_bytes()
        else:
            out[rel] = "dir"
    return out


def test_identity_reads_back_with_its_version():
    assert parse_version("0.1-debug-v2") == ("0.1-debug", 2)
    assert parse_version("0.1-debug") == ("0.1-debug", None)
    assert logical_name("0.1-debug-v3") == "debug"


def test_a_skill_placed_twice_has_two_versions_and_the_breadcrumb_leads_to_the_second(tmp_path):
    root = _tree(tmp_path)
    new = _skill(tmp_path / "incoming" / "debug", "debug", "how to debug, revised", "Debug by reading the trace first.",
                 extra={"notes.txt": "kept with the version"})
    rep = place(new, into="root", tree_root=root)
    assert rep["ok"], rep
    assert rep["version"] == 2
    skills = root / "debug" / ".claude" / "skills"
    assert sorted(p.name for p in skills.iterdir()) == ["0.1-debug-v1", "0.1-debug-v2", "0.1-debug-where-you-are"]
    v1 = (skills / "0.1-debug-v1" / "SKILL.md").read_text()
    v2 = (skills / "0.1-debug-v2" / "SKILL.md").read_text()
    assert "name: 0.1-debug-v1" in v1 and "version: 1" in v1 and "bisecting" in v1
    assert "name: 0.1-debug-v2" in v2 and "version: 2" in v2 and "trace first" in v2
    assert (skills / "0.1-debug-v2" / "notes.txt").read_text() == "kept with the version"
    parent = (root / ".claude" / "skills" / "0-root" / "SKILL.md").read_text()
    assert "debug/.claude/skills/0.1-debug-v2/SKILL.md" in parent
    assert "0.1-debug-v1" not in parent
    manifest = json.loads((root / "skilltree.json").read_text())
    node = manifest["skilltree"]["children"][0]
    assert node["versions"] == [1, 2] and node["newest"] == 2
    assert cohere(root) == []
    assert [v for v in validate(root) if v.severity == "error"] == []
    assert new.is_dir() and (new / "SKILL.md").is_file()          # placing copies, never moves the source


def test_a_third_placement_is_version_three(tmp_path):
    root = _tree(tmp_path)
    place(_skill(tmp_path / "a" / "debug", "debug", "two", "second"), into="root", tree_root=root)
    rep = place(_skill(tmp_path / "b" / "debug", "debug", "three", "third"), into="root", tree_root=root)
    assert rep["version"] == 3
    names = sorted(p.name for p in (root / "debug" / ".claude" / "skills").iterdir())
    assert names == ["0.1-debug-v1", "0.1-debug-v2", "0.1-debug-v3", "0.1-debug-where-you-are"]
    assert cohere(root) == []


def test_search_answers_the_newest_by_default_and_every_version_when_asked(tmp_path):
    root = _tree(tmp_path)
    place(_skill(tmp_path / "in" / "debug", "debug", "how to debug, revised", "Debug by bisecting the trace."),
          into="root", tree_root=root)
    hits = [h for h in search_tree(root, "bisecting") if logical_name(h["name"]) == "debug"]
    assert [h["name"] for h in hits] == ["0.1-debug-v2"]
    every = sorted(h["name"] for h in search_tree(root, "bisecting", newest_only=False)
                   if logical_name(h["name"]) == "debug")
    assert every == ["0.1-debug-v1", "0.1-debug-v2"]


def test_newest_only_leaves_unversioned_skills_of_one_name_apart(tmp_path):
    for where in ("a", "b"):
        _skill(tmp_path / where / ".claude" / "skills" / "deploy", "deploy", f"deploy from {where}", "deploy steps")
    assert len(search_tree(tmp_path, "deploy")) == 2


def test_unemit_undoes_the_placement_byte_for_byte(tmp_path):
    root = _tree(tmp_path)
    before = _snapshot(root)
    place(_skill(tmp_path / "in" / "debug", "debug", "revised", "new body"), into="root", tree_root=root)
    assert _snapshot(root) != before
    rep = unemit(root)
    assert rep["ok"], rep
    assert _snapshot(root) == before


def test_a_new_name_becomes_a_new_child_and_unemit_removes_it(tmp_path):
    root = _tree(tmp_path)
    before = _snapshot(root)
    rep = place(_skill(tmp_path / "in" / "refactor", "refactor", "how to refactor", "Small steps."),
                into="root", tree_root=root)
    assert rep["ok"] and rep["version"] is None and rep["node"] == "0.3-refactor"
    assert (root / "refactor" / ".claude" / "skills" / "0.3-refactor" / "SKILL.md").is_file()
    assert cohere(root) == []
    unemit(root)
    assert _snapshot(root) == before


def test_each_unemit_undoes_one_step_and_the_one_before_stays_undoable(tmp_path):
    root = _tree(tmp_path)
    before = _snapshot(root)
    place(_skill(tmp_path / "a" / "debug", "debug", "two", "second"), into="root", tree_root=root)
    middle = _snapshot(root)
    place(_skill(tmp_path / "b" / "debug", "debug", "three", "third"), into="root", tree_root=root)
    unemit(root)
    assert _snapshot(root) == middle
    unemit(root)
    assert _snapshot(root) == before


def test_cohere_reports_a_breadcrumb_to_an_older_version(tmp_path):
    root = _tree(tmp_path)
    place(_skill(tmp_path / "in" / "debug", "debug", "revised", "new"), into="root", tree_root=root)
    md = root / ".claude" / "skills" / "0-root" / "SKILL.md"
    md.write_text(md.read_text().replace("0.1-debug-v2", "0.1-debug-v1"))
    kinds = [(f.kind, f.name) for f in cohere(root)]
    assert ("stale_version", "debug") in kinds
    emit(root)
    assert cohere(root) == []


def test_discover_reads_the_versions_of_one_skill_as_one_node(tmp_path):
    root = _tree(tmp_path)
    place(_skill(tmp_path / "in" / "debug", "debug", "revised", "new"), into="root", tree_root=root)
    live = discover(root)
    debug = next(c for c in live.root.children if c.name == "debug")
    assert debug.versions == [1, 2]
    assert [f for f in cohere(root) if f.kind == "stray_skill"] == []


def test_emit_gives_every_version_its_coordinate(tmp_path):
    root = tmp_path / "flat"
    root.mkdir()
    _skill(root / ".claude" / "skills" / "alpha-v1", "alpha-v1", "first", "one")
    _skill(root / ".claude" / "skills" / "alpha-v2", "alpha-v2", "second", "two")
    _skill(root / ".claude" / "skills" / "beta", "beta", "other", "b")
    before = _snapshot(root)
    rep = emit(root, root_forest=True, forest_name="flat")
    assert rep["ok"], rep
    names = sorted(p.name for p in (root / "alpha" / ".claude" / "skills").iterdir())
    assert names == ["0.1-alpha-v1", "0.1-alpha-v2", "0.1-alpha-where-you-are"]
    assert "name: 0.1-alpha-v2" in (root / "alpha" / ".claude" / "skills" / "0.1-alpha-v2" / "SKILL.md").read_text()
    assert cohere(root) == []
    unemit(root)
    assert _snapshot(root) == before


def test_validate_warns_when_a_recorded_version_is_gone(tmp_path):
    root = _tree(tmp_path)
    place(_skill(tmp_path / "in" / "debug", "debug", "revised", "new"), into="root", tree_root=root)
    import shutil
    shutil.rmtree(root / "debug" / ".claude" / "skills" / "0.1-debug-v1")
    found = validate(root)
    assert [v for v in found if v.severity == "error"] == []
    assert any("version 1" in v.message for v in found if v.severity == "warning")


def test_the_manifest_keeps_its_versions_across_a_load_and_save(tmp_path):
    tree = SkillTree(TreeNode("r", "sc", children=[TreeNode("x", versions=[1, 2])]))
    path = tree.save(tmp_path / "skilltree.json")
    again = SkillTree.load(path)
    assert again.root.children[0].versions == [1, 2]
    assert again.to_manifest() == tree.to_manifest()


def test_the_command_line_places_and_searches_every_version(tmp_path):
    root = _tree(tmp_path)
    new = _skill(tmp_path / "in" / "debug", "debug", "revised", "Find the failing commit by bisecting.")
    runner = CliRunner()
    res = runner.invoke(main, ["place", str(new), "--into", "0", "--tree", str(root)])
    assert res.exit_code == 0, res.output
    assert "version 2 of 0.1-debug-v2" in res.output
    newest = runner.invoke(main, ["search", str(root), "bisecting"])
    assert "0.1-debug-v2" in newest.output and "0.1-debug-v1" not in newest.output
    every = runner.invoke(main, ["search", str(root), "bisecting", "--all-versions"])
    assert "0.1-debug-v1" in every.output and "0.1-debug-v2" in every.output
    bad = runner.invoke(main, ["place", str(new), "--into", "nowhere", "--tree", str(root)])
    assert bad.exit_code == 1
