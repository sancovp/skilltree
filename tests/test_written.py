"""What SkillTree wrote in a tree and what somebody changed since (`written`); the way on over changed files with every one of
them kept; and that only the record tells what is SkillTree's: nothing a person or an older SkillTree did is judged by its look."""
from __future__ import annotations

import json
from pathlib import Path

from click.testing import CliRunner
import pytest

import skilltree
from skilltree import (AS_WRITTEN, CHANGED, UNKNOWN, Skill, SkillTree, TreeNode, add_row, emit, materialize, placed, unemit, written)
from skilltree.cli import main
from skilltree.cohere import relink
from skilltree.wrote import WROTE


def _skill(at: Path, name: str) -> Path:
    Skill.new(name, f"what {name} does", f"The steps of {name}.").write(at / name)
    return at / name


def _tree(tmp: Path) -> SkillTree:
    a, b, c = (TreeNode(n, "cor", description=f"how to {n}", skill_src=str(_skill(tmp / "src", n))) for n in "abc")
    b.children.append(c)
    return SkillTree(TreeNode("top", "sc", children=[a, b]))


def _made(tmp: Path) -> Path:
    return materialize(_tree(tmp), tmp / "t")


def _older(root: Path, step) -> None:
    """A step of an older SkillTree: it writes its pages as this one does and knows nothing of the record."""
    before = (root / WROTE).read_text()
    step()
    (root / WROTE).write_text(before)


def _how(root: Path) -> dict[str | None, str]:
    return {w.node: w.how for w in written(root)}


def _page(root: Path, name: str) -> Path:
    return next(p.skill_folder for p in placed(SkillTree.load_written(root / "skilltree.json"), root) if p.node.name == name) / "SKILL.md"


def _files(root: Path) -> dict[str, bytes]:
    return {p.relative_to(root).as_posix(): p.read_bytes() for p in root.rglob("*") if p.is_file()}


# ── the one question ─────────────────────────────────────────────────────────
def test_written_says_what_somebody_changed(tmp_path):
    assert written(tmp_path) == []
    root = _made(tmp_path)
    assert _how(root) == {None: AS_WRITTEN, ".": AS_WRITTEN, "a": AS_WRITTEN, "b": AS_WRITTEN, "b/c": AS_WRITTEN}
    page = Skill.read(_page(root, "c").parent)
    page.description = "how to c MINE"
    page.write()
    c = written(root)[-1]
    assert (c.path, c.how, c.node, c.given, c.description) == (_page(root, "c"), CHANGED, "b/c", "how to c", "how to c MINE")
    relink(root)                                           # kept through a step that keeps their words
    assert written(root)[-1][1:] == (CHANGED, "b/c", "how to c", "how to c MINE")
    emit(root)                                             # taken in: the description is the tree's now, the page still theirs
    assert _how(root)["b/c"] == CHANGED
    (root / WROTE).unlink()                                # a tree of an older SkillTree
    assert _how(root)[None] == UNKNOWN and [w.given for w in written(root)] == [None] * 5


def test_the_question_and_its_answers_are_public():
    for name in ("written", "Written", "AS_WRITTEN", "CHANGED", "UNKNOWN"):
        assert name in skilltree.__all__ and hasattr(skilltree, name)
    assert skilltree.Written._fields == ("path", "how", "node", "given", "description")


def test_four_names_programs_took_from_wrote_before_there_was_a_public_call_stand(tmp_path):
    """Programs built on SkillTree 1.7.1 call `standing`, `CHANGED`, `key_of` and `described` from `skilltree.wrote`, and read
    `record["pages"][key]["sum" | "description"]` and `record["manifest"]`. The names go only when none of them does."""
    from skilltree.wrote import CHANGED as changed, described, key_of, standing
    root = _made(tmp_path)
    _page(root, "a").write_text(_page(root, "a").read_text() + "\nMINE\n")
    now = standing(root)
    keys = [key_of(p, root) for p in placed(SkillTree.load(root / "skilltree.json"), root)]
    assert keys == [".", "a", "b", "b/c"] and now.pages == {"a": changed} and now.manifest is None
    assert set(now.record["pages"]) == set(keys) and set(now.record["pages"]["a"]) == {"sum", "description"}
    assert isinstance(now.record["manifest"], str) and described(Skill.read(_page(root, "a").parent)) == now.record["pages"]["a"]["description"]


# ── only the record tells what is SkillTree's ────────────────────────────────
HEAD = {"a remark": ("---\nname", "---\n# MINE\nname"), "a remark beneath the name": ("\ndescription", "\n# MINE\ndescription"),
        "a remark beside the name": ("name: a\n", "name: a # MINE\n"), "a version": ("\ndescription", "\nversion: 7\ndescription"),
        "a release number": ("\ndescription", "\nversion: 1.2.3\ndescription"), "a field": ("\ndescription", "\nmine: MINE\ndescription"),
        "a line of the body": ("The steps of a.", "The steps of a. MINE"), "a row of the table": ("what w does", "what w does MINE"),
        "a name": ("name: a\n", "name: mine\n")}


def _in_the_page(root: Path, change: str) -> bytes:
    page = _page(root, "a")
    old, new = HEAD[change]
    assert old in page.read_text(), change
    page.write_text(page.read_text().replace(old, new, 1))
    return page.read_bytes()


def _in_the_list(root: Path, change: str) -> bytes:
    man = json.loads((root / "skilltree.json").read_text())
    a = man["skilltree"]["children"][0]
    if change == "a row changed":
        a["frameworks"][0]["what_for"] = "MINE"
    elif change == "a row added":
        a["frameworks"].append({**a["frameworks"][0], "name": "MINE"})
    elif change == "a description":
        a["description"] = "MINE"
    else:
        a["mine"] = "MINE"
    (root / "skilltree.json").write_text(json.dumps(man, indent=2))
    return (root / "skilltree.json").read_bytes()


AFTER = {"nothing": lambda root, w: None, "an older fold there": lambda root, w: _older(root, lambda: add_row(w, into="a", tree_root=root, name="more")),
         "an older fold elsewhere": lambda root, w: _older(root, lambda: add_row(w, into="b", tree_root=root)),
         "an older relink": lambda root, w: _older(root, lambda: relink(root, localize=True)), "a relink": lambda root, w: relink(root),
         "a fold elsewhere": lambda root, w: add_row(w, into="b", tree_root=root)}


@pytest.mark.parametrize("after", list(AFTER))
@pytest.mark.parametrize("where, change", [("page", c) for c in HEAD] + [("list", c) for c in ("a row changed", "a row added", "a description", "a key")])
def test_a_change_of_a_persons_stops_a_build_and_is_kept_by_the_way_on(tmp_path, where, change, after):
    """In a page or in the tree's list, then a step of this or of an older SkillTree, then a build from the first manifest."""
    root, w = _made(tmp_path), _skill(tmp_path / "w", "w")
    add_row(w, into="a", tree_root=root)
    (_in_the_page if where == "page" else _in_the_list)(root, change)
    AFTER[after](root, w)
    man = tmp_path / "again.json"
    _tree(tmp_path).save(man)
    before = _files(root)
    ours = {w.path.relative_to(root).as_posix() for w in written(root) if w.how == AS_WRITTEN}
    r = CliRunner().invoke(main, ["build", str(man), str(root)])
    assert r.exit_code == 1 and "was changed by hand" in r.output and _files(root) == before
    assert "may also be the work of an older SkillTree" in r.output and "--keep-mine-beside" in r.output and ",," not in r.output
    r = CliRunner().invoke(main, ["build", str(man), str(root), "--keep-mine-beside"])
    assert r.exit_code == 0 and "kept in" in r.output, r.output
    now = _files(root)
    last = max(k.split("/")[1] for k in now if k.startswith(".skilltree-kept/"))
    kept = {k.split("/", 2)[2]: v for k, v in now.items() if k.startswith(f".skilltree-kept/{last}/")}
    assert kept and all(before[k] == v for k, v in kept.items()) and all(k in r.output for k in kept)
    name = _page(root, "a").relative_to(root).as_posix() if where == "page" else "skilltree.json"
    assert name in kept                                    # the very file they changed, as it stood
    changed = {k for k in before if k in now and before[k] != now[k]} | {k for k in before if k not in now}
    assert changed - {WROTE} - ours <= set(kept)           # nothing was written over that isn't kept or as SkillTree wrote it
    assert set(_how(root).values()) == {AS_WRITTEN} and CliRunner().invoke(main, ["build", str(man), str(root)]).exit_code == 0


def test_the_way_on_opens_no_other_refusal(tmp_path):
    root = _made(tmp_path)
    (root / "a" / "letter.txt").write_text("MINE")
    with pytest.raises(ValueError, match="letter.txt"):
        materialize(_tree(tmp_path), root, keep_changed=True)
    (root / "a" / "letter.txt").unlink()
    (tmp_path / "src" / "a" / "SKILL.md").unlink()
    with pytest.raises(ValueError, match="only place"):
        materialize(SkillTree(TreeNode("top", "sc")), root, keep_changed=True)
    with pytest.raises(ValueError, match="without in_place"):
        materialize(_tree(tmp_path), root, keep_changed=True, in_place=True)


def test_a_page_with_no_skill_of_its_own_says_where_its_words_go(tmp_path):
    tree = lambda: SkillTree(TreeNode("top", "sc", children=[TreeNode("a", "cor")]))
    root = materialize(tree(), tmp_path / "t")
    _page(root, "a").write_text(_page(root, "a").read_text() + "\nMINE\n")
    with pytest.raises(ValueError, match="a skill of its own, or its description into the manifest, then delete that page"):
        materialize(tree(), root)


# ── a remark in a page's head ────────────────────────────────────────────────
@pytest.mark.parametrize("change", ["a remark", "a remark beneath the name", "a version"])
def test_a_remark_and_a_version_of_a_persons_outlive_emit_and_unemit(tmp_path, change):
    flat = tmp_path / "f"
    for n in "ab":
        _skill(flat / ".claude" / "skills", n)
    page = flat / ".claude" / "skills" / "a" / "SKILL.md"
    page.write_text(page.read_text().replace(*HEAD[change], 1))
    before, mine = page.read_bytes(), "version: 7" if change == "a version" else "# MINE"
    emit(flat, root_forest=True)
    assert mine in _page(flat, "a").read_text()
    _page(flat, "a").write_text(_page(flat, "a").read_text().replace("MINE", "MINE AGAIN").replace("version: 7", "version: 8"))
    emit(flat)
    unemit(flat)
    want = before.decode().replace("MINE", "MINE AGAIN").replace("version: 7", "version: 8")
    assert page.read_text().split() == want.split()        # an empty line above a body taken over may be new


@pytest.mark.parametrize("change", ["a remark", "a remark beneath the name", "a remark beside the name", "a version"])
def test_a_remark_in_a_tree_with_no_record_is_kept_aside_by_a_build(tmp_path, change):
    root = _made(tmp_path)
    (root / WROTE).unlink()
    was = _in_the_page(root, change)
    with pytest.warns(UserWarning, match="kept in"):
        materialize(_tree(tmp_path), root)
    assert was in _files(root / ".skilltree-kept").values()


@pytest.mark.parametrize("raw, beside, beneath", [
    ("name: a\n", "", ""), ("name: a  # b\n", "  # b", ""), ("name: a#b\n", "", ""), ('name: "a # b"\n', "", ""), ('name: "a # b" # c\n# d\n', " # c", "# d\n"),
    ("name: 'it\'\'s # b' # c\n", " # c", ""), ("name: >-\n  a\n  # text\n# c\n", "", "# c\n"), ('name: "a\n  # text\n  b" # c\n', " # c", ""),
    ("name: a\n  # c\n", "", "  # c\n"), ("name:\n", "", "")])
def test_what_is_a_remark_and_what_is_text(raw, beside, beneath):
    from skilltree.skill import _remarks
    assert _remarks(raw) == (beside, beneath)
    skill = Skill.parse(f"---\n{raw}---\n")
    skill.name = "new"
    assert Skill.parse(skill.text()).name == "new" and skill.text() == f"---\nname: new\n{beneath}---\n"
