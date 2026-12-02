"""Every reader and writer of a `SKILL.md` that moved onto the skill type, its behaviour pinned: each test here passes
on the code before the type and on the code after it, so the move changed what each one reads and writes in nothing
these tests hold."""
from __future__ import annotations

import os
from pathlib import Path

from click.testing import CliRunner

from skilltree import PLAIN, SkillTree, TreeNode, add_row, build_forest, materialize, validate
from skilltree.cli import main
from skilltree.cohere import discover, emit, place
from skilltree.mapper import read_description
from skilltree.model import find_node, skill_name
from skilltree.search import _read_skill, search_tree

SOURCE = "---\nname: src\ndescription: 'the source: skill'\n---\n\n# Src\n\nbody line\n"


def _src(d: Path, text: str = SOURCE) -> Path:
    d.mkdir(parents=True, exist_ok=True)
    (d / "SKILL.md").write_text(text, encoding="utf-8")
    return d


def _tree(tmp: Path) -> tuple[Path, SkillTree]:
    src = _src(tmp / "src")
    leaf = TreeNode("leaf", "skill", description="the leaf", skill_src=str(src))
    other = TreeNode("other", "skill", description="another one")
    tree = SkillTree(TreeNode("top", "skill", description="the top", children=[leaf, other]))
    root = materialize(tree, tmp / "tree", coords=True)
    return root, SkillTree.load(root / "skilltree.json")


def _leaf_md(root: Path, tree: SkillTree) -> Path:
    leaf = find_node(tree.root, "leaf")[0]
    return root / "leaf" / ".claude" / "skills" / skill_name(leaf) / "SKILL.md"


def _snapshot(root: Path) -> dict:
    out = {}
    for p in sorted(root.rglob("*")):
        rel = str(p.relative_to(root))
        out[rel] = ("l", os.readlink(p)) if p.is_symlink() else ("d",) if p.is_dir() else ("f", p.read_bytes())
    return out


def test_materialize_strips_the_source_frontmatter_and_writes_its_own(tmp_path):
    root, tree = _tree(tmp_path)
    leaf = find_node(tree.root, "leaf")[0]
    assert _leaf_md(root, tree).read_text(encoding="utf-8") == (
        f'---\nname: {skill_name(leaf)}\ndescription: "[{leaf.coord}] the leaf"\n---\n\n'
        "# Src\n\nbody line\n\n_(leaf — this is an actual skill.)_\n")


def test_emit_on_an_emitted_tree_changes_no_byte(tmp_path):
    root, _ = _tree(tmp_path)
    assert emit(root)["ok"]                    # an emitted tree: its maps written beside every node
    before = _snapshot(root)
    assert emit(root)["ok"]
    assert _snapshot(root) == before


def test_place_twice_then_emit_changes_no_byte_and_validates(tmp_path):
    root, _ = _tree(tmp_path)
    for i in (1, 2):
        new = _src(tmp_path / f"v{i}" / "extra", f"---\nname: extra\ndescription: version {i}\n---\n\nv{i}\n")
        assert place(new, into="top", tree_root=root)["ok"]
    tree = SkillTree.load(root / "skilltree.json")
    extra = find_node(tree.root, "extra")[0]
    assert extra.versions == [1, 2] and extra.description == "version 2"
    before = _snapshot(root)
    assert emit(root)["ok"]
    assert _snapshot(root) == before
    assert [v for v in validate(root) if v.severity == "error"] == []
    assert not any("does not say version" in v.message for v in validate(root))


def test_discover_reads_each_description_without_its_coordinate(tmp_path):
    root, _ = _tree(tmp_path)
    found = discover(root)
    assert find_node(found.root, "leaf")[0].description == "the leaf"
    assert find_node(found.root, "other")[0].description == "another one"


def test_validate_refuses_a_skill_with_no_description(tmp_path):
    root, tree = _tree(tmp_path)
    assert [v for v in validate(root) if v.severity == "error"] == []
    md = _leaf_md(root, tree)
    md.write_text(f"---\nname: {md.parent.name}\n---\n\nno description\n", encoding="utf-8")
    errors = [v.message for v in validate(root) if v.severity == "error"]
    assert any("lacks name/description" in m for m in errors)


def test_add_row_takes_its_name_and_what_for_from_the_target(tmp_path):
    root, _ = _tree(tmp_path)
    helper = _src(tmp_path / "helper", '---\nname: helper\ndescription: "helps: a lot"\n---\n\nhelp\n')
    assert add_row(helper, into="top", tree_root=root)["ok"]
    rows = SkillTree.load(root / "skilltree.json").root.rows[PLAIN]
    assert [(r["name"], r["what_for"]) for r in rows] == [("helper", "helps: a lot")]


def test_place_takes_the_name_and_description_from_the_source(tmp_path):
    root, _ = _tree(tmp_path)
    new = _src(tmp_path / "in" / "folder", "---\nname: newskill\ndescription: \"new: one\"\n---\n\nnew\n")
    assert place(new, into="top", tree_root=root)["ok"]
    node = find_node(SkillTree.load(root / "skilltree.json").root, "newskill")[0]
    assert node.description == "new: one"


def test_search_reads_a_skill_and_a_page(tmp_path):
    md = tmp_path / "x" / "SKILL.md"
    md.parent.mkdir()
    md.write_text('---\nname: "0.2-x"\ndescription: one line\nversion: 3\nfacet: hot\n---\n\nBody\n', encoding="utf-8")
    assert _read_skill(md, "facet") == ("0.2", "0.2-x", "one line", "Body", "hot", 3)
    page = tmp_path / "page.md"
    page.write_text("# Title\n\ntext\n", encoding="utf-8")
    assert _read_skill(page) == ("", "Title", "", "# Title\n\ntext", "", 1)


def test_search_over_a_tree_finds_the_leaf(tmp_path):
    root, tree = _tree(tmp_path)
    hits = search_tree(root, "leaf")
    assert hits and hits[0]["name"] == skill_name(find_node(tree.root, "leaf")[0])


def test_the_map_reads_a_skills_description(tmp_path):
    d = _src(tmp_path / "a", '---\nname: a\ndescription: "quoted: desc"\n---\n\nbody\n')
    assert read_description(d) == "quoted: desc"
    e = _src(tmp_path / "b", "---\nname: b\n---\n\nbody\n")
    assert read_description(e) == "name: b"


def test_an_adapter_layer_carries_the_leaf_as_written(tmp_path):
    from skilltree.adapters import layer
    root, tree = _tree(tmp_path)
    leaf = find_node(tree.root, "leaf")[0]
    texts = dict(layer(root, "leaf", lambda c: f"- {c.name}"))
    assert texts[skill_name(leaf)] == _leaf_md(root, tree).read_text(encoding="utf-8")
    top = dict(layer(root, None, lambda c: f"- go to {c.name}"))[skill_name(tree.root)]
    assert top.startswith(f'---\nname: {skill_name(tree.root)}\ndescription: "[{tree.root.coord}] the top"\n---\n\n')
    assert top.rstrip().endswith("- go to leaf\n- go to other")


def test_a_map_and_a_forest_root_are_written_with_their_frontmatter(tmp_path):
    root, tree = _tree(tmp_path)
    from skilltree.position import map_identity, write_map
    md = write_map(root)
    text = md.read_text(encoding="utf-8")
    assert text.startswith(f'---\nname: {map_identity(tree.root)}\ndescription: "[{tree.root.coord}] Where you are')
    shown = CliRunner().invoke(main, ["position", str(root)]).output
    assert shown.strip() == text.split("\n---\n", 1)[1].strip()
    users = tmp_path / "user-skills"
    users.mkdir()
    build_forest("myforest", [root], user_skills_dir=users, forest_dir=tmp_path / "forest")
    forest_md = tmp_path / "forest" / ".claude" / "skills" / "myforest" / "SKILL.md"
    ftext = forest_md.read_text(encoding="utf-8")
    assert ftext.startswith('---\nname: myforest\ndescription: "Forest of 1 skill tree(s): ')
    assert ftext.endswith("/SKILL.md`\n") and "\n---\n\nForest **myforest**" in ftext
