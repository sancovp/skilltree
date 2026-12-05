"""The Claude Code plugin detector SkillTree ships (`DESIGN.md` §4, `design/surfacing-and-rows.md`).

A stand-in `claude` on the PATH replays two reports recorded from Claude Code's own `claude plugin validate --json`
(`fixtures/claude-plugin-validate/`): one on a plugin it accepts, one on a plugin whose manifest it refuses. So the
suite reads the report's real shape and never needs Claude Code installed; a test that takes `claude` off the PATH
reads what the detector says with no validator at all.
"""
from __future__ import annotations

import json
import os
from pathlib import Path

import pytest
from click.testing import CliRunner

from skilltree import PluginDetector, detectors, is_valid, read_plugin, validate
from skilltree.cli import main
from skilltree.cohere import discover

FIXTURES = Path(__file__).resolve().parent / "fixtures" / "claude-plugin-validate"
GOOD = json.loads((FIXTURES / "plugin-report.json").read_text())


def _plugin(where: Path, name: str, version="1.0.0") -> Path:
    """A plugin folder: its manifest, and one skill."""
    (where / ".claude-plugin").mkdir(parents=True)
    (where / ".claude-plugin" / "plugin.json").write_text(json.dumps({"name": name, "version": version,
                                                                        "description": f"the {name} plugin"}))
    (where / "skills" / "one").mkdir(parents=True)
    (where / "skills" / "one" / "SKILL.md").write_text("---\nname: one\ndescription: a skill\n---\nbody\n")
    return where


@pytest.fixture
def claude(tmp_path: Path, monkeypatch):
    """A stand-in `claude`, first on the PATH: the refused report, exit 1, for a folder named `broken…` or holding a
    `BROKEN` marker; else the accepted one."""
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    script = bin_dir / "claude"
    broken = FIXTURES / "broken-plugin-report.json"
    script.write_text("#!/bin/sh\n"
                      f'if [ -e "$3/BROKEN" ]; then cat "{broken}"; exit 1; fi\n'
                      'case "$3" in\n'
                      f'  */broken*) cat "{broken}"; exit 1 ;;\n'
                      f'  *) cat "{FIXTURES / "plugin-report.json"}" ;;\n'
                      "esac\n")
    script.chmod(0o755)
    monkeypatch.setenv("PATH", f"{bin_dir}{os.pathsep}{os.environ.get('PATH', '')}")
    return script


@pytest.fixture
def no_claude(tmp_path: Path, monkeypatch):
    """No `claude` anywhere on the PATH."""
    empty = tmp_path / "empty-bin"
    empty.mkdir()
    monkeypatch.setenv("PATH", str(empty))


def test_skilltree_ships_one_detector_the_claude_code_plugin():
    assert [d.kind for d in detectors()] == ["claude-code-plugin"]
    d = detectors()[0]
    assert isinstance(d, PluginDetector) and d.heading == "Claude Code plugins" and d.columns == ("version", "holds")


def test_a_plugin_is_read_through_the_validator_its_name_and_version_from_its_manifest(tmp_path: Path, claude):
    rep = read_plugin(_plugin(tmp_path / "kit", "kit", "2.1.0"))
    row = rep["row"]
    assert rep["ok"] and row["name"] == "kit" and row["version"] == "2.1.0" and row["what_for"] == "the kit plugin"
    assert row["parts"] == GOOD["provides"]                        # the validator's parts, kept whole
    assert row["holds"] == "1 skill · 1 hook · 1 module"           # and the line that counts them
    assert row["skill_path"] == str(tmp_path / "kit")
    kinds = [p.kind for p in rep["findings"]]
    assert kinds == ["plugin-manifest"] and rep["findings"][0].level == "warning"   # the report's one warning
    assert "ICON_MISSING" not in kinds                             # the directory's submission findings are left out


def test_a_manifest_the_validator_refuses_gives_no_parts_and_its_errors(tmp_path: Path, claude):
    rep = read_plugin(_plugin(tmp_path / "broken-kit", "broken-kit", 3))
    row = rep["row"]
    assert not rep["ok"] and row["name"] == "broken-kit" and row["version"] == "3"
    assert "parts" not in row and "holds" not in row               # never a plugin with no parts
    errs = [p for p in rep["findings"] if p.level == "error"]
    assert len(errs) == 3 and {p.kind for p in errs} == {"plugin-manifest"}      # each code was null
    assert errs[0].detail.startswith("version: Invalid input") and errs[0].file.endswith("plugin.json")
    assert not any(p.kind == "README_MISSING" for p in rep["findings"])


def test_with_no_claude_the_plugin_is_unread_never_a_plugin_with_no_parts(tmp_path: Path, no_claude):
    rep = read_plugin(_plugin(tmp_path / "kit", "kit"))
    assert rep["ok"] and rep["row"]["name"] == "kit" and rep["row"]["version"] == "1.0.0"
    assert "parts" not in rep["row"] and "holds" not in rep["row"]
    [unread] = rep["findings"]
    assert unread.kind == "plugin-not-read" and unread.level == "warning" and "Claude Code" in unread.fix


def test_a_folder_with_no_manifest_is_no_plugin(tmp_path: Path, claude):
    (tmp_path / "plain").mkdir()
    rep = read_plugin(tmp_path / "plain")
    assert not rep["ok"] and rep["row"] is None and rep["findings"][0].kind == "not-a-plugin"


def test_discover_gives_each_plugin_beside_a_node_its_row_and_validate_runs_the_validators_check(
        tmp_path: Path, claude):
    flat = tmp_path / "flat"
    for n in ("alpha", "beta"):
        (flat / ".claude" / "skills" / n).mkdir(parents=True)
        (flat / ".claude" / "skills" / n / "SKILL.md").write_text(f"---\nname: {n}\ndescription: {n}\n---\nx\n")
    _plugin(flat / "kit", "kit")
    (flat / "notes").mkdir()                                       # a folder that holds no plugin
    node = discover(flat).root
    [row] = node.rows["claude-code-plugin"]
    assert row["name"] == "kit" and row["holds"] == "1 skill · 1 hook · 1 module"
    from skilltree.cohere import emit
    assert emit(flat, root_forest=True)["ok"]
    body = (flat / ".claude" / "skills" / "0-flat" / "SKILL.md").read_text()
    assert "## Claude Code plugins" in body and "| version | holds |" in body
    assert "| kit | the kit plugin | 1.0.0 | 1 skill · 1 hook · 1 module |" in body
    assert is_valid(flat)
    (flat / "kit" / "BROKEN").write_text("")                      # the validator now refuses the plugin's manifest
    errs = [v.message for v in validate(flat) if v.severity == "error"]
    assert len(errs) == 3 and all("[claude-code-plugin]" in e for e in errs)


def test_the_command_line_reads_a_plugin_and_lists_the_detector(tmp_path: Path, claude):
    runner = CliRunner()
    r = runner.invoke(main, ["plugin", str(_plugin(tmp_path / "kit", "kit"))])
    assert r.exit_code == 0 and "kit 1.0.0 — 1 skill · 1 hook · 1 module" in r.output, r.output
    assert "skills: skilltree:skilltree" in r.output and "⚠ plugin-manifest" in r.output
    r = runner.invoke(main, ["plugin", str(_plugin(tmp_path / "broken-kit", "broken-kit")), "--json"])
    data = json.loads(r.output)
    assert r.exit_code == 1 and data["ok"] is False and len(data["findings"]) == 3
    (tmp_path / "plain").mkdir()
    r = runner.invoke(main, ["plugin", str(tmp_path / "plain")])
    assert r.exit_code == 1 and "not-a-plugin" in r.output
    r = runner.invoke(main, ["detectors"])
    assert r.exit_code == 0 and "claude-code-plugin: ## Claude Code plugins · columns: version, holds" in r.output


def test_a_plugin_found_from_a_relative_folder_is_rowed_absolute_and_its_tree_validates(tmp_path: Path, claude,
                                                                                         monkeypatch):
    monkeypatch.chdir(tmp_path)                                    # the tree named by a path relative to here
    for n in ("alpha", "beta"):
        (tmp_path / "flat" / ".claude" / "skills" / n).mkdir(parents=True)
        (tmp_path / "flat" / ".claude" / "skills" / n / "SKILL.md").write_text(f"---\nname: {n}\ndescription: {n}\n---\nx\n")
    _plugin(tmp_path / "flat" / "kit", "kit")
    assert read_plugin(Path("flat/kit"))["row"]["skill_path"] == str((tmp_path / "flat" / "kit").resolve())
    from skilltree.cohere import emit
    assert emit(Path("flat"), root_forest=True)["ok"]
    assert is_valid(Path("flat")), [str(v) for v in validate(Path("flat"))]


def test_a_description_that_is_not_text_gives_no_what_for_and_no_traceback(tmp_path: Path, claude):
    flat = tmp_path / "flat"
    (flat / ".claude" / "skills" / "alpha").mkdir(parents=True)
    (flat / ".claude" / "skills" / "alpha" / "SKILL.md").write_text("---\nname: alpha\ndescription: a\n---\nx\n")
    (flat / ".claude" / "skills" / "beta").mkdir(parents=True)
    (flat / ".claude" / "skills" / "beta" / "SKILL.md").write_text("---\nname: beta\ndescription: b\n---\nx\n")
    kit = _plugin(flat / "kit", "kit")
    for odd in (123, ["a", "list"], {"a": "map"}):
        (kit / ".claude-plugin" / "plugin.json").write_text(json.dumps({"name": "kit", "version": "1.0.0",
                                                                         "description": odd}))
        assert read_plugin(kit)["row"]["what_for"] == ""
    from skilltree.cohere import emit
    assert emit(flat, root_forest=True)["ok"]                      # the table is written, no TypeError
    assert "| kit |  | 1.0.0 |" in (flat / ".claude" / "skills" / "0-flat" / "SKILL.md").read_text()


def test_holds_counts_each_kind_in_its_own_plural():
    from skilltree.claude_plugin import holds
    assert holds({"bin": ["a", "b"], "skills": ["s"]}) == "1 skill · 2 bin entries"
    assert holds({"mcpServers": {"x": 1, "y": 2}, "outputStyles": ["o", "p"]}) == "2 MCP servers · 2 output styles"
    assert holds({"widgets": [1, 2]}) == "2 widgets"                # a kind the report gives and this module does not name


def test_a_plugin_folder_keeping_skills_of_its_own_stays_a_branch_and_loses_none(tmp_path: Path, claude):
    proj = tmp_path / "proj"
    (proj / ".claude" / "skills" / "alpha").mkdir(parents=True)
    (proj / ".claude" / "skills" / "alpha" / "SKILL.md").write_text("---\nname: alpha\ndescription: a\n---\nx\n")
    kit = _plugin(proj / "kit", "kit")
    (kit / ".claude" / "skills" / "inner").mkdir(parents=True)
    (kit / ".claude" / "skills" / "inner" / "SKILL.md").write_text("---\nname: inner\ndescription: i\n---\nx\n")
    assert read_plugin(kit)["row"]["name"] == "kit"                # read as a plugin with no tree, all the same
    node = discover(proj).root
    names = [n.name for n in node.walk()]
    assert "inner" in names and not node.rows.get("claude-code-plugin"), names   # its skill a node, never dropped
    runner = CliRunner()
    assert "inner" in runner.invoke(main, ["tree", str(proj)]).output
    r = runner.invoke(main, ["emit", str(proj), "--root-forest", "--name", "proj"])
    assert r.exit_code == 0 and "emitted 2 node(s)" in r.output, r.output
    assert runner.invoke(main, ["cohere", str(proj)]).exit_code == 0 and is_valid(proj)


def _claude_replaying(tmp_path: Path, monkeypatch, report) -> None:
    """A stand-in `claude`, first on the PATH, that answers every call with REPORT as its JSON text."""
    (tmp_path / "report.json").write_text(json.dumps(report))
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    (bin_dir / "claude").write_text(f'#!/bin/sh\ncat "{tmp_path / "report.json"}"\n')
    (bin_dir / "claude").chmod(0o755)
    monkeypatch.setenv("PATH", f"{bin_dir}{os.pathsep}{os.environ.get('PATH', '')}")


def test_the_command_line_names_a_kind_the_validator_gives_as_a_mapping(tmp_path: Path, monkeypatch):
    _claude_replaying(tmp_path, monkeypatch,
                      dict(GOOD, provides={"skills": ["kit:lint"], "mcpServers": {"db": {"command": "x"}, "web": {}}}))
    r = CliRunner().invoke(main, ["plugin", str(_plugin(tmp_path / "kit", "kit"))])
    assert "1 skill · 2 MCP servers" in r.output and "  mcpServers: db, web" in r.output, r.output


def test_a_report_holding_values_of_any_type_is_read_whole_and_never_a_traceback(tmp_path: Path, monkeypatch):
    _claude_replaying(tmp_path, monkeypatch, {
        "provides": {"skills": [42, None, ["x"], True, {"name": 7}, {"other": 1}], "hooks": "not a list"},
        "manifest": {"file": 5, "errors": 3, "warnings": [{"code": 4, "path": ["a"], "message": 9}, "not a mapping"]},
        "contents": 5})
    kit = _plugin(tmp_path / "kit", "kit")
    rep = read_plugin(kit)
    assert rep["ok"] and rep["row"]["holds"] == "6 skills"
    [warn] = rep["findings"]                                       # the one finding the report's shapes hold
    assert warn.level == "warning" and warn.kind == "plugin-manifest" and warn.detail == '["a"]: 9'
    assert warn.file == "5"                                        # every field of a finding is text
    r = CliRunner().invoke(main, ["plugin", str(kit)])
    assert r.exit_code == 0 and r.exception is None, r.output
    assert '  skills: 42, null, ["x"], true, 7, {"other": 1}' in r.output, r.output
    for i, contents in enumerate(("text", {"a": 1}, 5, [5, None])):   # contents of any shape: no entry read from it
        (tmp_path / f"c{i}").mkdir()
        _claude_replaying(tmp_path / f"c{i}", monkeypatch, dict(GOOD, contents=contents))
        assert read_plugin(kit)["findings"] == [], contents        # the recorded warning sat in an entry of contents


def test_a_report_naming_no_parts_and_no_error_says_the_parts_were_not_read(tmp_path: Path, monkeypatch):
    _claude_replaying(tmp_path, monkeypatch, {"manifest": {"errors": [], "warnings": []}, "contents": []})
    rep = read_plugin(_plugin(tmp_path / "kit", "kit"))
    assert rep["ok"] and "parts" not in rep["row"] and "holds" not in rep["row"]   # never a plugin with no parts
    [unread] = rep["findings"]
    assert unread.kind == "plugin-not-read" and unread.level == "warning" and "claude update" in unread.fix
    r = CliRunner().invoke(main, ["plugin", str(tmp_path / "kit")])
    assert r.exit_code == 0 and "kit 1.0.0 — its parts unread" in r.output and "⚠ plugin-not-read" in r.output
