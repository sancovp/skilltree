"""CLI and site tests: every `skilltree` command (including `demo`) through click's runner, plus stylesheet hygiene."""
from __future__ import annotations

import re
from pathlib import Path

from click.testing import CliRunner

from skilltree import SkillTree, TreeNode, materialize
from skilltree.cli import main


def _flat(root: Path, names=("alpha", "beta")) -> Path:
    cs = root / ".claude" / "skills"
    for n in names:
        (cs / n).mkdir(parents=True)
        (cs / n / "SKILL.md").write_text(f"---\nname: {n}\ndescription: the {n} skill\n---\n\nbody {n}\n")
    return root


def test_cli_first_use_lifecycle_and_relink(tmp_path: Path):
    runner = CliRunner()
    proj = _flat(tmp_path / "proj", ("deploy", "rollback"))

    r = runner.invoke(main, ["cohere", str(proj)])
    assert r.exit_code == 1 and "bare_forest" in r.output

    r = runner.invoke(main, ["emit", str(proj), "--root-forest", "--name", "proj"])
    assert r.exit_code == 0 and "emitted 3 node(s)" in r.output

    r = runner.invoke(main, ["cohere", str(proj)])
    assert r.exit_code == 0 and "coherent" in r.output

    r = runner.invoke(main, ["tree", str(proj)])
    assert r.exit_code == 0 and "0-proj" in r.output and "0.1-deploy" in r.output

    r = runner.invoke(main, ["discover", str(proj)])
    assert r.exit_code == 0 and "0-proj" in r.output

    r = runner.invoke(main, ["validate", str(proj)])
    assert r.exit_code == 0 and "valid" in r.output

    r = runner.invoke(main, ["search", str(proj), "deploy", "--scope", "0.1"])
    assert r.exit_code == 0 and "deploy" in r.output

    r = runner.invoke(main, ["relink", str(proj), "--localize"])
    assert r.exit_code == 0 and "localized" in r.output
    r = runner.invoke(main, ["relink", str(proj)])
    assert r.exit_code == 0 and "portable" in r.output

    r = runner.invoke(main, ["unemit", str(proj)])
    assert r.exit_code == 0 and "reversed" in r.output

    r = runner.invoke(main, ["cohere", str(proj)])
    assert r.exit_code == 1 and "bare_forest" in r.output


def test_cli_tree_shows_each_node_kind_as_the_manifest_records_it(tmp_path: Path):
    # the README's Python tree: a skill chain over two chains of reasoning; `discover` reads the folders alone and says
    # `skill`, while `tree` takes each node's kind from the manifest beside the tree
    tree = SkillTree(TreeNode("root", "sc", children=[TreeNode("debug", "cor"), TreeNode("explain", "cor")]))
    materialize(tree, tmp_path / "out", coords=True)
    r = CliRunner().invoke(main, ["tree", str(tmp_path / "out")])
    assert r.exit_code == 0, r.output
    assert r.output.splitlines() == ["0-root (sc)", "  0.1-debug (cor)", "  0.2-explain (cor)"], r.output
    r = CliRunner().invoke(main, ["tree", str(_flat(tmp_path / "flat"))])
    assert r.exit_code == 0 and "(skill)" in r.output, r.output   # no manifest: the kinds `discover` reads


def test_cli_build_validate_fold_detectors_and_project(tmp_path: Path):
    runner = CliRunner()
    src = tmp_path / "src-tree"
    materialize(SkillTree(TreeNode("root", "sc", children=[TreeNode("branch", "cor")])), src, coords=True)
    built = tmp_path / "built"

    r = runner.invoke(main, ["build", str(src / "skilltree.json"), str(built)])
    assert r.exit_code == 0 and "valid" in r.output

    fw = tmp_path / "my-fw"
    fw.mkdir()
    (fw / "SKILL.md").write_text("---\nname: my-fw\ndescription: a framework skill\n---\nbody\n")
    r = runner.invoke(main, ["fold", str(fw), "--into", "branch", "--tree", str(built)])
    assert r.exit_code == 0 and "added row 'my-fw'" in r.output

    r = runner.invoke(main, ["detectors"])
    assert r.exit_code == 0 and "claude-code-plugin: ## Claude Code plugins" in r.output   # the one SkillTree ships

    out_prog = tmp_path / "surf-prog"
    r = runner.invoke(main, ["project", str(built), str(out_prog), "--policy", "progressive"])
    assert r.exit_code == 0 and "projected 2 link(s)" in r.output

    out_flat = tmp_path / "surf-flat"
    r = runner.invoke(main, ["project", str(built), str(out_flat), "--policy", "flat", "--node", "branch"])
    assert r.exit_code == 0 and "my-fw" in r.output

    # corrupt the built tree and verify validate exits non-zero
    (built / "branch" / ".claude" / "skills" / "0.1-branch" / "SKILL.md").unlink()
    r = runner.invoke(main, ["validate", str(built)])
    assert r.exit_code != 0 and "INVALID" in r.output


def test_cli_notify_watch_remedy_and_map_refusal(tmp_path: Path):
    runner = CliRunner()
    proj = _flat(tmp_path / "proj", ("a", "b"))
    rules = tmp_path / "rules"
    remedy = "Run `skilltree emit <release>` in a new release."

    r = runner.invoke(main, ["notify", str(proj), "--rules-dir", str(rules), "--remedy", remedy])
    assert r.exit_code == 1
    assert remedy in (rules / "00-system-notifications.md").read_text()

    r = runner.invoke(main, ["watch", str(proj), "--rules-dir", str(rules), "--once", "--remedy", remedy])
    assert r.exit_code == 0 and "once" in r.output and "every" not in r.output
    assert remedy in (rules / "00-system-notifications.md").read_text()

    # map prints stdout, writes to a plain folder, and refuses a loaded .claude/skills folder
    r = runner.invoke(main, ["map", str(proj / ".claude" / "skills")])
    assert r.exit_code == 0 and "Folder Map" in r.output

    r = runner.invoke(main, ["map", str(proj / ".claude" / "skills"), "--write"])
    assert r.exit_code == 1 and "loaded skills folder" in r.output
    assert not (proj / ".claude" / "skills" / "CLAUDE.md").exists()

    plain = tmp_path / "plain"
    (plain / "one").mkdir(parents=True)
    (plain / "one" / "SKILL.md").write_text("---\nname: one\ndescription: first\n---\nb\n")
    r = runner.invoke(main, ["map", str(plain), "--write"])
    assert r.exit_code == 0 and (plain / "CLAUDE.md").is_file()


def test_cli_demo_runs_and_catches_corruption():
    runner = CliRunner()
    r = runner.invoke(main, ["demo"])
    assert r.exit_code == 0
    assert "valid" in r.output and "dead breadcrumb" in r.output


def test_site_stylesheet_has_no_unused_or_missing_page_classes():
    """site/style.css drops unused rules (.glyph-band, .proof-grid, .btn-gold, .legacy, .bb, .finalcta, .install,
    .sec-head, .sec-title) and defines rules for .checklist and .cta-band used by site/index.html."""
    site = Path(__file__).resolve().parent.parent / "site"
    css = (site / "style.css").read_text(encoding="utf-8")
    for dead in (".glyph-band", ".proof-grid", ".sec-head", ".sec-title", ".finalcta", ".install",
                 ".btn-gold", "h2.legacy", ".pbody .bb"):
        assert dead not in css, f"unused CSS rule still present: {dead}"
    for needed in (".checklist", ".cta-band"):
        assert re.search(rf"{re.escape(needed)}\b", css), f"missing CSS rule for page class: {needed}"


def test_cli_a_manifest_with_no_skilltree_key_is_refused_in_a_line_by_tree_cohere_and_validate(tmp_path: Path):
    proj = _flat(tmp_path / "proj", ("deploy", "rollback"))
    runner = CliRunner()
    assert runner.invoke(main, ["emit", str(proj), "--root-forest", "--name", "proj"]).exit_code == 0
    manifest = proj / "skilltree.json"
    manifest.write_text('{"tree": {"name": "proj"}}')                 # JSON, but no `skilltree` key
    for cmd in ("tree", "cohere", "validate"):
        r = runner.invoke(main, [cmd, str(proj)])
        assert r.exit_code == 1, (cmd, r.output)
        assert "Traceback" not in r.output and not isinstance(r.exception, KeyError), (cmd, r.output)
        assert str(manifest) in r.output and "no `skilltree` key" in r.output, (cmd, r.output)


def test_cli_emit_root_forest_on_one_skill_names_no_synthesized_root(tmp_path: Path):
    proj = _flat(tmp_path / "solo", ("deploy",))
    r = CliRunner().invoke(main, ["emit", str(proj), "--root-forest", "--name", "solo"])
    assert r.exit_code == 0, r.output
    assert "emitted 1 node(s) under 0-deploy" in r.output
    assert "synthesized root" not in r.output
    many = _flat(tmp_path / "pair", ("deploy", "rollback"))             # two skills: a root is made, and said
    r = CliRunner().invoke(main, ["emit", str(many), "--root-forest", "--name", "pair"])
    assert r.exit_code == 0 and "under 0-pair (synthesized root)" in r.output, r.output


def test_cli_a_manifest_not_json_or_not_a_tree_is_refused_in_a_line_by_tree_cohere_and_validate(tmp_path: Path):
    proj = _flat(tmp_path / "proj", ("deploy", "rollback"))
    runner = CliRunner()
    assert runner.invoke(main, ["emit", str(proj), "--root-forest", "--name", "proj"]).exit_code == 0
    manifest = proj / "skilltree.json"
    for text, said in (("{not json", "it is not JSON"),                      # not JSON at all
                       ('{"skilltree": 5}', "its `skilltree` value is not a mapping"),
                       ('{"skilltree": {"children": [3]}}', "a node is not in a tree's shape")):
        manifest.write_text(text)
        for cmd in ("tree", "cohere", "validate"):
            r = runner.invoke(main, [cmd, str(proj)])
            assert r.exit_code == 1 and "Traceback" not in r.output, (text, cmd, r.output)
            assert str(manifest) in r.output and said in r.output, (text, cmd, r.output)


def test_cli_emit_refuses_a_row_with_no_skill_path_naming_it_and_its_node(tmp_path: Path):
    proj = _flat(tmp_path / "proj", ("deploy", "rollback"))
    runner = CliRunner()
    assert runner.invoke(main, ["emit", str(proj), "--root-forest", "--name", "proj"]).exit_code == 0
    manifest = proj / "skilltree.json"
    data = __import__("json").loads(manifest.read_text())
    data["skilltree"]["frameworks"] = [{"name": "old", "what_for": "", "chapter_path": "chapters/old.md"}]
    manifest.write_text(__import__("json").dumps(data))           # a row of an older shape, by hand
    before = manifest.read_bytes()
    r = runner.invoke(main, ["emit", str(proj)])
    assert r.exit_code == 1, r.output
    assert "Traceback" not in r.output and "'old'" in r.output and "'0-proj'" in r.output and "skill_path" in r.output
    assert manifest.read_bytes() == before                         # refused before anything is written


def test_cli_build_and_export_refuse_a_row_with_no_skill_path_in_a_line_removing_nothing(tmp_path: Path):
    import json
    proj = _flat(tmp_path / "proj", ("deploy", "rollback"))
    runner = CliRunner()
    assert runner.invoke(main, ["emit", str(proj), "--root-forest", "--name", "proj"]).exit_code == 0
    manifest = tmp_path / "old.json"
    data = json.loads((proj / "skilltree.json").read_text())
    data["skilltree"]["frameworks"] = [{"name": "old", "what_for": "", "chapter_path": "chapters/old.md"}]
    manifest.write_text(json.dumps(data))                          # a row of an older shape, by hand
    built = tmp_path / "built"
    assert runner.invoke(main, ["build", str(proj / "skilltree.json"), str(built)]).exit_code == 0
    before = sorted(str(p.relative_to(built)) for p in built.rglob("*"))
    r = runner.invoke(main, ["build", str(manifest), str(built)])
    assert r.exit_code == 1 and "Traceback" not in r.output, r.output
    assert str(manifest) in r.output and "'old'" in r.output and "skill_path" in r.output
    assert sorted(str(p.relative_to(built)) for p in built.rglob("*")) == before   # the tree there not removed
    masked = _flat(tmp_path / "masked", ("alpha",))
    assert runner.invoke(main, ["mask", str(masked)]).exit_code == 0
    md = json.loads((masked / "skilltree-mask.json").read_text())
    md["skilltree"]["frameworks"] = [{"name": "old", "what_for": ""}]
    (masked / "skilltree-mask.json").write_text(json.dumps(md))
    r = runner.invoke(main, ["export", str(masked), str(tmp_path / "out")])
    assert r.exit_code == 1 and "Traceback" not in r.output and "'old'" in r.output and "skill_path" in r.output, r.output


def test_cli_detectors_says_when_none_is_installed(monkeypatch):
    import skilltree.detect as detect
    monkeypatch.setattr(detect, "detectors", lambda: [])             # a source checkout not installed
    r = CliRunner().invoke(main, ["detectors"])
    assert r.exit_code == 0 and "no detector installed" in r.output and "pip install" in r.output, r.output


def test_cli_a_path_that_is_not_text_is_refused_in_a_line_by_load_and_validate(tmp_path: Path):
    import json
    runner = CliRunner()
    odd = tmp_path / "odd"
    odd.mkdir()
    (odd / "skilltree.json").write_text(json.dumps({"skilltree": {"name": "x", "kind": "sc", "skill_src": 123}}))
    r = runner.invoke(main, ["tree", str(odd)])
    assert r.exit_code == 1 and "Traceback" not in r.output and "skilltree.json" in r.output, r.output
    proj = _flat(tmp_path / "proj", ("deploy", "rollback"))
    assert runner.invoke(main, ["emit", str(proj), "--root-forest", "--name", "proj"]).exit_code == 0
    fw = tmp_path / "old"
    fw.mkdir()
    (fw / "SKILL.md").write_text("---\nname: old\ndescription: an older framework\n---\nbody\n")
    assert runner.invoke(main, ["fold", str(fw), "--into", "0", "--tree", str(proj)]).exit_code == 0
    data = json.loads((proj / "skilltree.json").read_text())
    data["skilltree"]["frameworks"][0]["skill_path"] = None         # its table written, its path then nulled
    (proj / "skilltree.json").write_text(json.dumps(data))
    r = runner.invoke(main, ["validate", str(proj)])
    assert r.exit_code == 1 and "Traceback" not in r.output and not isinstance(r.exception, TypeError), r.output
    assert "'old'" in r.output and "holds no `skill_path`" in r.output, r.output


def test_cli_a_row_name_that_is_not_text_is_written_as_text_and_refused_by_validate(tmp_path: Path):
    import json
    runner = CliRunner()
    proj = _flat(tmp_path / "proj", ("deploy", "rollback"))
    assert runner.invoke(main, ["emit", str(proj), "--root-forest", "--name", "proj"]).exit_code == 0
    fw = tmp_path / "old"
    fw.mkdir()
    (fw / "SKILL.md").write_text("---\nname: old\ndescription: an older framework\n---\nbody\n")
    assert runner.invoke(main, ["fold", str(fw), "--into", "0", "--tree", str(proj)]).exit_code == 0
    for i, odd in enumerate((123, None)):                            # a name that is a number, and no name at all
        data = json.loads((proj / "skilltree.json").read_text())
        row = data["skilltree"]["frameworks"][0]
        row.pop("name", None) if odd is None else row.update(name=odd)
        (proj / "skilltree.json").write_text(json.dumps(data))
        r = runner.invoke(main, ["emit", str(proj)])
        assert r.exception is None or isinstance(r.exception, SystemExit), r.output   # written, never a traceback
        r = runner.invoke(main, ["build", str(proj / "skilltree.json"), str(tmp_path / f"built{i}")])
        assert r.exit_code == 1 and (r.exception is None or isinstance(r.exception, SystemExit)), r.output
        assert "Traceback" not in r.output, r.output
        r = runner.invoke(main, ["validate", str(proj)])
        assert r.exit_code == 1 and "a row's name is one path segment" in r.output, r.output
