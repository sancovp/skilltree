"""`skilltree search` over any folder. ONE FTS5/BM25 engine; the
`--scope` coordinate filter is the only difference between coordinate-free and tree-aware search."""
from __future__ import annotations

from pathlib import Path

from skilltree.search import search_folder, build_index, search, DEFAULT_EXTS


def test_foldersearch_plain_folder_is_coordinate_free(tmp_path):
    """Any folder of text — no coordinates needed."""
    (tmp_path / "a.md").write_text("# Kubernetes\ningress timeout tuning and retries\n")
    (tmp_path / "b.txt").write_text("refund policy: thirty days, no questions asked\n")
    hits = search_folder(tmp_path, "ingress timeout")
    assert hits and hits[0]["path"].endswith("a.md")
    assert hits[0]["coord"] == ""                       # coordinate-free


def test_skillsearch_scope_restricts_to_a_coordinate_subtree(tmp_path):
    """SKILL.md carrying <coord>-<name> frontmatter → --scope restricts to a subtree.
    (One engine for both.)"""
    def sk(coord: str, name: str) -> None:
        d = tmp_path / name
        d.mkdir()
        (d / "SKILL.md").write_text(
            f"---\nname: {coord}-{name}\ndescription: d\n---\n\ndeploy rollback steps\n")
    sk("0.1", "alpha")
    sk("0.2", "beta")
    sk("0.2.1", "gamma")          # same terms, different branch / deeper

    allhits = search_folder(tmp_path, "deploy rollback")
    assert len(allhits) >= 3                              # unscoped finds all

    scoped = search_folder(tmp_path, "deploy rollback", scope_coord="0.2")
    assert {h["coord"] for h in scoped} == {"0.2", "0.2.1"}   # only 0.2 + its descendant


def test_cli_searches_a_tree_and_a_folder_under_a_hidden_ancestor(tmp_path):
    """The command line finds a tree's skills (they sit under `.claude/`), and a plain folder's
    files even when the folder itself sits inside a hidden folder."""
    from click.testing import CliRunner
    from skilltree import SkillTree, TreeNode, materialize
    from skilltree.cli import main
    tree = tmp_path / "tree"
    materialize(SkillTree(TreeNode("root", "sc", children=[
        TreeNode("debug", "cor", description="find the bug: symptom, repro, localize")])), tree, coords=True)
    out = CliRunner().invoke(main, ["search", str(tree), "symptom repro", "--scope", "0.1"])
    assert out.exit_code == 0 and "0.1-debug" in out.output
    notes = tmp_path / ".hidden" / "notes"
    notes.mkdir(parents=True)
    (notes / "a.md").write_text("# Ingress\ningress timeout tuning\n")
    out = CliRunner().invoke(main, ["search", str(notes), "ingress timeout"])
    assert out.exit_code == 0 and "a.md" in out.output


def test_one_engine_same_search_function(tmp_path):
    """foldersearch and skillsearch go through the SAME build_index + search; coord is just empty
    when the file has no <coord>-<name> name."""
    (tmp_path / "note.md").write_text("# Title\nsome uniquely searchable content here\n")
    con = build_index(tmp_path, exts=DEFAULT_EXTS)
    hits = search(con, "uniquely searchable")
    assert hits and hits[0]["coord"] == ""
