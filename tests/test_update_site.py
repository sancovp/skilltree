"""What the site's program reads as released, from a board of either form, each a made-up one."""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location("update_site", HERE / "scripts" / "update_site.py")
site = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(site)

VERSIONS = ["0.9.0", "1.0.0", "1.1.0", "1.2.0", "2.0.0"]


def _flows(cell: str, elsewhere: str = "") -> str:
    """A board of two flows, `cell` in the row of the base dev under RELEASE, `elsewhere` in the other flow's first phase."""
    return f"""# u — THE BOARD

## dev this system

The base dev — `how-to-develop-a-project`

| dev this system | after V9.9.9 | done | RELEASE / add a command |
|---|---|---|---|
| cog-9 | | | {cell} |

## add a command

`22-seq-add-a-command.md`

| add a command | RELEASE |
|---|---|
| {elsewhere} | |
"""


def _things(**released: str) -> str:
    rows = "\n".join(f"| V{v.replace('_', '.')[1:]} | `x` | {cell} |" for v, cell in released.items())
    return f"# u\n\n## THE VERSIONS\n\n| id | BUILT | RELEASED |\n|---|:-:|:-:|\n{rows}\n"


OLD = _things(v0_9_0="`git:a`", v1_0_0="`git:a`", v1_1_0="", v1_2_0="", v2_0_0="")
WANT = {"0.9.0": True, "1.0.0": True, "1.1.0": False, "1.2.0": False, "2.0.0": False}


def test_a_version_on_a_board_of_flows_is_not_released_and_one_that_left_it_is():
    """1.1.0 and 1.2.0 stand in RELEASE's cell, 2.0.0 is not begun; a phase's name and a mark's act name no thing there."""
    board = _flows("V1.1.0 `V1.2.0` ❌ (X: ask (once) about V1.0.0)")
    assert site.standing(board) == ["1.1.0", "1.2.0"]
    assert site.released({"b": board}, VERSIONS, "1.2.0") == WANT
    assert site.released({"b": _flows("", "V1.2.0")}, VERSIONS, "1.2.0") == {**WANT, "1.1.0": True}      # in any flow's cell
    assert site.released({"b": _flows("")}, VERSIONS, "1.2.0") == {**WANT, "1.1.0": True, "1.2.0": True}


def test_a_board_of_things_is_read_by_its_rows_as_before():
    assert site.standing(OLD) is None
    assert site.released({"b": OLD}, VERSIONS, "1.2.0") == WANT
    with pytest.raises(ValueError, match="no row for 3.0.0"):
        site.released({"b": OLD}, VERSIONS + ["3.0.0"], "1.2.0")


def test_two_boards_that_disagree_are_refused_and_two_that_agree_are_not():
    assert site.released({"new": _flows("V1.1.0 V1.2.0"), "old": OLD}, VERSIONS, "1.2.0") == WANT
    with pytest.raises(ValueError, match="new and old disagree on whether 1.1.0 is released"):
        site.released({"new": _flows("V1.2.0"), "old": OLD}, VERSIONS, "1.2.0")
    with pytest.raises(ValueError, match="disagree on whether 1.0.0 is released"):
        site.released({"new": _flows("V1.0.0 V1.1.0 V1.2.0"), "old": OLD}, VERSIONS, "1.2.0")


def test_what_no_board_can_tell_is_refused_saying_why():
    for boards, why in (({}, "no board tells"), ({"b": "# notes\n\n| a |\n|---|\n| V1.0.0 |\n"}, "no board tells"),
                        ({"a": _flows(""), "b": _flows("")}, "more than one board"), ({"a": OLD, "b": OLD}, "more than one board"),
                        ({"a": _flows("V1.2.0", "V1.2.0")}, "1.2.0 in more than one cell")):
        with pytest.raises(ValueError, match=why):
            site.released(boards, VERSIONS, "1.2.0")


def test_the_program_writes_the_same_data_from_either_form(tmp_path, monkeypatch, capsys):
    (tmp_path / "DESIGN.md").write_text("# u\n\n## ITS VERSIONS\n\n" + "".join(f"- **{v}** — it: does {v}\n" for v in VERSIONS))
    (tmp_path / "CHANGELOG.md").write_text("# u\n\n## 2026-01-02 — 1.0.0: it works\n")
    (tmp_path / "pyproject.toml").write_text('[project]\nname = "u"\nversion = "1.2.0"\n')
    board = tmp_path / "rules" / "u_states.md"
    board.parent.mkdir()
    for name, path in (("ROOT", ""), ("DESIGN", "DESIGN.md"), ("BOARDS", "rules"), ("BUILD", "pyproject.toml"),
                       ("CHANGELOG", "CHANGELOG.md"), ("DATA_OUT", "site/data.json")):
        monkeypatch.setattr(site, name, tmp_path / path)
    made = []
    for text in (OLD, _flows("V1.1.0 V1.2.0")):
        board.write_text(text)
        assert site.main() == 0
        made.append((tmp_path / "site" / "data.json").read_text())
    assert made[0] == made[1] and '"status": "in_progress"' in made[0]
    assert site.main(["--going-out"]) == 0
    out = {p["id"]: p["status"] for p in json.loads((tmp_path / "site" / "data.json").read_text())["phases"]}
    assert out == {"0.9.0": "done", "1.0.0": "done", "1.1.0": "done", "1.2.0": "done", "2.0.0": "in_progress"}
    assert site.main() == 0 and (tmp_path / "site" / "data.json").read_text() == made[1]
    board.write_text(_flows("V1.2.0", "V1.2.0"))
    assert site.main() == 1 and "more than one cell" in capsys.readouterr().err
    assert (tmp_path / "site" / "data.json").read_text() == made[1]
