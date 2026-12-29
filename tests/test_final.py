"""SkillTree is final. Three things hold it so: it needs nothing else its author made; its commands, their options and its public names are a
closed list; and the door by which a layer above teaches it a kind of its own stays open, with no line of SkillTree changed."""
import ast
import hashlib
import json
import os
import re
import subprocess
import sys
import tomllib
from pathlib import Path

import click
import pytest

import skilltree
from skilltree.cli import main

HERE = Path(__file__).resolve().parents[1]
SRC = Path(skilltree.__file__).resolve().parent
FINAL = "SkillTree is final. What you want belongs to what uses it."

# the whole of it: a name taken in here is SkillTree developed further
COMMANDS = {               # each with its arguments and its options, in order
    "adapt": "agent root target --node",
    "build": "manifest root --localize --keep-mine-beside",
    "cohere": "root",
    "demo": "",
    "detectors": "",
    "discover": "root",
    "emit": "root --root-forest --name --localize",
    "enter": "node --tree --mask --also --tool --shell",
    "export": "folder target",
    "fold": "target --into --tree --kind --what-for --name --relative/--absolute",
    "listing": "folder --mask --also --remedy",
    "map": "folder --write",
    "mask": "folder --name --skills --dry-run",
    "notify": "root --rules-dir --remedy --every",
    "pack": "sources target --name --version --description --author --manifest --parts",
    "place": "skill --into --tree --name --kind --description --localize",
    "plugin": "folder --json",
    "position": "root --node --all --hook",
    "project": "tree_root target --policy --link --node",
    "relink": "root --localize",
    "search": "folder query --scope --ext --limit --all-versions",
    "tree": "root",
    "unemit": "root",
    "unmask": "folder",
    "unproject": "tree_root target",
    "validate": "root",
    "view": "folder --json --mask --also --remedy",
    "watch": "root --rules-dir --interval --once --remedy --every",
}
NAMES = """ADAPTERS AS_WRITTEN CHANGED Crumb DEFAULT_EXTS Detector Finding NOTIFY_RULE PLAIN Placed PluginDetector Problem Skill
    SkillTree TreeNode UNKNOWN Violation Written __version__ adapter adapters add_row assign_coords build_forest build_index
    build_map cohere covered crumbs detectors discover emit enter export find_node fold index_texts is_valid link_tree list_links
    listing logical_name make_plugin mask masks_over materialize missing_placements newest parse_identity parse_version place
    placed placements position project read_plugin refresh_detectors refresh_sections register register_section
    render_notifications restore_placements rows_table search search_folder search_tree skill_name unemit unlink unmask
    unproject unregister unregister_section validate version_identity view walkable watch write_map write_maps
    write_notifications written""".split()


# ── it needs nothing else its author made ────────────────────────────────────
def reaches(source: str) -> set[str]:
    """Every package a module's text imports, but Python's own and SkillTree itself."""
    found = set()
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            found |= {a.name.split(".")[0] for a in node.names}
        elif isinstance(node, ast.ImportFrom) and not node.level:
            found.add(node.module.split(".")[0])
    return found - set(sys.stdlib_module_names) - {"skilltree"}


def asked_for(page: str) -> set[str]:
    """Everything a page has a person or an agent install."""
    got = set()
    for words in re.findall(r"\b(?:pip|pipx) (?:install|upgrade)((?: +-U)?(?: +[\w.@/\[\]-]+)*)", page):
        got |= {w for w in words.split() if w != "-U"}
    got |= set(re.findall(r"claude plugin install ([\w.@/-]+)", page)) | set(re.findall(r"claude plugin marketplace add ([\w./-]+)", page))
    return got


def test_no_line_of_it_reaches_for_another_program():
    assert reaches("import chainaios\nfrom os import path\nfrom .model import x\nfrom click import echo") == {"chainaios", "click"}
    assert set().union(*(reaches(p.read_text(encoding="utf-8")) for p in SRC.rglob("*.py"))) == {"click"}
    mod = (HERE / "hooks" / "register.ts").read_text(encoding="utf-8")
    assert re.findall(r"from '([^']+)'|require\(", mod) == ["claude-code"]


def test_an_install_brings_click_and_nothing_else():
    build = tomllib.loads((HERE / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    assert build["dependencies"] == ["click"] and "optional-dependencies" not in build
    assert "dependencies" not in json.loads((HERE / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))


@pytest.mark.parametrize("page", ["README.md", "DESIGN.md", "skills/skilltree/SKILL.md"])
def test_no_step_of_its_pages_asks_for_another_thing(page):
    """The catalogue named is where Claude Code finds the plugin; nothing else in it is asked for."""
    assert asked_for("pip install agent-skilltree chaincompiler") == {"agent-skilltree", "chaincompiler"}
    own = {"agent-skilltree", "-e", ".", "skilltree@sancrev-marketplace", "sancovp/sancrev-marketplace"}
    assert asked_for((HERE / page).read_text(encoding="utf-8")) <= own


# ── its commands and its public names are a closed list ──────────────────────
def refused(now, whole) -> str:
    """What is said of a list that is not the whole one: the names that came, and that they don't belong; or the names gone."""
    more, gone = sorted(set(now) - set(whole)), sorted(set(whole) - set(now))
    return f"{', '.join(more)}: {FINAL}" if more else f"gone, and somebody has them in use: {', '.join(gone)}" if gone else ""


def spelt(command) -> list[str]:
    """A command's arguments by their names, and its options as one types them."""
    return [p.name if isinstance(p, click.Argument) else "/".join(p.opts + p.secondary_opts) for p in command.params]


def test_one_command_one_option_or_one_public_name_more_is_refused():
    assert not refused(main.commands, COMMANDS), refused(main.commands, COMMANDS)
    assert not refused(skilltree.__all__, NAMES), refused(skilltree.__all__, NAMES)
    for name, command in main.commands.items():
        said = refused(spelt(command), COMMANDS[name].split())
        assert not said, f"{name} {said}"
    assert [o for o in spelt(main) if o != "--help"] == ["--version"]
    assert refused([*main.commands, "purpose"], COMMANDS) == f"purpose: {FINAL}"
    assert refused(list(COMMANDS)[1:], COMMANDS).endswith("adapt")


# ── the door: a kind from outside ────────────────────────────────────────────
KIND = '''from skilltree import Detector, Problem
class Songs(Detector):
    def __init__(self): super().__init__(kind="song", heading="Songs", columns=("key",))
    def detect(self, folder):
        return {"name": folder.name, "what_for": "to be sung", "skill_path": "song.txt", "key": "G"} if (folder / "song.txt").is_file() else None
    def check(self, row, folder):
        text = (folder / row["skill_path"]).read_text() if not row["skill_path"].startswith("/") else open(row["skill_path"]).read()
        return [] if text.strip() else [Problem(kind="silent", detail="the song has no words", level="error", why="nobody can sing it", fix="write it")]
'''


def test_a_kind_from_outside_comes_in_is_shown_is_checked_and_goes_with_no_line_of_skilltree_changed(tmp_path):
    outside, shop = tmp_path / "outside", tmp_path / "shop"
    (outside / "songs-1.0.dist-info").mkdir(parents=True)
    (outside / "songs.py").write_text(KIND)
    (outside / "songs-1.0.dist-info" / "METADATA").write_text("Metadata-Version: 2.1\nName: songs\nVersion: 1.0\n")
    (outside / "songs-1.0.dist-info" / "entry_points.txt").write_text("[skilltree.detectors]\nsongs = songs:Songs\n")
    for n in ("brew", "bake"):
        (shop / ".claude/skills" / n).mkdir(parents=True)
        (shop / ".claude/skills" / n / "SKILL.md").write_text(f"---\nname: {n}\ndescription: how to {n}\n---\n\nsteps\n")
    (shop / "lullaby").mkdir()
    (shop / "lullaby/song.txt").write_text("la la\n")
    sums = lambda: {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in SRC.rglob("*.py")}
    before = sums()

    def run(*args, plugged=True):
        path = [str(SRC.parent), *([str(outside)] if plugged else [])]
        return subprocess.run([sys.executable, "-c", "from skilltree.cli import main; main()", *map(str, args)], capture_output=True, text=True,
                              env={**os.environ, "PYTHONPATH": os.pathsep.join(path), "HOME": str(tmp_path), "PYTHONDONTWRITEBYTECODE": "1"})
    assert "song" not in run("detectors", plugged=False).stdout and "Songs" in run("detectors").stdout                       # it comes in
    assert run("mask", shop, "--name", "shop").returncode == 0
    page = run("enter", "0", "--tree", shop).stdout
    assert "## Songs" in page and "| lullaby | to be sung | G |" in page                                                     # it is shown
    assert run("validate", shop).returncode == 0 and run("cohere", shop).returncode == 0
    (shop / "lullaby/song.txt").write_text("\n")
    no = run("validate", shop)
    assert no.returncode == 1 and "the song has no words" in no.stdout                                                       # it is checked
    gone = run("validate", shop, plugged=False)
    assert gone.returncode == 0 and "no detector for it is installed" in gone.stdout                                          # it goes, and its row stays
    assert "lullaby" in run("enter", "0", "--tree", shop, plugged=False).stdout
    assert sums() == before
