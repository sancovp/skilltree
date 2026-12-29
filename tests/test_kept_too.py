"""What a person put where SkillTree writes again and the tree's own record or a map's marks did not tell: words between the
marks of a map, a row a `fold` added, a version that is no number."""
import json
import warnings

import pytest
from click.testing import CliRunner

from skilltree import SkillTree, TreeNode, emit, fold, materialize, place, unemit, write_map
from skilltree.cli import main
from skilltree.cohere import relink
from skilltree.mapper import BEGINS, ENDS
from skilltree.wrote import KEPT, WROTE


def _skill(folder, desc="what it does", body="its body", head=""):
    folder.mkdir(parents=True)
    (folder / "SKILL.md").write_text(f"---\nname: {folder.name}\ndescription: {desc}\n{head}---\n\n{body}\n")
    return folder


def _told(call):
    with warnings.catch_warnings(record=True) as told:
        warnings.simplefilter("always")
        call()
    return [str(w.message) for w in told]


# ── a map's marks ────────────────────────────────────────────────────────────
@pytest.fixture
def mapped(tmp_path):
    root = tmp_path / "s"
    _skill(root / "a")
    write_map(root)
    return root


def test_words_between_the_marks_of_a_map_are_kept_and_named(mapped):
    page = mapped / "CLAUDE.md"
    mine = page.read_text().replace("## Branches", "MY WORDS\n\n## Branches")
    page.write_text(mine)
    out = CliRunner().invoke(main, ["map", str(mapped), "--write"])
    kept = mapped / KEPT / "1" / "CLAUDE.md"
    assert out.exit_code == 0 and str(kept) in out.output and kept.read_text() == mine
    assert "MY WORDS" not in page.read_text()
    assert _told(lambda: write_map(mapped)) == [] and not (mapped / KEPT / "2").exists()


def test_a_line_taken_out_of_a_map_counts_too(mapped):
    page = mapped / "CLAUDE.md"
    page.write_text(page.read_text().replace("## Index (addressable)\n", ""))
    assert len(_told(lambda: write_map(mapped))) == 1


def test_a_map_nobody_wrote_in_is_written_again_without_a_word(mapped):
    _skill(mapped / "b")                                                     # the skills changed, the map did not
    assert _told(lambda: write_map(mapped)) == []
    page = mapped / "CLAUDE.md"
    page.write_bytes(b"above\r\n" + page.read_bytes().replace(b"\n", b"\r\n") + b"below")      # an editor's line endings
    assert _told(lambda: write_map(mapped)) == [] and not (mapped / KEPT).exists()
    assert page.read_bytes().startswith(b"above\r\n") and page.read_bytes().endswith(b"below")


def test_an_older_map_says_no_sum_and_is_kept_only_where_it_differs(mapped):
    page = mapped / "CLAUDE.md"
    older = "".join(ln for ln in page.read_text().splitlines(True) if not ln.startswith("<!-- sum:"))
    page.write_text(older)
    assert _told(lambda: write_map(mapped)) == []
    page.write_text(older.replace("## Branches", "MY WORDS\n\n## Branches"))
    assert len(_told(lambda: write_map(mapped))) == 1
    assert "MY WORDS" in (mapped / KEPT / "1" / "CLAUDE.md").read_text()


def test_nothing_between_the_marks_is_nothing_to_keep(tmp_path):
    _skill(tmp_path / "a")
    (tmp_path / "CLAUDE.md").write_text(f"mine\n{BEGINS}\n{ENDS}\n")
    assert _told(lambda: write_map(tmp_path)) == [] and not (tmp_path / KEPT).exists()


# ── a row a fold added ───────────────────────────────────────────────────────
@pytest.fixture
def made(tmp_path):
    """A tree of two nodes, a third skill beside it, and the call that writes the tree again from its own manifest."""
    a, x = _skill(tmp_path / "src" / "a"), _skill(tmp_path / "src" / "x")

    def tree(**kw):
        return SkillTree(TreeNode("work", kind="sc", children=[TreeNode("a", skill_src=str(a), **kw)]))
    root = tmp_path / "tree"
    materialize(tree(), root)
    return root, x, tree


def test_a_folded_row_the_new_tree_lacks_is_kept_and_named(made):
    root, x, tree = made
    fold(x, into="a", tree_root=root, what_for="my own words")
    before = (root / "skilltree.json").read_bytes()
    told = _told(lambda: materialize(tree(), root))
    kept = root / KEPT / "1" / "skilltree.json"
    assert len(told) == 1 and "'x'" in told[0] and "'a'" in told[0] and kept.read_bytes() == before
    assert _told(lambda: materialize(tree(), root)) == []                       # said once: the row is gone now


def test_a_folded_row_the_new_tree_holds_is_no_loss(made):
    root, x, tree = made
    fold(x, into="a", tree_root=root)
    row = json.loads((root / "skilltree.json").read_text())["skilltree"]["children"][0]["frameworks"][0]
    assert _told(lambda: materialize(tree(rows={"frameworks": [dict(row)]}), root)) == []
    fold(x, into="a", tree_root=root)
    absolute = {**row, "skill_path": str(x / "SKILL.md")}                      # the same file, named otherwise
    assert _told(lambda: materialize(tree(rows={"frameworks": [absolute]}), root)) == []
    fold(x, into="a", tree_root=root, what_for="my own words")
    assert len(_told(lambda: materialize(tree(rows={"frameworks": [dict(row)]}), root))) == 1
    assert "my own words" in (root / KEPT / "1" / "skilltree.json").read_text()


def test_a_row_of_the_built_manifest_taken_out_there_is_nobodys_loss(made):
    root, x, tree = made
    row = {"name": "x", "what_for": "", "skill_path": str(x / "SKILL.md")}
    materialize(tree(rows={"frameworks": [row]}), root)
    assert _told(lambda: materialize(tree(), root)) == [] and not (root / KEPT).exists()


def test_a_fold_is_remembered_through_the_steps_after_it(made):
    root, x, tree = made
    fold(x, into="a", tree_root=root)
    relink(root)
    assert json.loads((root / WROTE).read_text())["folded"] == [["a", "frameworks", "x"]]
    assert len(_told(lambda: materialize(tree(), root))) == 1


def test_a_record_of_an_older_skilltree_does_not_say_which_rows_were_folded(made):
    root, x, tree = made
    fold(x, into="a", tree_root=root)
    rec = json.loads((root / WROTE).read_text())
    del rec["folded"]
    (root / WROTE).write_text(json.dumps(rec))
    fold(x, into="work", tree_root=root)                                       # a step of this version cannot tell either
    assert "folded" not in json.loads((root / WROTE).read_text())
    told = _told(lambda: materialize(tree(), root))
    assert len(told) == 1 and "'a'" in told[0] and "'work'" in told[0]


def test_a_build_refused_leaves_nothing_behind(made):
    root, x, tree = made
    fold(x, into="a", tree_root=root)
    (root / ".emit-journal.json").write_text(json.dumps([{"op": "move", "from": "/x", "to": "/y"}]))
    with pytest.raises(ValueError, match="moved into this tree"):
        materialize(tree(), root)
    assert not (root / KEPT).exists()


# ── a version that is no number ──────────────────────────────────────────────
@pytest.mark.parametrize("was, mine, stands", [("2", "9.9-mine", "9.9-mine"), ("1.4.0", "9.9-mine", "9.9-mine"),
                                               ("2", "7", "7"), (None, "9.9-mine", "9.9-mine")])
def test_a_version_someone_wrote_comes_back_by_unemit(tmp_path, was, mine, stands):
    home = tmp_path / "h"
    for name in ("a", "b"):
        _skill(home / ".claude" / "skills" / name, head=f"version: {was}\n" if was else "")
    emit(home, root_forest=True)
    page = next(p for p in (home / "a" / ".claude" / "skills").glob("*/SKILL.md") if "where-you-are" not in str(p))
    text = page.read_text()
    page.write_text(text.replace(f"version: {was}", f"version: {mine}") if was else text.replace("\n---\n", f"\nversion: {mine}\n---\n", 1))
    assert unemit(home)["kept"]
    assert f"\nversion: {stands}\n" in (home / ".claude" / "skills" / "a" / "SKILL.md").read_text()


# ── what a reader of the draft found (28 December) ───────────────────────────
@pytest.fixture
def versioned(tmp_path):
    """A tree whose node `a` has two versions, and a third of it beside the tree."""
    skills = [_skill(tmp_path / f"v{n}" / "a", desc=f"version {n}") for n in (1, 2, 3)]
    root = materialize(SkillTree(TreeNode("work", "sc", children=[TreeNode("b")])), tmp_path / "t", coords=True)
    for s in skills[:2]:
        assert place(s, into="work", tree_root=root)["ok"]
    return root, skills[2], _skill(tmp_path / "x" / "x")


def _own(folder, n):
    """Somebody's own version, written over SkillTree's number in version `n`'s page."""
    page = next(folder.glob(f".claude/skills/*-a-v{n}/SKILL.md"))
    page.write_text(page.read_text().replace(f"\nversion: {n}\n", "\nversion: 9.9-mine\n"))
    assert "9.9-mine" in page.read_text()


def _kept(root):
    return "".join(p.read_text() for p in (root / KEPT).rglob("*") if p.is_file())


STEPS = {"emit": lambda root, new, x: emit(root), "place": lambda root, new, x: place(new, into="work", tree_root=root),
         "fold": lambda root, new, x: fold(x, into="a", tree_root=root)}


@pytest.mark.parametrize("n, step", [(1, "emit"), (2, "emit"), (2, "fold")])
def test_a_version_someone_wrote_over_skilltrees_number_is_kept_and_named(versioned, n, step):
    root, new, x = versioned
    _own(root / "a", n)
    rep = STEPS[step](root, new, x)
    assert rep["ok"] and len(rep["kept"]) == 1 and "9.9-mine" in _kept(root)
    assert STEPS[step](root, new, x)["kept"] == [] and not (root / KEPT / "2").exists()             # said once


def test_a_version_of_the_skill_placed_so_far_is_kept_when_it_becomes_version_1(tmp_path):
    root = materialize(SkillTree(TreeNode("work", "sc", children=[TreeNode("b")])), tmp_path / "t", coords=True)
    assert place(_skill(tmp_path / "v1" / "a", head="version: 1.4.0\n"), into="work", tree_root=root)["kept"] == []
    rep = place(_skill(tmp_path / "v2" / "a"), into="work", tree_root=root)
    assert rep["ok"] and len(rep["kept"]) == 1 and "version: 1.4.0" in _kept(root)


def test_placing_touches_no_older_version_and_keeps_nothing_it_does_not_write_over(versioned):
    root, new, x = versioned
    _own(root / "a", 2)
    assert place(new, into="work", tree_root=root)["kept"] == []
    assert fold(x, into="a", tree_root=root)["kept"] == []                     # it writes version 3 alone
    assert "9.9-mine" in next((root / "a").glob(".claude/skills/*-a-v2/SKILL.md")).read_text()


def test_a_map_someone_wrote_in_is_kept_by_a_build_and_named(tmp_path):
    tree = lambda: SkillTree(TreeNode("work", "sc", children=[TreeNode("a", skill_src=str(tmp_path / "s" / "a"))]))
    _skill(tmp_path / "s" / "a")
    root = materialize(tree(), tmp_path / "t", coords=True)
    emit(root)
    assert _told(lambda: materialize(tree(), root, coords=True)) == []          # maps nobody wrote in go without a word
    emit(root)
    maps = list(root.rglob("*-where-you-are/SKILL.md"))
    maps[0].write_text(maps[0].read_text() + "\nMY WORDS\n")
    told = _told(lambda: materialize(tree(), root, coords=True))
    assert len(told) == 1 and maps[0].relative_to(root).as_posix() in told[0] and "MY WORDS" in _kept(root)
    assert not maps[0].exists() and _told(lambda: materialize(tree(), root, coords=True)) == []


def test_search_finds_no_kept_copy(versioned):
    root, new, x = versioned
    _own(root / "a", 2)
    emit(root)
    assert (root / KEPT).is_dir()
    out = CliRunner().invoke(main, ["search", str(root), "version", "--all-versions"])
    assert out.exit_code == 0 and "-a-v2" in out.output and KEPT not in out.output


def test_a_keeping_that_fails_stops_the_step_before_anything_is_moved(tmp_path, monkeypatch):
    root = materialize(SkillTree(TreeNode("work", "sc", children=[TreeNode("b")])), tmp_path / "t", coords=True)
    place(_skill(tmp_path / "v1" / "a", head="version: 1.4.0\n"), into="work", tree_root=root)
    before = {p: p.read_bytes() for p in root.rglob("*") if p.is_file()}

    def full(*a, **k):
        raise OSError("No space left on device")
    monkeypatch.setattr("skilltree.wrote.shutil.copy2", full)
    with pytest.raises(OSError):
        place(_skill(tmp_path / "v2" / "a"), into="work", tree_root=root)
    assert {p: p.read_bytes() for p in root.rglob("*") if p.is_file()} == before


@pytest.mark.parametrize("step", ["emit", "fold"])
def test_a_line_of_yours_among_the_lines_skilltree_writes_is_kept_and_named(tmp_path, step):
    x, y = _skill(tmp_path / "x" / "x"), _skill(tmp_path / "y" / "y")
    root = materialize(SkillTree(TreeNode("work", "sc", children=[TreeNode("a")])), tmp_path / "t", coords=True)
    fold(x, into="work", tree_root=root)
    page = root / ".claude/skills/0-work/SKILL.md"
    row = next(ln for ln in page.read_text().splitlines() if ln.startswith("| x ") or ln.startswith("| `x`") or "| x |" in ln or ln.startswith("| [x]"))
    for old, mine in ((row, row + "\n" + row.replace("x", "mine", 1)), ("- 0.1-a (skill): Read", "- 0.1-a (the one I like): Read")):
        page.write_text(page.read_text().replace(old, mine))
        text = page.read_text()
        assert mine in text
        rep = STEPS[step](root, None, y) if step == "emit" else fold(y, into="work", tree_root=root)
        assert rep["ok"] and len(rep["kept"]) == 1 and mine in _kept(root), rep
        rep = emit(root)
        assert rep["kept"] == []


def test_walkable_asks_what_validate_asks(tmp_path):
    from skilltree import validate, walkable
    root = materialize(SkillTree(TreeNode("work", "sc", children=[TreeNode("a")])), tmp_path / "t", coords=True)
    assert walkable(root) == validate(root) == []
    (root / "a/.claude/skills/0.1-a/SKILL.md").unlink()
    assert [str(v) for v in walkable(root)] == [str(v) for v in validate(root)] != []


def test_in_a_tree_with_no_record_a_row_and_a_breadcrumb_under_a_name_of_yours_are_kept(tmp_path):
    root = materialize(SkillTree(TreeNode("work", "sc", children=[TreeNode("a")])), tmp_path / "t", coords=True)
    fold(_skill(tmp_path / "x" / "x"), into="work", tree_root=root)
    (root / WROTE).unlink()                                                    # as an older SkillTree left it
    page = root / ".claude/skills/0-work/SKILL.md"
    old = page.read_text().replace("nothing; you must", "nothing: you must")   # an older instruction is nobody's
    page.write_text(old)
    assert emit(root)["kept"] == []
    (root / WROTE).unlink()
    row = next(ln for ln in page.read_text().splitlines() if "| x " in ln or ln.startswith("| x"))
    page.write_text(page.read_text().replace(row, row + "\n" + row.replace("x", "mine", 1)))
    assert len(emit(root)["kept"]) == 1 and "| mine" in _kept(root)
