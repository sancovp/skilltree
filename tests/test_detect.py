"""Detectors: a package teaches SkillTree a kind beyond a skill, and SkillTree treats every kind the same way."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

from skilltree import (Detector, Problem, SkillTree, TreeNode, add_row, detectors, is_valid,
                       materialize, project, refresh_detectors, register, unregister, validate)
from skilltree import detect as detect_mod
from skilltree.cohere import discover, emit
from skilltree.materialize import node_skill_md


class Recipes(Detector):
    """A test kind: a folder holding `recipe.txt` is a recipe; a row must name who it serves."""
    def __init__(self):
        super().__init__(kind="recipe", heading="Recipes", columns=("serves",), name="recipes-test")

    def detect(self, folder: Path):
        f = folder / "recipe.txt"
        if f.is_file():
            return {"name": folder.name, "what_for": f.read_text().strip(), "skill_path": "recipe.txt",
                    "serves": "4"}
        return None

    def check(self, row: dict, node_dir: Path):
        if not row.get("serves"):
            return [Problem(kind="no-serves", detail="the row names no number served", level="error",
                            why="a recipe that feeds nobody is not checked against anything",
                            fix="add `serves` to the row")]
        return []


class StrictRecipes(Detector):
    """A second detector for the same kind: it adds a requirement and defines nothing."""
    def __init__(self):
        super().__init__(kind="recipe", name="strict-test")

    def check(self, row: dict, node_dir: Path):
        return [] if row.get("serves") == "4" else [Problem(
            kind="odd-serving", detail=f"serves {row.get('serves')!r}, not 4", level="warning",
            why="this kitchen plates for four", fix="set `serves` to 4")]


class Tools(Detector):
    def __init__(self):
        super().__init__(kind="tool", heading="Tools")

    def detect(self, folder: Path):
        return {"skill_path": "tool.sh"} if (folder / "tool.sh").is_file() else None


@pytest.fixture
def plugged():
    made = []

    def plug(d):
        register(d)
        made.append(d)
        return d
    yield plug
    for d in made:
        unregister(d)


def _tree(tmp_path: Path) -> Path:
    root = tmp_path / "tree"
    materialize(SkillTree(TreeNode("kitchen", "sc", description="the kitchen", children=[
        TreeNode("mains", "sc", description="main dishes")])), root)
    return root


def _recipe(at: Path, name: str, text: str = "a stew") -> Path:
    d = at / name
    d.mkdir(parents=True)
    (d / "recipe.txt").write_text(text + "\n")
    return d


def test_skilltree_ships_only_its_own_detector():
    assert [d.kind for d in detectors()] == ["claude-code-plugin"]                # the Claude Code plugin's


def test_a_registered_detector_finds_its_kind_and_its_rows_land_on_the_node(tmp_path: Path, plugged):
    plugged(Recipes())
    flat = tmp_path / "flat"
    for n in ("a", "b"):
        (flat / ".claude" / "skills" / n).mkdir(parents=True)
        (flat / ".claude" / "skills" / n / "SKILL.md").write_text(f"---\nname: {n}\ndescription: {n}\n---\n{n}\n")
    _recipe(flat, "stew")
    (flat / "notes").mkdir()                                     # a folder that holds no recipe
    live = discover(flat)
    assert [r["name"] for r in live.root.rows["recipe"]] == ["stew"]
    assert live.root.row_meta["recipe"] == {"heading": "Recipes", "columns": ["serves"]}

    assert emit(flat, root_forest=True)["ok"]
    saved = json.loads((flat / "skilltree.json").read_text())["skilltree"]
    row = saved["rows"]["recipe"]["items"][0]
    assert not Path(row["skill_path"]).is_absolute()             # stored relative to the node's skill folder
    body = node_skill_md(flat, "0-flat").read_text()
    assert "## Recipes" in body and "| Name | What it's for | serves | Path |" in body
    assert "| stew | a stew | 4 | stew (" in body
    assert is_valid(flat)
    emit(flat)                                                    # a re-cohere regenerates the table once
    assert node_skill_md(flat, "0-flat").read_text().count("## Recipes") == 1


def _plugged_package(tmp_path: Path, body: str | None = None) -> Path:
    """A package on disk registering one detector under the entry-point group, as an installed one would."""
    pkg = tmp_path / "site"
    (pkg / "plugged_kind").mkdir(parents=True)
    (pkg / "plugged_kind" / "__init__.py").write_text(body or (
        "from skilltree import Detector\n"
        "class Plugged(Detector):\n"
        "    def __init__(self):\n"
        "        super().__init__(kind='plugged', heading='Plugged')\n"))
    info = pkg / "plugged_kind-1.0.dist-info"
    info.mkdir()
    (info / "METADATA").write_text("Metadata-Version: 2.1\nName: plugged-kind\nVersion: 1.0\n")
    (info / "entry_points.txt").write_text("[skilltree.detectors]\nplugged = plugged_kind:Plugged\n")
    return pkg


def test_a_detector_installed_after_the_first_read_is_found_only_after_refresh(tmp_path: Path, monkeypatch):
    refresh_detectors()
    assert [d.kind for d in detectors()] == ["claude-code-plugin"]   # the read is held from here on
    monkeypatch.syspath_prepend(str(_plugged_package(tmp_path)))  # the package arrives while the program runs
    assert [d.kind for d in detectors()] == ["claude-code-plugin"]   # answered from what is held
    refresh_detectors()
    found = detectors()
    assert [d.kind for d in found] == ["claude-code-plugin", "plugged"] and found[1].heading == "Plugged"
    refresh_detectors()                                           # leave no held plug-in for the next test
    sys.modules.pop("plugged_kind", None)


def test_the_entry_points_are_read_once_across_many_folders_and_rows_and_again_after_refresh(
        tmp_path: Path, monkeypatch, plugged):
    reads: list[str] = []
    real = detect_mod.entry_points
    monkeypatch.setattr(detect_mod, "entry_points", lambda **kw: reads.append(kw.get("group")) or real(**kw))
    refresh_detectors()
    plugged(Recipes())
    flat = tmp_path / "flat"                                      # many folders for discover to ask about
    for n in range(12):
        (flat / ".claude" / "skills" / f"s{n}").mkdir(parents=True)
        (flat / ".claude" / "skills" / f"s{n}" / "SKILL.md").write_text(f"---\nname: s{n}\ndescription: s{n}\n---\n")
    for n in range(8):
        _recipe(flat, f"dish{n}")
    live = discover(flat)
    assert len(live.root.rows["recipe"]) == 8
    root = _tree(tmp_path)                                        # many rows for validate to check
    for n in range(8):
        add_row(_recipe(tmp_path / "pantry", f"r{n}") / "recipe.txt", into="mains", tree_root=root,
                kind="recipe", what_for="a stew", serves="4")
    assert is_valid(root)
    assert reads == ["skilltree.detectors"]                       # one read for all of it
    refresh_detectors()
    detectors()
    assert reads == ["skilltree.detectors", "skilltree.detectors"]


def test_load_errors_names_the_failures_of_the_held_read(tmp_path: Path, monkeypatch):
    monkeypatch.syspath_prepend(str(_plugged_package(tmp_path, body="raise RuntimeError('broken on import')\n")))
    refresh_detectors()
    assert [d.kind for d in detectors()] == ["claude-code-plugin"]   # a broken plug-in never stops the rest
    assert any("plugged" in e and "broken on import" in e for e in detect_mod.load_errors())
    assert detect_mod.load_errors() == detect_mod.load_errors()   # asking again reads nothing new
    refresh_detectors()
    assert not any("broken on import" in e for e in detect_mod.load_errors())
    sys.modules.pop("plugged_kind", None)
    monkeypatch.undo()
    refresh_detectors()


def test_a_row_added_by_hand_is_checked_by_its_detector(tmp_path: Path, plugged):
    plugged(Recipes())
    root = _tree(tmp_path)
    stew = _recipe(tmp_path, "stew")
    rep = add_row(stew / "recipe.txt", into="mains", tree_root=root, kind="recipe", what_for="a stew")
    assert rep["ok"] and rep["kind"] == "recipe"
    errs = [v for v in validate(root) if v.severity == "error"]
    assert len(errs) == 1 and "no-serves" in errs[0].message and "fix: add `serves`" in errs[0].message
    assert "[recipes-test]" in errs[0].message                    # the finding names the detector it came from
    add_row(stew / "recipe.txt", into="mains", tree_root=root, kind="recipe", what_for="a stew", serves="4")
    assert is_valid(root)
    links = project(root, tmp_path / "flat", policy="flat", node="mains")
    assert {p.name for p in links} == {"stew", "mains"}           # a row of any kind is linked flat
    assert (tmp_path / "flat" / "stew").resolve() == stew.resolve()


def test_two_detectors_of_one_kind_both_check_each_row(tmp_path: Path, plugged):
    plugged(Recipes()); plugged(StrictRecipes())
    root = _tree(tmp_path)
    add_row(_recipe(tmp_path, "stew") / "recipe.txt", into="mains", tree_root=root, kind="recipe", serves="6")
    found = validate(root)
    assert not [v for v in found if v.severity == "error"]         # the first detector is satisfied
    warns = [v.message for v in found if v.severity == "warning"]
    assert len(warns) == 1 and "odd-serving" in warns[0] and "[strict-test]" in warns[0]
    body = node_skill_md(root / "mains", "mains").read_text()
    assert body.count("## Recipes") == 1                           # one table: the first detector defines it


def test_two_kinds_on_one_tree_each_see_only_their_own(tmp_path: Path, plugged):
    plugged(Recipes()); plugged(Tools())
    flat = tmp_path / "flat"
    (flat / ".claude" / "skills" / "only").mkdir(parents=True)
    (flat / ".claude" / "skills" / "only" / "SKILL.md").write_text("---\nname: only\ndescription: only\n---\nx\n")
    _recipe(flat, "stew")
    (flat / "hammer").mkdir()
    (flat / "hammer" / "tool.sh").write_text("#!/bin/sh\n")
    node = discover(flat).root
    assert [r["name"] for r in node.rows["recipe"]] == ["stew"]
    assert [r["name"] for r in node.rows["tool"]] == ["hammer"]


def test_a_row_whose_detector_is_gone_is_kept_shown_and_reported_once(tmp_path: Path, plugged):
    d = Recipes()
    register(d)
    root = _tree(tmp_path)
    for n in ("stew", "soup"):
        add_row(_recipe(tmp_path, n) / "recipe.txt", into="mains", tree_root=root, kind="recipe", serves="4")
    unregister(d)
    assert emit(root)["ok"]                                        # a re-cohere with no detector installed
    body = (root / "mains" / ".claude" / "skills" / "0.1-mains" / "SKILL.md").read_text()
    assert body.count("## Recipes") == 1 and "| stew |" in body and "| soup |" in body
    found = validate(root)
    assert is_valid(root)
    said = [v for v in found if "no detector for it is installed" in v.message]
    assert len(said) == 1 and said[0].severity == "warning"


def test_a_kind_keeps_one_table_and_its_columns_when_its_detector_arrives(tmp_path: Path, plugged):
    root = _tree(tmp_path)
    stew = _recipe(tmp_path, "stew")
    add_row(stew / "recipe.txt", into="mains", tree_root=root, kind="recipe", what_for="a stew", cook="ana")
    md = node_skill_md(root / "mains", "mains")
    assert "## Rows: recipe" in md.read_text()                    # no detector yet: the kind's own name
    d = plugged(Recipes())
    add_row(stew / "recipe.txt", into="mains", tree_root=root, kind="recipe", what_for="a stew", cook="ana",
            serves="4")
    text = md.read_text()
    assert "## Recipes" in text and "## Rows: recipe" not in text  # one table, under the detector's heading
    assert "| Name | What it's for | serves | cook | Path |" in text and "| ana |" in text   # the earlier column kept
    meta = json.loads((root / "skilltree.json").read_text())["skilltree"]["children"][0]["rows"]["recipe"]
    assert meta["columns"] == ["serves", "cook"]
    assert is_valid(root)
    md.write_text(text + "\n## Rows: recipe\n\n| Name | What it's for | Path |\n|---|---|---|\n")
    errs = [v.message for v in validate(root) if v.severity == "error"]
    assert len(errs) == 1 and "a second table stands under ## Rows: recipe" in errs[0]   # the gate says so
    add_row(stew / "recipe.txt", into="mains", tree_root=root, kind="recipe", what_for="a stew", cook="ana",
            serves="4")
    assert "## Rows: recipe" not in md.read_text() and is_valid(root)        # and the next write of the node removes it
    unregister(d)


def test_the_package_names_nothing_built_on_it():
    import skilltree
    src = Path(skilltree.__file__).resolve().parent
    upper = ("to" + "me", "vol" + "ume", "chap" + "ter", "gly" + "ph", "market" + "place", "regis" + "try",
             "feder" + "ation", "ex" + "change")
    hits = []
    for py in sorted(src.glob("*.py")):
        for n, line in enumerate(py.read_text().splitlines(), 1):
            if 'modules[__name__ + ".' in line or 'globals()["' in line:
                continue                                           # the one alias for the rows module's earlier name
            for w in upper:
                if w in line.lower():
                    hits.append(f"{py.name}:{n}: {w}")
    assert hits == []


def test_a_plain_row_must_name_a_file_and_a_detectors_row_may_name_a_folder(tmp_path: Path, plugged):
    plugged(Recipes())
    root = _tree(tmp_path)
    stew = _recipe(tmp_path, "stew")
    add_row(stew, into="mains", tree_root=root, kind="recipe", what_for="a stew", serves="4")   # a folder, by its kind
    assert is_valid(root)
    man = root / "skilltree.json"
    data = json.loads(man.read_text())
    data["skilltree"]["children"][0]["frameworks"] = [{"name": "dir", "what_for": "", "skill_path": str(stew)}]
    man.write_text(json.dumps(data))
    add_row(stew / "recipe.txt", into="mains", tree_root=root, kind="recipe", name="again", serves="4")  # rewrites the node
    errs = [v.message for v in validate(root) if v.severity == "error"]
    assert len(errs) == 1 and "'dir' (frameworks): target does not resolve" in errs[0]


class Escaping(Detector):
    """A detector that names its row with a path out of any folder it is linked into."""
    def __init__(self):
        super().__init__(kind="recipe", heading="Recipes", name="escaping-test")

    def detect(self, folder: Path):
        return {"name": "../../outside", "skill_path": "recipe.txt"} if (folder / "recipe.txt").is_file() else None


def test_a_row_name_that_is_not_one_folder_name_is_refused_everywhere(tmp_path: Path, plugged):
    from skilltree.detect import load_errors
    plugged(Escaping())
    flat = tmp_path / "flat-skills"
    flat.mkdir()
    _recipe(flat, "stew")
    for n in ("alpha", "beta"):
        (flat / ".claude" / "skills" / n).mkdir(parents=True)
        (flat / ".claude" / "skills" / n / "SKILL.md").write_text(f"---\nname: {n}\ndescription: {n}\n---\nbody\n")
    assert emit(flat, root_forest=True)["ok"]
    tree = SkillTree.load(flat / "skilltree.json")
    assert not any(n.rows for n in tree.root.walk())                 # discover never takes the row
    assert any("not one path segment" in e for e in load_errors())   # and says which detector offered it
    root = _tree(tmp_path)
    stew = _recipe(tmp_path, "stew")
    bad = add_row(stew / "recipe.txt", into="mains", tree_root=root, kind="recipe", name="../../outside")
    assert not bad["ok"] and "one path segment" in bad["error"]      # nor does a row added by hand
    man = root / "skilltree.json"
    data = json.loads(man.read_text())
    data["skilltree"]["children"][0]["rows"] = {"recipe": {"heading": "Recipes", "columns": [], "items": [
        {"name": "../../outside", "what_for": "", "skill_path": str(stew / "recipe.txt")}]}}
    man.write_text(json.dumps(data))                                 # a manifest edited by hand
    assert any("one path segment" in v.message for v in validate(root) if v.severity == "error")
    out = tmp_path / "deep" / "er" / "target"
    project(root, out, policy="flat", node="mains")
    assert not (tmp_path / "deep" / "outside").exists() and not (tmp_path / "outside").exists()
    assert {p.name for p in out.iterdir()} == {"mains"}              # the projection links nothing outside its target


class Cookbook(Detector):
    """A second detector of the kind `recipe` that finds what the first does not, under its own heading."""
    def __init__(self):
        super().__init__(kind="recipe", heading="Cookbook", columns=("time",), name="cookbook-test")

    def detect(self, folder: Path):
        return {"skill_path": "dish.txt", "time": "9", "serves": "2"} if (folder / "dish.txt").is_file() else None


def test_a_kind_takes_its_heading_from_its_defining_detector_on_every_path(tmp_path: Path, plugged):
    plugged(Recipes())                    # defines the kind: "Recipes", ("serves",); finds recipe.txt only
    plugged(Cookbook())                   # finds dish.txt, under a heading of its own
    flat = tmp_path / "flat-skills"
    d = flat / "pie"
    d.mkdir(parents=True)
    (d / "dish.txt").write_text("a pie\n")
    for n in ("alpha", "beta"):
        (flat / ".claude" / "skills" / n).mkdir(parents=True)
        (flat / ".claude" / "skills" / n / "SKILL.md").write_text(f"---\nname: {n}\ndescription: {n}\n---\nbody\n")
    assert emit(flat, root_forest=True)["ok"]
    meta = lambda: json.loads((flat / "skilltree.json").read_text())["skilltree"]["rows"]["recipe"]
    assert meta()["heading"] == "Recipes" and "former" not in meta()        # discover: the defining detector's
    rootname = json.loads((flat / "skilltree.json").read_text())["skilltree"]["name"]
    stew = _recipe(tmp_path, "stew")
    assert add_row(stew / "recipe.txt", into=rootname, tree_root=flat, kind="recipe", serves="4")["ok"]
    assert meta()["heading"] == "Recipes" and "former" not in meta()        # add_row: the same one
    assert is_valid(flat)


class RelativePathCheckingDetector(Detector):
    """A detector whose check resolves the row's relative skill_path directly against the dir handed to check()."""
    def __init__(self):
        super().__init__(kind="kit", heading="Kits", name="relpath-test")

    def detect(self, folder: Path):
        if (folder / ".claude").is_dir() and (folder / "KIT.md").is_file():
            return {"name": folder.name, "what_for": "a kit", "skill_path": "KIT.md"}
        return None

    def check(self, row: dict, node_dir: Path):
        target = Path(row["skill_path"])
        if not target.is_absolute():
            target = Path(node_dir) / target
        if not target.is_file():
            return [Problem(kind="unresolvable-from-base", detail=f"cannot read {target}", level="error")]
        return []


def test_detector_check_receives_holder_skill_dir_for_relative_paths(tmp_path: Path, plugged):
    """validate hands a detector's check() the node's skill folder so relative row paths resolve directly."""
    plugged(RelativePathCheckingDetector())
    root = _tree(tmp_path)
    kit = tmp_path / "my-kit"
    (kit / ".claude").mkdir(parents=True)
    (kit / "KIT.md").write_text("# my kit\n")
    assert add_row(kit / "KIT.md", into="mains", tree_root=root, kind="kit")["ok"]
    errs = [v for v in validate(root) if v.severity == "error"]
    assert errs == [], [str(e) for e in errs]


def test_discover_asks_detectors_about_folders_carrying_dotclaude_skills(tmp_path: Path, plugged):
    """discover asks detectors about folders carrying `.claude/skills` (empty scaffold, standalone tree with
    skilltree.json, or uncoordinated detected folder) while preserving normal coordinated child nodes."""
    plugged(RelativePathCheckingDetector())
    flat = tmp_path / "home"
    for n in ("alpha", "beta"):
        (flat / ".claude" / "skills" / n).mkdir(parents=True)
        (flat / ".claude" / "skills" / n / "SKILL.md").write_text(f"---\nname: {n}\ndescription: {n}\n---\nbody\n")

    # 1. folder with empty .claude/skills scaffold
    k1 = flat / "kit-empty"
    (k1 / ".claude" / "skills").mkdir(parents=True)
    (k1 / "KIT.md").write_text("# empty skills scaffold\n")

    # 2. standalone nested tree carrying its own skilltree.json + .claude/skills
    k2 = flat / "kit-tree"
    materialize(SkillTree(TreeNode("kit-tree", "sc")), k2, coords=True)
    (k2 / "KIT.md").write_text("# standalone tree\n")

    # 3. folder with uncoordinated .claude/skills/<skill>
    k3 = flat / "kit-skill"
    (k3 / ".claude" / "skills" / "helper").mkdir(parents=True)
    (k3 / ".claude" / "skills" / "helper" / "SKILL.md").write_text("---\nname: helper\ndescription: h\n---\nb\n")
    (k3 / "KIT.md").write_text("# folder with skills\n")

    live = discover(flat)
    assert sorted(r["name"] for r in live.root.rows.get("kit", [])) == ["kit-empty", "kit-skill", "kit-tree"]
    assert sorted(c.name for c in live.root.children) == ["alpha", "beta"]

    assert emit(flat, root_forest=True)["ok"]
    assert is_valid(flat)
    from skilltree.cohere import cohere
    assert cohere(flat) == []



def test_refresh_detectors_drops_the_row_names_it_refused(tmp_path: Path, plugged):
    from skilltree.detect import load_errors
    plugged(Escaping())
    flat = tmp_path / "flat"
    _recipe(flat, "stew")
    discover(flat)
    assert any("not one path segment" in e for e in load_errors())
    refresh_detectors()                                            # a refusal belongs to the read that made it
    assert not any("not one path segment" in e for e in load_errors())


def test_every_folder_is_handed_to_a_detector_absolute_so_a_row_naming_it_resolves(tmp_path: Path, plugged,
                                                                                    monkeypatch):
    class Handed(Detector):                                        # hands back exactly the folder it is given
        def __init__(self):
            super().__init__(kind="handed", heading="Handed")

        def detect(self, folder: Path):
            return {"skill_path": str(folder)} if (folder / "MARK").is_file() else None

    plugged(Handed())
    monkeypatch.chdir(tmp_path)                                    # the tree named by a path relative to here
    for n in ("alpha", "beta"):
        (tmp_path / "flat" / ".claude" / "skills" / n).mkdir(parents=True)
        (tmp_path / "flat" / ".claude" / "skills" / n / "SKILL.md").write_text(f"---\nname: {n}\ndescription: {n}\n---\nx\n")
    (tmp_path / "flat" / "thing").mkdir()
    (tmp_path / "flat" / "thing" / "MARK").write_text("")
    [row] = discover(Path("flat")).root.rows["handed"]
    assert row["skill_path"] == str((tmp_path / "flat" / "thing").resolve())
    assert emit(Path("flat"), root_forest=True)["ok"]
    assert is_valid(Path("flat")), [str(v) for v in validate(Path("flat"))]


def test_a_detectors_cell_that_is_not_text_is_written_as_text(tmp_path: Path, plugged):
    class Odd(Detector):                                           # hands back numbers where a table wants text
        def __init__(self):
            super().__init__(kind="odd", heading="Odd", columns=("size",))

        def detect(self, folder: Path):
            return {"skill_path": str(folder), "what_for": 7, "size": 3} if (folder / "ODD").is_file() else None

    plugged(Odd())
    flat = tmp_path / "flat"
    for n in ("alpha", "beta"):
        (flat / ".claude" / "skills" / n).mkdir(parents=True)
        (flat / ".claude" / "skills" / n / "SKILL.md").write_text(f"---\nname: {n}\ndescription: {n}\n---\nx\n")
    (flat / "thing").mkdir()
    (flat / "thing" / "ODD").write_text("")
    assert emit(flat, root_forest=True)["ok"]
    assert "| thing | 7 | 3 |" in (flat / ".claude" / "skills" / "0-flat" / "SKILL.md").read_text()


def test_a_row_refused_for_its_name_is_one_finding_not_two(tmp_path: Path, plugged):
    from skilltree.model import rows_table
    root = _tree(tmp_path)
    stew = _recipe(tmp_path, "stew")
    assert add_row(stew / "recipe.txt", into="mains", tree_root=root, kind="recipe", name="stew")["ok"]
    man = root / "skilltree.json"
    for bad in ("../../outside", "a/b", "..", "", None):
        data = json.loads(man.read_text())
        node = next(n for n in data["skilltree"]["children"] if n.get("rows"))
        rows = node["rows"]["recipe"]
        items = rows["items"] if isinstance(rows, dict) else rows
        items[0]["name"] = bad
        man.write_text(json.dumps(data))
        tree = SkillTree.load(man)
        holder = next(n for n in tree.root.walk() if n.rows)
        page = next(p for p in (root / "mains" / ".claude" / "skills").glob("*/SKILL.md") if "where-you-are" not in p.parent.name)
        page.write_text(page.read_text().split("\n## ")[0] + "\n\n" + rows_table(holder, "recipe") + "\n")
        found = [v for v in validate(root) if "one path segment" in v.message or "not declared" in v.message]
        assert len(found) == 1 and found[0].severity == "error", (bad, [str(v) for v in found])


def test_the_tree_command_takes_what_the_manifest_names_for_a_node_whatever_a_detector_says(tmp_path, plugged):
    """A tree written with no addresses, a branch of which a detector would take for a thing of its own."""
    from click.testing import CliRunner
    from skilltree.cli import main
    plugged(Recipes())
    root = materialize(SkillTree(TreeNode("book", "sc", children=[
        TreeNode("soups", "cor", children=[TreeNode("broth", "ac")]), TreeNode("plain", "ac")])), tmp_path / "t")
    (root / "soups" / "recipe.txt").write_text("a pot of soup")
    materialize(SkillTree(TreeNode("stranger")), root / "stranger")
    (root / "stranger" / "skilltree.json").unlink()
    (root / "stranger" / "recipe.txt").write_text("no branch of the book")
    assert [c.name for c in discover(root).root.children] == ["plain"]       # the folders alone cannot tell
    said = CliRunner().invoke(main, ["tree", str(root)]).output.splitlines()
    assert said == ["book (sc)", "  plain (ac)", "  soups (cor)", "    broth (ac)"]
