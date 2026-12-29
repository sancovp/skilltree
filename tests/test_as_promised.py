"""What the page and the paper promise of a tree that lives on: undone after its folder was moved, told of two skills of one
name, of a skill gone and of a description changed; and an agent that walks it told of one way in, by a path that needs no
putting together, with everything named that lies below."""
import hashlib
import json
import os
import re
import shlex
import shutil
import subprocess
from pathlib import Path

import pytest
from click.testing import CliRunner

from skilltree import Skill, SkillTree, TreeNode, cohere, emit, export, is_valid, mask, materialize, place, unemit
from skilltree.cli import main
from skilltree.cohere import JOURNAL, relink
from skilltree.mask import MASK_FILE, enter

HOOKS = Path(__file__).resolve().parents[1] / "hooks" / "hooks.json"


def _skill(folder, desc="what it does", name=None):
    folder.mkdir(parents=True)
    (folder / "SKILL.md").write_text(f"---\nname: {name or folder.name}\ndescription: {desc}\n---\n\nits body\n")
    return folder


def _shop(root):
    for n in ("bake", "brew", "clean"):
        _skill(root / ".claude/skills" / n, f"how to {n}")
    (root / ".claude/skills/bake/recipe.txt").write_text("flour\n")
    (root / "letter.txt").write_text("dear landlord\n")
    return root


def _sums(root):
    return {str(p.relative_to(root)): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(root.rglob("*")) if p.is_file()}


def _kinds(root):
    return [(f.kind, f.name) for f in cohere(root)]


def _run(*args):
    return CliRunner().invoke(main, [str(a) for a in args])


# ── an undo after the folder was moved ───────────────────────────────────────
def test_a_project_renamed_since_is_put_back_whole(tmp_path):
    before = _sums(_shop(tmp_path / "old"))
    assert emit(tmp_path / "old", root_forest=True)["ok"]
    (tmp_path / "old").rename(tmp_path / "new")
    rep = unemit(tmp_path / "new")
    assert rep["ok"] and rep["moved_back"] == 3 and _sums(tmp_path / "new") == before
    assert not (tmp_path / "old").exists()


def test_an_undo_in_a_copy_leaves_the_tree_it_was_copied_from_alone(tmp_path):
    before = _sums(_shop(tmp_path / "a"))
    emit(tmp_path / "a", root_forest=True)
    shutil.copytree(tmp_path / "a", tmp_path / "b")
    tree = _sums(tmp_path / "a")
    assert unemit(tmp_path / "b")["moved_back"] == 3
    assert _sums(tmp_path / "a") == tree and _sums(tmp_path / "b") == before


def test_every_step_beneath_is_undone_too_after_a_move(tmp_path):
    before = _sums(_shop(tmp_path / "old"))
    emit(tmp_path / "old", root_forest=True)
    placed = _sums(tmp_path / "old")
    assert place(_skill(tmp_path / "lib/pour"), into="0", tree_root=tmp_path / "old")["ok"]
    (tmp_path / "old").rename(tmp_path / "new")
    assert unemit(tmp_path / "new")["ok"] and _sums(tmp_path / "new") == placed
    assert unemit(tmp_path / "new")["ok"] and _sums(tmp_path / "new") == before


def test_a_step_done_from_inside_the_folder_is_undone_from_anywhere(tmp_path, monkeypatch):
    before = _sums(_shop(tmp_path / "shop"))
    monkeypatch.chdir(tmp_path / "shop")
    assert _run("emit", ".", "--root-forest").exit_code == 0
    monkeypatch.chdir(tmp_path)
    assert _run("unemit", tmp_path / "shop").exit_code == 0 and _sums(tmp_path / "shop") == before


def test_where_the_way_back_is_not_sure_nothing_is_touched_and_the_record_stays(tmp_path):
    emit(_shop(tmp_path / "shop"), root_forest=True)
    at = tmp_path / "shop" / JOURNAL
    journal = json.loads(at.read_text())
    move = next(e for e in journal if e["op"] == "move")
    move["from"] = str(tmp_path / "elsewhere/bake")
    at.write_text(json.dumps(journal))
    before = _sums(tmp_path / "shop")
    out = _run("unemit", tmp_path / "shop")
    assert out.exit_code == 1 and "elsewhere/bake" in out.output and "nothing was changed" in out.output
    assert _sums(tmp_path / "shop") == before and not (tmp_path / "elsewhere").exists()


# ── what the checks see in a mask ────────────────────────────────────────────
def test_two_skills_of_one_name_are_told_with_both_folders(tmp_path):
    root = _shop(tmp_path / "shop")
    _skill(root / ".claude/skills/scrub", name="clean")
    mask(root)
    [f] = cohere(root)
    assert f.kind == "same_name" and "`clean`" in f.detail and "/scrub" in f.detail and "/skills/clean" in f.detail
    assert _run("cohere", root).exit_code == 1


def test_one_name_in_two_folders_of_skills_or_in_two_versions_is_no_finding(tmp_path):
    root = _shop(tmp_path / "shop")
    _skill(root / "till/.claude/skills/clean")                 # Claude Code lists that one behind its folder's name
    mask(root)
    assert cohere(root) == []
    place(root / ".claude/skills/bake", into="brew", tree_root=root)         # one skill reached from two places
    for lib in ("one", "two"):
        place(_skill(tmp_path / lib / "pour"), into="0", tree_root=root)     # two versions of one skill
    assert [k for k, _ in _kinds(root) if k == "same_name"] == []


def test_of_a_skill_gone_the_answer_says_how_its_place_is_taken_out_and_that_way_works(tmp_path):
    root = _shop(tmp_path / "shop")
    mask(root)
    shutil.rmtree(root / ".claude/skills/brew")
    [f] = cohere(root)
    assert f.kind == "missing_node" and ".children.remove(" in f.detail
    tree = SkillTree.load(root / MASK_FILE)                                  # the page's own lines
    node = next(n for n in tree.nodes() if n.name == "brew")
    above = next(n for n in tree.nodes() if node in n.children)
    above.children.remove(node)
    above.children += node.children
    tree.save(root / MASK_FILE)
    assert cohere(root) == [] and _run("validate", root).exit_code == 0


def test_a_description_changed_since_is_named_until_the_mask_takes_it_over(tmp_path):
    root = _shop(tmp_path / "shop")
    mask(root)
    assert cohere(root) == []
    skill = Skill.read(root / ".claude/skills/brew")
    skill.description = "how to brew, in the big pot"
    skill.write(root / ".claude/skills/brew")
    [f] = cohere(root)
    assert f.kind == "stale_description" and f.name == "brew" and "in the big pot" in f.detail
    tree = SkillTree.load(root / MASK_FILE)
    next(n for n in tree.nodes() if n.name == "brew").description = "how to brew, in the big pot"
    tree.save(root / MASK_FILE)
    assert cohere(root) == []


def test_words_somebody_gave_a_place_are_no_drift(tmp_path):
    root = _shop(tmp_path / "shop")
    mask(root)
    place(_skill(tmp_path / "lib/pour", "pour it"), into="0", tree_root=root, description="for the regulars")
    tree = SkillTree.load(root / MASK_FILE)
    next(n for n in tree.nodes() if n.name == "bake").description = "my own words"
    tree.save(root / MASK_FILE)
    assert cohere(root) == []
    (tmp_path / "lib/pour/SKILL.md").write_text("---\nname: pour\ndescription: pour it slowly\n---\n\nits body\n")
    assert _kinds(root) == [("stale_description", "pour")]                   # its skill says something else since


def test_a_mask_of_an_older_skilltree_is_asked_nothing_it_cannot_answer(tmp_path):
    root = _shop(tmp_path / "shop")
    mask(root)
    text = (root / MASK_FILE).read_text()
    (root / MASK_FILE).write_text(re.sub(r',?\s*"skill_says": "[^"]*"', "", text))
    assert "skill_says" not in (root / MASK_FILE).read_text()
    (root / ".claude/skills/brew/SKILL.md").write_text("---\nname: brew\ndescription: other words\n---\n\nits body\n")
    assert cohere(root) == []


# ── what an agent that walks the tree is told ────────────────────────────────
def _deep(root):
    """A mask three steps down: bake, under it brew, under that clean."""
    mask(_shop(root))
    tree = SkillTree.load(root / MASK_FILE)
    by = {c.name: c for c in tree.root.children}
    by["brew"].children, by["bake"].children, tree.root.children = [by["clean"]], [by["brew"]], [by["bake"]]
    tree.save(root / MASK_FILE)
    return root


@pytest.mark.parametrize("node", ["0", "bake", "brew", "clean"])
def test_a_page_of_a_mask_names_one_way_into_a_place(tmp_path, node):
    page = enter(node, tree=_deep(tmp_path / "shop"))
    assert "Read `" not in page and "SKILL.md" not in page and "or by a Read" not in page
    assert "Skill `0.1-bake`" in page


def test_a_page_of_a_mask_names_all_that_lies_below(tmp_path):
    root = _deep(tmp_path / "shop")
    assert "Reachable below: brew, clean." in enter("bake", tree=root)
    assert "Reachable below" not in enter("brew", tree=root)                 # its one child is shown with its line


def _paths(root):
    return [p for md in root.rglob("SKILL.md") for p in re.findall(r"Read `([^`]+/SKILL\.md)`", md.read_text())]


def test_a_tree_written_where_it_stands_tells_whole_paths_and_keeps_them(tmp_path):
    out = tmp_path / "out"
    assert export(_deep(tmp_path / "shop"), out)["ok"]
    assert _paths(out) and all(os.path.isabs(p) and Path(p).is_file() for p in _paths(out))
    assert emit(out)["ok"] and all(os.path.isabs(p) for p in _paths(out))
    assert _run("build", out / "skilltree.json", tmp_path / "built").exit_code == 0
    assert _paths(tmp_path / "built") and all(os.path.isabs(p) for p in _paths(tmp_path / "built"))
    assert _run("emit", _shop(tmp_path / "flat"), "--root-forest").exit_code == 0
    assert all(os.path.isabs(p) for p in _paths(tmp_path / "flat"))


def test_relink_makes_it_ready_to_be_copied_and_brings_it_right_in_its_new_place(tmp_path):
    out = tmp_path / "out"
    export(_deep(tmp_path / "shop"), out)
    assert relink(out)["ok"] and not any(os.path.isabs(p) for p in _paths(out))
    out.rename(tmp_path / "there")
    assert _run("validate", tmp_path / "there").exit_code == 0
    relink(tmp_path / "there", localize=True)
    assert all(Path(p).is_file() for p in _paths(tmp_path / "there"))


# ── what a tree says of this computer ────────────────────────────────────────
def _whole_lines(out):
    return [ln for ln in out.splitlines() if "this computer's folders" in ln]


def test_whoever_writes_a_tree_with_whole_paths_is_told_last_what_to_do_before_it_goes_online(tmp_path):
    shop, flat, one = _deep(tmp_path / "my shop"), _shop(tmp_path / "flat"), tmp_path / "one"
    round_ = Path(f"{_shop(tmp_path / 'round')}/../round")                                       # typed the long way round
    _skill(one / ".claude/skills/bake")                                                          # its map alone names the folder
    for args, root in ((("export", shop, tmp_path / "out"), tmp_path / "out"), (("build", tmp_path / "out/skilltree.json", tmp_path / "bu ilt"), tmp_path / "bu ilt"),
                       (("emit", flat, "--root-forest"), flat), (("emit", one, "--root-forest"), one), (("emit", round_, "--root-forest"), round_)):
        said = _run(*args)
        assert said.exit_code == 0 and _whole_lines(said.output) == [said.output.splitlines()[-1]], said.output
        [last] = _whole_lines(said.output)
        assert "before it goes to GitHub or to anybody" in last
        command = shlex.split(re.search(r"`skilltree (relink .+?)`", last)[1])               # as one pastes it, a space in a name too
        assert command == ["relink", str(root)] and _run(*command).exit_code == 0
        left = {p.name for p in root.rglob("*") if p.is_file() and str(tmp_path) in p.read_text(errors="replace")}
        assert left == ({".emit-journal.json"} if root in (flat, one, round_) else set())                      # what `relink` cannot clear is named
        assert all((f"`{name}`" in last) for name in left) and ("Leave out" in last) == bool(left)
    rep = export(shop, tmp_path / "again")                                                    # a program that calls it is told in the report
    assert rep["before_sharing"] == _whole_lines(_run("export", shop, tmp_path / "third").output)[0].replace("third", "again").removeprefix("  ⚠ ")
    assert export(shop, tmp_path / "small", localize=False)["before_sharing"] is None


def test_a_tree_without_whole_paths_is_told_nothing(tmp_path):
    tree = tmp_path / "tree"
    materialize(SkillTree(TreeNode("shop", "sc", children=[TreeNode("brew", "skill")])), tree, coords=True)
    assert _whole_lines(_run("emit", tree).output) == [] and _whole_lines(_run("relink", tree).output) == []


# ── a tree that lacks a version it names ─────────────────────────────────────
def test_pack_says_in_a_sentence_which_version_is_not_there_and_what_to_do(tmp_path):
    tree = _shop(tmp_path / "tree")
    emit(tree, root_forest=True, forest_name="shop")
    place(_skill(tmp_path / "lib/brew", "how to brew, better"), into="0", tree_root=tree)
    assert _run("build", tree / "skilltree.json", tmp_path / "built").exit_code == 0            # writes the newest, and warns of the other
    pack = lambda tree, to: _run("pack", tree, tmp_path / to, "--version", "1.0.0", "--description", "how we ship", "--author", "you")
    no = pack(tmp_path / "built", "plugin")
    assert no.exit_code == 1 and isinstance(no.exception, SystemExit) and no.output.count("\n") == 1, no.output
    assert "version 1 of brew" in no.output and "pack the tree it was built from" in no.output and not (tmp_path / "plugin").exists()
    assert pack(tree, "plugin").exit_code == 0                                 # the way it names
    manifest = tmp_path / "built/skilltree.json"                                                  # and the other
    said = json.loads(manifest.read_text())
    next(c for c in said["skilltree"]["children"] if c["name"] == "brew")["versions"].remove(1)
    manifest.write_text(json.dumps(said))
    assert "`versions`" in no.output and pack(tmp_path / "built", "plugin2").exit_code == 0


# ── an edge that loads nothing is no edge ────────────────────────────────────
CATS = {"cat `path`": r"cat `\1`", "`cat` `path`": r"`cat` `\1`", "`cat path`": r"`cat \1`"}


def _catted(root, how, only=None):
    """Every breadcrumb of a tree turned into a `cat`, in one of the three ways a hand writes it, a person's words around them."""
    for md in root.rglob("SKILL.md"):
        text = md.read_text()
        if "## Descend" in text and "where-you-are" not in str(md):
            text = re.sub(r"(?m)^(- %s \([^)]*\): )Read `([^`]+)`" % (only or ".+"), lambda m: m[1] + CATS[how].replace(r"\1", m[2]), text)
            md.write_text(text.replace("## Index summary", "## My notes\n\nBefore the shop opens, cat `letter.txt` twice.\n\n## Index summary") + "\nMY LAST LINE\n")
    return root


@pytest.mark.parametrize("whole", [False, True])
@pytest.mark.parametrize("how", CATS)
def test_a_cat_breadcrumb_is_refused_and_the_remedy_named_makes_the_tree_valid_with_every_word_kept(tmp_path, how, whole):
    tree = SkillTree(TreeNode("shop", "sc", children=[TreeNode("open", "cor", children=[TreeNode("brew", "skill")]), TreeNode("close", "ac")]))
    root = tmp_path / "shop"
    materialize(tree, root, coords=True, localize=whole)
    assert is_valid(root)
    good = _sums(root)
    _catted(root, how)
    no = _run("validate", root)
    assert no.exit_code == 1 and no.output.count("says `cat`") == 3 and "loads nothing" in no.output
    [remedy] = set(re.findall(r"`(skilltree relink [^`]+)`", no.output))
    assert remedy.endswith(" --localize") == whole
    assert _run(*remedy.split()[1:]).exit_code == 0
    yes = _run("validate", root)
    assert yes.exit_code == 0 and yes.output.startswith("✓"), yes.output
    for md in (p for p in root.rglob("SKILL.md") if "## Descend" in p.read_text()):
        text = md.read_text()
        assert "Before the shop opens, cat `letter.txt` twice." in text and text.endswith("\nMY LAST LINE\n")
        mine = text.replace("## My notes\n\nBefore the shop opens, cat `letter.txt` twice.\n\n", "").replace("\nMY LAST LINE\n", "")
        assert hashlib.sha256(mine.encode()).hexdigest() == good[str(md.relative_to(root))]       # but for a person's words, the page it was


def test_emit_too_writes_a_cat_breadcrumb_as_read_and_keeps_the_form_of_the_paths(tmp_path):
    for how in CATS:
        root = tmp_path / how.replace("`", "x").replace(" ", "_")
        materialize(SkillTree(TreeNode("shop", "sc", children=[TreeNode("brew", "skill")])), root, coords=True, localize=True)
        assert emit(_catted(root, how))["ok"] and is_valid(root)
        page = (root / ".claude/skills/0-shop/SKILL.md").read_text()
        assert f"Read `{root.resolve()}/brew/" in page and page.count("0.1-brew (skill)") == 1 and "MY LAST LINE" in page


def test_a_sentence_with_cat_in_it_a_fenced_line_and_a_read_beside_it_are_no_fault(tmp_path):
    root = tmp_path / "shop"
    materialize(SkillTree(TreeNode("shop", "sc", children=[TreeNode("brew", "skill")])), root, coords=True)
    md = root / ".claude/skills/0-shop/SKILL.md"
    line = "- 0.1-brew (skill): cat `brew/.claude/skills/0.1-brew/SKILL.md`"
    kept = md.read_text() + f"\nTo see the bytes alone, cat `brew/.claude/skills/0.1-brew/SKILL.md`.\n\n```\n{line}\n```\n\n{line}\n"
    md.write_text(kept)
    assert _run("validate", root).output.startswith("✓")
    assert relink(root)["ok"] and md.read_text() == kept                        # it has its Read, and what stands beside is a person's


# ── the command, found where the page puts it ────────────────────────────────
@pytest.mark.parametrize("at, answers", [("skilltree-env/bin", True), ("elsewhere", False)])
def test_the_position_hook_finds_the_command_in_the_pages_environment(tmp_path, at, answers):
    there = tmp_path / at
    there.mkdir(parents=True)
    (there / "skilltree").write_text('#!/bin/sh\necho "ran $*"\n')
    (there / "skilltree").chmod(0o755)
    line = json.loads(HOOKS.read_text())["hooks"]["PostToolUse"][0]["hooks"][0]["command"]
    ran = subprocess.run(["/bin/sh", "-c", line], input="{}", text=True, capture_output=True, env={"HOME": str(tmp_path), "PATH": "/usr/bin:/bin"})
    assert ran.returncode == 0 and ran.stdout == ("ran position --hook\n" if answers else "") and not ran.stderr
