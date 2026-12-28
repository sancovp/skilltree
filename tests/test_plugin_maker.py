"""The base plugin maker (`DESIGN.md` §4, `design/surfacing-and-rows.md`): skills, or a tree of them, packed into a folder
Claude Code installs, read there before it is given out.

A stand-in `claude` on the PATH answers as `claude plugin validate --json` does: it lists each folder of `skills/` that
holds a `SKILL.md` as `<plugin>:<folder>`, and refuses a manifest whose `version` is `bad`.
"""
from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

import pytest
from click.testing import CliRunner

from skilltree import SkillTree, TreeNode, cohere, fold, make_plugin, mask, materialize, read_plugin, validate
from skilltree.cli import main
from skilltree.skill import Skill

SAID = {"name": "kit", "version": "1.0.0", "description": "the kit", "author": "someone"}
ANSWERS = '''#!{python}
import json, pathlib, sys
root = pathlib.Path(sys.argv[3])
data = json.loads((root / ".claude-plugin" / "plugin.json").read_text())
bad = data["version"] == "bad"
report = {{"manifest": {{"file": str(root / ".claude-plugin" / "plugin.json"), "warnings": [],
                       "errors": [{{"path": "version", "message": "no version", "code": None}}] if bad else []}}, "contents": []}}
if not bad:
    hide = (root / "HIDE").exists()
    report["provides"] = {{"skills": [] if hide else sorted(f"{{data['name']}}:{{p.parent.name}}" for p in root.glob("skills/*/SKILL.md"))}}
print(json.dumps(report))
'''


def _skill(folder: Path, body: str = "", front: str = "") -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "SKILL.md").write_text(f"---\nname: {folder.name}\ndescription: the {folder.name}\n{front}---\n\nBODY-{folder.name}{body}\n")
    return folder


@pytest.fixture(autouse=True)
def claude(tmp_path_factory, monkeypatch):
    at = tmp_path_factory.mktemp("bin") / "claude"
    at.write_text(ANSWERS.format(python=sys.executable))
    at.chmod(0o755)
    monkeypatch.setenv("PATH", f"{at.parent}{os.pathsep}{os.environ['PATH']}")
    return at


@pytest.fixture
def proj(tmp_path) -> Path:
    """A project of three skills, one with a script beside its page."""
    p = tmp_path.resolve() / "proj"
    for n in ("build", "deploy", "rollback"):
        _skill(p / ".claude" / "skills" / n)
    (p / ".claude" / "skills" / "deploy" / "ship.sh").write_text("echo ship\n")
    (p / ".claude" / "skills" / "deploy" / "ship.sh").chmod(0o755)
    (p / ".env").write_text("not a skill's\n")
    return p


def _shot(root: Path) -> dict[str, bytes | None]:
    return {str(p.relative_to(root)): p.read_bytes() if p.is_file() else None for p in sorted(root.rglob("*"))}


def _descend(page: Path) -> dict[str, Path]:
    """Where the breadcrumbs of a page lead, as an agent resolves them: from the skill's own folder where Claude Code fills
    it in, else from the folder that holds the page's `.claude`."""
    text = page.read_text().replace("${CLAUDE_SKILL_DIR}", str(page.parent))
    return {m.group(1): Path(os.path.normpath(page.parents[3] / m.group(2)))
            for m in re.finditer(r"^- (\S+) \([^)]*\): Read `([^`]+)`", text, re.M)}


# ── plain skills ──────────────────────────────────────────────────────────────
def test_a_folder_of_skills_is_packed_whole_and_read_before_it_is_given(proj, tmp_path):
    before = _shot(proj)
    out = tmp_path / "out"
    rep = make_plugin(proj, out, **SAID, fields={"license": "MIT"})
    assert rep["ok"] and rep["checked"] and rep["skills"] == ["build", "deploy", "rollback"] and rep["findings"] == []
    assert json.loads((out / ".claude-plugin" / "plugin.json").read_text()) == {
        "name": "kit", "version": "1.0.0", "description": "the kit", "author": {"name": "someone"}, "license": "MIT"}
    for n in rep["skills"]:
        assert _shot(out / "skills" / n) == _shot(proj / ".claude" / "skills" / n)
    assert os.access(out / "skills" / "deploy" / "ship.sh", os.X_OK) and not list(out.rglob(".env"))
    assert _shot(proj) == before and read_plugin(out)["row"]["holds"] == "3 skills"
    assert sorted(p.name for p in tmp_path.iterdir()) == ["out", "proj"]            # nothing left of the making


def test_one_skill_a_folder_holding_skills_and_a_list_are_packed(proj, tmp_path):
    skills = proj / ".claude" / "skills"
    assert make_plugin(skills / "build", tmp_path / "a", **SAID)["skills"] == ["build"]
    assert make_plugin(skills, tmp_path / "b", **SAID)["skills"] == ["build", "deploy", "rollback"]
    assert make_plugin([skills / "deploy", _skill(tmp_path / "x")], tmp_path / "c", **SAID)["skills"] == ["deploy", "x"]


# ── a tree ────────────────────────────────────────────────────────────────────
def _arranged(proj: Path) -> Path:
    mask(proj)
    tree = SkillTree.load(proj / "skilltree-mask.json")
    kids = {c.name: c for c in tree.root.children}
    tree.root.children.remove(kids["rollback"])
    kids["deploy"].children.append(kids["rollback"])
    tree.save(proj / "skilltree-mask.json")
    return proj


@pytest.mark.parametrize("form", ["mask", "folders"])
def test_a_tree_is_listed_as_its_root_and_walked_down_from_it_wherever_it_is_moved(proj, tmp_path, form):
    source = _arranged(proj)
    if form == "folders":
        from skilltree import export
        assert export(proj, tmp_path / "folders")["ok"]
        source = tmp_path / "folders"
        (source / "notes.txt").write_text("beside the tree, no node's\n")
    rep = make_plugin(source, tmp_path / "out", **SAID)
    assert rep["ok"] and rep["skills"] == ["0-proj"] and read_plugin(tmp_path / "out")["row"]["holds"] == "1 skill"
    moved = tmp_path / "elsewhere" / "kit"
    moved.parent.mkdir()
    (tmp_path / "out").rename(moved)
    proj.rename(tmp_path / "gone")
    entry = moved / "skills" / "0-proj" / "SKILL.md"
    first = _descend(entry)
    assert sorted(first) == ["0.1-build", "0.2-deploy"] and all(p.is_file() for p in first.values())
    second = _descend(first["0.2-deploy"])
    assert "BODY-rollback" in second["0.2.1-rollback"].read_text()
    assert (first["0.2-deploy"].parent / "ship.sh").read_text() == "echo ship\n"
    tree = entry.parent / "tree"
    assert validate(tree) == [] and cohere(tree) == []
    assert Skill.read(entry.parent).problems() == [] and entry.read_text().count("## Index summary") == 1
    for p in moved.rglob("*"):                             # no file names the machine it was made on, none was swept in
        assert p.is_dir() or str(tmp_path).encode() not in p.read_bytes(), p
    assert not list(moved.rglob("notes.txt")) and '"skill_src": null' in (tree / "skilltree.json").read_text()


RULE = "Read(/${CLAUDE_SKILL_DIR}/tree/**)"


@pytest.mark.parametrize("front, gives", [
    ("", RULE), ("allowed-tools:\n", RULE), ("allowed-tools: Bash, Grep\n", f"Bash, Grep, {RULE}"), ("allowed-tools: Bash # why\n", f"Bash, {RULE}"),
    ("allowed-tools: Bash(git add:*) Grep\n", f"Bash(git add:*) Grep, {RULE}"), ('allowed-tools: "Bash, Grep" # why\n', f"Bash, Grep, {RULE}"),
    ("allowed-tools: >\n  Bash,\n  Grep\n", f"Bash, Grep, {RULE}"), ("allowed-tools: []\n", [RULE]), ("allowed-tools: [ ] # none\n", [RULE]),
    ("allowed-tools: [Bash, 'Grep', \"Read(a, b)\", Bash(x, y)] # see [this]\n", ["Bash", "Grep", "Read(a, b)", "Bash(x, y)", RULE]),
    ("allowed-tools: [\"x(\", Read, 'it''s )', \"a\\\\\", \"b\\\"],\", Grep]\n", ["x(", "Read", "it's )", "a\\", 'b"],', "Grep", RULE]),
    ("allowed-tools:\n  - \"x(\"\n  - 'a''b'\n  - Read\n", ["x(", "a'b", "Read", RULE]),
    ("allowed-tools: [Bash, # one\n  Grep]\n", ["Bash", "Grep", RULE]), ("allowed-tools:\n- Bash\n", ["Bash", RULE]),
    ("allowed-tools:\n  # the two\n  - Bash # why\n  - \"Bash(git log:*)\"\n", ["Bash", "Bash(git log:*)", RULE])])
def test_the_packed_root_lets_its_reader_read_the_tree_and_what_its_author_allowed_stays(tmp_path, front, gives):
    tree = SkillTree(TreeNode("root", "sc", skill_src=str(_skill(tmp_path / "root", front=front)), children=[TreeNode("a")]))
    assert make_plugin(materialize(tree, tmp_path / "t", coords=True), tmp_path / "out", **SAID)["ok"]
    page = (tmp_path / "out" / "skills" / "0-root" / "SKILL.md").read_text()
    head = page.split("---")[1]
    want = "allowed-tools:\n" + "".join(f"  - {json.dumps(g)}\n" for g in gives) if isinstance(gives, list) else f"allowed-tools: {gives}\n"
    if isinstance(gives, str) and ":*)" in gives:        # what a YAML reader takes from it is asked below, where one is
        want = "allowed-tools: "
    assert want in head
    try:
        import yaml
    except ImportError:
        yaml = None
    assert yaml is None or yaml.safe_load(head)["allowed-tools"] == gives
    assert "allowed-tools" not in (tmp_path / "out" / "skills" / "0-root" / "tree" / "a" / ".claude" / "skills" / "0.1-a" / "SKILL.md").read_text()


def test_a_trees_versions_and_what_its_rows_point_at_go_with_it(tmp_path):
    from skilltree import place
    root = materialize(SkillTree(TreeNode("root", "sc", children=[TreeNode("a")])), tmp_path / "t", coords=True)
    _skill(root / "kit")
    outside = _skill(tmp_path / "far")
    (outside / "tool.py").write_text("beside its page\n")
    fold(root / "kit", into="root", tree_root=root, what_for="w", name="kit")
    fold(outside, into="a", tree_root=root)
    place(_skill(tmp_path / "again" / "a"), into="root", tree_root=root)
    before = _shot(root)
    rep = make_plugin(root, tmp_path / "out", **SAID)
    assert rep["ok"], rep
    assert _shot(root) == before
    skill = tmp_path / "out" / "skills" / "0-root"
    assert validate(skill / "tree") == []
    assert (skill / "tree" / "a" / ".claude" / "skills" / "0.1-a-v1" / "SKILL.md").is_file()
    assert (skill / "tree" / "a" / "far" / "tool.py").is_file()
    row = re.search(r"kit \(([^)]+)\) \|", (skill / "SKILL.md").read_text()).group(1)
    assert row.startswith("${CLAUDE_SKILL_DIR}/tree/") and Path(row.replace("${CLAUDE_SKILL_DIR}", str(skill))).exists()


def test_a_tree_with_a_placement_and_absolute_paths_is_packed_portable(tmp_path):
    from skilltree import project
    root = materialize(SkillTree(TreeNode("root", "sc", children=[TreeNode("a", children=[TreeNode("b")])])), tmp_path / "t", coords=True)
    project(root, tmp_path / "installed")
    assert make_plugin(root, tmp_path / "out", **SAID)["ok"]
    assert not [p for p in (tmp_path / "out").rglob("*") if p.is_file() and str(tmp_path) in p.read_text()]


def test_a_tree_written_with_no_addresses_is_packed_with_them(tmp_path):
    root = materialize(SkillTree(TreeNode("root", "sc", children=[TreeNode("a", children=[TreeNode("b")])])), tmp_path / "t")
    assert make_plugin(root, tmp_path / "out", **SAID)["skills"] == ["0-root"]
    tree = tmp_path / "out" / "skills" / "0-root" / "tree"
    assert validate(tree) == [] and cohere(tree) == [] and list(_descend(tree.parent / "SKILL.md")) == ["0.1-a"]


def test_a_tree_of_one_skill_is_packed_as_that_skill(tmp_path):
    p = tmp_path / "p"
    _skill(p / ".claude" / "skills" / "only")
    mask(p)
    rep = make_plugin(p, tmp_path / "out", **SAID)
    assert rep["skills"] == ["0-only"] and not (tmp_path / "out" / "skills" / "0-only" / "tree").exists()
    assert "BODY-only" in (tmp_path / "out" / "skills" / "0-only" / "SKILL.md").read_text()


def test_a_tree_that_cannot_be_walked_is_refused(proj, tmp_path):
    _arranged(proj)
    (proj / ".claude" / "skills" / "rollback").rename(proj / "moved")
    rep = make_plugin(proj, tmp_path / "out", **SAID)
    assert not rep["ok"] and not (tmp_path / "out").exists()
    (tmp_path / "bare").mkdir()
    (tmp_path / "bare" / "skilltree-mask.json").write_text('{"skilltree": {"name": "x", "kind": "sc"}, "form": "mask"}')
    assert "holds no SKILL.md" in make_plugin(tmp_path / "bare", tmp_path / "out", **SAID)["error"]
    root = materialize(SkillTree(TreeNode("root", "sc", children=[TreeNode("a")])), tmp_path / "t", coords=True)
    (root / "a" / ".claude" / "skills" / "0.1-a" / "SKILL.md").unlink()
    rep = make_plugin(root, tmp_path / "out", **SAID)
    assert not rep["ok"] and "0.1-a" in rep["error"] and not (tmp_path / "out").exists()


# ── a layer's own parts ───────────────────────────────────────────────────────
def test_a_layer_wraps_the_maker_and_its_parts_are_read_with_the_rest(proj, tmp_path):
    agents = tmp_path / "agents"
    (agents / "__pycache__").mkdir(parents=True)
    (agents / "__pycache__" / "x.pyc").write_bytes(b"x")
    (agents / "one.md").write_text("an agent\n")
    rep = make_plugin(proj, tmp_path / "out", **SAID, parts={
        "README.md": "# kit\n", "assets/icon.png": b"\x89PNG", "agents": agents, "run.sh": proj / ".claude" / "skills" / "deploy" / "ship.sh"})
    out = tmp_path / "out"
    assert rep["ok"] and {"README.md", "assets/icon.png", "agents/one.md", "run.sh"} <= set(rep["files"])
    assert (out / "assets" / "icon.png").read_bytes() == b"\x89PNG" and os.access(out / "run.sh", os.X_OK)
    assert not (out / "agents" / "__pycache__").exists()


@pytest.mark.parametrize("path", ["../out-of-it", "/etc/x", ".", ".claude-plugin/plugin.json", "skills/build/SKILL.md",
                                  "skills/build/SKILL.md/x", "skills", ".skilltree-plugin.json"])
def test_a_part_outside_the_plugin_or_on_a_path_it_has_is_refused(proj, tmp_path, path):
    rep = make_plugin(proj, tmp_path / "out", **SAID, parts={path: "x"})
    assert not rep["ok"] and "the part" in rep["error"] and not (tmp_path / "out").exists()


# ── what is refused ───────────────────────────────────────────────────────────
def test_what_the_validator_refuses_is_never_given_out(proj, tmp_path):
    out = tmp_path / "out"
    rep = make_plugin(proj, out, **{**SAID, "version": "bad"})
    assert not rep["ok"] and "version: no version" in rep["error"] and not out.exists()
    assert rep["findings"][0].file == str(out / ".claude-plugin" / "plugin.json")       # named where it would have stood
    assert make_plugin(proj, out, **SAID)["ok"]
    before = _shot(out)
    assert not make_plugin(proj, out, **{**SAID, "version": "bad"})["ok"] and _shot(out) == before
    assert "does not list build" in make_plugin(proj, tmp_path / "hid", **SAID, parts={"HIDE": ""})["error"]


def test_with_no_claude_the_plugin_is_made_and_said_to_be_unread(proj, tmp_path, monkeypatch):
    monkeypatch.setenv("PATH", str(tmp_path))
    rep = make_plugin(proj, tmp_path / "out", **SAID)
    assert rep["ok"] and not rep["checked"] and [p.kind for p in rep["findings"]] == ["plugin-not-read"]


def test_a_source_that_gives_no_plugin_is_refused_in_words(proj, tmp_path):
    out, skills = tmp_path / "out", proj / ".claude" / "skills"
    (tmp_path / "empty").mkdir()
    broken = tmp_path / "broken"
    broken.mkdir()
    (broken / "SKILL.md").write_text("no header\n")
    for source, said in ((tmp_path / "empty", "holds no skill to pack"), (tmp_path / "none", "is not a folder"), ([], "nothing to pack"),
                         (broken, "would not load"), ([skills / "build", _skill(tmp_path / "b" / "build")], "two skills are named 'build'")):
        rep = make_plugin(source, out, **SAID)
        assert not rep["ok"] and said in rep["error"] and not out.exists()
    for wrong in ({"name": "a kit"}, {"name": ""}, {"version": ""}, {"version": None}, {"description": " "}, {"author": 5}, {"fields": {"name": "x"}}):
        assert not make_plugin(proj, out, **{**SAID, **wrong})["ok"] and not out.exists()
    assert "inside" in make_plugin(skills / "build", skills / "build" / "out", **SAID)["error"]
    assert not (skills / "build" / "out").exists()


def test_what_a_link_leads_to_outside_the_skill_never_gets_into_a_plugin(proj, tmp_path):
    private, out = tmp_path / "private", tmp_path / "out"
    private.mkdir()
    (private / "diary.md").write_text("mine alone\n")
    build = proj / ".claude" / "skills" / "build"
    (tmp_path / "parts").mkdir()
    for at in (build / "all", build / "deep" / "one", tmp_path / "parts" / "all"):
        at.parent.mkdir(exist_ok=True)
        for to in (private, private / "diary.md", tmp_path / "nowhere", at.parent):
            at.symlink_to(to)
            for source, more in ((proj, {}), (build, {})) if at.is_relative_to(proj) else ((proj, {"parts": {"p": tmp_path / "parts"}}),):
                rep = make_plugin(source, out, **SAID, **more)
                assert not rep["ok"] and str(at) in rep["error"] and "is a link to" in rep["error"] and not out.exists()
            mask(proj)
            assert not make_plugin(proj, out, **SAID, **more)["ok"] and not out.exists()
            (proj / "skilltree-mask.json").unlink()
            at.unlink()
    (build / ".git").mkdir()
    (build / ".git" / "config").write_text("a key\n")
    (build / "conf").symlink_to(".git/config")             # inside, and into what no copy carries
    assert "conf is a link to .git/config" in make_plugin(proj, out, **SAID)["error"] and not out.exists()
    (build / "conf").unlink()
    (build / "real.md").write_text("inside\n")
    (build / "same.md").symlink_to("real.md")              # one that stays inside goes along as what it leads to
    assert make_plugin(proj, out, **SAID)["ok"]
    same = out / "skills" / "build" / "same.md"
    assert same.read_text() == "inside\n" and not same.is_symlink()


def test_a_skill_kept_elsewhere_and_linked_into_the_folder_is_packed(proj, tmp_path):
    far = _skill(tmp_path / "far" / "linked")
    (proj / ".claude" / "skills" / "linked").symlink_to(far)
    assert "linked" in make_plugin(proj, tmp_path / "out", **SAID)["skills"]


def test_what_a_row_points_at_is_held_to_the_same(tmp_path):
    root = materialize(SkillTree(TreeNode("root", "sc", children=[TreeNode("a")])), tmp_path / "t", coords=True)
    far = _skill(tmp_path / "far")
    fold(far, into="a", tree_root=root)
    assert "inside" in make_plugin(root, far / "out", **SAID)["error"] and not (far / "out").exists()
    (far / "home").symlink_to(tmp_path)
    assert "is a link to" in make_plugin(root, tmp_path / "out", **SAID)["error"] and not (tmp_path / "out").exists()


def test_files_whose_names_begin_with_a_dot_are_named(proj, tmp_path):
    (proj / ".claude" / "skills" / "build" / ".env").write_text("x\n")
    assert make_plugin(proj, tmp_path / "a", **SAID)["hidden"] == ["skills/build/.env"]
    mask(proj)
    assert make_plugin(proj, tmp_path / "b", **SAID)["hidden"] == ["skills/0-proj/tree/build/.claude/skills/0.1-build/.env"]
    got = CliRunner().invoke(main, ["pack", str(proj), str(tmp_path / "c"), "--version", "1", "--description", "d"])
    assert "begin with a dot" in got.output and "0.1-build/.env" in got.output


# ── making it again ───────────────────────────────────────────────────────────
def test_made_again_it_takes_away_only_what_it_wrote_and_keeps_the_rest(proj, tmp_path):
    out = tmp_path / "out"
    make_plugin(proj, out, **SAID)
    (out / "CHANGELOG.md").write_text("mine\n")
    (out / ".git").mkdir()
    (out / ".git" / "HEAD").write_text("ref\n")
    (proj / ".claude" / "skills" / "rollback").rename(tmp_path / "rollback")
    rep = make_plugin(proj, out, **{**SAID, "version": "1.1.0"})
    assert rep["ok"] and rep["kept"] == ["CHANGELOG.md"] and rep["skills"] == ["build", "deploy"]
    assert not (out / "skills" / "rollback").exists() and (out / "CHANGELOG.md").read_text() == "mine\n"
    assert (out / ".git" / "HEAD").read_text() == "ref\n" and json.loads((out / ".claude-plugin" / "plugin.json").read_text())["version"] == "1.1.0"
    before = _shot(out)
    assert make_plugin(proj, out, **{**SAID, "version": "1.1.0"})["ok"] and _shot(out) == before


def test_nothing_a_person_wrote_is_written_over(proj, tmp_path):
    out = tmp_path / "out"
    out.mkdir()
    (out / "a.txt").write_text("someone's\n")
    assert "did not make" in make_plugin(proj, out, **SAID)["error"] and _shot(out) == {"a.txt": b"someone's\n"}
    (out / "a.txt").unlink()
    make_plugin(proj, out, **SAID)
    page = out / "skills" / "build" / "SKILL.md"
    page.write_text(page.read_text() + "a word of mine\n")
    before = _shot(out)
    rep = make_plugin(proj, out, **SAID)
    assert not rep["ok"] and "skills/build/SKILL.md" in rep["error"] and _shot(out) == before
    page.unlink()                                          # deleted, as the refusal says to, and made again
    (out / "README.md").write_text("mine\n")
    assert "README.md" in make_plugin(proj, out, **SAID, parts={"README.md": "the maker's"})["error"]
    assert (out / "README.md").read_text() == "mine\n" and make_plugin(proj, out, **SAID)["ok"] and page.is_file()


def test_a_persons_file_whose_name_differs_in_capitals_alone_stands_in_the_way(proj, tmp_path):
    out = tmp_path / "out"
    make_plugin(proj, out, **SAID)
    (out / "Readme.md").write_text("mine\n")
    rep = make_plugin(proj, out, **SAID, parts={"README.md": "the maker's"})
    assert not rep["ok"] and "Readme.md" in rep["error"] and (out / "Readme.md").read_text() == "mine\n"


@pytest.mark.parametrize("stops", [1, 3, 5])
def test_a_run_stopped_half_way_is_made_again(proj, tmp_path, monkeypatch, stops):
    out = tmp_path / "out"
    make_plugin(proj, out, **SAID)
    (out / "mine.md").write_text("mine\n")
    real = os.replace

    def stop_after(n):
        left = [n]

        def move(a, b):
            if left[0] == 0:
                raise KeyboardInterrupt
            left[0] -= 1
            real(a, b)
        monkeypatch.setattr(os, "replace", move)
    for word in ("second", "third"):                       # stopped twice, each time on other text
        for n in ("build", "deploy"):
            _skill(proj / ".claude" / "skills" / n, word)
        stop_after(stops)
        with pytest.raises(KeyboardInterrupt):
            make_plugin(proj, out, **SAID)
        monkeypatch.setattr(os, "replace", real)
    rep = make_plugin(proj, out, **SAID)
    assert rep["ok"] and rep["kept"] == ["mine.md"], rep
    assert "third" in (out / "skills" / "deploy" / "SKILL.md").read_text() and "before" not in json.loads((out / ".skilltree-plugin.json").read_text())


def test_nothing_is_written_through_a_link(proj, tmp_path):
    out, far = tmp_path / "out", tmp_path / "far"
    make_plugin(proj, out, **SAID)
    (out / "skills").rename(far)
    (out / "skills").symlink_to(far)
    before = _shot(far)
    assert "skills" in make_plugin(proj, out, **{**SAID, "version": "2.0.0"})["error"] and _shot(far) == before


# ── the command ───────────────────────────────────────────────────────────────
def test_the_command_packs_and_says_what_claude_code_lists(proj, tmp_path):
    run, out = CliRunner(), tmp_path / "kit"
    got = run.invoke(main, ["pack", str(proj), str(out), "--version", "1.0.0", "--description", "d"])
    assert got.exit_code == 0 and "✓ packed kit 1.0.0" in got.output and "build, deploy, rollback" in got.output
    (tmp_path / "m.json").write_text(json.dumps({"name": "other", "version": "2.0.0", "description": "d", "license": "MIT"}))
    (tmp_path / "parts").mkdir()
    (tmp_path / "parts" / "README.md").write_text("# r\n")
    got = run.invoke(main, ["pack", str(proj), str(out), "--manifest", str(tmp_path / "m.json"), "--version", "3.0.0", "--parts", str(tmp_path / "parts")])
    said = json.loads((out / ".claude-plugin" / "plugin.json").read_text())
    assert got.exit_code == 0 and (said["name"], said["version"], said["license"]) == ("other", "3.0.0", "MIT") and (out / "README.md").is_file()
    assert run.invoke(main, ["pack", str(proj), str(tmp_path / "no")]).exit_code == 1 and not (tmp_path / "no").exists()
    for text in ("{", "[]"):
        (tmp_path / "m.json").write_text(text)
        got = run.invoke(main, ["pack", str(proj), str(tmp_path / "no"), "--manifest", str(tmp_path / "m.json")])
        assert got.exit_code == 1 and "not a JSON object" in got.output
