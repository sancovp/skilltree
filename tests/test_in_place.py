"""A tree written over the one that stands there, where each node of a tree stands, the keys a manifest holds that are not
SkillTree's, and the breadcrumbs of a page read back — each run on a real folder and read off what it holds."""
from __future__ import annotations

import json
import os
from pathlib import Path

import pytest

from skilltree import (Crumb, Skill, SkillTree, TreeNode, assign_coords, crumbs, emit, make_plugin, mask, materialize, placed,
                       skill_name, validate, write_maps)
from skilltree.materialize import WRITING
from skilltree.model import ManifestError


def _source(at: Path, name: str) -> str:
    Skill.new(name, f"what {name} does", f"The steps of {name}.").write(at / name)
    return str(at / name)


def _tree(src: Path, *names: str) -> SkillTree:
    """A root over one branch per name, `a/b` a child `b` of the branch `a`."""
    root = TreeNode("top", "sc")
    made: dict[str, TreeNode] = {"": root}
    for path in names:
        up, _, name = path.rpartition("/")
        made[path] = TreeNode(name, skill_src=_source(src, name))
        made[up].children.append(made[path])
    return SkillTree(root)


def _held(root: Path) -> dict[str, bytes]:
    return {p.relative_to(root).as_posix(): p.read_bytes() for p in sorted(root.rglob("*")) if p.is_file()}


PERSONS = {"kb/what-I-learned.md": "mine", "registry.json": "{}", ".claude/agents/one.md": "an agent", "CLAUDE.md": "my own words",
           "old/notes.txt": "beside a node that goes", "old/.claude/skills/0.1-old/picture.txt": "in its skill's folder",
           ".claude/skills/by-hand/SKILL.md": "---\nname: by-hand\ndescription: mine\n---\n"}


def _with_a_persons_things(root: Path) -> dict[str, bytes]:
    for rel, text in PERSONS.items():
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        (root / rel).write_text(text)
    return {rel: text.encode() for rel, text in PERSONS.items()}


KEEP = ("kb", "registry.json", ".claude/agents")


def test_in_place_gives_the_tree_a_new_folder_would_hold_and_every_file_of_a_persons(tmp_path):
    root = materialize(_tree(tmp_path / "src", "old", "stays", "stays/leaf", "gone"), tmp_path / "t", coords=True)
    write_maps(root)
    mine = _with_a_persons_things(root)
    before = {d: (root / d).stat().st_ino for d in (".", "stays", "stays/leaf", "old", "kb")}
    new = _tree(tmp_path / "src", "added", "stays", "stays/leaf")
    assert materialize(new, root, coords=True, in_place=True, keep=KEEP) == root
    fresh = _held(materialize(_tree(tmp_path / "src", "added", "stays", "stays/leaf"), tmp_path / "u", coords=True))
    assert _held(root) == {**fresh, **mine}               # named in `keep` or not, nothing of a person's is gone
    assert {d: (root / d).stat().st_ino for d in before} == before           # each folder that remains is the same folder
    assert not (root / "gone").exists()                    # a folder left with nothing in it goes with its page
    assert validate(root) == []


def test_in_place_makes_a_folder_that_is_not_there_and_writes_the_same_twice(tmp_path):
    tree = _tree(tmp_path / "src", "a", "a/b")
    root = materialize(tree, tmp_path / "t", coords=True, in_place=True)
    first = _held(root)
    fresh = _held(materialize(_tree(tmp_path / "src", "a", "a/b"), tmp_path / "u", coords=True))
    assert fresh.pop(".skilltree-wrote.json") and first == fresh           # written in place, a tree gets no record
    materialize(tree, root, coords=True, in_place=True)
    assert _held(root) == first


def test_a_writing_broken_off_at_any_step_loses_nothing_and_the_next_finishes_it(tmp_path, monkeypatch):
    """Broken off before each change to the disk in turn: a person's files stand every time, and the same call again
    gives what an unbroken one gives."""
    whole = _held(materialize(_tree(tmp_path / "src", "added", "stays"), tmp_path / "u", coords=True))
    real = {n: getattr(os, n) for n in ("replace", "unlink", "rmdir")}

    class Broken(Exception):
        pass
    steps = 0
    while True:
        root = materialize(_tree(tmp_path / "src", "old", "stays", "gone"), tmp_path / f"t{steps}", coords=True)
        mine = _with_a_persons_things(root)
        left = [steps]

        def breaking(name):
            def act(*a, **k):
                if left[0] == 0:
                    raise Broken(name)
                left[0] -= 1
                return real[name](*a, **k)
            return act
        with monkeypatch.context() as m:
            for name in real:
                m.setattr(os, name, breaking(name))
            m.setattr(Path, "unlink", lambda self, missing_ok=False: os.unlink(self) if self.exists() or not missing_ok else None)
            m.setattr(Path, "rmdir", lambda self: os.rmdir(self))
            try:
                materialize(_tree(tmp_path / "src", "added", "stays"), root, coords=True, in_place=True, keep=KEEP)
                done = True
            except Broken:
                done = False
        now = _held(root)
        assert {rel: now.get(rel) for rel in mine} == mine, f"broken off at step {steps}"
        SkillTree.load(root / "skilltree.json")            # the manifest is the old one or the new one, never half of one
        materialize(_tree(tmp_path / "src", "added", "stays"), root, coords=True, in_place=True, keep=KEEP)
        assert _held(root) == {**whole, **mine}, f"broken off at step {steps}"
        if done:
            break
        steps += 1
    assert steps > 8                                       # the pages, the manifest, what is gone and the note


def test_a_page_under_a_kept_name_stays_when_its_node_goes(tmp_path):
    root = materialize(_tree(tmp_path / "src", "a", "b"), tmp_path / "t", coords=True)
    materialize(_tree(tmp_path / "src", "b"), root, coords=True, in_place=True, keep=("a",))
    assert (root / "a" / ".claude" / "skills" / "0.1-a" / "SKILL.md").is_file()


def _refused(root: Path, tree: SkillTree, word: str, **how) -> None:
    before = _held(root)
    with pytest.raises(ValueError, match=word):
        materialize(tree, root, coords=True, in_place=True, **how)
    assert _held(root) == before


def test_a_place_a_person_holds_is_refused_before_anything_changes(tmp_path):
    src = tmp_path / "src"
    root = materialize(_tree(src, "a"), tmp_path / "t", coords=True)
    (root / "kb").mkdir()
    (root / "kb" / "x.md").write_text("mine")
    _refused(root, _tree(src, "a", "kb"), "keep", keep=("kb",))
    (root / "b").write_text("a file, not a folder")
    _refused(root, _tree(src, "a", "b"), "is a file where")
    Skill.new("c", "mine", "my own").write(root / "c" / ".claude" / "skills" / "0.2-c")
    _refused(root, _tree(src, "a", "c"), "not this tree's")
    outside = tmp_path / "outside"
    outside.mkdir()
    (root / "d").symlink_to(outside)
    _refused(root, _tree(src, "a", "d"), "is a link")
    assert not any(outside.iterdir())
    for name in ("../t", "/etc", "."):
        _refused(root, _tree(src, "a"), "below the tree's folder", keep=(name,))
    with pytest.raises(ValueError, match="in_place"):
        materialize(_tree(src, "a"), root, keep=("kb",))
    assert (root / "kb" / "x.md").is_file()


def test_a_link_where_a_node_that_goes_stood_is_never_followed(tmp_path):
    root = materialize(_tree(tmp_path / "src", "a", "b"), tmp_path / "t", coords=True)
    (root / "b").rename(tmp_path / "moved")
    (root / "b").symlink_to(tmp_path / "moved")
    held = _held(tmp_path / "moved")
    materialize(_tree(tmp_path / "src", "a"), root, coords=True, in_place=True)
    assert _held(tmp_path / "moved") == held and (root / "b").is_symlink()


def test_pages_that_may_be_the_only_ones_are_refused(tmp_path):
    flat = tmp_path / "flat"
    for name in ("x", "y"):
        _source(flat / ".claude" / "skills", name)
    assert emit(flat, root_forest=True)["ok"]              # each skill moved into the tree: its page is the person's own
    _refused(flat, _tree(tmp_path / "src", "x"), "moved into this tree")
    root = materialize(_tree(tmp_path / "src", "a"), tmp_path / "t", coords=True)
    tree = _tree(tmp_path / "src", "b")
    tree.root.children[0].skill_src = str(root / "a" / ".claude" / "skills" / "0.1-a")
    _refused(root, tree, "`emit` writes a tree again")


def test_a_manifest_that_is_none_and_a_note_that_is_none_are_refused(tmp_path):
    root = tmp_path / "t"
    root.mkdir()
    (root / "skilltree.json").write_text('{"mine": 1}')
    _refused(root, _tree(tmp_path / "src", "a"), "skilltree")
    (root / "skilltree.json").unlink()
    (root / WRITING).write_text("[")
    _refused(root, _tree(tmp_path / "src", "a"), "note")
    (tmp_path / "outside.md").write_text("mine")
    (root / WRITING).write_text(json.dumps({"files": ["../outside.md", str(tmp_path / "outside.md")]}))
    materialize(_tree(tmp_path / "src", "a"), root, coords=True, in_place=True)
    assert (tmp_path / "outside.md").read_text() == "mine"


def test_a_mask_written_as_folders_never_writes_where_its_skills_live(tmp_path):
    home = tmp_path / "proj"
    for name in ("x", "y"):
        _source(home / ".claude" / "skills", name)
    mask(home)
    before = _held(home)
    for how in ({}, {"in_place": True}):
        materialize(SkillTree.load(home / "skilltree-mask.json"), tmp_path / "out", coords=True, **how)
        assert _held(home) == before and (tmp_path / "out" / "x" / ".claude" / "skills" / "0.1-x" / "SKILL.md").is_file()


def test_placed_says_where_each_node_stands_without_a_folder_there(tmp_path):
    tree = _tree(tmp_path / "src", "a", "a/b", "c")
    assign_coords(tree.root)
    at = placed(tree, tmp_path / "nowhere")
    assert [(p.node.name, p.parent and p.parent.name, p.depth) for p in at] == [
        ("top", None, 0), ("a", "top", 1), ("b", "a", 2), ("c", "top", 1)]
    assert at[2].folder == tmp_path / "nowhere" / "a" / "b"
    assert at[2].skill_folder == tmp_path / "nowhere" / "a" / "b" / ".claude" / "skills" / "0.1.1-b"
    assert not (tmp_path / "nowhere").exists()
    root = materialize(tree, tmp_path / "t", coords=True)
    assert all((p.skill_folder / "SKILL.md").is_file() for p in placed(tree, root))
    plain = materialize(_tree(tmp_path / "src", "a"), tmp_path / "plain")          # a tree with no coordinates
    assert all((p.skill_folder / "SKILL.md").is_file() for p in placed(SkillTree.load(plain / "skilltree.json"), plain))


def test_placed_on_a_mask_gives_the_skills_where_they_live(tmp_path):
    home = tmp_path / "proj"
    for name in ("x", "y"):
        _source(home / ".claude" / "skills", name)
    mask(home)
    at = placed(SkillTree.load(home / "skilltree-mask.json"), home)
    assert at[0].skill_folder is None and at[1].skill_folder == home / ".claude" / "skills" / "x"
    assert at[1].folder == home.resolve()


def test_keys_that_are_not_skilltrees_are_kept(tmp_path):
    given = {"domain": "gardens", "skilltree": {"name": "top", "kind": "sc", "_profile": {"role": ["r"]}, "children": [
        {"name": "a", "kind": "cor", "_lord": {"name": "Ada", "moves": ["look"]}, "newest": 7}]}}
    text = json.dumps(given)
    tree = SkillTree.from_manifest(given)
    assert tree.extra == {"domain": "gardens"} and tree.root.extra == {"_profile": {"role": ["r"]}}
    assert tree.root.children[0].extra == {"_lord": {"name": "Ada", "moves": ["look"]}}       # `newest` is SkillTree's
    tree.root.extra["_profile"]["role"].append("s")
    assert json.dumps(given) == text                       # the data handed in stays as it was
    root = materialize(tree, tmp_path / "t", coords=True)
    assert emit(root)["ok"]
    back = SkillTree.load(root / "skilltree.json")
    assert back.extra == {"domain": "gardens"} and back.root.extra == {"_profile": {"role": ["r", "s"]}}
    tree.root.extra["name"] = "not this"                   # a key of SkillTree's is SkillTree's to write
    assert tree.to_manifest()["skilltree"]["name"] == "top"


def test_a_manifests_paths_are_taken_from_and_given_to_the_folder_named(tmp_path):
    src = _source(tmp_path / "src", "a")
    data = {"skilltree": {"name": "top", "children": [{"name": "a", "skill_src": "../src/a"}]}}
    tree = SkillTree.from_manifest(data, base=tmp_path / "t")
    assert tree.root.children[0].skill_src == src
    assert data["skilltree"]["children"][0]["skill_src"] == "../src/a"
    assert SkillTree.from_manifest(data).root.children[0].skill_src == "../src/a"            # no folder named: as given
    assert tree.to_manifest(relative_to=tmp_path / "t")["skilltree"]["children"][0]["skill_src"] == "../src/a"
    assert tree.to_manifest()["skilltree"]["children"][0]["skill_src"] == src
    assert tree.root.children[0].skill_src == src          # the tree itself is not changed


def test_crumbs_reads_back_what_a_branchs_page_leads_to(tmp_path):
    for i, localize in enumerate((False, True)):
        tree = _tree(tmp_path / "src", "a", "a/b", "c")
        root = materialize(tree, tmp_path / f"t{i}", coords=True, localize=localize)
        at = {p.node.name: p for p in placed(tree, root)}
        for name in ("top", "a", "b"):
            want = [Crumb(skill_name(c), c.kind, (at[c.name].skill_folder / "SKILL.md")) for c in at[name].node.children]
            got = crumbs(at[name].skill_folder)
            assert [(c.name, c.kind, c.path.resolve()) for c in got] == [(c.name, c.kind, c.path.resolve()) for c in want]
            assert all(c.path.is_absolute() for c in got)


def test_crumbs_leaves_out_what_is_no_breadcrumb(tmp_path):
    Skill.new("m", "a master", "Pick one and Read `trees/none/SKILL.md`.\n\n```\n- no (tree): Read `x/SKILL.md`\n```\n\n"
              "## Trees\n- one (tree): Read `trees/one/.claude/skills/0-one/SKILL.md`\n- a line of a person's").write(
                  tmp_path / "repo" / ".claude" / "skills" / "m")
    assert crumbs(tmp_path / "repo" / ".claude" / "skills" / "m") == [
        Crumb("one", "tree", tmp_path / "repo" / "trees" / "one" / ".claude" / "skills" / "0-one" / "SKILL.md")]


def test_crumbs_in_a_tree_rooted_at_a_claude_folder_and_in_a_packed_plugin(tmp_path):
    at = tmp_path / "home" / ".claude"
    tree = _tree(tmp_path / "src", "a")
    materialize(tree, at, coords=True)
    assert [c.path for c in crumbs(at / "skills" / "0-top")] == [at / "a" / ".claude" / "skills" / "0.1-a" / "SKILL.md"]
    made = make_plugin(at, tmp_path / "plug", name="plug", version="1.0.0", description="d", author="you")
    assert made["ok"], made
    entry = crumbs(tmp_path / "plug" / "skills" / "0-top")
    assert [c.name for c in entry] == ["0.1-a"] and entry[0].path.is_file()


def test_a_standing_manifest_broken_in_a_node_is_refused(tmp_path):
    root = tmp_path / "t"
    root.mkdir()
    (root / "skilltree.json").write_text('{"skilltree": {"kind": "sc"}}')
    with pytest.raises(ManifestError):
        materialize(_tree(tmp_path / "src", "a"), root, in_place=True)
