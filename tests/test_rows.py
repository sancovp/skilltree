"""Rows of the plain kind: fold, the generated ## Frameworks table, the
validate round-trip, and project(policy="flat"/"progressive")."""
from __future__ import annotations

import re
from pathlib import Path

from click.testing import CliRunner

from skilltree import (
    SkillTree,
    TreeNode,
    fold,
    is_valid,
    link_tree,
    materialize,
    project,
    validate,
)
from skilltree.cli import main
from skilltree.cohere import emit
from skilltree.materialize import node_skill_md


def _framework(tmp_path: Path, name: str, desc: str = "does the thing") -> Path:
    d = tmp_path / f"fw-{name}"
    d.mkdir()
    (d / "SKILL.md").write_text(
        f"---\nname: {name}\ndescription: {desc}\n---\n\nThe {name} framework.\n")
    return d


def _volume_tree(tmp_path: Path) -> Path:
    tree = SkillTree(TreeNode("my-shelf", "sc", description="the shelf root", children=[
        TreeNode("patterns", "sc", description="the pattern branch"),
    ]))
    root = tmp_path / "shelf_tree"
    materialize(tree, root)
    return root


def test_fold_adds_row_and_emits_table(tmp_path: Path):
    root = _volume_tree(tmp_path)
    fw = _framework(tmp_path, "alpha", "greek things")
    rep = fold(fw, into="patterns", tree_root=root, relative=False)
    assert rep["ok"] and not rep["updated"] and rep["rows"] == 1
    # manifest carries the row
    tree = SkillTree.load(root / "skilltree.json")
    node = next(n for n in tree.nodes() if n.name == "patterns")
    assert node.frameworks[0]["name"] == "alpha"
    assert node.frameworks[0]["skill_path"].endswith("SKILL.md")
    # SKILL.md carries the generated table with the `name (path)` cell every table reader parses
    body = node_skill_md(root / "patterns", "patterns").read_text()
    assert "## Frameworks" in body
    assert "| Framework | What it's for | Framework skill |" in body
    assert re.search(r"\| alpha \| greek things \| alpha \(/.*?/SKILL\.md\) \|", body)
    assert is_valid(root)


def test_fold_is_idempotent_one_row_per_framework(tmp_path: Path):
    root = _volume_tree(tmp_path)
    fw = _framework(tmp_path, "alpha")
    assert fold(fw, into="patterns", tree_root=root)["rows"] == 1
    rep = fold(fw, into="patterns", tree_root=root, what_for="updated purpose")
    assert rep["updated"] and rep["rows"] == 1          # updated in place, not duplicated
    body = node_skill_md(root / "patterns", "patterns").read_text()
    assert body.count("| alpha |") == 1
    assert "updated purpose" in body


def test_fold_bad_targets_are_reported(tmp_path: Path):
    root = _volume_tree(tmp_path)
    fw = _framework(tmp_path, "alpha")
    assert not fold(fw, into="nope", tree_root=root)["ok"]
    empty = tmp_path / "not-a-framework"
    empty.mkdir()
    assert not fold(empty, into="patterns", tree_root=root)["ok"]


def test_every_writer_quotes_a_coordinate_description(tmp_path: Path):
    # emit and fold write a node's frontmatter through the one writer, so a description that opens
    # with its coordinate's `[` is a quoted scalar a strict YAML parser reads
    import json
    root = _volume_tree(tmp_path)
    fold(_framework(tmp_path, "alpha"), into="patterns", tree_root=root)
    emit(root)
    for smd in (m for m in root.rglob("SKILL.md") if m.parent.name[0].isdigit()):
        line = next(l for l in smd.read_text().splitlines() if l.startswith("description: "))
        value = line[len("description: "):]
        assert value.startswith('"[') and json.loads(value).startswith("["), (smd, value)


def test_emit_regenerates_table_from_model(tmp_path: Path):
    # a re-cohere (emit) must RE-EMIT the folded table, never wipe it
    root = _volume_tree(tmp_path)
    fold(_framework(tmp_path, "alpha"), into="patterns", tree_root=root)
    rep = emit(root)
    assert rep["ok"]
    tree = SkillTree.load(root / "skilltree.json")
    node = next(n for n in tree.nodes() if n.name == "patterns")
    smd = root / "patterns" / ".claude" / "skills" / f"{node.coord}-patterns" / "SKILL.md"
    body = smd.read_text()
    assert body.count("## Frameworks") == 1             # regenerated once, not doubled
    assert "| alpha |" in body


def test_validate_round_trip_catches_drift(tmp_path: Path):
    root = _volume_tree(tmp_path)
    fw = _framework(tmp_path, "alpha")
    fold(fw, into="patterns", tree_root=root)
    assert is_valid(root)
    # dead target: the framework dir vanishes → error
    (fw / "SKILL.md").rename(fw / "GONE.md")
    errs = [v for v in validate(root) if v.severity == "error"]
    assert any("does not resolve" in v.message for v in errs)
    (fw / "GONE.md").rename(fw / "SKILL.md")
    # missing table: SKILL.md hand-stripped of the section → error
    smd = node_skill_md(root / "patterns", "patterns")
    smd.write_text(re.sub(r"\n+## Frameworks\b.*\Z", "\n", smd.read_text(), flags=re.S))
    errs = [v for v in validate(root) if v.severity == "error"]
    assert any("no ## Frameworks table" in v.message for v in errs)


def test_validate_warns_on_undeclared_table_row(tmp_path: Path):
    root = _volume_tree(tmp_path)
    fold(_framework(tmp_path, "alpha"), into="patterns", tree_root=root)
    smd = node_skill_md(root / "patterns", "patterns")
    smd.write_text(smd.read_text() + "| ghost | not in manifest | ghost (/nowhere/SKILL.md) |\n")
    warns = [v for v in validate(root) if v.severity == "warning"]
    assert any("ghost" in v.message and "not declared" in v.message for v in warns)


def test_project_flat_symlinks_rows_and_holder(tmp_path: Path):
    root = _volume_tree(tmp_path)
    fw_a = _framework(tmp_path, "alpha")
    fw_b = _framework(tmp_path, "beta")
    fold(fw_a, into="patterns", tree_root=root)
    fold(fw_b, into="patterns", tree_root=root)
    target = tmp_path / "flat_skills"
    links = project(root, target, policy="flat", node="patterns")
    names = {p.name for p in links}
    assert names == {"alpha", "beta", "patterns"}       # every row + the holder
    for p in links:
        assert p.is_symlink() and (p / "SKILL.md").is_file()
    # the originals stay the source of truth (symlinks, not copies)
    assert (target / "alpha").resolve() == fw_a.resolve()


def test_project_flat_relative_links_and_reruns_cleanly(tmp_path: Path):
    root = _volume_tree(tmp_path)
    fold(_framework(tmp_path, "alpha"), into="patterns", tree_root=root)
    target = tmp_path / "flat_skills"
    project(root, target, policy="flat", node="patterns", link="relative")
    raw = (target / "alpha").readlink()
    assert not raw.is_absolute()                        # relative = portable together
    # idempotent re-run
    links = project(root, target, policy="flat", node="patterns", link="relative")
    assert {p.name for p in links} == {"alpha", "patterns"}


def test_project_flat_self_clobber_guard(tmp_path: Path):
    # projecting INTO the holder's own dir must never destroy the source
    root = _volume_tree(tmp_path)
    fold(_framework(tmp_path, "alpha"), into="patterns", tree_root=root)
    inside = root / "patterns" / ".claude" / "skills"
    links = project(root, inside, policy="flat", node="patterns")
    assert "patterns" not in {p.name for p in links}    # holder self-link skipped
    assert node_skill_md(root / "patterns", "patterns").is_file()   # source intact


def test_relative_fold_survives_relocation(tmp_path: Path):
    # a committed tree: relative rows must validate + project from ANY checkout path
    site_a = tmp_path / "checkout_a"
    site_a.mkdir()
    root = _volume_tree(site_a)
    fw = _framework(site_a, "alpha")
    rep = fold(fw, into="patterns", tree_root=root)            # relative is the default
    assert rep["ok"] and not Path(rep["row"]["skill_path"]).is_absolute()
    assert is_valid(root)
    # relocate the WHOLE checkout (tree + framework move together, like a fresh CI clone)
    site_b = tmp_path / "checkout_b"
    site_a.rename(site_b)
    root_b = site_b / "shelf_tree"
    # emit re-coheres at the NEW location from the manifest (the portable canon). The
    # relative rows need no rewrite — that is the point of a relative path.
    assert emit(root_b)["ok"]
    assert is_valid(root_b)                             # emit + validate = the CI gate flow
    links = project(root_b, tmp_path / "flat_b", policy="flat", node="patterns")
    assert (tmp_path / "flat_b" / "alpha").resolve() == (site_b / "fw-alpha").resolve()
    # emit coordinatized the tree, so the holder projects under its coord identity
    assert {p.name for p in links} == {"alpha", "0.1-patterns"}


def test_project_progressive_matches_link_tree(tmp_path: Path):
    root = _volume_tree(tmp_path)
    a = tmp_path / "user_a"
    b = tmp_path / "user_b"
    via_project = {p.name for p in project(root, a, policy="progressive")}
    via_link_tree = {p.name for p in link_tree(root, user_skills_dir=b)}
    assert via_project == via_link_tree == {"my-shelf", "patterns"}


def test_a_manifest_of_the_plain_kind_loads_and_saves_equal(tmp_path: Path):
    # a manifest written before rows had kinds holds its rows under `frameworks`, and still does
    import json
    root = _volume_tree(tmp_path)
    fold(_framework(tmp_path, "alpha"), into="patterns", tree_root=root)
    before = json.loads((root / "skilltree.json").read_text())
    assert "rows" not in json.dumps(before)                      # no key a 0.3.0 reader lacks
    tree = SkillTree.load(root / "skilltree.json")
    tree.save(root / "skilltree.json")
    assert json.loads((root / "skilltree.json").read_text()) == before
    assert tree.to_manifest()["skilltree"]["children"][0]["frameworks"][0]["name"] == "alpha"


def test_the_rows_module_answers_to_its_earlier_name():
    import skilltree
    from skilltree import rows
    import importlib
    assert importlib.import_module("skilltree." + "to" + "me") is rows
    assert getattr(skilltree, "to" + "me").fold is rows.fold


def test_fold_writes_the_manifest_only_once_the_nodes_page_is_written(tmp_path: Path):
    import json
    root = _volume_tree(tmp_path)
    assert fold(_framework(tmp_path, "alpha"), into="patterns", tree_root=root)["ok"]
    manifest = root / "skilltree.json"
    data = json.loads(manifest.read_text())
    data["skilltree"]["children"][0]["frameworks"].append({"name": "old", "what_for": ""})   # no path: no page draws it
    manifest.write_text(json.dumps(data))
    before = manifest.read_bytes()
    rep = fold(_framework(tmp_path, "beta"), into="patterns", tree_root=root)
    assert not rep["ok"] and "'old'" in rep["error"] and "skill_path" in rep["error"]
    assert manifest.read_bytes() == before                         # the page failed, so the manifest is as it was


def test_a_tree_built_from_another_trees_manifest_keeps_its_rows_leading_to_their_targets(tmp_path):
    """A row's path is relative to its node's folder: built elsewhere, at another depth, the row leads to the same thing, or the
    build says that it leads nowhere."""
    target = tmp_path / "kit" / "x"
    target.mkdir(parents=True)
    (target / "SKILL.md").write_text("---\nname: x\ndescription: d\n---\n\nb\n")
    first = materialize(SkillTree(TreeNode("work", "sc", children=[TreeNode("a")])), tmp_path / "first", coords=True)
    fold(target, into="a", tree_root=first)
    r = CliRunner().invoke(main, ["build", str(first / "skilltree.json"), str(tmp_path / "far" / "away")])
    assert r.exit_code == 0, r.output
    row = SkillTree.load(tmp_path / "far" / "away" / "skilltree.json").root.children[0].rows["frameworks"][0]
    holder = tmp_path / "far" / "away" / "a" / ".claude" / "skills" / "0.1-a"
    assert (holder / row["skill_path"]).resolve() == (target / "SKILL.md").resolve()
    assert CliRunner().invoke(main, ["build", str(first / "skilltree.json"), str(first)]).exit_code == 0      # over itself: as it was
    (target / "SKILL.md").unlink()
    r = CliRunner().invoke(main, ["build", str(first / "skilltree.json"), str(tmp_path / "third")])
    assert r.exit_code == 1 and "does not resolve" in r.output


def test_build_names_the_page_of_the_root_that_stands_there(tmp_path):
    first = materialize(SkillTree(TreeNode("work", "sc", children=[TreeNode("a")])), tmp_path / "first", coords=True)
    r = CliRunner().invoke(main, ["build", str(first / "skilltree.json"), str(tmp_path / "again")])
    assert Path(r.output.rsplit("root: Read ", 1)[1].splitlines()[0]).is_file()
