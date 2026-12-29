"""skilltree — the command line over the whole library: build, check, cohere, surface and search skill trees."""
from __future__ import annotations

from pathlib import Path
import tempfile

import click

from .materialize import materialize, node_skill_md
from .model import ManifestError, Refused, SkillTree, TreeNode, skill_name
from .validate import validate
from .skill import Skill


class _Group(click.Group):
    """The command group: a file read as a tree's manifest that is not one, and a place that holds what is someone's,
    are refused in one line naming it, exit 1, whichever command met it."""

    def invoke(self, ctx: click.Context):
        try:
            return super().invoke(ctx)
        except (ManifestError, Refused) as e:
            click.echo(f"✗ {e}", err=True)
            raise SystemExit(1)


@click.group(cls=_Group)
@click.version_option(package_name="agent-skilltree", message="skilltree %(version)s")
def main() -> None:
    """SkillTree — a nested tree of skill dirs wired by Read-breadcrumbs (validated)."""


def _show(node: TreeNode, depth: int = 0) -> None:
    """A node and everything beneath it, one line each: its identity and its kind."""
    click.echo("  " * depth + f"{skill_name(node)} ({node.kind})")
    for c in node.children:
        _show(c, depth + 1)


@main.command(name="discover")
@click.argument("root", type=click.Path(exists=True, file_okay=False, path_type=Path))
def discover_cmd(root: Path) -> None:
    """Read the live filesystem and print the tree that is ACTUALLY there
    (every dir with a .claude/skills, nested by plain-dir path)."""
    from .cohere import discover
    _show(discover(root).root)


@main.command(name="cohere")
@click.argument("root", type=click.Path(exists=True, file_okay=False, path_type=Path))
def cohere_cmd(root: Path) -> None:
    """Report DECOHERENCE: how the on-disk tree drifted from its engineered shape
    (bare forest, stale breadcrumbs, coord drift, strays). Exit 1 if any drift —
    so a cron can notify on a non-zero exit."""
    from .cohere import cohere
    findings = cohere(root)
    if not findings:
        click.echo("✓ coherent — the tree on disk matches its recorded shape")
        return
    click.echo(f"⚠ {len(findings)} decoherence finding(s):")
    for f in findings:
        click.echo(f"  - {f}")
    raise SystemExit(1)


def _before_sharing(said: str | None) -> None:
    """The last line of a command that wrote a tree with whole paths: what to do before it leaves this computer."""
    if said:
        click.echo(f"  ⚠ {said}")


@main.command(name="emit")
@click.argument("root", type=click.Path(exists=True, file_okay=False, path_type=Path))
@click.option("--root-forest", is_flag=True, help="tree-ify a bare forest (synthesize + save a root)")
@click.option("--name", "forest_name", default=None, help="name for the synthesized root")
@click.option("--localize", is_flag=True,
              help="write breadcrumbs absolute for THIS machine")
def emit_cmd(root: Path, root_forest: bool, forest_name: str | None, localize: bool) -> None:
    """Re-cohere IN PLACE: reassign coords + rewrite breadcrumbs/index from the
    canonical shape (non-destructive). With --root-forest, root a bare forest.
    Breadcrumbs keep the form the tree has; a tree made by --root-forest gets absolute ones, and `relink` writes them
    relative, for a tree that ships by copy."""
    from .cohere import emit, names_this_computer
    report = emit(root, root_forest=root_forest, forest_name=forest_name, localize=localize or root_forest)
    if not report.get("ok"):
        click.echo(f"✗ {report.get('error')}")
        raise SystemExit(1)
    extra = " (synthesized root)" if report.get("synthesized_root") else ""
    moves = f", {report.get('moves')} moved" if report.get("moves") else ""
    restored = f", {report.get('restored')} placement link(s) restored" if report.get("restored") else ""
    click.echo(f"✓ emitted {report['nodes']} node(s) under {report['root']}{extra}{moves}{restored}")
    for p in report["taken"]:
        click.echo(f"  took in the description written in {p}")
    for p in report["kept"]:
        click.echo(f"  ⚠ kept, since someone may have written in it: {p}")
    if report.get("journal"):
        click.echo(f"  journal: {report['journal']}  (reverse with `skilltree unemit`)")
    if root_forest:
        _before_sharing(names_this_computer(root))


@main.command(name="relink")
@click.argument("root", type=click.Path(exists=True, file_okay=False, path_type=Path))
@click.option("--localize", is_flag=True, help="absolute paths for THIS machine (install time)")
def relink_cmd(root: Path, localize: bool) -> None:
    """Rewrite only the breadcrumb paths, in place: portable (the shipped form, relative to
    each node's folder) or --localize (absolute, the install-time step). Nothing else moves."""
    from .cohere import relink
    report = relink(root, localize=localize)
    if not report.get("ok"):
        click.echo(f"✗ {report.get('error')}")
        raise SystemExit(1)
    form = "localized (absolute)" if localize else "portable (relative)"
    click.echo(f"✓ relinked {report['nodes']} node(s): {form}")
    for p in report["taken"]:
        click.echo(f"  took in the description written in {p}")
    for p in report["kept"]:
        click.echo(f"  ⚠ kept, since someone may have written in it: {p}")


@main.command(name="unemit")
@click.argument("root", type=click.Path(exists=True, file_okay=False, path_type=Path))
def unemit_cmd(root: Path) -> None:
    """Reverse the last journaled step — a tree-making `emit` or a `place`: replay `.emit-journal.json`
    backwards — move every relocated skill dir back, restore its SKILL.md and every file the step
    rewrote, drop what it created. Run it again to undo the step before. What you wrote or put there since the step is
    copied into ROOT/.skilltree-kept first."""
    from .cohere import unemit
    rep = unemit(root)
    if not rep.get("ok"):
        click.echo(f"✗ {rep.get('error')}")
        raise SystemExit(1)
    click.echo(f"✓ reversed: {rep['moved_back']} dir(s) moved back, {rep['removed']} folder(s) the step made removed")
    if rep["kept"]:
        click.echo(f"  ⚠ what was written there since the step is kept in {rep['kept_in']}: {', '.join(rep['kept'])}")


_DEFAULT_RULES = Path.home() / ".claude" / "rules"


def _refuse_mask(root: Path) -> None:
    """Refuse, in one line, a command that writes folders when `root` holds a mask."""
    from .cohere import refuse_mask
    if (refused := refuse_mask(root)):
        click.echo(f"✗ {refused}")
        raise SystemExit(1)


@main.command(name="notify")
@click.argument("root", required=False, type=click.Path(exists=True, file_okay=False, path_type=Path))
@click.option("--rules-dir", type=click.Path(path_type=Path), default=None,
              help="where to write the managed rule (default ~/.claude/rules)")
@click.option("--remedy", default=None,
              help="the line printed under findings: the procedure this installation runs to bring a folder's skills "
                   "under a tree (default: `skilltree mask <folder>`)")
@click.option("--every", type=click.Path(exists=True, file_okay=False, path_type=Path), default=None,
              help="also report every folder under this one whose skills no tree covers")
def notify_cmd(root: Path | None, rules_dir: Path | None, remedy: str | None, every: Path | None) -> None:
    """One decoherence check → (re)write the self-managed `system_notifications`
    rule. READ-ONLY on the tree; only the rule file changes. Exit 1 on any drift."""
    from .cohere import write_notifications
    if root is None and every is None:
        click.echo("✗ ROOT or --every is needed")
        raise SystemExit(1)
    rep = write_notifications(root, rules_dir=rules_dir or _DEFAULT_RULES, remedy=remedy, every=every)
    state = "nominal" if rep["nominal"] else f"{rep['errors']} error(s), {rep['warnings']} warning(s)"
    wrote = "rewrote" if rep["changed"] else "unchanged"
    click.echo(f"[SKILLTREE] {state} — {wrote} {rep['path']}")
    raise SystemExit(0 if rep["nominal"] else 1)


@main.command(name="watch")
@click.argument("root", required=False, type=click.Path(exists=True, file_okay=False, path_type=Path))
@click.option("--rules-dir", type=click.Path(path_type=Path), default=None,
              help="where to write the managed rule (default ~/.claude/rules)")
@click.option("--interval", default=300, type=float, help="seconds between checks (default 300)")
@click.option("--once", is_flag=True, help="run a single check and exit (for testing)")
@click.option("--remedy", default=None,
              help="the line printed under findings: the procedure this installation runs to bring a folder's skills "
                   "under a tree (default: `skilltree mask <folder>`)")
@click.option("--every", type=click.Path(exists=True, file_okay=False, path_type=Path), default=None,
              help="also report every folder under this one whose skills no tree covers")
def watch_cmd(root: Path | None, rules_dir: Path | None, interval: float, once: bool, remedy: str | None,
              every: Path | None) -> None:
    """The decoherence cron: every --interval seconds, re-check the tree and refresh
    the `system_notifications` rule. Start as a background process. READ-ONLY on the
    tree (it only writes the rule); the FIX is agent-initiated via the skilltree skill."""
    from .cohere import watch
    if root is None and every is None:
        click.echo("✗ ROOT or --every is needed")
        raise SystemExit(1)
    rd = rules_dir or _DEFAULT_RULES
    click.echo(f"[SKILLTREE] checking {root or every} once → {rd}" if once else f"[SKILLTREE] watching {root or every} every {interval:.0f}s → {rd}")
    watch(root, rules_dir=rd, interval=interval, iterations=1 if once else None, remedy=remedy, every=every)


@main.command(name="tree")
@click.argument("root", type=click.Path(exists=True, file_okay=False, path_type=Path))
def tree_cmd(root: Path) -> None:
    """Show the coordinate tree on disk — every node with its `<coord>-<name>` address — read from the live
    filesystem as `discover` reads it; where the root holds a `skilltree.json`, a folder it names is a node, and each node's
    kind is taken from the manifest's node of the same path of names, since the folders alone cannot say a node's kind. A
    mask shows its own tree."""
    from .cohere import discover
    from .mask import is_masked, load_mask
    from .model import placed
    if is_masked(root):
        _show(load_mask(root).root)
        return
    kinds: dict[Path, str] = {}
    if (root / "skilltree.json").is_file():
        kinds = {p.folder: p.node.kind for p in placed(SkillTree.load_written(root / "skilltree.json"), root)}

    def show(node, folder: Path, depth: int = 0) -> None:
        click.echo("  " * depth + f"{skill_name(node)} ({kinds.get(folder, node.kind)})")
        for c in node.children:
            show(c, folder / c.name, depth + 1)
    show(discover(root, nodes=frozenset(kinds)).root, root)


@main.command(name="map")
@click.argument("folder", type=click.Path(exists=True, file_okay=False, path_type=Path))
@click.option("--write", is_flag=True, help="write it into the folder's CLAUDE.md, between two marks; words of yours around them stay, a file with "
                                          "words between them is copied into FOLDER/.skilltree-kept first (default: print to stdout)")
def map_cmd(folder: Path, write: bool) -> None:
    """Render a flat folder into ONE coordinate-addressed CLAUDE.md — a Folder Map + an
    addressable Index + branch summaries — for progressive disclosure (open a branch, descend
    to the coordinate you need). Uses skilltree's own coordinate scheme."""
    from .mapper import build_map, write_map
    if write:
        import warnings
        try:
            with warnings.catch_warnings(record=True) as told:
                warnings.simplefilter("always")
                click.echo(f"wrote {write_map(folder)}")
        except ValueError as exc:
            click.echo(f"✗ {exc}")
            raise SystemExit(1)
        for w in told:
            click.echo(f"  ⚠ {w.message}")
    else:
        click.echo(build_map(folder))


@main.command(name="search")
@click.argument("folder", type=click.Path(exists=True, file_okay=False, path_type=Path))
@click.argument("query")
@click.option("--scope", "scope_coord", default=None,
              help="restrict to a coordinate subtree, e.g. 0.1 (when the folder carries skilltree coordinates)")
@click.option("--ext", default=None, help="comma-separated extensions (default: SKILL.md files when any, else .md,.txt,.mdx,.rst)")
@click.option("--limit", default=10, type=int)
@click.option("--all-versions", is_flag=True, help="answer every version of a skill, not only its newest")
def search_cmd(folder: Path, query: str, scope_coord: str | None, ext: str | None, limit: int,
               all_versions: bool) -> None:
    """FTS5/BM25 search over ANY folder: its skills when it holds any SKILL.md, else its text files
    (or the --ext files). `--scope` restricts to a coordinate subtree when names carry coordinates.
    A skill kept in several versions is answered by its newest unless --all-versions."""
    from .mask import is_masked
    from .search import search_folder, DEFAULT_EXTS
    exts = (tuple(e if e.startswith(".") else "." + e for e in ext.split(",")) if ext
            else None if is_masked(folder) or any(folder.rglob("SKILL.md")) else DEFAULT_EXTS)
    hits = search_folder(folder, query, scope_coord=scope_coord, exts=exts, limit=limit,
                         newest_only=not all_versions)
    where = f" in {scope_coord}" if scope_coord else ""
    if not hits:
        click.echo(f"(no matches{where} for: {query})")
        return
    click.echo(f"(top {len(hits)}{where} for: {query})\n")
    for i, h in enumerate(hits, 1):
        coord = f"[{h['coord']}] " if h["coord"] else ""
        desc = f" — {' '.join(h['description'].split())}" if h["description"] else ""
        click.echo(f"{i}. {coord}{h['name']}{desc}")
        click.echo(f"   {h['path']}")


@main.command(name="build")
@click.argument("manifest", type=click.Path(exists=True, dir_okay=False, path_type=Path))
@click.argument("root", type=click.Path(path_type=Path))
@click.option("--localize", is_flag=True, help="write breadcrumbs absolute for THIS machine: it does so anyway since 1.7.4")
@click.option("--keep-mine-beside", is_flag=True,
              help="go on over pages or a manifest changed since: each is copied into ROOT/.skilltree-kept first, and named")
def build_cmd(manifest: Path, root: Path, localize: bool, keep_mine_beside: bool) -> None:
    """Materialize a SkillTree from a JSON MANIFEST into ROOT, then validate. ROOT is a new or an empty folder, or one that
    holds a tree of SkillTree's and nothing else; any other is refused, and nothing in it is changed. A row a `fold` put in
    that tree and MANIFEST lacks is named, and the tree's own manifest, which holds it, kept in ROOT/.skilltree-kept.
    Breadcrumbs are absolute; `relink` writes them relative, for a tree that ships by copy."""
    tree = SkillTree.load(manifest)
    if tree.is_mask:
        click.echo(f"✗ {manifest} is a mask: a mask is shown by the plugin where its skills are and shipped as folders "
                   f"by `skilltree export <folder> <target>`, never built")
        raise SystemExit(1)
    import warnings
    from .rows import lead_on
    lead_on(tree, manifest.parent, root)
    try:
        with warnings.catch_warnings(record=True) as told:
            warnings.simplefilter("always")
            materialize(tree, root, localize=True, keep_changed=keep_mine_beside)
    except Refused:                             # the folder's matter, not the manifest's
        raise
    except ValueError as exc:                   # a row no table can draw: refused in a line, the root untouched
        raise ManifestError(manifest, str(exc)) from None
    issues = validate(root)
    errors = [v for v in issues if v.severity == "error"]
    click.echo(f"built {len(tree.nodes())} nodes at {root}")
    for w in told:
        click.echo(f"  ⚠ {w.message}")
    for v in issues:
        click.echo(f"  {'✗' if v.severity == 'error' else '⚠'} [{v.where}] {v.message}")
    if errors:
        raise SystemExit(f"✗ INVALID — {len(errors)} error(s)")
    click.echo(f"✓ valid — root: Read {node_skill_md(root, skill_name(tree.root))}")
    from .cohere import names_this_computer
    _before_sharing(names_this_computer(root))


@main.command(name="validate")
@click.argument("root", type=click.Path(exists=True, file_okay=False, path_type=Path))
def validate_cmd(root: Path) -> None:
    """Validate the tree at ROOT: a tree in folders, or a mask."""
    issues = validate(root)
    for v in issues:
        click.echo(f"  {'✗' if v.severity == 'error' else '⚠'} [{v.where}] {v.message}")
    if any(v.severity == "error" for v in issues):
        raise SystemExit("✗ INVALID")
    click.echo("✓ valid — every node loads, and every breadcrumb or pointer leads to its skill.")


@main.command(name="fold")
@click.argument("target", type=click.Path(exists=True, path_type=Path))
@click.option("--into", required=True, help="the node that holds the row (name or coord)")
@click.option("--tree", "tree_root", required=True,
              type=click.Path(exists=True, file_okay=False, path_type=Path),
              help="the materialized tree root (holds skilltree.json)")
@click.option("--kind", default=None,
              help="the row's kind: one a detector speaks for (see `skilltree detectors`); default: a plain pointer row")
@click.option("--what-for", default=None, help="the row's purpose text (default: the target skill's description)")
@click.option("--name", default=None, help="the row name (default: the target skill's frontmatter name)")
@click.option("--relative/--absolute", default=True,
              help="store the row's path relative to the node's skill folder (the default), or absolute for this machine")
def fold_cmd(target: Path, into: str, tree_root: Path, kind: str | None, what_for: str | None,
             name: str | None, relative: bool) -> None:
    """Add a pointer row for TARGET to a node's table (idempotent, one row per name).
    The manifest is updated and the node's SKILL.md regenerated."""
    from .model import PLAIN
    from .rows import add_row
    rep = add_row(target, into=into, tree_root=tree_root, kind=kind or PLAIN, what_for=what_for,
                  name=name, relative=relative)
    if not rep.get("ok"):
        click.echo(f"✗ {rep.get('error')}")
        raise SystemExit(1)
    verb = "updated" if rep["updated"] else "added"
    click.echo(f"✓ {verb} row {rep['row']['name']!r} on node {rep['node']!r} "
               f"({rep['rows']} row(s) of kind {rep['kind']})")
    for p in rep.get("taken") or ():
        click.echo(f"  took in the description written in {p}")
    for p in rep.get("kept") or ():
        click.echo(f"  ⚠ kept, since someone may have written in it: {p}")


@main.command(name="place")
@click.argument("skill", type=click.Path(exists=True, file_okay=False, path_type=Path))
@click.option("--into", required=True, help="the node the skill is placed under (name or coord)")
@click.option("--tree", "tree_root", required=True,
              type=click.Path(exists=True, file_okay=False, path_type=Path),
              help="the materialized tree root (holds skilltree.json)")
@click.option("--name", default=None, help="the node's name (default: the skill's frontmatter name)")
@click.option("--kind", default="skill", help="the node's kind when it is new: ac, cor, sc or skill")
@click.option("--description", default=None, help="the node's description (default: the skill's)")
@click.option("--localize", is_flag=True, help="write breadcrumbs absolute for THIS machine; default is portable")
def place_cmd(skill: Path, into: str, tree_root: Path, name: str | None, kind: str,
              description: str | None, localize: bool) -> None:
    """Place the skill folder SKILL under a node. A new name becomes a new child; a name the node has
    becomes the child's next version — the earlier kept on disk, the breadcrumb led to the newest.
    Journaled: `skilltree unemit` undoes it."""
    from .cohere import place
    rep = place(skill, into=into, tree_root=tree_root, name=name, kind=kind,
                description=description, localize=localize)
    if not rep.get("ok"):
        click.echo(f"✗ {rep.get('error')}")
        raise SystemExit(1)
    what = f"version {rep['version']} of" if rep.get("version") else "new node"
    click.echo(f"✓ placed {what} {rep['node']} under {rep['parent']}")
    for p in rep.get("taken") or ():
        click.echo(f"  took in the description written in {p}")
    for p in rep.get("kept") or ():
        click.echo(f"  ⚠ kept, since someone may have written in it: {p}")
    if rep.get("journal"):
        click.echo(f"  journal: {rep['journal']}  (reverse with `skilltree unemit`)")
    else:
        click.echo(f"  recorded in the mask as a pointer to {rep['path']}; nothing copied")


@main.command(name="adapt")
@click.argument("agent", type=click.Choice(["codex", "gemini"]))
@click.argument("root", type=click.Path(exists=True, file_okay=False, path_type=Path))
@click.argument("target", required=False, type=click.Path(file_okay=False, path_type=Path))
@click.option("--node", default=None, help="the node the agent stands at (name or coord; default the root)")
def adapt_cmd(agent: str, root: Path, target: Path | None, node: str | None) -> None:
    """Write the layer of a node into TARGET/.agents/skills for another coding agent: the node's skill and
    each child's, with how to descend under that agent. Codex's TARGET defaults to the node's own folder,
    where Codex is started; Gemini's is the folder Gemini reads, and is required."""
    from .adapters import adapter
    mod = adapter(agent)
    if agent == "gemini" and target is None:
        click.echo("✗ gemini needs TARGET: the folder Gemini reads its skills from")
        raise SystemExit(1)
    try:
        rep = mod.write(root, target, node)
    except ValueError as exc:
        click.echo(f"✗ {exc}")
        raise SystemExit(1)
    click.echo(f"✓ {agent}: layer of {rep['node']} written to {rep['folder']} ({len(rep['skills'])} skill(s))")
    for name in rep["skills"]:
        click.echo(f"  - {name}")
    for p in rep["kept"]:
        click.echo(f"  ⚠ kept, since someone may have written in it: {p}")
    if rep.get("start_in"):
        click.echo(f"  start Codex in {rep['start_in']}")


@main.command(name="position")
@click.argument("root", required=False, type=click.Path(exists=True, file_okay=False, path_type=Path))
@click.option("--node", default=None, help="the node whose map to write and show (name or coord; default the root)")
@click.option("--all", "every", is_flag=True, help="write the map of every node")
@click.option("--hook", is_flag=True, help="run as the position hook: read a PostToolUse event on stdin")
def position_cmd(root: Path | None, node: str | None, every: bool, hook: bool) -> None:
    """Write and show the positional map of a node: where it is, the path down to it, every top-level branch and
    the siblings at each level. With --hook it is the hook the plugin installs: after the agent Reads a node's
    SKILL.md, that node's map is rewritten and handed to the agent."""
    from .position import hook as run_hook, write_map, write_maps
    if hook:
        raise SystemExit(run_hook())
    if root is None:
        click.echo("✗ ROOT is needed unless --hook is given")
        raise SystemExit(1)
    from .mask import is_masked, load_mask, node_path
    if is_masked(root):                    # a mask's map is rendered, and nothing is written
        from .position import render
        tree = load_mask(root)
        hit = node_path(tree, node) if node else ([tree.root], None)
        if hit is None:
            click.echo(f"✗ no node {node!r} in the mask at {root}")
            raise SystemExit(1)
        click.echo(render(root, tree, hit[0], localize=True))
        return
    try:
        if every:
            made = write_maps(root)
            click.echo(f"✓ wrote every node's map ({len(made)} new)")
            return
        md = write_map(root, node)
    except ValueError as exc:
        click.echo(f"✗ {exc}")
        raise SystemExit(1)
    click.echo(Skill.read(md.parent).content)


@main.command(name="unproject")
@click.argument("tree_root", type=click.Path(exists=True, file_okay=False, path_type=Path))
@click.argument("target", type=click.Path(path_type=Path))
def unproject_cmd(tree_root: Path, target: Path) -> None:
    """Retire every placement of TREE_ROOT into TARGET: its links removed (never a real folder) and its ledger
    entries dropped, so `cohere` no longer asks for it back."""
    from .forest import unproject
    _refuse_mask(tree_root)
    removed = unproject(tree_root, target)
    click.echo(f"✓ retired {len(removed)} link(s) from {target}")


@main.command(name="detectors")
def detectors_cmd() -> None:
    """List the detectors installed: each kind, its table's heading and columns, and who speaks for it."""
    from .detect import detectors, heading_of, load_errors, who
    for d in detectors():
        cols = ", ".join(d.columns) or "—"
        click.echo(f"{d.kind}: ## {heading_of(d)} · columns: {cols} · by {who(d)}")
    if not detectors():                    # a source checkout not installed registers none, SkillTree's own included
        click.echo("(no detector installed — SkillTree's own is registered when its package is installed: "
                   "`pip install agent-skilltree`, or `pip install -e .` in a source checkout)")
    for err in load_errors():
        click.echo(f"✗ could not load {err}")
    if load_errors():
        raise SystemExit(1)


@main.command(name="plugin")
@click.argument("folder", type=click.Path(exists=True, file_okay=False, path_type=Path))
@click.option("--json", "as_json", is_flag=True, help="the row and the findings as JSON")
def plugin_cmd(folder: Path, as_json: bool) -> None:
    """Read the Claude Code plugin in FOLDER through Claude Code's own validator: its name, version and parts by kind,
    and every error and warning the validator gives. Exit 1 on an error, or when FOLDER holds no plugin."""
    import json as _json
    from dataclasses import asdict
    from .claude_plugin import part_name, read_plugin
    rep = read_plugin(folder)
    if as_json:
        click.echo(_json.dumps({"ok": rep["ok"], "row": rep["row"],
                                "findings": [asdict(p) for p in rep["findings"]]}, indent=2))
    else:
        row = rep["row"]
        if row is not None:
            click.echo(f"{row['name']} {row['version'] or '(no version)'} — {row.get('holds', 'its parts unread')}")
            for kind, items in (row.get("parts") or {}).items():
                if isinstance(items, dict):        # a kind given as a mapping is named by its keys
                    items = list(items)
                if isinstance(items, list) and items:
                    click.echo(f"  {kind}: {', '.join(part_name(i) for i in items)}")
        for p in rep["findings"]:
            click.echo(f"  {'✗' if p.level == 'error' else '⚠'} {p}")
    if not rep["ok"]:
        raise SystemExit(1)


@main.command(name="pack")
@click.argument("sources", nargs=-1, required=True, type=click.Path(exists=True, file_okay=False, path_type=Path))
@click.argument("target", type=click.Path(file_okay=False, path_type=Path))
@click.option("--name", default=None, help="the plugin's name (default: the manifest's, else TARGET's own)")
@click.option("--version", "version_", default=None, help="the plugin's version")
@click.option("--description", default=None, help="what the plugin is for, in a line")
@click.option("--author", default=None, help="who made it")
@click.option("--manifest", default=None, type=click.Path(exists=True, dir_okay=False, path_type=Path),
              help="a JSON file of `plugin.json`'s keys; each option above stands in place of its key")
@click.option("--parts", default=None, type=click.Path(exists=True, file_okay=False, path_type=Path),
              help="a folder whose files are put in the plugin beside its skills: a README.md, agents/, hooks/")
def pack_cmd(sources: tuple[Path, ...], target: Path, name: str | None, version_: str | None, description: str | None,
             author: str | None, manifest: Path | None, parts: Path | None) -> None:
    """Pack the skills or the tree in each of SOURCES into TARGET, a folder Claude Code installs as a plugin. A tree is
    listed as its root alone and walked down from it. What Claude Code's validator refuses is never written; a TARGET
    made before is made again, and a file there that this command did not write is kept."""
    import json as _json
    from .plugin_maker import make_plugin
    keys = {}
    if manifest is not None:
        try:
            keys = _json.loads(manifest.read_text(encoding="utf-8"))
        except ValueError as exc:
            keys = exc
        if not isinstance(keys, dict):
            raise SystemExit(f"✗ {manifest} is not a JSON object of plugin.json's keys")
    said = {"name": name, "version": version_, "description": description, "author": author}
    four = {k: v or keys.pop(k, None) for k, v in said.items()}
    [keys.pop(k, None) for k in said]
    rep = make_plugin(list(sources), target, name=four["name"] or target.resolve().name, version=four["version"],
                      description=four["description"], author=four["author"], fields=keys,
                      parts={p.name: p for p in sorted(parts.iterdir())} if parts else None)
    for p in rep["findings"]:
        click.echo(f"  {'✗' if p.level == 'error' else '⚠'} {p}")
    if not rep["ok"]:
        raise SystemExit(f"✗ {rep['error']}")
    click.echo(f"✓ packed {rep['name']} {rep['version']} — {len(rep['files'])} file(s) in {rep['plugin']}; Claude Code lists "
               f"{', '.join(rep['skills'])}")
    if rep["hidden"]:
        click.echo(f"  ⚠ files whose names begin with a dot are in it: {', '.join(rep['hidden'])}")
    if rep["kept"]:
        click.echo(f"  kept, not this command's: {', '.join(rep['kept'])}")


@main.command(name="project")
@click.argument("tree_root", type=click.Path(exists=True, file_okay=False, path_type=Path))
@click.argument("target", type=click.Path(path_type=Path))
@click.option("--policy", type=click.Choice(["progressive", "flat"]), default="progressive",
              help="progressive = root + first-layer branches; flat = a node's rows + the node")
@click.option("--link", type=click.Choice(["absolute", "relative"]), default="absolute")
@click.option("--node", default=None, help="(flat) the node to project (name or coord; default root)")
def project_cmd(tree_root: Path, target: Path, policy: str, link: str, node: str | None) -> None:
    """Project TREE_ROOT into TARGET (a skills dir) as symlinks — progressive
    disclosure, or a node's rows flat, each found as a top-level skill. Projecting is an install:
    TREE_ROOT's breadcrumbs are localized (absolute) for this machine first."""
    from .forest import project
    _refuse_mask(tree_root)
    try:
        links = project(tree_root, target, policy=policy, link=link, node=node)
    except ValueError as exc:
        click.echo(f"✗ {exc}", err=True)
        raise SystemExit(1)
    click.echo(f"✓ projected {len(links)} link(s) ({policy}, {link}) into {target}")
    for p in links:
        click.echo(f"  - {p.name} -> {p.readlink()}")


@main.command(name="mask")
@click.argument("folder", type=click.Path(exists=True, file_okay=False, path_type=Path))
@click.option("--name", default=None, help="the name the mask's root takes over two or more skills (default: the folder's)")
@click.option("--skills", multiple=True, type=click.Path(exists=True, file_okay=False, path_type=Path),
              help="a skills folder kept elsewhere than in a `.claude`, whose skills the mask takes in too")
@click.option("--dry-run", is_flag=True, help="print the tree the mask would be, and write nothing")
def mask_cmd(folder: Path, name: str | None, skills: tuple[Path, ...], dry_run: bool) -> None:
    """Lay the starting mask over FOLDER's skills where they are: FOLDER/skilltree-mask.json, every node a pointer to
    its skill. Nothing is moved, copied or written into any skill; `skilltree unmask` takes it away."""
    from .mask import mask
    rep = mask(folder, name=name, skills=skills, write=not dry_run)
    if not rep.get("ok"):
        click.echo(f"✗ {rep['error']}")
        raise SystemExit(1)
    if dry_run:
        _show(rep["tree"].root)
        click.echo(f"(nothing written: {rep['skills']} skill(s) would be masked by {rep['path']})")
        return
    click.echo(f"✓ masked {rep['skills']} skill(s) under {rep['root']} ({rep['nodes']} node(s)) — {rep['path']}")
    click.echo(f"  arrange it with `skilltree place <skill> --into <node> --tree {folder}`; "
               f"`skilltree view {folder}` shows what Claude Code is shown")


@main.command(name="unmask")
@click.argument("folder", type=click.Path(exists=True, file_okay=False, path_type=Path))
def unmask_cmd(folder: Path) -> None:
    """Remove FOLDER's mask; nothing else was written, so nothing else changes."""
    from .mask import unmask
    rep = unmask(folder)
    if not rep.get("ok"):
        click.echo(f"✗ {rep['error']}")
        raise SystemExit(1)
    click.echo(f"✓ unmasked — removed {rep['path']}")


@main.command(name="view")
@click.argument("folder", type=click.Path(exists=True, file_okay=False, path_type=Path))
@click.option("--json", "as_json", is_flag=True, help="the whole answer as JSON, as the plugin's mod reads it")
@click.option("--mask", "extra", multiple=True, help="a mask beyond those found by walking up (a file or its folder)")
@click.option("--also", multiple=True, help="a folder whose skills Claude Code added after the session's start")
@click.option("--remedy", default=None, help="the line that brings an unmasked folder under a tree (default: `skilltree mask <folder>`)")
def view_cmd(folder: Path, as_json: bool, extra: tuple[str, ...], also: tuple[str, ...], remedy: str | None) -> None:
    """The list of skills for a session standing at FOLDER: every covering mask's top layer, the names the masks
    cover, and a line for each folder of listed skills no tree covers."""
    import json as _json
    from .mask import view
    rep = view(folder, extra=extra, also=also, remedy=remedy)
    if as_json:
        click.echo(_json.dumps(rep, indent=2))
        return
    click.echo(rep["text"] or "(no mask over this folder)")
    if rep["covered"]:
        click.echo(f"\n(in place of: {', '.join(rep['covered'])})")
    for u in rep["unmasked"]:
        click.echo(u["line"])


@main.command(name="listing")
@click.argument("folder", type=click.Path(exists=True, file_okay=False, path_type=Path))
@click.option("--mask", "extra", multiple=True, help="a mask beyond those found by walking up (a file or its folder)")
@click.option("--also", multiple=True, help="a folder beyond FOLDER the agent's skills come from")
@click.option("--remedy", default=None, help="the line that brings an unmasked folder under a tree (default: `skilltree mask <folder>`)")
def listing_cmd(folder: Path, extra: tuple[str, ...], also: tuple[str, ...], remedy: str | None) -> None:
    """The list of skills any program shows an agent standing at FOLDER, seen through the masks. Reads the skills the
    program would show on standard input, a JSON list of objects with a `name` and, where known, a `path`; prints the
    entries to show in their place, as JSON: each skill no mask covers as given, each mask's top layer where its first
    skill stood (`node` true, entered by `skilltree enter`), and a `note` after a folder's skills no tree covers."""
    import json as _json
    import sys
    from .mask import listing
    try:
        skills = _json.load(sys.stdin)
        if not isinstance(skills, list) or not all(isinstance(s, dict) and "name" in s for s in skills):
            raise ValueError("not a list of objects each with a `name`")
    except ValueError as exc:
        click.echo(f"✗ standard input is not a JSON list of skills: {exc}", err=True)
        raise SystemExit(1)
    click.echo(_json.dumps(listing(skills, folder, extra=extra, also=also, remedy=remedy), indent=2))


@main.command(name="enter")
@click.argument("node")
@click.option("--tree", "tree", required=True, type=click.Path(exists=True, file_okay=False, path_type=Path),
              help="the mask's folder, or a session's folder whose masks are found by walking up")
@click.option("--mask", "extra", multiple=True, help="a mask beyond those found by walking up (a file or its folder)")
@click.option("--also", multiple=True, help="a folder whose skills Claude Code added after the session's start")
@click.option("--tool", default="Skill", help="the tool by which the agent reading the page enters a node (default: Skill)")
@click.option("--shell", is_flag=True, help="the agent enters a node by running this command: the page says so")
def enter_cmd(node: str, tree: Path, extra: tuple[str, ...], also: tuple[str, ...], tool: str, shell: bool) -> None:
    """The page for entering NODE of a mask: its skill's body, read where it lives, its rows, its children and its
    positional map — what the plugin's mod answers a Skill call for the node with."""
    from .mask import enter
    page = enter(node, tree=tree, extra=extra, also=also, tool=None if shell else tool)
    if page is None:
        click.echo(f"✗ no mask over {tree} holds a node {node!r}")
        raise SystemExit(1)
    click.echo(page, nl=False)


@main.command(name="export")
@click.argument("folder", type=click.Path(exists=True, file_okay=False, path_type=Path))
@click.argument("target", type=click.Path(file_okay=False, path_type=Path))
def export_cmd(folder: Path, target: Path) -> None:
    """Write FOLDER's mask as a tree of folders in TARGET — every skill copied, every breadcrumb and map written —
    then validate it: the form a reader with no mod (Codex, Gemini, Claude Code without the plugin) walks. Its paths are
    absolute: `relink` writes them relative, for a tree that ships by copy, and `relink --localize` for its new place."""
    from .mask import export
    rep = export(folder, target)
    if rep.get("error"):
        click.echo(f"✗ {rep['error']}")
        raise SystemExit(1)
    for v in rep["violations"]:
        click.echo(f"  {v}")
    if not rep["ok"]:
        raise SystemExit(f"✗ exported {rep['nodes']} node(s) to {rep['target']}, INVALID")
    click.echo(f"✓ exported {rep['nodes']} node(s) to {rep['target']} — valid as a tree of folders")
    _before_sharing(rep["before_sharing"])


@main.command()
def demo() -> None:
    """Build a breadcrumb tree, walk it by Read, validate, then break a breadcrumb."""
    tree = SkillTree(TreeNode("cc-skill-tree", "sc", description="root of the cognition skill tree", children=[
        TreeNode("debug", "cor", description="how to debug", children=[
            TreeNode("symptom-attn", "ac", description="attend to the symptom"),
        ]),
        TreeNode("explain", "cor", description="how to explain", children=[
            TreeNode("simplify-attn", "ac", description="attend to the simplest form"),
        ]),
    ]))
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp) / "cc_tree_test"
        materialize(tree, root)

        click.echo("══ 1. only the ROOT auto-loads; everything else is reached by the Read tool ══")
        rootmd = node_skill_md(root, "cc-skill-tree")
        click.echo(f"  auto-loaded: {rootmd}")
        click.echo("  ── its body (the breadcrumbs) ──")
        click.echo("\n".join("    " + l for l in Skill.read(rootmd.parent).body.splitlines() if l.strip()))

        click.echo("\n══ 2. follow a breadcrumb down to a leaf ══")
        debugmd = node_skill_md(root / "debug", "debug")
        leafmd = node_skill_md(root / "debug" / "symptom-attn", "symptom-attn")
        click.echo(f"  Read {debugmd}  → then → Read {leafmd}")

        click.echo("\n══ 3. validate (the harness) ══")
        click.echo(f"  {'✓ valid' if not validate(root) else 'issues:'}")
        for v in validate(root):
            click.echo(f"    {v.severity}: [{v.where}] {v.message}")

        click.echo("\n══ 4. corrupt a breadcrumb (rename a child dir); substrate stays silent ══")
        (root / "debug" / "symptom-attn").rename(root / "debug" / "renamed-away")
        for v in validate(root):
            click.echo(f"    ✗ [{v.where}] {v.message}")


if __name__ == "__main__":
    main()
