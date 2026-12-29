"""`skilltree map`. Verifies the single-CLAUDE.md rendering AND that it
uses skilltree's OWN coordinate code (assign_coords / skill_name) — no vendored copy."""
from __future__ import annotations

from pathlib import Path

from skilltree import assign_coords, skill_name
from skilltree.mapper import BEGINS, ENDS, MAP_LINE, build_map, build_tree, write_map


def _skill(d: Path, name: str, desc: str) -> None:
    d.mkdir(parents=True, exist_ok=True)
    (d / "SKILL.md").write_text(f"---\nname: {name}\ndescription: {desc}\n---\n\nbody of {name}\n")


def test_map_renders_the_three_sections_and_canonical_coords(tmp_path):
    root = tmp_path / "skills"
    _skill(root / "alpha", "alpha", "the alpha skill")
    _skill(root / "beta", "beta", "the beta skill")
    _skill(root / "beta" / "sub", "sub", "nested under beta")

    out = build_map(root)
    assert "## Folder Map" in out and "## Index (addressable)" in out and "## Branches" in out
    # coordinates from skilltree.assign_coords (root 0, children 0.1/0.2, nested 0.2.1)
    assert "0.1" in out and "0.2" in out and "0.2.1" in out
    # the addressable <coord>-<name> identity (skill_name) appears
    assert "0.1-alpha" in out
    # descriptions were read from frontmatter
    assert "the alpha skill" in out and "nested under beta" in out


def test_build_tree_uses_skilltree_coordinate_code(tmp_path):
    """The tree is skilltree TreeNodes; coords + identities come from model.py, not a copy."""
    root = tmp_path / "s"
    _skill(root / "a", "a", "x")
    _skill(root / "b", "b", "y")
    tree = assign_coords(build_tree(root))
    assert tree.coord == "0"
    assert tree.children[0].coord == "0.1" and tree.children[1].coord == "0.2"
    assert skill_name(tree.children[0]) == "0.1-a"      # the canonical <coord>-<name>
    # the dir path rides in skill_src (so the Index can show a relative path)
    assert Path(tree.children[0].skill_src).name == "a"


def test_write_map_creates_one_claude_md(tmp_path):
    root = tmp_path / "s"
    _skill(root / "a", "a", "x")
    dest = write_map(root)
    assert dest == root / "CLAUDE.md" and dest.exists()
    assert "skill map" in dest.read_text() and "0.1-a" in dest.read_text()


def test_write_map_refuses_loaded_dotclaude_skills_folder(tmp_path):
    import pytest
    loaded = tmp_path / "proj" / ".claude" / "skills"
    _skill(loaded / "a", "a", "x")
    with pytest.raises(ValueError, match="loaded skills folder"):
        write_map(loaded)
    assert not (loaded / "CLAUDE.md").exists()



def test_write_map_refuses_a_claude_md_it_did_not_write_and_rewrites_its_own(tmp_path):
    import pytest
    from click.testing import CliRunner
    from skilltree.cli import main
    root = tmp_path / "s"
    _skill(root / "a", "a", "x")
    mine = root / "CLAUDE.md"
    quotes = f"# mine\n\nThe map says `{MAP_LINE}` and stands between `{BEGINS}` and `{ENDS}`.\n".encode()
    for text in (b"# mine\nwritten by hand\n", b"", b"\xff\xfe not text", quotes, f"{BEGINS}\nmine\n".encode(),
                 f"{ENDS}\nmine\n{BEGINS}\n".encode(), f"{BEGINS}\n{BEGINS}\n{ENDS}\n".encode(),
                 f"It is written so:\n```\n{BEGINS}\nmy own words\n{ENDS}\n```\n".encode(),
                 build_map(root).encode()):            # the last a map of an earlier skilltree, with no marks
        mine.write_bytes(text)
        with pytest.raises(ValueError, match="would lose it"):
            write_map(root)
        r = CliRunner().invoke(main, ["map", str(root), "--write"])
        assert r.exit_code == 1 and "would lose it" in r.output
        assert mine.read_bytes() == text
    mine.unlink()
    write_map(root)
    _skill(root / "b", "b", "y")
    write_map(root)                                    # its own map is brought up to date
    assert "0.2-b" in mine.read_text()


def test_write_map_keeps_what_a_person_wrote_around_its_map(tmp_path):
    root = tmp_path / "s"
    _skill(root / "a", "a", "x")
    mine = write_map(root)
    text = mine.read_text()
    assert text.startswith(f"{BEGINS}\n{build_map(root)}<!-- sum: ") and text.endswith(f" -->\n{ENDS}\n")
    for above, below in (("", "\n## My notes\nkept\n"), ("# mine\n\n", "\n"), ("# mine\r\n", "\r\n\\1 \\g<0> kept"), ("caf\udce9\n", "\n")):
        inside = mine.read_bytes().split(BEGINS.encode())[1].split(ENDS.encode())[0]
        mine.write_bytes(above.encode("utf-8", "surrogateescape") + BEGINS.encode() + inside + ENDS.encode() + below.encode())
        _skill(root / f"n{len(above)}", "n", "y")
        write_map(root)
        text = mine.read_bytes()
        assert text.startswith(above.encode("utf-8", "surrogateescape") + BEGINS.encode()) and text.endswith(ENDS.encode() + below.encode())
        assert build_map(root).encode() in text
    # a person puts the two marks into a file of their own, and the map goes between them
    mine.write_text(f"# mine\n{BEGINS}\n{ENDS}\nafter\n")
    write_map(root)
    text = mine.read_text()
    assert text.startswith(f"# mine\n{BEGINS}\n{build_map(root)}<!-- sum: ") and text.endswith(f" -->\n{ENDS}\nafter\n")


def test_the_map_says_what_a_readme_says_not_its_title(tmp_path):
    root = tmp_path / "recipes"
    for name, text in (("jam", "# jam\n\nJam from the plum tree.\n"), ("salt", "# salt, a title alone\n"), ("stew", "A stew of beans.\n")):
        (root / name).mkdir(parents=True)
        (root / name / "README.md").write_text(text)
    out = build_map(root)
    assert "Jam from the plum tree." in out and "salt, a title alone" in out and "A stew of beans." in out
