"""1.6.0 — each fault the reviews read after 0.4.0 to 1.0.0 were merged found, held on a
real folder."""
from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest

from skilltree import (Detector, SkillTree, TreeNode, adapter, cohere, discover, emit, fold, listing, mask, materialize, place,
                       project, register, unemit, unregister, validate)
from skilltree.cohere import relink
from skilltree.detect import load_errors, refresh_detectors


def _skill(folder: Path, name: str | None = None, extra: str = "") -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "SKILL.md").write_text(f"---\nname: {name or folder.name}\ndescription: the {folder.name}\n{extra}---\n\nbody\n", encoding="utf-8")
    return folder


@pytest.fixture
def tree(tmp_path) -> Path:
    return materialize(SkillTree(TreeNode("root", "sc", children=[TreeNode("alpha", children=[TreeNode("one")]),
                                                                 TreeNode("beta")])), tmp_path / "tree", coords=True)


def _files(root: Path) -> dict[str, bytes | None]:
    return {str(p.relative_to(root)): p.read_bytes() if p.is_file() else None for p in sorted(root.rglob("*"))}


@pytest.fixture
def detector():
    made = []

    def make(detect=None, check=None):
        d = Detector("thing", "Things", name=f"d{len(made)}")
        d.detect, d.check = detect or d.detect, check or d.check
        made.append(d)
        register(d)
        return d
    yield make
    for d in made:
        unregister(d)
    refresh_detectors()


# ── names that end in -v<N> ───────────────────────────────────────────────────
def test_two_skills_whose_names_differ_by_a_version_ending_are_two_nodes(tmp_path):
    for n in ("deploy", "deploy-v2", "other"):
        _skill(tmp_path / ".claude" / "skills" / n)
    before = _files(tmp_path)
    assert sorted((n.name, n.versions) for n in discover(tmp_path).root.children) == [("deploy", []), ("deploy-v2", []), ("other", [])]
    assert mask(tmp_path)["skills"] == 3
    (tmp_path / "skilltree-mask.json").unlink()
    assert emit(tmp_path, root_forest=True, forest_name="r")["moves"] == 3
    assert cohere(tmp_path) == [] and [v for v in validate(tmp_path) if v.severity == "error"] == []
    unemit(tmp_path)
    assert _files(tmp_path) == before


def test_a_skill_placed_keeps_the_ending_its_author_wrote(tree, tmp_path):
    assert place(_skill(tmp_path / "deploy-v2"), into="root", tree_root=tree)["node"] == "0.3-deploy-v2"
    assert place(_skill(tmp_path / "deploy"), into="root", tree_root=tree)["node"] == "0.4-deploy"
    assert cohere(tree) == []
    assert place(_skill(tmp_path / "again" / "deploy"), into="root", tree_root=tree)["node"] == "0.4-deploy-v2"
    assert cohere(tree) == [] and [v for v in validate(tree) if v.severity == "error"] == []


# ── place ─────────────────────────────────────────────────────────────────────
def test_unplacing_a_skill_leaves_a_folder_that_was_there_as_it_was(tree, tmp_path):
    (tree / "x").mkdir()
    before = _files(tree)
    assert place(_skill(tmp_path / "x"), into="root", tree_root=tree)["ok"]
    unemit(tree)
    assert _files(tree) == before


@pytest.mark.parametrize("there", ["0.2-beta-v1", "0.2-beta-v2"])
def test_a_placement_refused_has_changed_nothing(tree, tmp_path, there):
    (tree / "beta" / ".claude" / "skills" / there).mkdir()
    before = _files(tree)
    rep = place(_skill(tmp_path / "beta"), into="root", tree_root=tree)
    assert not rep["ok"] and there in rep["error"] and _files(tree) == before


def test_a_placement_keeps_the_trees_form(tree, tmp_path):
    place(_skill(tmp_path / "n1"), into="root", tree_root=tree, localize=True)
    root_skills = tree / ".claude" / "skills"
    assert str(tree) in (root_skills / "0-root-where-you-are" / "SKILL.md").read_text()
    place(_skill(tmp_path / "n2"), into="root", tree_root=tree)          # localized already, and not asked again
    assert f"Read `{tree.resolve()}/n2" in (root_skills / "0-root" / "SKILL.md").read_text()


def test_a_tree_written_with_no_coordinates_is_placed_into_and_adapted_by_its_names(tmp_path):
    root = materialize(SkillTree(TreeNode("root", "sc", children=[TreeNode("a")])), tmp_path / "t")
    assert adapter("codex").write(root)["skills"] == ["root", "a", "root-where-you-are"]
    assert place(_skill(tmp_path / "b"), into="root", tree_root=root)["node"] == "b"
    assert sorted(p.name for p in (root / ".claude" / "skills").iterdir()) == ["root", "root-where-you-are"]
    assert [v for v in validate(root) if v.severity == "error"] == []


# ── the ledger of placements ──────────────────────────────────────────────────
def test_the_place_of_a_node_the_tree_no_longer_holds_is_reported_and_retired(tree, tmp_path):
    project(tree, tmp_path / "sk", policy="flat", node="alpha")
    data = json.loads((tree / "skilltree.json").read_text())
    data["skilltree"]["children"] = data["skilltree"]["children"][1:]
    (tree / "skilltree.json").write_text(json.dumps(data))
    shutil.rmtree(tree / "alpha")
    assert any(f.kind == "stale_placement" and f.name == "alpha" for f in cohere(tree))
    assert emit(tree)["ok"]
    assert cohere(tree) == [] and list((tmp_path / "sk").iterdir()) == []


def test_a_ledger_cut_short_is_one_finding_and_emit_changes_nothing(tree, tmp_path):
    project(tree, tmp_path / "sk")
    ledger = tree / ".skilltree-placements.json"
    ledger.write_text(ledger.read_text()[:40])
    assert [f.kind for f in cohere(tree)] == ["unreadable_ledger"]
    before = _files(tree)
    rep = emit(tree)
    assert not rep["ok"] and str(ledger) in rep["error"] and "delete it" in rep["error"] and _files(tree) == before


# ── what someone wrote ────────────────────────────────────────────────────────
def test_a_section_written_after_the_generated_ones_is_kept(tree, tmp_path):
    md = tree / ".claude" / "skills" / "0-root" / "SKILL.md"
    md.write_text(md.read_text() + "\n## My notes\n\n```\n## not a heading of mine\n```\n\n## More\n\nlast\n")
    emit(tree)
    once = md.read_text()
    assert "## My notes\n\n```\n## not a heading of mine\n```\n\n## More\n\nlast" in once and once.count("## Index summary") == 1
    emit(tree)
    assert md.read_text() == once and validate(tree) == []


def test_every_line_someone_wrote_on_a_page_outlives_every_emit(tree, tmp_path):
    fold(_skill(tmp_path / "fw"), into="root", tree_root=tree)
    md = tree / ".claude" / "skills" / "0-root" / "SKILL.md"
    page = md.read_text()
    mine = ["a line under the summary", "a line among the children", "### a part of mine", "under the table", "| Name | What it's for | Path |",
            "| mine | a table | no path |", "## Index summary\nin a fence", "## Index summary\n\nmy own words under that heading"]
    page = page.replace("\n\n## Descend", f"\n{mine[0]}\n\n## Descend")
    page = page.replace("\n- 0.2-beta", f"\n{mine[1]}\n- 0.2-beta", 1).replace("\n\n## Frameworks", f"\n\n{mine[2]}\n\nits text\n\n## Frameworks")
    page = page.rstrip("\n") + (f"\n\n{mine[3]}\n\n## A table\n\n{mine[4]}\n|---|---|---|\n{mine[5]}\n\n````md\n```\n{mine[6]}\n```\n````\n\n{mine[7]}\n")
    md.write_text(page)
    emit(tree)
    once = md.read_text()
    for words in mine:
        assert once.count(words) == 1, words
    assert "````md\n```\n## Index summary\nin a fence\n```\n````" in once and once.count("): Read `") == 2 and once.count("| fw |") == 1
    for _ in range(3):
        emit(tree)
        assert md.read_text() == once
    assert validate(tree) == [] and cohere(tree) == []


def test_a_table_whose_rows_are_gone_goes_with_them(tree, tmp_path):
    fold(_skill(tmp_path / "fw"), into="beta", tree_root=tree)
    md = tree / "beta" / ".claude" / "skills" / "0.2-beta" / "SKILL.md"
    assert "## Frameworks" in md.read_text()
    data = json.loads((tree / "skilltree.json").read_text())
    data["skilltree"]["children"][1]["frameworks"] = []
    (tree / "skilltree.json").write_text(json.dumps(data))
    emit(tree)
    assert "Framework" not in md.read_text()


def test_an_adapter_writes_over_nothing_that_is_not_its_own(tree, tmp_path):
    for how in ("link", "folder"):
        target = tmp_path / how
        skills = target / ".agents" / "skills"
        skills.mkdir(parents=True)
        if how == "link":
            (skills / "0-root").symlink_to(_skill(tmp_path / "mine"))
        else:
            _skill(skills / "0-root", "mine")
        before = _files(target)
        with pytest.raises(ValueError, match="0-root is not a skill this adapter wrote"):
            adapter("gemini").write(tree, target)
        assert _files(target) == before
    assert "name: mine" in (tmp_path / "mine" / "SKILL.md").read_text()


def test_an_adapters_broken_marker_is_named(tree, tmp_path):
    adapter("gemini").write(tree, tmp_path / "g")
    marker = tmp_path / "g" / ".agents" / "skills" / ".skilltree-layer.json"
    for text in ("{", "{}", '{"skills": 3}'):
        marker.write_text(text)
        with pytest.raises(ValueError, match="skilltree-layer.json cannot be read"):
            adapter("gemini").write(tree, tmp_path / "g")


# ── detectors and rows ────────────────────────────────────────────────────────
def test_two_things_of_one_name_keep_a_row_each_and_both_are_linked(tmp_path, detector):
    detector(lambda f: {"name": "index", "skill_path": "it.txt"} if (f / "it.txt").exists() else None)
    for n in ("a", "b"):
        (tmp_path / "p" / n).mkdir(parents=True)
        (tmp_path / "p" / n / "it.txt").write_text(n)
    _skill(tmp_path / "p" / ".claude" / "skills" / "s")
    _skill(tmp_path / "p" / ".claude" / "skills" / "z")
    emit(tmp_path / "p", root_forest=True)
    assert [v for v in validate(tmp_path / "p") if v.severity == "error"] == []
    names = {p.name for p in project(tmp_path / "p", tmp_path / "sk", policy="flat")}
    assert {"index", "index-b"} <= names


def test_two_rows_of_one_name_in_a_manifest_are_refused(tree, tmp_path):
    fold(_skill(tmp_path / "fw"), into="beta", tree_root=tree)
    data = json.loads((tree / "skilltree.json").read_text())
    data["skilltree"]["children"][1]["frameworks"] *= 2
    (tree / "skilltree.json").write_text(json.dumps(data))
    assert [v.message.split(":")[0] for v in validate(tree)] == ["two rows of kind frameworks are named 'fw'"]


def test_a_detector_that_fails_stops_nothing_and_says_so(tmp_path, detector):
    def fails(*_):
        raise RuntimeError("broken")
    detector(fails)
    detector(lambda f: {"name": f.name, "skill_path": "."} if f.name == "a" else None, fails)
    (tmp_path / "a").mkdir()
    for n in ("s", "z"):
        _skill(tmp_path / ".claude" / "skills" / n)
    assert [r["name"] for r in discover(tmp_path).root.rows["thing"]] == ["a"]
    assert any("its detect failed" in e and "RuntimeError: broken" in e for e in load_errors())
    mask(tmp_path)
    assert ["check-failed" in v.message and v.severity for v in validate(tmp_path)] == ["error"]


def test_a_thing_put_beside_a_masked_node_is_named_with_the_line_that_adds_it_whole(tmp_path, detector):
    d = detector(lambda f: {"name": f.name, "what_for": "found", "skill_path": ".", "size": "3"} if (f / "it").exists() else None)
    d.columns = ("size",)
    p = tmp_path.resolve()
    for n in ("s", "z"):
        _skill(p / ".claude" / "skills" / n)
    mask(p)
    (p / "kit").mkdir()
    (p / "kit" / "it").write_text("")
    found = cohere(p)
    assert [(f.kind, f.name) for f in found] == [("unlisted_row", "kit")]
    assert f"skilltree fold {p / 'kit'} --into 0 --tree {p} --kind thing" in found[0].detail
    from skilltree import add_row
    row = add_row(p / "kit", into="0", tree_root=p, kind="thing")["row"]
    assert (row["what_for"], row["size"], row["skill_path"]) == ("found", "3", str(p / "kit"))
    assert cohere(p) == [] and validate(p) == []


def test_a_row_added_to_an_installed_tree_leaves_its_paths_absolute(tree, tmp_path):
    project(tree, tmp_path / "sk")
    fold(_skill(tmp_path / "fw"), into="alpha", tree_root=tree)
    assert f"Read `{tree.resolve()}/alpha/one" in (tree / "alpha" / ".claude" / "skills" / "0.1-alpha" / "SKILL.md").read_text()


# ── a header never closed ─────────────────────────────────────────────────────
def test_a_header_never_closed_is_the_one_fault_the_gate_names(tmp_path):
    (tmp_path / ".claude" / "skills" / "s").mkdir(parents=True)
    (tmp_path / ".claude" / "skills" / "s" / "SKILL.md").write_text("---\nname: s\ndescription: d\n\nbody\n")
    mask(tmp_path)
    assert ["never closed" in v.message for v in validate(tmp_path)] == [True]
    assert listing([{"name": "s"}], tmp_path)["entries"][0]["name"] == "0-s"


# ── what a table and a header say to another reader ───────────────────────────
def test_a_row_whose_words_hold_a_bar_or_a_line_break_is_one_row(tree, tmp_path):
    fold(_skill(tmp_path / "fw"), into="beta", tree_root=tree, name="a|b", what_for="this | that\nand more")
    page = (tree / "beta" / ".claude" / "skills" / "0.2-beta" / "SKILL.md").read_text()
    assert r"| a\|b | this \| that and more | a\|b (" in page
    assert validate(tree) == [] and emit(tree)["ok"] and validate(tree) == []


MISREAD = ["mend it #1 first", "# a", "true", "No", "12", "1_000", "1.5e3", "0x1F", "12:30", "2026-12-23", "~", "null", "ends in colon:", "? a", "?", "-", ": a",
           "- a", "a: b", "[0] a", "{a", "&a", "*a", "!a", "|", ">", "%a", "@a", "`a", "'a", '"a', ", a", "a\tb #c", " a ", "a\nb", "---", ".inf", "a\x07b", "[0] a \U0001f600 b", "=", "<<"]
AS_IT_IS = ["a \U0001f600 b", "the deploy", "a - b", "it's here", "C:/x", "a#b", "-a", "1.4.1", "12 skills", "yes please", "what is this? — a thing", "x:y"]


@pytest.mark.parametrize("value", MISREAD + AS_IT_IS)
def test_a_header_value_is_read_back_the_same_by_a_yaml_reader(value):
    from skilltree import Skill
    skill = Skill.new("n", "d")
    skill.set("note", value)
    line = next(ln for ln in skill.text().splitlines() if ln.startswith("note:"))
    assert (line != f"note: {value}") == (value in MISREAD), line
    assert Skill.parse(skill.text()).get("note") == value
    yaml = pytest.importorskip("yaml", reason="the other reader is PyYAML, where it is installed")
    assert yaml.safe_load(line) == {"note": value}


def test_skilltrees_version_stays_a_number(tmp_path):
    from skilltree import Skill
    assert "\nversion: 2\n" in Skill.new("n", "d", version=2).text()


# ── only our own lines are rewritten ──────────────────────────────────────────
def test_relink_writes_into_no_sentence_of_the_author(tmp_path):
    src = _skill(tmp_path / "src")
    mine = ("To load it you must use the Read tool. Then go on.\n\nyou must use the Read tool: here too\n\n"
            "- 0.1-a (skill): Read `my/own/line`\n\n```\n## Descend — the next layer (1)\nyou must use the Read tool.\n```")
    (src / "SKILL.md").write_text(f"---\nname: src\ndescription: d\n---\n\n{mine}\n")
    root = materialize(SkillTree(TreeNode("root", "sc", skill_src=str(src), children=[TreeNode("a")])), tmp_path / "t", coords=True)
    md = root / ".claude" / "skills" / "0-root" / "SKILL.md"
    md.write_text(md.read_text().rstrip("\n") + "\n\nBeneath the children: you must use the Read tool: always.\n")
    before = md.read_text()
    assert relink(root, localize=True)["ok"]
    assert "Beneath the children: you must use the Read tool: always." in md.read_text()
    there = md.read_text()
    assert mine in there and f"Read `{root.resolve()}/a/.claude" in there and "Each path below is relative" not in there
    assert relink(root)["ok"] and md.read_text() == before


def test_a_page_saved_with_windows_line_endings_does_not_grow(tree):
    md = tree / ".claude" / "skills" / "0-root" / "SKILL.md"
    md.write_bytes(md.read_bytes().replace(b"\n", b"\r\n") + b"\r\nmy line\r\n")
    for _ in range(3):
        assert emit(tree)["ok"]
        page = md.read_text()
        assert page.count("## Index summary") == page.count("## Descend") == page.count("my line") == 1
    assert validate(tree) == []


def test_a_folder_named_as_the_shell_names_it_keeps_its_own_name(tmp_path, monkeypatch):
    from skilltree import build_map
    p = tmp_path / "garden"
    for n in ("a", "b"):
        _skill(p / ".claude" / "skills" / n)
    monkeypatch.chdir(p)
    assert {f.name for f in cohere(".")} == {"garden"} and discover(".").root.name == "garden"
    assert build_map(".").startswith("# garden")
    (tmp_path / "plot").symlink_to(p)                      # a folder reached by a link is called what it was called
    assert build_map(tmp_path / "plot").startswith("# plot") and discover(tmp_path / "plot").root.name == "plot"
    monkeypatch.chdir(p / ".claude")
    assert build_map("..").startswith("# garden") and discover("..").root.name == "garden"
    monkeypatch.chdir(p)
    assert emit(".", root_forest=True)["ok"] and (p / ".claude" / "skills" / "0-garden" / "SKILL.md").is_file()
    assert cohere(".") == []


def test_a_tree_rooted_with_no_name_is_refused_with_the_way_out(tmp_path, monkeypatch):
    p = tmp_path / "garden"
    for n in ("a", "b"):
        _skill(p / ".claude" / "skills" / n)
    before = _files(p)
    assert emit(p, root_forest=True, forest_name="x")["ok"]
    root = p / ".claude" / "skills"                       # as 1.6.1 left it when it was pointed at `.`
    (root / "0-x").rename(root / "0-")
    for f in (p / "skilltree.json", root / "0-" / "SKILL.md"):
        f.write_text(f.read_text().replace('"name": "x"', '"name": ""').replace("name: 0-x", "name: 0-"))
    journal = p / ".emit-journal.json"
    journal.write_text(journal.read_text().replace("0-x/", "0-/").replace('0-x"', '0-"'))
    assert ["has no name" in v.message for v in validate(p)][0]
    assert unemit(p)["ok"] and {k for k in _files(p)} >= set(before)
    assert emit(p, root_forest=True)["ok"] and (root / "0-garden" / "SKILL.md").is_file() and validate(p) == []
