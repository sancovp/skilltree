"""The mask (`DESIGN.md` §14, `design/the-mask.md`): a tree laid over a folder's skills where they are.

Every test runs on a real temporary folder, and the folder is the oracle: a snapshot of every file and link before
and after shows that nothing but the one file `mask` adds, `skilltree-mask.json`, is ever written into a masked
folder, and that no command on a mask writes a `skilltree.json`. HOME points into the test's own folder, so the
user's own `~/.claude` is never read.
"""
from __future__ import annotations

import hashlib
import io
import json
import os
from pathlib import Path

import pytest
from click.testing import CliRunner

from skilltree import Detector, Problem, register, unregister
from skilltree.cli import main
from skilltree.cohere import cohere, emit, write_notifications, NOTIFY_RULE
from skilltree.mask import (MASK_FILE, enter, export, is_masked, load_mask, mask, masks_over, place_pointer,
                            stands_for, unmask, view)
from skilltree.model import TREE_FILE, ManifestError, SkillTree, TreeNode
from skilltree.materialize import materialize
from skilltree.position import hook, register_section, unregister_section
from skilltree.validate import validate


@pytest.fixture(autouse=True)
def home(tmp_path, monkeypatch):
    """The user's own folder, inside the test's, with no skills in it."""
    h = tmp_path / "home"
    (h / ".claude").mkdir(parents=True)
    monkeypatch.setenv("HOME", str(h))
    return h


def _skill(where: Path, name: str, description: str | None = None, body: str | None = None) -> Path:
    d = where / ".claude" / "skills" / name
    d.mkdir(parents=True)
    (d / "SKILL.md").write_text(f"---\nname: {name}\ndescription: {description or 'the ' + name + ' skill'}\n---\n\n"
                                f"{body or 'BODY-' + name.upper()}\n")
    return d


def _flat(folder: Path, names=("alpha", "beta", "gamma")) -> Path:
    for n in names:
        _skill(folder, n)
    (folder / ".claude" / "skills" / names[0] / "notes.txt").write_text("an extra file beside the skill\n")
    return folder


def _snapshot(folder: Path) -> dict[str, tuple[str, str]]:
    """Every file, folder and link under `folder`: its kind and its bytes' digest, or what a link points at."""
    out: dict[str, tuple[str, str]] = {}
    for here, dirs, files in os.walk(folder):
        for name in dirs + files:
            p = Path(here) / name
            rel = p.relative_to(folder).as_posix()
            if p.is_symlink():
                out[rel] = ("link", os.readlink(p))
            elif p.is_dir():
                out[rel] = ("dir", "")
            else:
                out[rel] = ("file", hashlib.md5(p.read_bytes()).hexdigest())
    return out


def _tree_files(root: Path) -> list[Path]:
    return sorted(root.rglob(TREE_FILE))


# ── the mask on disk: one file, and nothing else written ────────────────────
def test_mask_writes_one_file_and_leaves_every_skill_where_it_is(tmp_path):
    proj = _flat(tmp_path / "proj")
    before = _snapshot(proj)
    rep = mask(proj, name="proj")
    assert rep["ok"] and rep["skills"] == 3 and rep["root"] == "0-proj"
    after = _snapshot(proj)
    assert set(after) - set(before) == {MASK_FILE}
    assert {k: v for k, v in after.items() if k != MASK_FILE} == before
    data = json.loads((proj / MASK_FILE).read_text())
    assert data["form"] == "mask" and "skilltree" in data
    # every path the mask holds is relative to it, so the mask names no machine
    srcs = [c["skill_src"] for c in data["skilltree"]["children"]]
    assert srcs == [".claude/skills/alpha", ".claude/skills/beta", ".claude/skills/gamma"]
    assert _tree_files(tmp_path) == [] and is_masked(proj)


def test_a_mask_reads_back_absolute_with_its_coordinates(tmp_path):
    proj = _flat(tmp_path / "proj")
    mask(proj, name="proj")
    tree = load_mask(proj)
    assert tree.is_mask and tree.root.skill_src is None and tree.root.description is None
    assert [(c.coord, c.name) for c in tree.root.children] == [("0.1", "alpha"), ("0.2", "beta"), ("0.3", "gamma")]
    assert all(Path(c.skill_src).is_absolute() and (Path(c.skill_src) / "SKILL.md").is_file()
               for c in tree.root.children)


def test_a_mask_keeps_the_folders_nesting_and_points_at_every_skill(tmp_path):
    proj = tmp_path / "proj"
    for where, n in [(proj, "a"), (proj, "b"), (proj / "kitchen", "cook")]:
        _skill(where, n)
    mask(proj)
    tree = load_mask(proj)
    # the folder's own skills beside a folder of skills: one root made over all of them, named by the folder
    assert [(n.coord, n.name) for n in tree.root.walk()] == [("0", "proj"), ("0.1", "a"), ("0.2", "b"),
                                                              ("0.3", "cook")]
    assert tree.root.kind == "sc" and tree.root.skill_src is None
    assert cohere(proj) == [] and validate(proj) == []


def test_name_names_the_root_made_over_own_skills_beside_folders_of_skills(tmp_path):
    proj = tmp_path / "proj"
    for where, n in [(proj, "a"), (proj / "kitchen", "cook")]:
        _skill(where, n)
    rep = mask(proj, name="house")
    tree = load_mask(proj)
    assert rep["root"] == "0-house" and tree.root.name == "house" and tree.root.kind == "sc"
    assert [(n.coord, n.name) for n in tree.root.walk()] == [("0", "house"), ("0.1", "a"), ("0.2", "cook")]


def test_a_folder_named_from_the_working_folder_is_masked_relative_to_the_mask(tmp_path, monkeypatch):
    proj = _flat(tmp_path / "proj")
    monkeypatch.chdir(tmp_path)
    assert _run("mask", "proj", "--name", "proj").exit_code == 0
    srcs = [c["skill_src"] for c in json.loads((proj / MASK_FILE).read_text())["skilltree"]["children"]]
    assert srcs == [".claude/skills/alpha", ".claude/skills/beta", ".claude/skills/gamma"]
    tree = SkillTree.load("proj/" + MASK_FILE)          # read, arranged and saved by a path from the working folder
    beta = tree.root.children.pop(1)
    tree.root.children[0].children.append(beta)
    tree.save("proj/" + MASK_FILE)
    assert cohere(proj) == [] and validate(proj) == []
    assert [(n.coord, n.name) for n in load_mask(proj).root.walk()] == [
        ("0", "proj"), ("0.1", "alpha"), ("0.1.1", "beta"), ("0.2", "gamma")]


def test_a_folder_of_one_skill_is_a_mask_of_one_node(tmp_path):
    proj = tmp_path / "one"
    _skill(proj, "solo")
    mask(proj)
    tree = load_mask(proj)
    assert tree.root.name == "solo" and tree.root.skill_src and tree.root.children == []


def test_mask_refuses_a_masked_folder_and_a_folder_of_no_skill(tmp_path):
    proj = _flat(tmp_path / "proj")
    assert mask(proj)["ok"]
    again = mask(proj)
    assert not again["ok"] and f"skilltree view {proj}" in again["error"]
    empty = tmp_path / "empty"
    empty.mkdir()
    assert not mask(empty)["ok"] and not (empty / MASK_FILE).exists()


def test_mask_refuses_a_folder_a_tree_in_folders_covers(tmp_path):
    proj = _flat(tmp_path / "proj", names=("alpha", "beta"))
    emit(proj, root_forest=True, forest_name="proj")      # a tree in folders: its `skilltree.json` is what is read
    before = _snapshot(proj)
    rep = mask(proj)
    assert not rep["ok"] and TREE_FILE in rep["error"] and f"skilltree tree {proj}" in rep["error"]
    below = next(p for p in proj.iterdir() if p.is_dir() and p.name != ".claude")
    assert not mask(below)["ok"]                           # a folder under that tree too
    assert _snapshot(proj) == before and not list(tmp_path.rglob(MASK_FILE))


def test_unmask_leaves_the_folder_as_it_was_before_the_mask(tmp_path):
    proj = _flat(tmp_path / "proj")
    before = _snapshot(proj)
    mask(proj)
    assert unmask(proj)["ok"]
    assert _snapshot(proj) == before
    assert not unmask(proj)["ok"]


def test_a_file_that_is_no_mask_is_refused_in_words(tmp_path):
    proj = _flat(tmp_path / "proj")
    tree = SkillTree(TreeNode("proj", "sc"))
    tree.save(proj / MASK_FILE)                         # a manifest, but not in the mask form
    with pytest.raises(ManifestError, match="not a mask"):
        load_mask(proj)
    assert [f.kind for f in cohere(proj)] == ["not_a_mask"]


# ── what the mod shows: the list, and a node entered ────────────────────────
def test_view_shows_the_top_layer_and_names_every_covered_skill(tmp_path):
    proj = _flat(tmp_path / "proj")
    mask(proj, name="proj")
    v = view(proj)
    lines = v["text"].splitlines()
    assert lines[0].startswith("- 0-proj: (sc) ")            # a grouping root, shown from what it opens to
    assert lines[1:] == ["- 0.1-alpha: (skill) the alpha skill",
                         "- 0.2-beta: (skill) the beta skill",
                         "- 0.3-gamma: (skill) the gamma skill"]
    assert v["covered"] == ["alpha", "beta", "gamma"]
    assert v["masks"] == [str(proj / MASK_FILE)] and v["unmasked"] == []


def test_view_names_a_skill_of_a_folder_below_the_session_with_its_folder_prefix(tmp_path):
    work = tmp_path / "work"
    sub = work / "lib"
    _skill(sub, "helper")
    mask(sub)
    v = view(work, also=[sub])
    assert {"helper", "lib:helper"} <= set(v["covered"])


def test_view_announces_a_folder_no_tree_covers_with_the_remedy_line(tmp_path, home):
    proj = _flat(tmp_path / "proj")
    v = view(proj)
    assert v["text"] == "" and v["covered"] == []
    [line] = v["unmasked"]
    assert line["folder"] == str(proj.resolve()) and line["skills"] == ["alpha", "beta", "gamma"]
    assert "not under a tree" in line["line"] and f"skilltree mask {proj.resolve()}" in line["line"]
    own = view(proj, remedy="Cut a release that masks {folder}.")["unmasked"][0]["line"]
    assert f"Cut a release that masks {proj.resolve()}." in own
    # the user's own skills are announced as the user's `.claude` folder, never as the home folder
    _skill(home, "mine")
    names = [u["folder"] for u in view(proj)["unmasked"]]
    assert str((home / ".claude").resolve()) in names and str(home.resolve()) not in names


def test_a_folder_the_masks_cover_is_not_announced(tmp_path):
    proj = _flat(tmp_path / "proj")
    mask(proj)
    assert view(proj)["unmasked"] == []
    tree_proj = _flat(tmp_path / "tree_proj")
    emit(tree_proj, root_forest=True, forest_name="tp")     # a tree in folders covers it too
    assert view(tree_proj)["unmasked"] == []


def test_masks_over_finds_a_mask_above_the_session_and_one_the_settings_name(tmp_path):
    proj = _flat(tmp_path / "proj")
    mask(proj)
    deep = proj / "src" / "pkg"
    deep.mkdir(parents=True)
    assert masks_over(deep) == [proj / MASK_FILE]
    other = _flat(tmp_path / "elsewhere")
    mask(other)
    assert masks_over(deep, extra=[str(other)]) == [proj / MASK_FILE, other / MASK_FILE]
    assert masks_over(deep, extra=[str(other / MASK_FILE), ""]) == [proj / MASK_FILE, other / MASK_FILE]


def test_a_mask_inside_a_projects_claude_is_found_with_no_setting_naming_it(tmp_path):
    proj = _flat(tmp_path / "proj")
    assert mask(proj / ".claude", name="proj")["ok"]
    inside = proj / ".claude" / MASK_FILE
    deep = proj / "src"
    deep.mkdir()
    assert masks_over(proj) == [inside] and masks_over(deep) == [inside]
    v = view(proj)
    assert v["text"].splitlines()[0].startswith("- 0-proj: (sc) ") and v["unmasked"] == []
    assert "BODY-BETA" in enter("0.2-beta", tree=proj)
    # one mask over one set of skills: the project and its `.claude` are masked once between them
    again = mask(proj)
    assert not again["ok"] and "already masked" in again["error"] and not (proj / MASK_FILE).exists()
    other = _flat(tmp_path / "other")
    mask(other)
    assert not mask(other / ".claude")["ok"] and not (other / ".claude" / MASK_FILE).exists()


def test_enter_answers_a_node_with_its_skill_its_children_and_its_map(tmp_path):
    proj = _flat(tmp_path / "proj")
    mask(proj, name="proj")
    root_page = enter("0-proj", tree=proj)
    assert root_page.startswith("# 0-proj (sc)")
    assert "## Its children (3) — enter one by calling the Skill tool with its identity" in root_page
    assert "- 0.2-beta (skill): the beta skill" in root_page
    page = enter("0.2-beta", tree=proj)
    assert page.startswith("# 0.2-beta (skill)") and "BODY-BETA" in page
    beside = (proj / ".claude" / "skills" / "beta").resolve()
    assert f"`{beside}`" in page and "SKILL.md" not in page          # where its files lie, and no second way in
    assert "## Where you are in the tree" in page and "0-proj" in page
    assert enter("0.9-nothing", tree=proj) is None
    # a session's folder finds its mask by walking up
    assert enter("0.1-alpha", tree=proj / ".claude") is not None


def test_entering_and_viewing_write_nothing(tmp_path):
    proj = _flat(tmp_path / "proj")
    mask(proj, name="proj")
    before = _snapshot(proj)
    view(proj)
    for ident in ("0-proj", "0.1-alpha", "0.2-beta", "0.3-gamma"):
        enter(ident, tree=proj)
    assert _snapshot(proj) == before and _tree_files(tmp_path) == []


def test_the_position_hook_shows_a_masked_skills_map_and_writes_nothing(tmp_path):
    proj = _flat(tmp_path / "proj")
    mask(proj, name="proj")
    before = _snapshot(proj)
    md = proj / ".claude" / "skills" / "beta" / "SKILL.md"
    out = io.StringIO()
    assert hook(io.StringIO(json.dumps({"tool_name": "Read", "tool_input": {"file_path": str(md)},
                                        "cwd": str(proj)})), out) == 0
    ctx = json.loads(out.getvalue())["hookSpecificOutput"]["additionalContext"]
    assert "the mask at" in ctx and "0.2-beta" in ctx
    assert _snapshot(proj) == before


# ── what a layer built on SkillTree is handed for a mask ────────────────────
class Recipes(Detector):
    """A test kind: a folder holding `recipe.txt` is a recipe. Its check records what it was handed."""
    handed: list[tuple[dict, Path]] = []

    def __init__(self):
        super().__init__(kind="recipe", heading="Recipes", columns=("serves",), name="mask-recipes-test")

    def detect(self, folder: Path):
        f = folder / "recipe.txt"
        return {"name": folder.name, "what_for": f.read_text().strip(), "skill_path": "recipe.txt",
                "serves": "4"} if f.is_file() else None

    def check(self, row: dict, node_dir: Path):
        Recipes.handed.append((dict(row), Path(node_dir)))
        p = Path(row["skill_path"])                       # absolute, or relative to the folder it is handed
        if not (p if p.is_absolute() else Path(node_dir) / p).is_file():
            return [Problem(kind="no-recipe", detail=f"no file at {row['skill_path']}", level="error",
                            why="a row points at its file", fix="put the file back")]
        return []


@pytest.fixture
def recipes():
    d = Recipes()
    Recipes.handed = []
    register(d)
    yield d
    unregister(d)


def _kitchen(tmp_path: Path) -> Path:
    """A project with a skill of its own and a folder below it holding a skill and a recipe beside its `.claude`."""
    proj = tmp_path / "proj"
    _skill(proj, "home")
    kitchen = proj / "kitchen"
    _skill(kitchen, "cook")
    (kitchen / "pasta").mkdir()
    (kitchen / "pasta" / "recipe.txt").write_text("boil, then drain\n")
    return proj


def test_a_detectors_check_gets_the_rows_absolute_path_and_the_folder_its_node_stands_for(tmp_path, recipes):
    proj = _kitchen(tmp_path)
    before = _snapshot(proj)
    mask(proj)
    tree = load_mask(proj)
    cook = tree.root.children[0]
    assert cook.name == "cook" and [r["name"] for r in cook.rows["recipe"]] == ["pasta"]
    stored = json.loads((proj / MASK_FILE).read_text())["skilltree"]["children"][0]["rows"]["recipe"]["items"][0]
    assert stored["skill_path"] == "kitchen/pasta/recipe.txt"         # relative to the mask
    assert validate(proj) == []
    [(row, node_dir)] = Recipes.handed
    assert Path(row["skill_path"]) == (proj / "kitchen" / "pasta" / "recipe.txt").resolve()
    assert node_dir == (proj / "kitchen").resolve()                    # the folder holding cook's `.claude`
    assert stands_for(cook, proj) == (proj / "kitchen").resolve()
    assert stands_for(tree.root, proj) == proj.resolve()
    # the row is shown when the node is entered, rendered and never written into the skill
    page = enter("0.1-cook", tree=proj)
    assert "Recipes" in page and "pasta" in page
    assert {k: v for k, v in _snapshot(proj).items() if k != MASK_FILE} == before
    # the check finds a row whose file is gone
    (proj / "kitchen" / "pasta" / "recipe.txt").unlink()
    assert any("no file at" in v.message for v in validate(proj))


def test_a_map_section_gets_the_masks_folder_as_the_trees_root(tmp_path):
    proj = _flat(tmp_path / "proj")
    mask(proj, name="proj")
    seen: list[tuple[Path, str]] = []

    def zones(tree_root, node, path):
        seen.append((Path(tree_root), node.name))
        return ("Zones", f"- the zone that holds {node.name}")
    register_section(zones)
    try:
        page = enter("0.2-beta", tree=proj)
    finally:
        unregister_section(zones)
    assert "## Zones" in page and "- the zone that holds beta" in page
    assert seen and all(root.resolve() == proj.resolve() for root, _ in seen)


# ── a mask's drift ───────────────────────────────────────────────────────────
def test_a_skill_renamed_by_hand_is_reported_by_cohere_and_refused_by_validate(tmp_path):
    proj = _flat(tmp_path / "proj")
    mask(proj, name="proj")
    assert cohere(proj) == [] and validate(proj) == []
    sk = proj / ".claude" / "skills"
    (sk / "beta").rename(sk / "beta-renamed")
    kinds = {(f.kind, f.name) for f in cohere(proj)}
    assert ("missing_node", "beta") in kinds and ("unmasked_skill", "beta-renamed") in kinds
    errors = [v for v in validate(proj) if v.severity == "error"]
    assert errors and any("beta" in v.where or "beta" in v.message for v in errors)


def test_a_skill_added_beside_the_masked_ones_is_an_unmasked_skill(tmp_path):
    proj = _flat(tmp_path / "proj")
    mask(proj)
    _skill(proj, "delta")
    findings = cohere(proj)
    assert [(f.kind, f.name) for f in findings] == [("unmasked_skill", "delta")]
    assert f"skilltree place {proj / '.claude' / 'skills' / 'delta'} --into <node> --tree {proj}" in findings[0].detail


def test_notify_every_names_each_folder_no_tree_covers(tmp_path):
    work = tmp_path / "work"
    _flat(work / "one")
    _flat(work / "two", names=("x", "y"))
    _flat(work / "three", names=("z",))
    mask(work / "one")
    rules = tmp_path / "rules"
    rep = write_notifications(None, rules_dir=rules, every=work)
    body = (rules / NOTIFY_RULE).read_text()
    assert rep["errors"] == 2 and "bare_forest" in body
    assert str(work / "two") in body and str(work / "three") in body and str(work / "one") not in body
    assert "`skilltree mask <folder>`" in body                  # the remedy, for each folder named above it
    out = CliRunner().invoke(main, ["notify", "--every", str(work), "--rules-dir", str(rules),
                                    "--remedy", "Cut a release that masks each folder named above."])
    assert out.exit_code == 1
    assert "Cut a release that masks each folder named above." in (rules / NOTIFY_RULE).read_text()
    mask(work / "two")
    mask(work / "three")
    assert write_notifications(None, rules_dir=rules, every=work)["nominal"] is True


# ── every command on a mask ──────────────────────────────────────────────────
def _run(*args):
    return CliRunner().invoke(main, [str(a) for a in args])


def test_the_command_line_masks_views_enters_and_unmasks(tmp_path):
    proj = _flat(tmp_path / "proj")
    before = _snapshot(proj)
    out = _run("mask", proj, "--name", "proj")
    assert out.exit_code == 0 and "skilltree-mask.json" in out.output
    v = _run("view", proj, "--json")
    assert v.exit_code == 0 and json.loads(v.output)["covered"] == ["alpha", "beta", "gamma"]
    assert "- 0.1-alpha: (skill) the alpha skill" in _run("view", proj).output
    e = _run("enter", "0.1-alpha", "--tree", proj)
    assert e.exit_code == 0 and "BODY-ALPHA" in e.output
    assert _run("enter", "0.7-nope", "--tree", proj).exit_code == 1
    t = _run("tree", proj)
    assert t.exit_code == 0 and "0.3-gamma" in t.output
    assert _run("cohere", proj).exit_code == 0 and _run("validate", proj).exit_code == 0
    assert _run("unmask", proj).exit_code == 0 and _snapshot(proj) == before


@pytest.mark.parametrize("args", [
    ("emit", "{p}"), ("unemit", "{p}"), ("relink", "{p}"), ("project", "{p}", "{t}"),
    ("unproject", "{p}", "{t}"), ("build", "{p}/skilltree-mask.json", "{t}"),
])
def test_the_commands_that_write_folders_refuse_a_mask_in_one_line(tmp_path, args):
    proj = _flat(tmp_path / "proj")
    mask(proj)
    target = tmp_path / "target"
    target.mkdir()
    before = _snapshot(proj)
    out = _run(*[a.format(p=proj, t=target) for a in args])
    assert out.exit_code == 1, out.output
    assert "mask" in out.output and "export" in out.output and "Traceback" not in out.output
    assert _snapshot(proj) == before and _tree_files(tmp_path) == []
    assert list(target.iterdir()) == []


def test_place_records_a_pointer_and_its_next_version_and_copies_nothing(tmp_path):
    proj = _flat(tmp_path / "proj")
    mask(proj, name="proj")
    elsewhere = tmp_path / "lib"
    first = _skill(elsewhere, "deploy", "ship it")
    before = _snapshot(proj)
    out = _run("place", first, "--into", "0.1-alpha", "--tree", proj)
    assert out.exit_code == 0 and "recorded in the mask" in out.output
    tree = load_mask(proj)
    deploy = tree.root.children[0].children[0]
    assert deploy.coord == "0.1.1" and Path(deploy.skill_src) == first.resolve()
    second = _skill(tmp_path / "lib2", "deploy", "ship it, checked")
    rep = place_pointer(second, into="0.1-alpha", tree_root=proj)
    assert rep["ok"] and rep["version"] == 2
    deploy = load_mask(proj).root.children[0].children[0]
    assert deploy.versions == [1, 2] and Path(deploy.skill_src) == second.resolve()
    assert {v: Path(s) for v, s in deploy.version_srcs.items()} == {1: first.resolve(), 2: second.resolve()}
    assert "- 0.1.1-deploy-v2 (skill): ship it, checked" in enter("0.1-alpha", tree=proj)   # listed by its newest
    newest_page = enter("0.1.1-deploy-v2", tree=proj)
    assert newest_page.startswith("# 0.1.1-deploy-v2") and f"`{second.resolve()}`" in newest_page
    assert f"`{first.resolve()}`" in enter("0.1.1-deploy-v1", tree=proj)
    assert {k: v for k, v in _snapshot(proj).items() if k != MASK_FILE} == {
        k: v for k, v in before.items() if k != MASK_FILE}
    assert _tree_files(tmp_path) == []


def test_fold_keeps_the_row_in_the_mask_and_writes_no_skill(tmp_path):
    proj = _flat(tmp_path / "proj")
    mask(proj, name="proj")
    target = _skill(tmp_path / "lib", "helper", "a helper")
    before = _snapshot(proj)
    out = _run("fold", target, "--into", "0.2", "--tree", proj)
    assert out.exit_code == 0, out.output
    beta = load_mask(proj).root.children[1]
    [row] = beta.rows["plain"] if "plain" in beta.rows else next(iter(beta.rows.values()))
    assert row["name"] == "helper" and Path(row["skill_path"]).is_absolute()
    assert {k: v for k, v in _snapshot(proj).items() if k != MASK_FILE} == {
        k: v for k, v in before.items() if k != MASK_FILE}
    assert "helper" in enter("0.2-beta", tree=proj) and validate(proj) == []


def test_search_ranks_the_skills_a_mask_points_at_by_their_coordinates(tmp_path):
    proj = _flat(tmp_path / "proj")
    _skill(proj, "deploy", "ship the branch and roll it back on failure")
    mask(proj, name="proj")
    out = _run("search", proj, "roll back")
    assert out.exit_code == 0 and "0.3-deploy" in out.output          # numbered in name order: alpha beta deploy gamma
    scoped = _run("search", proj, "skill", "--scope", "0.2")
    assert scoped.exit_code == 0 and "0.2-beta" in scoped.output and "0.1-alpha" not in scoped.output


def test_adapt_writes_a_masked_nodes_layer_read_where_each_skill_lives(tmp_path):
    proj = _flat(tmp_path / "proj")
    mask(proj, name="proj")
    before = _snapshot(proj)
    target = tmp_path / "codex-here"
    target.mkdir()
    out = _run("adapt", "codex", proj, target)
    assert out.exit_code == 0, out.output
    written = target / ".agents" / "skills"
    assert (written / "0-proj" / "SKILL.md").is_file() and (written / "0.1-alpha" / "SKILL.md").is_file()
    assert "BODY-ALPHA" in (written / "0.1-alpha" / "SKILL.md").read_text()
    assert _snapshot(proj) == before


# ── the folder form, written from a mask ────────────────────────────────────
def test_export_writes_the_folder_form_and_it_passes_validate(tmp_path, recipes):
    proj = _kitchen(tmp_path)
    mask(proj)
    before = _snapshot(proj)
    target = tmp_path / "shipped"
    rep = export(proj, target)
    assert rep["ok"], rep["violations"]
    assert (target / TREE_FILE).is_file() and not (target / MASK_FILE).exists()
    assert validate(target) == [] and cohere(target) == []
    assert _snapshot(proj) == before                      # the masked folder untouched
    assert not export(proj, target)["ok"]                 # never into a folder that holds anything
    out = _run("export", proj, tmp_path / "again")
    assert out.exit_code == 0 and _run("validate", tmp_path / "again").exit_code == 0


def test_a_rows_target_travels_with_the_export_and_the_tree_works_moved_away(tmp_path, recipes):
    proj = _kitchen(tmp_path)
    mask(proj)
    target = tmp_path / "shipped"
    assert export(proj, target)["ok"]
    cook = next(d for d in target.iterdir() if d.name == "cook")
    copy_ = cook / "pasta" / "recipe.txt"                  # where its node stood: beside cook's `.claude`
    assert copy_.read_text() == "boil, then drain\n"
    row = json.loads((target / TREE_FILE).read_text())["skilltree"]["children"][0]["rows"]["recipe"]["items"][0]
    assert not os.path.isabs(row["skill_path"])
    assert ((cook / ".claude" / "skills" / "0.1-cook") / row["skill_path"]).resolve() == copy_.resolve()
    # made ready to ship by `relink` and moved away, the original folder gone, the tree still walks and every row still resolves
    from skilltree.cohere import relink
    assert relink(target)["ok"]
    moved = tmp_path / "far" / "shipped"
    moved.parent.mkdir()
    target.rename(moved)
    import shutil
    shutil.rmtree(proj)
    Recipes.handed = []
    assert validate(moved) == [] and cohere(moved) == []
    assert Recipes.handed and all(Path(r["skill_path"]).is_file() or (Path(d) / r["skill_path"]).is_file()
                                  for r, d in Recipes.handed)


def test_a_tree_of_1_2_0_is_read_emitted_and_unchanged(tmp_path):
    tree = SkillTree(TreeNode("root", "sc", children=[TreeNode("debug", "cor"), TreeNode("explain", "cor")]))
    out = tmp_path / "out"
    materialize(tree, out, coords=True)
    emit(out)
    before = _snapshot(out)
    loaded = SkillTree.load(out / TREE_FILE)
    assert not loaded.is_mask and loaded.form is None
    emit(out)
    assert _snapshot(out) == before and not (out / MASK_FILE).exists()
    assert "form" not in json.loads((out / TREE_FILE).read_text())
    assert validate(out) == [] and cohere(out) == []
    assert view(out)["unmasked"] == [] and enter("0.1-debug", tree=out) is None


def test_enter_on_a_version_names_that_version_as_where_you_are(tmp_path):
    proj = _flat(tmp_path / "proj")
    mask(proj, name="proj")
    place_pointer(_skill(tmp_path / "lib", "deploy", "ship it"), into="0.1-alpha", tree_root=proj)
    place_pointer(_skill(tmp_path / "lib2", "deploy", "ship it, checked"), into="0.1-alpha", tree_root=proj)
    v1, v2 = ((tmp_path / lib / ".claude" / "skills" / "deploy").resolve() for lib in ("lib", "lib2"))
    for want, other, md, desc in (("0.1.1-deploy-v1", "0.1.1-deploy-v2", v1, "ship it"),
                                  ("0.1.1-deploy-v2", "0.1.1-deploy-v1", v2, "ship it, checked")):
        page = enter(want, tree=proj)
        assert f"You are at **{want}** (skill), address `0.1.1`: {desc}\n" in page   # that version's own words
        [here] = [ln for ln in page.splitlines() if ln.endswith("← you are here")]    # the map's line for this node
        assert here == f"- {want} (skill): {desc} — Skill `{want}` ← you are here" and f"`{md}`" in page
        assert f"- under 0.1-alpha: {want}, beside it (none)" in page              # and its level's line
        assert other not in page.split("## Where you are in the tree")[1]          # the map never names the other


def test_fold_on_a_mask_selects_its_node_by_identity_as_place_does(tmp_path):
    from skilltree import fold
    proj = _flat(tmp_path / "proj")
    mask(proj, name="proj")
    fw = tmp_path / "fw"
    fw.mkdir()
    (fw / "SKILL.md").write_text("---\nname: fw\ndescription: a framework\n---\nbody\n")
    rep = fold(fw, into="0.1-alpha", tree_root=proj)
    assert rep["ok"] and rep["node"] == "alpha", rep
    assert [r["name"] for r in load_mask(proj).root.children[0].rows["frameworks"]] == ["fw"]


def test_masks_own_words_say_each_skill_below_is_a_branch_of_the_root():
    assert "nesting kept" not in mask.__doc__
    assert "each of their skills a branch of the root" in " ".join(mask.__doc__.split())


def test_mask_under_a_tree_in_folders_names_that_tree_and_the_command_that_shows_it(tmp_path):
    outer = tmp_path / "outer"
    materialize(SkillTree(TreeNode("outer", "sc")), outer, coords=True)
    inner = _flat(outer / "inner")
    rep = mask(inner)
    assert not rep["ok"] and str(outer / TREE_FILE) in rep["error"] and f"skilltree tree {outer}" in rep["error"]


def test_a_folder_whose_own_skills_are_links_is_rooted_over_all_its_skills(tmp_path):
    store = tmp_path / "store"                                     # the skills kept elsewhere, as releases
    proj = tmp_path / "proj"
    (proj / ".claude" / "skills").mkdir(parents=True)
    for n in ("alpha", "beta"):
        (proj / ".claude" / "skills" / n).symlink_to(_skill(store, n), target_is_directory=True)
    _skill(proj / "sub", "gamma")                                  # a folder of skills below
    rep = mask(proj, name="proj")
    root = load_mask(proj).root
    assert rep["ok"] and root.name == "proj" and root.kind == "sc" and root.skill_src is None
    assert sorted(c.name for c in root.children) == ["alpha", "beta", "gamma"]


def test_a_mask_holding_a_row_path_that_is_not_text_is_written_without_a_traceback(tmp_path):
    import json
    from click.testing import CliRunner
    from skilltree.cli import main
    proj = _flat(tmp_path / "proj")
    mask(proj, name="proj")
    mf = proj / "skilltree-mask.json"
    data = json.loads(mf.read_text())
    data["skilltree"]["frameworks"] = [{"name": "odd", "what_for": "", "skill_path": 5}]
    mf.write_text(json.dumps(data))
    runner = CliRunner()
    r = runner.invoke(main, ["place", str(_skill(tmp_path / "lib", "extra")), "--into", "0", "--tree", str(proj)])
    assert r.exit_code == 0 and r.exception is None, r.output                  # the mask written, no TypeError
    r = runner.invoke(main, ["validate", str(proj)])
    assert r.exit_code == 1 and "'odd'" in r.output and "holds no `skill_path`" in r.output, r.output


def test_cohere_mask_and_emit_on_a_skills_folder_name_the_folder_it_belongs_to(tmp_path: Path, monkeypatch):
    from skilltree.cohere import cohere
    home, proj = tmp_path / "home", tmp_path / "proj"
    monkeypatch.setattr(Path, "home", lambda: home)
    for base in (home, proj):
        for n in ("alpha", "beta"):
            d = base / ".claude" / "skills" / n
            d.mkdir(parents=True)
            (d / "SKILL.md").write_text(f"---\nname: {n}\ndescription: {n}\n---\nbody\n")
    for skills, holder in ((proj / ".claude" / "skills", proj), (home / ".claude" / "skills", home / ".claude")):
        line = f"`skilltree mask {holder}`"
        bare = [f for f in cohere(skills) if f.kind == "bare_forest"]
        assert len(bare) == 1 and line in str(bare[0]), bare
        refused = mask(skills)
        assert not refused["ok"] and line in refused["error"], refused
        before = sorted(p.name for p in skills.iterdir())
        refused = emit(skills, root_forest=True)       # rooted here, it would be a tree of no skill
        assert not refused["ok"] and f"`skilltree emit {holder} --root-forest`" in refused["error"], refused
        assert sorted(p.name for p in skills.iterdir()) == before
        assert mask(holder)["ok"]                      # the line given is one that works
    # a folder that finds no skill is refused whoever it belongs to: an empty one, and a skills folder reached through a link
    linked, none = tmp_path / "linked", tmp_path / "skills"
    linked.symlink_to(proj / ".claude" / "skills")
    none.mkdir()
    for folder in (linked, none):
        refused = emit(folder, root_forest=True)
        assert not refused["ok"] and f"no skill is found in {folder}" in refused["error"], refused
        assert not (folder / "skilltree.json").exists() and not (folder / ".claude").exists()
    monkeypatch.chdir(proj)
    assert "`skilltree mask " in str(cohere(".claude/skills")[0]) and str(proj) in str(cohere(".claude/skills")[0])
    empty = tmp_path / "plain"
    empty.mkdir()
    assert "skilltree mask" not in str(cohere(empty)[0]) and ".claude/skills" in str(cohere(empty)[0])
