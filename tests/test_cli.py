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
    assert r.exit_code == 0 and "no detector installed" in r.output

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
    assert r.exit_code == 0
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
