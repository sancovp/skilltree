# Coherence — discover, cohere, emit, unemit, relink, the notice

REFERENCE DETAIL — READ when its topic is the active task; NOT deprecated, NOT skippable

Details `DESIGN.md` §3. The versions that change this file are in `the-versions.md`: 0.4.2 (its frontmatter through
`materialize._front`), 0.5.0 (`discover` asking each detector, and one table per kind in the generated tail), 0.6.0 (`extra_node` reported, no strays from
`emit`, the identity parser from the model, the notice's remedy fitted to the installation), 1.0.0 (the positional map
and restoring projections).

## The design of this group

One module carries the whole maintenance loop, because every part of it reads and writes the same three things: the
disk as it is, the manifest as it should be, and each node's generated tail.

**Reality.** `discover` reads the folders alone. A folder is a node when it holds `.claude/skills/`; its children are
its plain sub-folders that are nodes. Where a folder's skills folder holds one skill, or there is real nesting below
it, that folder owns its subtree, its best-coordinated skill being the node and any other skill there a stray; where
a skills folder holds many skills and nothing nests below it, every skill is its own node — a flat forest — whatever
coordinates some of them carry. More than one top node is wrapped in a synthesized root, so the answer is a tree.

**Drift.** `cohere` with no manifest reports a bare forest (an error) when the folder's skills have no single root —
two or more top skills, or none — and, when its skills carry no coordinates, that they are uncoordinated (a warning); a
folder holding one skill is a tree of one. With a manifest, it reassigns the coordinates the manifest implies and, at each node, reports what the
disk says otherwise: missing, present under another coordinate, a branch's breadcrumbs naming other children than it
has, a stray skill in its skills folder, and a node folder on disk the manifest does not hold.

**Repair.** `emit` rewrites in place. Each node's `SKILL.md` keeps its hand-written body — everything above the first
generated heading (`## Index summary` or a row table's heading) — and gets a fresh frontmatter, written by
`materialize._front` like every node's, and a fresh tail. When the
folder is a bare forest and rooting it is asked for, the forest is discovered, a root synthesized, and each skill folder
moved whole into its node's folder (a symlinked skill copied from what it points at and the link dropped); every act is
journaled, and `unemit` replays the journal backwards to the exact prior state. `relink` rewrites only the breadcrumb
paths, matching each breadcrumb line by its child's identity and kind.

**The notice.** `write_notifications` renders `cohere`'s findings into one rule file, `00-system-notifications.md` (a
name that sorts first in a rules folder), headed as managed by SkillTree and not to be edited: errors first, then
warnings, each with its badge, then how to fix them; or that the tree is nominal. It writes only when the text changed.
`watch` repeats it on an interval, bounded for tests. Neither writes to the tree.

## `src/skilltree/cohere.py` — 511 lines

Imported by `tome.py` (frontmatter and the single-node rewrite), `forest.py` (`relink`), `__init__.py` and the command
line. It imports only the model.

| lines | what it is | what it does | called by | calls |
|---|---|---|---|---|
| 1-18 | the module's docstring | discover, cohere and emit, and the no-bare-forest law | — | — |
| 19-43 | imports and the patterns | the one frontmatter writer and its reader, imported from `materialize`; folders never nodes (`.claude`, `kb`, caches, `.git`, `node_modules`, `.aios.src`); a coordinate-prefixed identity; the generated tail from its first heading to the end; a breadcrumb's path; the breadcrumb line | every function below | `materialize._front`, `materialize._read_scalar` |
| 44-60 | `_parse_ident` and `_front` | splits `0.1.2-name` into coordinate and name; reads a `SKILL.md`'s frontmatter lines, each value through `_read_scalar` | `_discover_node`, `cohere`, `tome.fold` | — |
| 61-79 | `_skills_dir`, `_skill_dirs_in`, `_child_dirs` | where a folder keeps its skills (`<.claude>/skills` for a `.claude` folder itself); the skill folders in it; its sub-folders that are nodes | `_discover_node` | — |
| 80-121 | `_discover_node` | rebuilds the node or nodes rooted at a folder, and the strays sharing a skills folder, by the owning rule above | `discover`, `cohere` | `_skill_dirs_in`, `_child_dirs`, `_parse_ident`, `_front` |
| 122-135 | `discover` | the tree on disk, a forest wrapped in a synthesized `sc` root | `cohere`, `emit`, `cli discover_cmd`, `cli tree_cmd` | `_discover_node` |
| 136-156 | `Finding` and `_node_dir` | one drift finding (kind, coordinate, name, detail); a node's folder from its path of names | `cohere`, the notice | — |
| 157-220 | `cohere` | the drift report: with no manifest, a bare forest when the folder's skills have no single root, and uncoordinated skills; with one, every drift against it | `write_notifications`, `cli cohere_cmd`, the tests | `discover`, `SkillTree.load`, `assign_coords`, `_discover_node` |
| 221-265 | `_rewrite_node_md` | one node's `SKILL.md` rewritten: the body kept (or carried from its source, or a stub), the description coordinate-prefixed, the index summary and descend block for a branch, the node's row table | `emit`, `tome.fold` | `compose_summary`, `crumb_path`, `tome_table`, `skill_name`, `materialize._front` |
| 266-301 | `relink` | every branch's breadcrumb paths rewritten portable or localized, and the portable note put in or taken out | `forest.project`, `cli relink_cmd` | `SkillTree.load`, `crumb_path` |
| 302-376 | `JOURNAL` and `emit` | the in-place re-cohere; for a bare forest asked to be rooted, the synthesized root, the whole-folder moves and de-symlinks, each journaled; the manifest saved | `cli emit_cmd`, the tests | `discover`, `assign_coords`, `_rewrite_node_md`, `SkillTree.save`, `shutil` |
| 377-385 | `_prune_empty` | removes a folder and its emptied parents, up to the root | `unemit` | — |
| 386-430 | `unemit` | replays the journal backwards: moves back with the original `SKILL.md`, links made again, created nodes and the manifest removed, the journal consumed | `cli unemit_cmd`, the tests | `_prune_empty`, `shutil`, `os.symlink` |
| 431-452 | the notice's constants | each finding kind's severity, the badges, the rule's file name, its managed header | the three functions below | — |
| 453-476 | `render_notifications` | the rule's text from the findings | `write_notifications` | — |
| 477-494 | `write_notifications` | runs `cohere`, renders, writes the rule into the folder it is given only when the text changed, and reports counts | `watch`, `cli notify_cmd`, the tests | `cohere`, `render_notifications` |
| 495-511 | `watch` | the timed loop, bounded by `iterations` and with an injectable sleep for tests | `cli watch_cmd`, the tests | `write_notifications` |
