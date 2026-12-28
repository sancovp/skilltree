"""1.6.0 — one list for every agent: any program's list of skills seen through the masks, a node's page worded for the
tool that agent has, and a mask over skills kept in another skills folder (design/the-mask.md, Any other program)."""
from __future__ import annotations

import json
from pathlib import Path

import pytest
from click.testing import CliRunner

from skilltree import SkillTree, cohere, enter, listing, mask, validate, view
from skilltree.cli import main


def _skill(folder: Path, desc: str = "", name: str | None = None) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "SKILL.md").write_text(f"---\nname: {name or folder.name}\ndescription: {desc or 'the ' + folder.name}\n---\n\n"
                                     f"BODY-{folder.name}\n", encoding="utf-8")
    return folder


@pytest.fixture
def proj(tmp_path, monkeypatch) -> Path:
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    p = tmp_path.resolve() / "proj"
    for n in ("alpha", "beta"):
        _skill(p / ".claude" / "skills" / n)
    for n in ("own-one", "own-two"):
        _skill(p / ".agent" / "skills" / n)
    return p


def _given(p: Path) -> list[dict]:
    """What a program would show: every skill of the project, by its `SKILL.md`, then one it knows only by name."""
    return [{"name": md.parent.name, "path": str(md), "mine": True} for md in sorted(p.rglob("SKILL.md"))] + [{"name": "worn"}]


def _names(rep: dict) -> list[str]:
    return [e.get("note", "").split(" — ")[-1] or e["name"] for e in rep["entries"]]


def test_with_no_mask_every_skill_stays_and_each_bare_folder_says_what_roots_it(proj):
    rep = listing(_given(proj), proj)
    assert _names(rep) == ["own-one", "own-two", f"skilltree mask {proj} --skills {proj / '.agent' / 'skills'}",
                           "alpha", "beta", f"skilltree mask {proj}", "worn"]
    assert rep["masks"] == [] and rep["errors"] == []


def test_a_masks_top_layer_stands_where_its_first_skill_stood_and_the_rest_is_handed_back_as_given(proj):
    assert mask(proj)["ok"]
    given = _given(proj)
    rep = listing(given, proj)
    assert [e["name"] for e in rep["entries"] if e.get("node")] == ["0-proj", "0.1-alpha", "0.2-beta"]
    assert [e["name"] for e in rep["entries"] if "note" not in e] == ["own-one", "own-two", "0-proj", "0.1-alpha", "0.2-beta", "worn"]
    assert rep["entries"][0] is given[0]
    node = rep["entries"][4]
    assert node["path"] == str(proj / ".claude" / "skills" / "alpha" / "SKILL.md") and node["description"] == "the alpha"
    assert rep["entries"][3]["path"] is None                       # the grouping root has no skill of its own
    assert "skilltree place" in rep["entries"][2]["note"]         # the folder is masked: its other skills are placed in it


def test_a_skill_known_only_by_name_is_covered_by_its_name(proj):
    mask(proj)
    rep = listing([{"name": "alpha"}, {"name": "worn"}], proj)
    assert [e["name"] for e in rep["entries"]] == ["0-proj", "0.1-alpha", "0.2-beta", "worn"]


def test_a_mask_none_of_whose_skills_is_shown_gives_nothing_unless_it_is_named(proj):
    mask(proj)
    assert listing([{"name": "worn"}], proj)["entries"] == [{"name": "worn"}]
    assert [e["name"] for e in listing([{"name": "worn"}], proj, extra=[proj])["entries"]] == ["worn", "0-proj", "0.1-alpha", "0.2-beta"]


def test_a_mask_that_cannot_be_read_leaves_its_skills_as_they_were(proj):
    (proj / "skilltree-mask.json").write_text("{", encoding="utf-8")
    rep = listing([{"name": "alpha"}], proj)
    assert rep["entries"] == [{"name": "alpha"}] and "skilltree-mask.json" in rep["errors"][0]


def test_a_mask_takes_in_a_skills_folder_kept_elsewhere_and_remembers_it(proj):
    rep = mask(proj, skills=[proj / ".agent" / "skills"])
    assert rep["ok"] and rep["skills"] == 4
    data = json.loads((proj / "skilltree-mask.json").read_text())
    assert data["skills"] == [".agent/skills"]
    assert [c["name"] for c in data["skilltree"]["children"]] == ["alpha", "beta", "own-one", "own-two"]
    assert cohere(proj) == [] and validate(proj) == []
    assert [e["name"] for e in listing(_given(proj), proj)["entries"]] == ["0-proj", "0.1-alpha", "0.2-beta", "0.3-own-one",
                                                                           "0.4-own-two", "worn"]
    _skill(proj / ".agent" / "skills" / "late")
    assert [(f.kind, f.name) for f in cohere(proj)] == [("unmasked_skill", "late")]


def test_a_folder_with_no_skills_of_its_own_and_one_with_a_single_skill_are_rooted_over_the_skills_kept_elsewhere(tmp_path):
    for own in (0, 1):
        p = tmp_path / f"p{own}"
        _skill(p / ".agent" / "skills" / "one")
        if own:
            _skill(p / ".claude" / "skills" / "zed")
        assert mask(p, skills=[p / ".agent" / "skills"])["ok"]
        root = SkillTree.load(p / "skilltree-mask.json").root
        assert (root.name, root.skill_src, [c.name for c in root.children]) == (p.name, None, ["one", "zed"][:own + 1])


def test_a_skills_folder_that_holds_none_is_refused_and_nothing_is_written(proj):
    rep = mask(proj, skills=[proj])
    assert not rep["ok"] and "holds no skill" in rep["error"] and not (proj / "skilltree-mask.json").exists()


def test_a_dry_run_gives_the_tree_and_writes_nothing(proj):
    rep = mask(proj, write=False)
    assert rep["ok"] and not rep["written"] and [n.coord for n in rep["tree"].nodes()] == ["0", "0.1", "0.2"]
    out = CliRunner().invoke(main, ["mask", str(proj), "--dry-run"])
    assert out.exit_code == 0 and "0.1-alpha (skill)" in out.output and "nothing written" in out.output
    assert not (proj / "skilltree-mask.json").exists()


def test_a_node_whose_skill_is_gone_is_not_listed_and_every_description_is_one_line(proj):
    (proj / ".claude" / "skills" / "beta" / "SKILL.md").write_text("---\nname: beta\ndescription: |\n  first\n  second\n---\n\nb\n")
    mask(proj)
    assert "- 0.2-beta: (skill) first second" in view(proj)["text"].splitlines()
    assert "- 0.2-beta (skill): first second — " in enter("0.1-alpha", tree=proj)
    found = CliRunner().invoke(main, ["search", str(proj), "beta"]).output
    assert any("0.2-beta" in ln and "first second" in ln for ln in found.splitlines())
    (proj / ".claude" / "skills" / "beta").rename(proj / ".claude" / "skills" / "beta.off")
    assert "0.2-beta" not in [ln.split(":")[0][2:] for ln in view(proj)["text"].splitlines()]


def test_the_page_says_how_the_agent_reading_it_enters_a_node(proj):
    mask(proj)
    assert "calling the Skill tool" in enter("0-proj", tree=proj)
    other = enter("0-proj", tree=proj, tool="open_skill")
    assert "calling the open_skill tool" in other and "open_skill `0.1-alpha`" in other and "Skill tool" not in other
    shell = CliRunner().invoke(main, ["enter", "0-proj", "--tree", str(proj), "--shell"]).output
    assert f"skilltree enter <identity> --shell --tree {proj}" in shell and "the Skill tool" not in shell


def test_the_command_reads_a_programs_list_and_prints_what_to_show(proj):
    mask(proj)
    run = CliRunner()
    out = run.invoke(main, ["listing", str(proj)], input=json.dumps([{"name": "alpha"}, {"name": "worn"}]))
    assert out.exit_code == 0 and [e["name"] for e in json.loads(out.output)["entries"]] == ["0-proj", "0.1-alpha", "0.2-beta", "worn"]
    for bad in ("not json", "{}", '[{"path": "x"}]'):
        got = run.invoke(main, ["listing", str(proj)], input=bad)
        assert got.exit_code == 1 and "not a JSON list of skills" in got.output and got.exception.__class__ is SystemExit
