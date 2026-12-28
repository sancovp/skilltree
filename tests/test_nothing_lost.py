"""No command that writes a tree, takes one back or surfaces one loses what a person wrote or put there: each run on a real
folder that holds a letter, a photo and a CLAUDE.md, or a page a person wrote in, and read off what is there afterwards."""
from __future__ import annotations

import json
import os
from pathlib import Path

from click.testing import CliRunner
import pytest

from skilltree import Skill, SkillTree, TreeNode, build_forest, cohere, emit, materialize, place, placed, project, skill_name, unemit, validate
from skilltree.adapters import adapter
from skilltree.cli import main
from skilltree.position import MAP_MARK

PERSONS = {"letter.txt": b"Dear M., ...", "photo.jpg": bytes(range(256)), "CLAUDE.md": b"# my own words\n"}


def _persons(at: Path) -> Path:
    at.mkdir(parents=True, exist_ok=True)
    for name, data in PERSONS.items():
        (at / name).write_bytes(data)
    return at


def _all(at: Path) -> dict[str, object]:
    """Everything below a folder: a link by where it leads, a folder, a file by its bytes."""
    out: dict[str, object] = {}
    for here, dirs, files in os.walk(at):
        for name in dirs + files:
            p = Path(here) / name
            out[p.relative_to(at).as_posix()] = os.readlink(p) if p.is_symlink() else None if p.is_dir() else p.read_bytes()
    return out


def _tree(*names: str, src: Path | None = None) -> SkillTree:
    nodes = []
    for n in names:
        if src is not None:
            Skill.new(n, f"what {n} does", f"The steps of {n}.").write(src / n)
        nodes.append(TreeNode(n, "cor", skill_src=str(src / n) if src else None))
    return SkillTree(TreeNode("top", "sc", children=nodes))


def _page(root: Path, name: str) -> Path:
    tree = SkillTree.load_written(root / "skilltree.json")
    return next(p.skill_folder for p in placed(tree, root) if p.node.name == name) / "SKILL.md"


def _write_in(page: Path, words: str) -> None:
    skill = Skill.read(page.parent)
    skill.content = f"{words}\n\n{skill.content}"
    skill.write()


def _flat(at: Path, *names: str) -> Path:
    for n in names:
        Skill.new(n, f"does {n}", f"The steps of {n}.").write(at / ".claude" / "skills" / n)
    return at


def _run(*args) -> tuple[int, str]:
    r = CliRunner().invoke(main, [str(a) for a in args])
    assert r.exception is None or isinstance(r.exception, SystemExit), r.exception       # never a traceback
    return r.exit_code, r.output


def _refused(root: Path, tree: SkillTree, *words: str, **how) -> None:
    before = _all(root)
    with pytest.raises(ValueError) as said:
        materialize(tree, root, coords=True, **how)
    assert all(w in str(said.value) for w in words), said.value
    assert _all(root) == before


# ── writing a tree ───────────────────────────────────────────────────────────
def test_a_folder_that_holds_a_persons_files_is_refused_before_anything_changes(tmp_path):
    _refused(_persons(tmp_path / "mine"), _tree("a"), "letter.txt", "photo.jpg", "CLAUDE.md", "new folder", "in_place")
    root = materialize(_tree("a", "b"), tmp_path / "t", coords=True)
    _persons(root / "a")                                   # inside a tree of SkillTree's own, however deep
    _refused(root, _tree("a"), "a/letter.txt")
    (root / "a" / "letter.txt").unlink()
    (root / "a" / "photo.jpg").unlink()
    (root / "a" / "CLAUDE.md").rename(_page(root, "b").parent / "notes.md")
    _refused(root, _tree("a"), "notes.md")
    made = materialize(_tree("a"), tmp_path / "u", coords=True)
    (made / "drafts").mkdir()                              # a folder of theirs with nothing in it yet
    _refused(made, _tree("a"), "drafts/")


def test_many_things_are_named_by_the_first_five(tmp_path):
    (tmp_path / "m").mkdir()
    for i in range(8):
        (tmp_path / "m" / f"f{i}").write_text("x")
    _refused(tmp_path / "m", _tree("a"), "f4 and 3 more")


def test_a_tree_made_anew_over_its_own_is_the_new_one_and_nothing_else(tmp_path):
    src = tmp_path / "src"
    root = materialize(_tree("a", "b", src=src), tmp_path / "t", coords=True)
    emit(root)                                             # with the maps and the pages `emit` writes
    (root / ".DS_Store").write_bytes(b"a Mac's Finder")
    (root / ".skilltree-placements.json").write_text("[]")
    materialize(_tree("b", "c", src=src), root, coords=True)
    fresh = _all(materialize(_tree("b", "c", src=src), tmp_path / "u", coords=True))
    now = _all(root)
    assert now.pop(".DS_Store") and now.pop(".skilltree-placements.json") == b"[]" and now == fresh
    again = _tree("b", "c", src=src)
    Skill.new("b", "what b does", "New steps.").write(src / "b")             # the skill changed, and the tree made again
    materialize(again, root, coords=True)
    assert "New steps." in _page(root, "b").read_text()


def test_an_empty_folder_and_a_new_one_take_a_tree(tmp_path):
    (tmp_path / "empty").mkdir()
    for at in ("empty", "new", "deep/er"):
        assert validate(materialize(_tree("a"), tmp_path / at, coords=True)) == []


def test_words_that_stand_only_in_the_tree_are_refused(tmp_path):
    root = materialize(_tree("a"), tmp_path / "t", coords=True)
    _write_in(_page(root, "a"), "MY SENTENCE")             # a node with no skill of its own: the page is the only place
    _refused(root, _tree("a"), "changed by hand", str(_page(root, "a")))
    src = tmp_path / "src"
    root = materialize(_tree("b", src=src), tmp_path / "u", coords=True)
    page = _page(root, "b")
    _write_in(page, "MY SENTENCE")
    _refused(root, _tree("b", src=None), "changed by hand", str(src / "b" / "SKILL.md"))
    page.unlink()
    materialize(_tree("b", src=src), root, coords=True)    # what the refusal says to do lets the tree be made
    root = materialize(_tree("c", src=src), tmp_path / "v", coords=True)
    (src / "c" / "SKILL.md").unlink()                      # its skill gone since, the page holds the only words
    _refused(root, _tree("c"), "only place")
    flat = _flat(tmp_path / "flat", "x", "y")
    assert emit(flat, root_forest=True)["ok"]              # the person's skills themselves, moved into the tree
    _refused(flat, _tree("a"), "only place")


def test_a_link_is_never_followed_into_deleting(tmp_path):
    outside = _persons(tmp_path / "outside")
    before = _all(outside)
    (tmp_path / "link").symlink_to(outside)
    with pytest.raises(ValueError, match="is a link to"):
        materialize(_tree("a"), tmp_path / "link")
    root = materialize(_tree("a", "b"), tmp_path / "t", coords=True)
    (root / "a" / "album").symlink_to(outside)
    _refused(root, _tree("a"), "a/album")
    (root / "a" / "album").unlink()
    (root / "b").rename(tmp_path / "moved")
    (root / "b").symlink_to(tmp_path / "moved")            # a node's own folder, moved away and linked back
    moved = _all(tmp_path / "moved")
    _refused(root, _tree("a"), "b")
    assert _all(outside) == before and _all(tmp_path / "moved") == moved


def test_without_overwrite_no_page_of_a_persons_is_written_over(tmp_path):
    at = tmp_path / "t"
    Skill.new("0.1-a", "mine", "my own").write(at / "a" / ".claude" / "skills" / "0.1-a")
    _refused(at, _tree("a"), "not this tree's", overwrite=False)
    _persons(tmp_path / "u")
    materialize(_tree("a"), tmp_path / "u", coords=True, overwrite=False)
    assert all((tmp_path / "u" / n).read_bytes() == data for n, data in PERSONS.items())


def test_a_writing_broken_off_is_finished_by_the_next(tmp_path, monkeypatch):
    root = materialize(_tree("a", "b"), tmp_path / "t", coords=True)
    real, left = os.replace, [2]

    def breaking(*a):
        left[0] -= 1
        if left[0] < 0:
            raise KeyboardInterrupt
        return real(*a)
    with monkeypatch.context() as m, pytest.raises(KeyboardInterrupt):
        m.setattr(os, "replace", breaking)
        materialize(_tree("b", "c"), root, coords=True)
    materialize(_tree("b", "c"), root, coords=True)
    assert _all(root) == _all(materialize(_tree("b", "c"), tmp_path / "u", coords=True))


def test_build_says_it_in_one_line(tmp_path):
    man = tmp_path / "tree.json"
    man.write_text(json.dumps({"skilltree": {"name": "top", "kind": "sc", "children": [{"name": "a", "kind": "cor"}]}}))
    mine = _persons(tmp_path / "mine")
    before = _all(mine)
    code, said = _run("build", man, mine)
    assert code == 1 and said.startswith("✗ the tree is not written at") and said.count("\n") == 1 and "letter.txt" in said
    assert _all(mine) == before
    for _ in range(2):
        assert _run("build", man, tmp_path / "t")[0] == 0


# ── taking a step back ───────────────────────────────────────────────────────
def _kept(root: Path) -> dict[str, object]:
    return {k: v for k, v in _all(root / ".skilltree-kept" / "1").items() if v is not None}


def test_unemit_with_nothing_done_since_keeps_nothing_and_gives_the_folder_back(tmp_path):
    flat = _flat(tmp_path / "f", "x", "y")
    _persons(flat / ".claude" / "skills" / "x")
    Skill.new("z", "does z", "Elsewhere.").write(tmp_path / "far" / "z")
    (tmp_path / "far" / "z" / "beside.txt").write_text("with it")
    (flat / ".claude" / "skills" / "z").symlink_to(tmp_path / "far" / "z")
    before = _all(flat)
    emit(flat, root_forest=True)
    placed_ = place(_flat(tmp_path / "g", "w") / ".claude" / "skills" / "w", into="0.1", tree_root=flat)
    assert placed_["ok"]
    emit(flat)                                             # the pages written again, which is no one's change
    for _ in range(2):
        rep = unemit(flat)
        assert rep["ok"] and rep["kept"] == [] and rep["kept_in"] is None
    assert _all(flat) == before


def test_unemit_keeps_what_was_done_since_the_step(tmp_path):
    flat = _flat(tmp_path / "f", "x", "y")
    Skill.new("z", "does z", "Elsewhere.").write(tmp_path / "far" / "z")
    (flat / ".claude" / "skills" / "z").symlink_to(tmp_path / "far" / "z")
    before = _all(flat)
    emit(flat, root_forest=True)
    _write_in(_page(flat, "x"), "MY SENTENCE")             # in a skill the step moved
    _write_in(_page(flat, "f"), "ON THE ROOT")             # in a page it made
    _persons(_page(flat, "z").parent)                      # beside the copy it made of a linked skill
    Skill.new("y", "a new y", "another skill").write(flat / ".claude" / "skills" / "y")    # where a moved skill stood
    code, said = _run("unemit", flat)
    assert code == 0 and ".skilltree-kept/1" in said and "letter.txt" in said
    kept = _kept(flat)
    assert any(b"MY SENTENCE" in v for v in kept.values()) and any(b"ON THE ROOT" in v for v in kept.values())
    assert {Path(k).name: v for k, v in kept.items() if Path(k).name in PERSONS} == PERSONS
    assert b"another skill" in kept[".claude/skills/y/SKILL.md"]
    now = {k: v for k, v in _all(flat).items() if not k.startswith(".skilltree-kept")}
    x = ".claude/skills/x/SKILL.md"
    assert b"MY SENTENCE" in now[x] and Skill.parse(now[x].decode()).name == "x"      # their skill, as they left it
    assert {**now, x: before[x]} == before


def test_unemit_of_a_place_keeps_what_was_put_in_and_what_was_written_above(tmp_path):
    root = materialize(_tree("a", src=tmp_path / "src"), tmp_path / "t", coords=True)
    assert place(_flat(tmp_path / "g", "w") / ".claude" / "skills" / "w", into="0", tree_root=root)["ok"]
    _persons(root / "w")
    _write_in(_page(root, "top"), "ABOVE")
    rep = unemit(root)
    assert rep["ok"] and not (root / "w").exists() and cohere(root) == []
    kept = _kept(root)
    assert {k: v for k, v in kept.items() if k.startswith("w/")} == {f"w/{n}": v for n, v in PERSONS.items()}
    assert any(b"ABOVE" in v for v in kept.values()) and "w/letter.txt" in rep["kept"]


def test_a_journal_of_an_older_skilltree_is_undone_and_what_came_later_kept(tmp_path):
    root = materialize(_tree("a", src=tmp_path / "src"), tmp_path / "t", coords=True)
    place(_flat(tmp_path / "g", "w") / ".claude" / "skills" / "w", into="0", tree_root=root)
    journal = root / ".emit-journal.json"
    journal.write_text(json.dumps([{k: v for k, v in e.items() if k != "made"} for e in json.loads(journal.read_text())]))
    _persons(root / "w")
    assert unemit(root)["ok"] and {k: v for k, v in _kept(root).items() if Path(k).name in PERSONS} == {
        f"w/{n}": v for n, v in PERSONS.items()}


def test_a_link_put_where_a_step_made_a_folder_is_refused(tmp_path):
    root = materialize(_tree("a", src=tmp_path / "src"), tmp_path / "t", coords=True)
    place(_flat(tmp_path / "g", "w") / ".claude" / "skills" / "w", into="0", tree_root=root)
    (root / "w").rename(tmp_path / "moved")
    _persons(tmp_path / "moved")
    (root / "w").symlink_to(tmp_path / "moved")
    before, tree = _all(tmp_path / "moved"), _all(root)
    rep = unemit(root)
    assert not rep["ok"] and "is a link now" in rep["error"]
    assert _all(root) == tree and _all(tmp_path / "moved") == before


# ── maps, links, layers ──────────────────────────────────────────────────────
def test_emit_takes_an_old_maps_two_files_and_no_other(tmp_path):
    root = materialize(_tree("a"), tmp_path / "t", coords=True)
    emit(root)
    old = _persons(_page(root, "a").parent.with_name("0.9-old-where-you-are"))
    (old / MAP_MARK).write_text("x")
    Skill.new(old.name, "a map", "You are at").write(old)
    Skill.new("mine", "my own", "a skill a mark was copied into").write(root / "a" / ".claude" / "skills" / "mine")
    (root / "a" / ".claude" / "skills" / "mine" / MAP_MARK).write_text("x")
    assert emit(root)["ok"]
    assert _all(old) == PERSONS and Skill.read(root / "a" / ".claude" / "skills" / "mine").name == "mine"


@pytest.mark.parametrize("what", ["file", "folder", "link", "dangling"])
def test_project_replaces_nothing_that_is_a_persons(tmp_path, what):
    root = materialize(_tree("a"), tmp_path / "t", coords=True)
    target = tmp_path / "skills"
    there = target / "0.1-a"
    target.mkdir()
    if what == "file":
        there.write_bytes(PERSONS["letter.txt"])
    elif what == "folder":
        _persons(there)
    else:
        there.symlink_to(_persons(tmp_path / "far") if what == "link" else tmp_path / "a disk not plugged in")
    before, tree = _all(target), _all(root)
    code, said = _run("project", root, target)
    assert code == 1 and "0.1-a" in said and said.count("\n") == 1
    assert _all(target) == before and _all(root) == tree


def test_project_takes_its_own_links_again_and_emit_leaves_what_came_in_their_place(tmp_path):
    root = materialize(_tree("a", "b"), tmp_path / "t", coords=True)
    target = tmp_path / "skills"
    for _ in range(2):
        assert len(project(root, target)) == 3
    (target / "0.1-a").unlink()
    _persons(target / "0.1-a")
    (target / "0.2-b").unlink()
    assert "placement_conflict" in {f.kind for f in cohere(root)}
    assert emit(root)["ok"]
    assert _all(target / "0.1-a") == PERSONS and (target / "0.2-b").is_symlink()


def test_a_layer_written_again_leaves_a_persons_files_and_refuses_a_changed_page(tmp_path):
    root = materialize(_tree("a", "b"), tmp_path / "t", coords=True)
    codex, target = adapter("codex"), tmp_path / "cx"
    codex.write(root, target, None)
    skills = target / ".agents" / "skills"
    _persons(skills / "0.1-a")
    codex.write(root, target, "0.2")                       # a layer that holds no `a`
    assert _all(skills / "0.1-a") == PERSONS
    codex.write(root, target, None)                        # and one that holds it again, beside them
    assert (skills / "0.1-a" / "SKILL.md").is_file() and PERSONS.items() <= _all(skills / "0.1-a").items()
    _write_in(skills / "0.1-a" / "SKILL.md", "MY SENTENCE")
    before = _all(target)
    code, said = _run("adapt", "codex", root, target)
    assert code == 1 and "changed since the last layer" in said and _all(target) == before
    marker = skills / ".skilltree-layer.json"              # a layer an older SkillTree wrote says no sums
    marker.write_text(json.dumps({"skills": json.loads(marker.read_text())["skills"]}))
    code, said = _run("adapt", "codex", root, target)
    assert code == 0 and said.count("SKILL-before-1.md") == 1           # the one page that differs, and no other
    assert "MY SENTENCE" in (skills / "0.1-a" / "SKILL-before-1.md").read_text()
    assert codex.write(root, target, None)["kept"] == []


def test_words_written_into_a_map_stay_beside_it_and_are_named(tmp_path):
    root = materialize(_tree("a", "b"), tmp_path / "t", coords=True)
    emit(root)
    maps = {n: next((root / n / ".claude" / "skills").glob("*-where-you-are")) for n in ("a", "b")}
    old = maps["b"].with_name("0.9-old-where-you-are")
    for d in maps.values():
        with open(d / "SKILL.md", "a") as fh:
            fh.write("\nMY SENTENCE\n")
    mark = maps["a"] / MAP_MARK                            # one map as an older SkillTree left it, its mark with no sum
    mark.write_text("SkillTree's positional map for this node; never edited by hand.\n")
    maps["b"].rename(old)                                  # and one no node holds
    code, said = _run("emit", root)
    assert code == 0 and said.count("changed-by-hand-1.md") == 2
    for d in (maps["a"], old):
        assert "MY SENTENCE" in (d / "changed-by-hand-1.md").read_text()
    mark.write_text("SkillTree's positional map for this node; never edited by hand.\n")
    assert emit(root)["kept"] == [] and cohere(root) == []           # nobody wrote in it since
    assert "MY SENTENCE" not in (maps["a"] / "SKILL.md").read_text()


def test_unemit_keeps_words_written_into_a_map(tmp_path):
    flat = _flat(tmp_path / "f", "x", "y")
    emit(flat, root_forest=True)
    place(_flat(tmp_path / "g", "w") / ".claude" / "skills" / "w", into="0", tree_root=flat)
    maps = sorted(flat.rglob("*-where-you-are/SKILL.md"))
    for i, p in enumerate(maps):                           # a map the step made, and maps it wrote again
        p.write_text(p.read_text() + f"\nWORDS-{i}\n")
    assert unemit(flat)["ok"]
    texts = b"".join(v for v in _kept(flat).values() if isinstance(v, bytes))
    assert len(maps) == 4 and all(f"WORDS-{i}".encode() in texts for i in range(4))


def test_a_file_of_a_persons_under_a_name_skilltree_writes_is_left(tmp_path):
    mine = tmp_path / "skilltree-mask.json"
    mine.write_text('{"my": "masks"}')
    code, said = _run("unmask", tmp_path)
    assert code == 1 and "not in a mask's shape" in said and mine.read_text() == '{"my": "masks"}'
    rule = tmp_path / "rules" / "00-system-notifications.md"
    rule.parent.mkdir()
    rule.write_text("# my own rule")
    root = materialize(_tree("a"), tmp_path / "t", coords=True)
    code, said = _run("notify", root, "--rules-dir", rule.parent)
    assert code == 1 and "no notice SkillTree wrote" in said and rule.read_text() == "# my own rule"
    rule.unlink()
    for _ in range(2):
        assert "system" in _run("notify", root, "--rules-dir", rule.parent)[1] and rule.is_file()
    Skill.new("all", "mine", "my own").write(tmp_path / "w" / ".claude" / "skills" / "all")
    with pytest.raises(ValueError, match="no forest's page"):
        build_forest("all", [root], user_skills_dir=tmp_path / "top", forest_dir=tmp_path / "w")
    assert Skill.read(tmp_path / "w" / ".claude" / "skills" / "all").content == "my own"


# ── what is known to be changed, whatever became of its skill ────────────────
def _describe(page: Path, words: str) -> None:
    skill = Skill.read(page.parent)
    skill.description = f"{skill.description} {words}"
    skill.write()


def _older(root: Path) -> Path:
    """The tree as an older SkillTree leaves it: with no record of what was written."""
    (root / ".skilltree-wrote.json").unlink()
    return root


@pytest.mark.parametrize("older", [False, True])
def test_a_description_changed_in_a_page_is_taken_in_and_comes_back(tmp_path, older):
    flat = _flat(tmp_path / "f", "x", "y")
    emit(flat, root_forest=True)
    if older:
        _older(flat)
    _describe(_page(flat, "x"), "MY WORDS")
    code, said = _run("emit", flat)
    assert code == 0 and "took in the description" in said
    assert Skill.read(_page(flat, "x").parent).description == "[0.1] does x MY WORDS"
    assert "MY WORDS" in (flat / "skilltree.json").read_text() and "MY WORDS" in _page(flat, "f").with_name("SKILL.md").parent.parent.joinpath(
        "0-f-where-you-are", "SKILL.md").read_text()       # in the manifest, and in the map above
    assert emit(flat)["taken"] == [] and emit(flat)["kept"] == []
    assert unemit(flat)["ok"]
    back = Skill.read(flat / ".claude" / "skills" / "x")
    assert (back.name, back.description, back.content) == ("x", "does x MY WORDS", "The steps of x.")


def test_a_description_changed_in_the_page_and_in_the_manifest_keeps_both(tmp_path):
    root = materialize(SkillTree(TreeNode("top", "sc", children=[TreeNode("a", "cor", description="how")])), tmp_path / "t", coords=True)
    man = root / "skilltree.json"
    man.write_text(man.read_text().replace('"how"', '"how, by the manifest"'))
    assert emit(root)["kept"] == [] and "by the manifest" in _page(root, "a").read_text()       # changed there alone
    _describe(_page(root, "a"), "BY THE PAGE")
    man.write_text(man.read_text().replace("by the manifest", "by the manifest again"))
    code, said = _run("emit", root)
    assert code == 0 and ".skilltree-kept/1" in said and "manifest again" in _page(root, "a").read_text()
    assert any(b"BY THE PAGE" in v for v in _kept(root).values())


def test_place_and_fold_take_a_changed_description_in_too(tmp_path):
    root = materialize(_tree("a", "b", src=tmp_path / "src"), tmp_path / "t", coords=True)
    w = _flat(tmp_path / "g", "w") / ".claude" / "skills" / "w"
    _describe(_page(root, "a"), "ONE")
    assert "took in" in _run("place", w, "--into", "0.1", "--tree", root)[1]
    _describe(_page(root, "b"), "TWO")
    assert "took in" in _run("fold", w, "--into", "0.2", "--tree", root)[1]
    assert "ONE" in _page(root, "a").read_text() and "TWO" in _page(root, "b").read_text()
    _describe(_page(root, "a"), "THREE")
    assert unemit(root)["ok"] and any(b"THREE" in v for v in _kept(root).values())


@pytest.mark.parametrize("how", ["body", "description", "field"])
def test_a_page_changed_by_hand_is_refused_though_its_skill_changed_later(tmp_path, how):
    src = tmp_path / "src"
    root, again = materialize(_tree("a", src=src), tmp_path / "t", coords=True), _tree("a", src=src)
    page = _page(root, "a")
    if how == "body":
        _write_in(page, "MY WORDS")
    elif how == "description":
        _describe(page, "MY WORDS")
    else:
        page.write_text(page.read_text().replace("---\n", "---\nmine: MY WORDS\n", 1))
    Skill.new("a", "what a does", "Newer steps.").write(src / "a")
    _refused(root, again, "changed by hand", str(src / "a" / "SKILL.md"))
    emit(root)                                             # their words kept in the page: it is changed by hand still
    _refused(root, again, "changed by hand")
    page.unlink()
    materialize(again, root, coords=True)
    assert "Newer steps." in _page(root, "a").read_text()


def test_a_manifest_changed_by_hand_is_refused(tmp_path):
    root = materialize(_tree("a", "b"), tmp_path / "t", coords=True)
    tree = SkillTree.load(root / "skilltree.json")
    tree.root.children[0].description = "MY WORDS"
    tree.save(root / "skilltree.json")
    _refused(root, _tree("a", "b"), "skilltree.json was changed by hand")
    emit(root)
    _refused(root, _tree("a", "b"), "skilltree.json was changed by hand")
    materialize(SkillTree.load(root / "skilltree.json"), root, coords=True)            # the same tree, the change in it


def test_a_tree_of_an_older_skilltree_stops_nobody_and_loses_nothing(tmp_path):
    src = tmp_path / "src"
    root = _older(materialize(_tree("a", "b", src=src), tmp_path / "t"))
    assert _run("project", root, tmp_path / "skills")[0] == 0            # a step begins its record, and says what isn't known
    _older(root)
    man = tmp_path / "again.json"
    _tree("a", "b", src=src).save(man)
    code, said = _run("build", man, root)
    assert code == 0 and "kept in" not in said and not (root / ".skilltree-kept").exists()            # touched by nobody
    page = _page(root, "a")
    for step in (lambda: _write_in(page, "MY WORDS"), lambda: _describe(page, "MY WORDS")):
        _older(root)
        step()
        Skill.new("a", "what a does", "Newer steps.").write(src / "a")
        code, said = _run("build", man, root)
        assert code == 0 and "kept in" in said and "MY WORDS" not in page.read_text()
    assert sum(b"MY WORDS" in v for n in ("1", "2") for v in _all(root / ".skilltree-kept" / n).values() if v) == 2
    assert _run("build", man, root) == (0, _run("build", man, root)[1]) and not (root / ".skilltree-kept" / "3").exists()


# ── a description someone changed, through every act before `emit` takes it in ───
ACTS = {"relink": ("relink", "TREE"), "relink localized": ("relink", "TREE", "--localize"), "project": ("project", "TREE", "SKILLS"),
        "place on another": ("place", "SKILL", "--into", "0.2", "--tree", "TREE"), "place on it": ("place", "SKILL", "--into", "0.1", "--tree", "TREE"),
        "place above it": ("place", "SKILL", "--into", "0", "--tree", "TREE"),
        "fold on another": ("fold", "SKILL", "--into", "0.2", "--tree", "TREE"), "fold on it": ("fold", "SKILL", "--into", "0.1", "--tree", "TREE"),
        "position": ("position", "TREE", "--all"), "adapt": ("adapt", "codex", "TREE"), "emit": ("emit", "TREE"),
        "emit localized": ("emit", "TREE", "--localize"), "map": ("map", "TREE", "--write"), "unproject": ("unproject", "TREE", "SKILLS"),
        "cohere": ("cohere", "TREE"), "validate": ("validate", "TREE"), "notify": ("notify", "TREE", "--rules-dir", "RULES"),
        "search": ("search", "TREE", "x"), "tree": ("tree", "TREE"), "discover": ("discover", "TREE")}


@pytest.mark.parametrize("older", [False, True])
def test_every_command_is_among_the_acts_or_writes_no_page_of_a_standing_tree(older):
    elsewhere = {"build", "export", "pack", "mask", "unmask", "view", "listing", "enter", "plugin", "detectors", "demo", "watch", "unemit"}
    assert {a[0] for a in ACTS.values()} | elsewhere == set(main.commands)


@pytest.mark.parametrize("older", [False, True])
@pytest.mark.parametrize("act", list(ACTS))
def test_a_changed_description_outlives_every_act(tmp_path, act, older):
    flat = _flat(tmp_path / "f", "x", "y")
    emit(flat, root_forest=True)
    if older:
        _older(flat)
    names = {"TREE": flat, "SKILL": _flat(tmp_path / "g", "w") / ".claude" / "skills" / "w", "SKILLS": tmp_path / "s", "RULES": tmp_path / "r"}
    _describe(_page(flat, "x"), "MY WORDS")
    for _ in range(2):                                     # twice: what the first one recorded is what the second reads
        _run(*[names.get(a, a) for a in ACTS[act]])
        assert "does x MY WORDS" in _page(flat, "x").read_text(), act
    assert _run("emit", flat)[0] == 0
    assert "does x MY WORDS" in _page(flat, "x").read_text() and "does x MY WORDS" in (flat / "skilltree.json").read_text()


def test_a_changed_description_outlives_an_undone_step(tmp_path):
    flat = _flat(tmp_path / "f", "x", "y")
    emit(flat, root_forest=True)
    _describe(_page(flat, "x"), "MY WORDS")
    place(_flat(tmp_path / "g", "w") / ".claude" / "skills" / "w", into="0.2", tree_root=flat)
    assert unemit(flat)["ok"] and "MY WORDS" in _page(flat, "x").read_text()
    assert len(emit(flat)["taken"]) == 1 and "MY WORDS" in _page(flat, "x").read_text()


@pytest.mark.parametrize("older", [False, True])
@pytest.mark.parametrize("words", ["Restart node exporters", "Check node health", "opens to 2 branch(es): x (skill) and MORE",
                                   "(synthesized root over my garden)"])
def test_a_description_that_sounds_like_ours_is_theirs(tmp_path, words, older):
    flat = _flat(tmp_path / "f", "x", "y")
    emit(flat, root_forest=True)
    if older:
        _older(flat)
    skill = Skill.read(_page(flat, "x").parent)
    skill.description = words
    skill.write()
    emit(flat)
    assert Skill.read(_page(flat, "x").parent).description == f"[0.1] {words}"
    assert unemit(flat)["ok"] and Skill.read(flat / ".claude" / "skills" / "x").description == words


@pytest.mark.parametrize("older", [False, True])
def test_a_summary_is_ours_by_the_record_and_copied_aside_where_there_is_none(tmp_path, older):
    root = materialize(_tree("a", "b"), tmp_path / "t", coords=True)
    emit(root)
    if older:
        _older(root)
        assert emit(root)["kept"] == []                    # the very one we would write: nothing to keep
        _older(root)
    man = json.loads((root / "skilltree.json").read_text())
    man["skilltree"]["children"].pop()                     # arranged in the manifest: the root's summary is out of date
    (root / "skilltree.json").write_text(json.dumps(man))
    rep = emit(root)
    assert rep["taken"] == [] and not json.loads((root / "skilltree.json").read_text())["skilltree"].get("description")
    assert "opens to 1 branch" in _page(root, "top").read_text() and len(rep["kept"]) == (1 if older else 0)
