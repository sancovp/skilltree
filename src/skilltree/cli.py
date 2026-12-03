"""skilltree — the command line over the whole library: build, check, cohere, surface and search skill trees."""
from __future__ import annotations

from pathlib import Path
import tempfile

import click

from .materialize import materialize, node_skill_md
from .model import ManifestError, SkillTree, TreeNode
from .validate import validate
from .skill import Skill


class _Group(click.Group):
    """The command group: a file read as a tree's manifest that is not one is refused in one line naming it, exit 1,
    whichever command read it."""

    def invoke(self, ctx: click.Context):
        try:
            return super().invoke(ctx)
        except ManifestError as e:
            click.echo(f"✗ {e}", err=True)
            raise SystemExit(1)


@click.group(cls=_Group)
@click.version_option(package_name="agent-skilltree", message="skilltree %(version)s")
def main() -> None:
    """SkillTree — a nested tree of skill dirs wired by Read-breadcrumbs (validated)."""


@main.command(name="discover")
@click.argument("root", type=click.Path(exists=True, file_okay=False, path_type=Path))
def discover_cmd(root: Path) -> None:
    """Read the live filesystem and print the tree that is ACTUALLY there
    (every dir with a .claude/skills, nested by plain-dir path)."""
    from .cohere import discover
    from .model import skill_name

    tree = discover(root)

    def show(node, depth=0):
        click.echo("  " * depth + f"{skill_name(node)} ({node.kind})")
        for c in node.children:
            show(c, depth + 1)
    show(tree.root)


@main.command(name="cohere")
@click.argument("root", type=click.Path(exists=True, file_okay=False, path_type=Path))
def cohere_cmd(root: Path) -> None:
    """Report DECOHERENCE: how the on-disk tree drifted from its engineered shape
    (bare forest, stale breadcrumbs, coord drift, strays). Exit 1 if any drift —
    so a cron can notify on a non-zero exit."""
    from .cohere import cohere
    findings = cohere(root)
    if not findings:
        click.echo("✓ coherent — the tree shape and the breadcrumbs agree")
        return
    click.echo(f"⚠ {len(findings)} decoherence finding(s):")
    for f in findings:
        click.echo(f"  - {f}")
    raise SystemExit(1)


@main.command(name="emit")
@click.argument("root", type=click.Path(exists=True, file_okay=False, path_type=Path))
@click.option("--root-forest", is_flag=True, help="tree-ify a bare forest (synthesize + save a root)")
@click.option("--name", "forest_name", default=None, help="name for the synthesized root")
@click.option("--localize", is_flag=True,
              help="write breadcrumbs absolute for THIS machine (install time); default is portable")
def emit_cmd(root: Path, root_forest: bool, forest_name: str | None, localize: bool) -> None:
    """Re-cohere IN PLACE: reassign coords + rewrite breadcrumbs/index from the
    canonical shape (non-destructive). With --root-forest, root a bare forest.
    Breadcrumbs are portable (relative to each node's folder) unless --localize."""
    from .cohere import emit
    report = emit(root, root_forest=root_forest, forest_name=forest_name, localize=localize)
    if not report.get("ok"):
        click.echo(f"✗ {report.get('error')}")
        raise SystemExit(1)
    extra = " (synthesized root)" if report.get("synthesized_root") else ""
    moves = f", {report.get('moves')} moved" if report.get("moves") else ""
    restored = f", {report.get('restored')} placement link(s) restored" if report.get("restored") else ""
    click.echo(f"✓ emitted {report['nodes']} node(s) under {report['root']}{extra}{moves}{restored}")
    if report.get("journal"):
        click.echo(f"  journal: {report['journal']}  (reverse with `skilltree unemit`)")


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


@main.command(name="unemit")
@click.argument("root", type=click.Path(exists=True, file_okay=False, path_type=Path))
def unemit_cmd(root: Path) -> None:
    """Reverse the last journaled step — a tree-making `emit` or a `place`: replay `.emit-journal.json`
    backwards — move every relocated skill dir back, restore its SKILL.md and every file the step
    rewrote, drop what it created. Run it again to undo the step before. Lossless undo."""
    from .cohere import unemit
    rep = unemit(root)
    if not rep.get("ok"):
        click.echo(f"✗ {rep.get('error')}")
        raise SystemExit(1)
    click.echo(f"✓ reversed: {rep['moved_back']} dir(s) moved back, {rep['removed']} folder(s) the step made removed")


_DEFAULT_RULES = Path.home() / ".claude" / "rules"


@main.command(name="notify")
@click.argument("root", type=click.Path(exists=True, file_okay=False, path_type=Path))
@click.option("--rules-dir", type=click.Path(path_type=Path), default=None,
              help="where to write the managed rule (default ~/.claude/rules)")
@click.option("--remedy", default=None,
              help="custom remedy line printed under findings (e.g. for a read-only release skills folder)")
def notify_cmd(root: Path, rules_dir: Path | None, remedy: str | None) -> None:
    """One decoherence check → (re)write the self-managed `system_notifications`
    rule. READ-ONLY on the tree; only the rule file changes. Exit 1 on any drift."""
    from .cohere import write_notifications
    rep = write_notifications(root, rules_dir=rules_dir or _DEFAULT_RULES, remedy=remedy)
    state = "nominal" if rep["nominal"] else f"{rep['errors']} error(s), {rep['warnings']} warning(s)"
    wrote = "rewrote" if rep["changed"] else "unchanged"
    click.echo(f"[SKILLTREE] {state} — {wrote} {rep['path']}")
    raise SystemExit(0 if rep["nominal"] else 1)


@main.command(name="watch")
@click.argument("root", type=click.Path(exists=True, file_okay=False, path_type=Path))
@click.option("--rules-dir", type=click.Path(path_type=Path), default=None,
              help="where to write the managed rule (default ~/.claude/rules)")
@click.option("--interval", default=300, type=float, help="seconds between checks (default 300)")
@click.option("--once", is_flag=True, help="run a single check and exit (for testing)")
@click.option("--remedy", default=None,
              help="custom remedy line printed under findings (e.g. for a read-only release skills folder)")
def watch_cmd(root: Path, rules_dir: Path | None, interval: float, once: bool, remedy: str | None) -> None:
    """The decoherence cron: every --interval seconds, re-check the tree and refresh
    the `system_notifications` rule. Start as a background process. READ-ONLY on the
    tree (it only writes the rule); the FIX is agent-initiated via the skilltree skill."""
    from .cohere import watch
    rd = rules_dir or _DEFAULT_RULES
    click.echo(f"[SKILLTREE] watching {root} every {interval:.0f}s → {rd}")
    watch(root, rules_dir=rd, interval=interval, iterations=1 if once else None, remedy=remedy)


@main.command(name="tree")
@click.argument("root", type=click.Path(exists=True, file_okay=False, path_type=Path))
def tree_cmd(root: Path) -> None:
    """Show the coordinate tree on disk — every node with its `<coord>-<name>` address — read from the live
    filesystem as `discover` reads it, each node's kind taken from the manifest's node at the same coordinate where
    the root holds a `skilltree.json`, since the folders alone cannot say a node's kind."""
    from .cohere import discover
    from .model import SkillTree, assign_coords, skill_name
    root_node = discover(root).root
    kinds: dict[str, str] = {}
    if (root / "skilltree.json").is_file():
        canon = SkillTree.load(root / "skilltree.json")
        assign_coords(canon.root)
        kinds = {n.coord: n.kind for n in canon.nodes() if n.coord is not None}

    def show(node, depth: int = 0) -> None:
        click.echo("  " * depth + f"{skill_name(node)} ({kinds.get(node.coord, node.kind)})")
        for c in node.children:
            show(c, depth + 1)
    show(root_node)


@main.command(name="map")
@click.argument("folder", type=click.Path(exists=True, file_okay=False, path_type=Path))
@click.option("--write", is_flag=True, help="write CLAUDE.md into the folder (default: print to stdout)")
def map_cmd(folder: Path, write: bool) -> None:
    """Render a flat folder into ONE coordinate-addressed CLAUDE.md — a Folder Map + an
    addressable Index + branch summaries — for progressive disclosure (open a branch, descend
    to the coordinate you need). Uses skilltree's own coordinate scheme."""
    from .mapper import build_map, write_map
    if write:
        try:
            click.echo(f"wrote {write_map(folder)}")
        except ValueError as exc:
            click.echo(f"✗ {exc}")
            raise SystemExit(1)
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
    from .search import search_folder, DEFAULT_EXTS
    exts = (tuple(e if e.startswith(".") else "." + e for e in ext.split(",")) if ext
            else None if any(folder.rglob("SKILL.md")) else DEFAULT_EXTS)
    hits = search_folder(folder, query, scope_coord=scope_coord, exts=exts, limit=limit,
                         newest_only=not all_versions)
    where = f" in {scope_coord}" if scope_coord else ""
    if not hits:
        click.echo(f"(no matches{where} for: {query})")
        return
    click.echo(f"(top {len(hits)}{where} for: {query})\n")
    for i, h in enumerate(hits, 1):
        coord = f"[{h['coord']}] " if h["coord"] else ""
        desc = f" — {h['description']}" if h["description"] else ""
        click.echo(f"{i}. {coord}{h['name']}{desc}")
        click.echo(f"   {h['path']}")


@main.command(name="build")
@click.argument("manifest", type=click.Path(exists=True, dir_okay=False, path_type=Path))
@click.argument("root", type=click.Path(path_type=Path))
@click.option("--localize", is_flag=True,
              help="write breadcrumbs absolute for THIS machine; default is portable")
def build_cmd(manifest: Path, root: Path, localize: bool) -> None:
    """Materialize a SkillTree from a JSON MANIFEST into ROOT, then validate."""
    tree = SkillTree.load(manifest)
    materialize(tree, root, localize=localize)
    issues = validate(root)
    errors = [v for v in issues if v.severity == "error"]
    click.echo(f"built {len(tree.nodes())} nodes at {root}")
    for v in issues:
        click.echo(f"  {'✗' if v.severity == 'error' else '⚠'} [{v.where}] {v.message}")
    if errors:
        raise SystemExit(f"✗ INVALID — {len(errors)} error(s)")
    click.echo(f"✓ valid — root: Read {node_skill_md(root, tree.root.name)}")


@main.command(name="validate")
@click.argument("root", type=click.Path(exists=True, file_okay=False, path_type=Path))
def validate_cmd(root: Path) -> None:
    """Validate a materialized SkillTree at ROOT."""
    issues = validate(root)
    for v in issues:
        click.echo(f"  {'✗' if v.severity == 'error' else '⚠'} [{v.where}] {v.message}")
    if any(v.severity == "error" for v in issues):
        raise SystemExit("✗ INVALID")
    click.echo("✓ valid — every breadcrumb resolves.")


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
    click.echo(f"  journal: {rep['journal']}  (reverse with `skilltree unemit`)")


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
    removed = unproject(tree_root, target)
    click.echo(f"✓ retired {len(removed)} link(s) from {target}")


@main.command(name="detectors")
def detectors_cmd() -> None:
    """List the detectors installed: each kind, its table's heading and columns, and who speaks for it."""
    from .detect import detectors, heading_of, load_errors, who
    found = detectors()
    if not found:
        click.echo("(no detector installed — SkillTree knows skills only)")
    for d in found:
        cols = ", ".join(d.columns) or "—"
        click.echo(f"{d.kind}: ## {heading_of(d)} · columns: {cols} · by {who(d)}")
    for err in load_errors():
        click.echo(f"✗ could not load {err}")
    if load_errors():
        raise SystemExit(1)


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
    links = project(tree_root, target, policy=policy, link=link, node=node)
    click.echo(f"✓ projected {len(links)} link(s) ({policy}, {link}) into {target}")
    for p in links:
        click.echo(f"  - {p.name} -> {p.readlink()}")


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
