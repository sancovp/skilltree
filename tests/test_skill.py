"""The skill type: one skill folder read and written whole, every field kept, the reader and the writer each the
inverse of the other, and the gate that names what keeps a skill from loading."""
from __future__ import annotations

from pathlib import Path

import pytest

import skilltree
from skilltree.skill import Skill


AUTHORED = (
    "---\n"
    "name: deep-dive\n"
    "description: |\n"
    "  Read a whole package.\n"
    "  Then report.\n"
    "allowed-tools: Read, Grep\n"
    "metadata:\n"
    "  owner: someone\n"
    "  tags:\n"
    "    - a\n"
    "    - b\n"
    "# a comment the author kept\n"
    "user-invocable: true\n"
    "---\n"
    "\n"
    "# Deep dive\n"
    "\n"
    "Body text.   \n"
)


def test_exported_by_the_library():
    assert skilltree.Skill is Skill
    assert "Skill" in skilltree.__all__


def test_read_then_written_is_byte_for_byte(tmp_path):
    folder = tmp_path / "deep-dive"
    folder.mkdir()
    (folder / "SKILL.md").write_bytes(AUTHORED.encode("utf-8"))
    skill = Skill.read(folder)
    assert skill.text() == AUTHORED
    out = tmp_path / "copy"
    skill.write(out)
    assert (out / "SKILL.md").read_bytes() == AUTHORED.encode("utf-8")


def test_crlf_and_no_trailing_newline_are_kept():
    text = "---\r\nname: a\r\ndescription: b\r\n---\r\nbody"
    assert Skill.parse(text).text() == text


def test_every_field_kept_in_order():
    skill = Skill.parse(AUTHORED)
    assert skill.keys() == ["name", "description", "allowed-tools", "metadata", "user-invocable"]
    assert skill.get("allowed-tools") == "Read, Grep"
    assert skill.get("user-invocable") == "true"
    assert skill.get("metadata") is None          # a mapping is carried, not read
    assert "    - b\n" in skill.raw("metadata")


def test_block_and_folded_scalars_read_as_yaml_reads_them():
    assert Skill.parse(AUTHORED).description == "Read a whole package.\nThen report."
    folded = "---\nname: a\ndescription: >-\n  one\n  two\n\n  three\n---\n"
    assert Skill.parse(folded).get("description") == "one two\nthree"
    plain = "---\nname: a\ndescription: first line\n  continued here\n---\n"
    assert Skill.parse(plain).description == "first line continued here"


def test_quoted_scalars_read_back_as_their_text():
    text = ('---\nname: "[0.1] x"\ndescription: \'it\'\'s: here\'\n'
            'path: "C:\\Users\\me"\n---\n')
    skill = Skill.parse(text)
    assert skill.name == "[0.1] x"
    assert skill.description == "it's: here"
    assert skill.get("path") == "C:\\Users\\me"


def test_a_double_quoted_scalar_over_lines_reads_as_yaml_reads_it():
    text = ('---\nname: a\ndescription: "first \\u2014 part\\\n  \\ joined\\nnext line, folded\n  here"\n---\n')
    assert Skill.parse(text).description == "first \u2014 part joined\nnext line, folded here"
    assert Skill.parse('---\nname: "\\ud83d\\ude00 \\x41 \\e"\n---\n').name == "\U0001F600 A \x1b"


def test_new_writes_what_the_frontmatter_writer_wrote():
    skill = Skill.new("0.1-alpha", "[0.1] alpha: the first", "Body.\n\n", version=2)
    assert skill.text() == ('---\nname: 0.1-alpha\ndescription: "[0.1] alpha: the first"\n'
                            'version: 2\n---\n\nBody.\n')
    back = Skill.parse(skill.text())
    assert (back.name, back.description, back.version, back.content) == (
        "0.1-alpha", "[0.1] alpha: the first", 2, "Body.")


def test_setting_an_unchanged_value_changes_nothing():
    skill = Skill.parse(AUTHORED)
    skill.description = "Read a whole package.\nThen report."
    skill.name = "deep-dive"
    assert skill.text() == AUTHORED


def test_setting_another_value_rewrites_only_that_field():
    skill = Skill.parse(AUTHORED)
    skill.description = "Short now."
    text = skill.text()
    assert "description: Short now.\n" in text
    assert "allowed-tools: Read, Grep\n" in text and "    - b\n" in text
    assert text.endswith("Body text.   \n")


def test_a_new_field_lands_after_its_neighbours():
    skill = Skill.parse("---\nname: a\ndescription: b\nmodel: x\n---\nbody\n")
    skill.version = 3
    assert skill.keys() == ["name", "description", "version", "model"]


def test_version_is_skilltrees_integer_only():
    authored = Skill.parse("---\nname: a\ndescription: b\nversion: 2.0.0\n---\n")
    assert authored.version is None and authored.get("version") == "2.0.0"
    authored.version = None                       # an author's release number is never taken away
    assert authored.get("version") == "2.0.0"
    ours = Skill.parse("---\nname: a\ndescription: b\nversion: 4\n---\n")
    assert ours.version == 4
    ours.version = None
    assert "version" not in ours.keys()


def test_a_file_without_frontmatter_is_all_body():
    skill = Skill.parse("# Just a page\n\ntext\n")
    assert not skill.has_frontmatter
    assert skill.name is None and skill.text() == "# Just a page\n\ntext\n"
    skill.name, skill.description = "page", "a page"
    assert skill.text().startswith("---\nname: page\ndescription: a page\n---\n")


def test_emit_keeps_every_field_an_authored_skill_carries(tmp_path):
    from skilltree.cohere import emit
    skills = tmp_path / "proj" / ".claude" / "skills"
    for name in ("alpha", "beta"):
        (skills / name).mkdir(parents=True)
        (skills / name / "SKILL.md").write_text(
            f"---\nname: {name}\ndescription: the {name} skill\nallowed-tools: Read, Grep\n"
            "metadata:\n  owner: someone\n---\n\nbody\n", encoding="utf-8")
    assert emit(tmp_path / "proj", root_forest=True)["ok"]
    written = [p for p in (tmp_path / "proj").rglob("SKILL.md")
               if p.parent.name.endswith(("alpha", "beta")) and "where-you-are" not in p.parent.name]
    assert len(written) == 2
    for md in written:
        skill = Skill.read(md.parent)
        assert skill.get("allowed-tools") == "Read, Grep"
        assert skill.raw("metadata") == "metadata:\n  owner: someone\n"


def test_materialize_keeps_the_sources_fields(tmp_path):
    from skilltree import SkillTree, TreeNode, materialize
    src = tmp_path / "src"
    src.mkdir()
    (src / "SKILL.md").write_text("---\nname: src\ndescription: d\nmodel: opus\n---\n\nbody\n", encoding="utf-8")
    root = materialize(SkillTree(TreeNode("top", "skill", description="t", skill_src=str(src))), tmp_path / "t")
    assert Skill.read(root / ".claude" / "skills" / "top").get("model") == "opus"


def _crlf_forest(tmp_path):
    skills = tmp_path / "proj" / ".claude" / "skills"
    for name in ("alpha", "beta"):
        (skills / name).mkdir(parents=True)
        (skills / name / "SKILL.md").write_bytes(
            f"---\r\nname: {name}\r\ndescription: the {name} skill\r\n---\r\n\r\nbody\r\n".encode())
    return tmp_path / "proj"


def test_emit_then_unemit_returns_a_crlf_skill_byte_for_byte(tmp_path):
    from skilltree.cohere import emit, unemit
    proj = _crlf_forest(tmp_path)
    before = {p: p.read_bytes() for p in proj.rglob("SKILL.md")}
    assert emit(proj, root_forest=True)["ok"]
    assert unemit(proj)["ok"]
    assert {p: p.read_bytes() for p in proj.rglob("SKILL.md")} == before


def test_relink_keeps_a_crlf_skills_line_endings(tmp_path):
    from skilltree import SkillTree, TreeNode, materialize
    from skilltree.cohere import relink
    root = materialize(SkillTree(TreeNode("top", "sc", children=[TreeNode("a", "cor")])), tmp_path / "t", coords=True)
    md = next(p for p in root.glob(".claude/skills/0-top/SKILL.md"))
    md.write_bytes(md.read_bytes().replace(b"\n", b"\r\n"))
    assert relink(root, localize=True)["ok"]
    data = md.read_bytes()
    assert str(root).encode() in data                      # the breadcrumb was rewritten absolute
    assert b"\n" not in data.replace(b"\r\n", b"")         # and every line still ends in CRLF


def test_emit_keeps_an_authors_version_on_a_node_it_never_versioned(tmp_path):
    from skilltree.cohere import emit
    skills = tmp_path / "proj" / ".claude" / "skills"
    for name, version in (("alpha", "3"), ("beta", "2.0.0")):
        (skills / name).mkdir(parents=True)
        (skills / name / "SKILL.md").write_text(
            f"---\nname: {name}\ndescription: the {name} skill\nversion: {version}\n---\n\nbody\n", encoding="utf-8")
    assert emit(tmp_path / "proj", root_forest=True)["ok"]
    kept = {Skill.read(p.parent).get("version") for p in (tmp_path / "proj").rglob("SKILL.md")
            if p.parent.name.endswith(("alpha", "beta")) and "where-you-are" not in p.parent.name}
    assert kept == {"3", "2.0.0"}


def test_the_gate_reads_only_the_frontmatter(tmp_path):
    from skilltree.validate import _has_frontmatter
    d = tmp_path / "s"
    d.mkdir()
    (d / "SKILL.md").write_text("# A page\n\nname: x\ndescription: y\n", encoding="utf-8")
    assert not _has_frontmatter(d / "SKILL.md")      # a body line that looks like a field loads nothing


def test_problems_name_what_keeps_a_skill_from_loading():
    assert Skill.parse(AUTHORED).problems() == []
    assert Skill.parse("---\ndescription: b\n---\n").problems() == ["no `name` in its frontmatter"]
    assert Skill.parse("---\nname: a\ndescription:\n---\n").problems() == [
        "no `description` in its frontmatter"]
    assert len(Skill.parse("no frontmatter").problems()) == 2


# ── the cases every reader of a header is held to ─────────────────────────────
def _header_cases() -> list[dict]:
    import json
    return json.loads((Path(__file__).parent / "fixtures" / "header-cases.json").read_text(encoding="utf-8"))["cases"]


@pytest.mark.parametrize("case", _header_cases(), ids=lambda c: c["case"])
def test_a_header_is_read_as_the_shared_cases_say_and_its_text_kept(case):
    skill = Skill.parse(case["text"], headerless=case.get("headerless", False))
    assert (skill.name, skill.description, skill.problems()) == (case["name"], case["description"], case["problems"])
    assert skill.text() == case["text"]


def test_a_name_read_from_a_file_with_no_header_is_written_when_it_is_set():
    skill = Skill.parse("name: a\ndescription: d\n", headerless=True)
    skill.name, skill.description = "a", "d"
    assert skill.text() == "---\nname: a\ndescription: d\n---\nname: a\ndescription: d\n" and skill.problems() == []
