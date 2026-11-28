"""Search tests: FTS5/BM25 + coordinate-scoped subtree search."""
from __future__ import annotations

from pathlib import Path

from skilltree import SkillTree, TreeNode, build_index, materialize, search, search_tree


def _tree() -> SkillTree:
    return SkillTree(TreeNode("cc-skill-tree", "sc", description="root of the cognition tree", children=[
        TreeNode("reason", "cor", description="how to reason carefully", children=[
            TreeNode("einstein", "cor", description="fix the invariant, run a thought experiment"),
        ]),
        TreeNode("debug", "cor", description="find the bug: symptom, repro, localize", children=[
            TreeNode("symptom-attn", "ac", description="attend to the symptom first"),
        ]),
    ]))


def test_search_finds_by_description(tmp_path: Path):
    root = tmp_path / "t"
    materialize(_tree(), root, coords=True)
    hits = search_tree(root, "thought experiment")
    assert any("einstein" in h["name"] for h in hits)


def test_search_ranks_relevant_first(tmp_path: Path):
    root = tmp_path / "t"
    materialize(_tree(), root, coords=True)
    hits = search_tree(root, "symptom repro localize")
    assert hits and "debug" in hits[0]["name"]


def test_coordinate_scope_restricts_to_subtree(tmp_path: Path):
    root = tmp_path / "t"
    materialize(_tree(), root, coords=True)
    con = build_index(root)
    # "attend" appears under the debug subtree (0.2). Scope to reason (0.1) → no hit.
    assert search(con, "attend symptom", scope_coord="0.2")          # found under debug
    assert search(con, "attend symptom", scope_coord="0.1") == []    # not under reason


def test_coords_are_carried_in_results(tmp_path: Path):
    root = tmp_path / "t"
    materialize(_tree(), root, coords=True)
    hits = search_tree(root, "reason")
    assert any(h["coord"] for h in hits)            # coordinate addresses come back with hits


def test_any_query_is_answered_and_never_raises(tmp_path: Path):
    # a query's words are passed to FTS5 as quoted terms, so quotes, operator words, punctuation and
    # a query with no word at all are answered — a query with no word, with no hits — and never raise
    root = tmp_path / "t"
    materialize(_tree(), root, coords=True)
    con = build_index(root)
    for q in ('"', "NOT", "AND", "symptom AND", "NOT symptom", "OR NEAR", "***", "", "   "):
        assert isinstance(search(con, q), list), q
    assert any("symptom-attn" in h["name"] for h in search(con, "NOT symptom"))
    assert search(con, "***") == [] and search(con, "") == []


def test_a_yaml_only_escape_in_a_description_never_raises(tmp_path: Path):
    # YAML's double-quoted style is wider than JSON's: a description holding a backslash another author wrote
    # is read back as its text when it can be, and as written otherwise, and the search answers
    d = tmp_path / "x"
    d.mkdir()
    (d / "SKILL.md").write_text('---\nname: 0.1-x\ndescription: "copy to C:\\Users\\me, then deploy"\n---\ndeploy\n')
    (tmp_path / "y").mkdir()
    (tmp_path / "y" / "SKILL.md").write_text('---\nname: 0.2-y\ndescription: "a \\_ b"\n---\ndeploy\n')
    hits = search(build_index(tmp_path), "deploy")
    assert {h["name"] for h in hits} == {"0.1-x", "0.2-y"}
    assert all(not h["description"].startswith('"') for h in hits)


def test_a_quoted_name_keeps_its_coordinate(tmp_path: Path):
    # a name the writer quoted (it holds ": ") is read back as its text, so its coordinate scopes the search
    d = tmp_path / "a"
    d.mkdir()
    (d / "SKILL.md").write_text('---\nname: "0.1-a: b"\ndescription: deploy\n---\ndeploy\n')
    hits = search(build_index(tmp_path), "deploy", scope_coord="0.1")
    assert [(h["name"], h["coord"]) for h in hits] == [("0.1-a: b", "0.1")]
