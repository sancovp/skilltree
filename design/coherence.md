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

## `src/skilltree/cohere.py` — 593 lines

Imported by `rows.py` (frontmatter and the single-node rewrite), `forest.py` (`relink`), `__init__.py` and the command
line. It imports the model, the frontmatter writer/reader from `materialize`, and `detect`.

| lines | what it is | what it does | called by | calls |
|---|---|---|---|---|
| 1-18 | the module's docstring | discover, cohere and emit, and the no-bare-forest law | — | — |
| 19-36 | imports and `_SKIP` | the one frontmatter writer and its reader, imported from `materialize`; the detectors' `detect_found` and `heading_of`; `node_skills_dir` and `parse_identity` from `model`; folders never nodes | every function below | `materialize._front`, `materialize._read_scalar`, `model.parse_identity`, `model.node_skills_dir` |
| 37-49 | `_strip_generated`, patterns and aliases | a `SKILL.md` body with its generated tail removed; breadcrumb patterns; `_parse_ident` and `_skills_dir` aliases to the model | `_rewrite_node_md`, `_discover_node`, `cohere` | `model.kind_headings`, `model.parse_identity`, `model.node_skills_dir` |
| 50-61 | `_front` | reads a `SKILL.md`'s frontmatter lines, each value through `_read_scalar` | `_discover_node`, `rows.add_row` | `materialize._read_scalar` |
| 62-88 | `_skill_dirs_in`, `_is_tree_child`, `_child_dirs` | skill folders in a node's skills folder; plain sub-folders that are child nodes of this tree (excluding standalone trees carrying `skilltree.json`, empty `.claude/skills` scaffolds, and uncoordinated folders claimed by an installed detector) | `_discover_node`, `discover`, `cohere`, `emit` | `_skills_dir`, `parse_identity`, `detect.detect_found` |
| 89-104 | `_attach_rows` | asks every detector about each non-skipped folder beside a node that is not a child node of this tree (including folders carrying `.claude/skills`), putting each row on the node with an absolute path and its kind's heading and columns | `_discover_node`, `discover` | `detect.detect_found`, `detect.heading_of`, `model.set_kind_meta` |
| 105-149 | `_discover_node` | rebuilds the node or nodes rooted at a folder, and the strays sharing a skills folder, by the owning rule above; asked to detect, gives each node that owns its folder the rows the detectors find beside it | `discover`, `cohere` | `_skill_dirs_in`, `_child_dirs`, `parse_identity`, `_front`, `_attach_rows` |
| 150-165 | `discover` | the tree on disk, detectors asked about every folder it reads; a forest wrapped in a synthesized `sc` root that takes the rows found beside it | `cohere`, `emit`, `cli discover_cmd`, `cli tree_cmd` | `_discover_node`, `_attach_rows`, `_child_dirs` |
| 166-186 | `Finding` and `_node_dir` | one drift finding (kind, coordinate, name, detail); a node's folder from its path of names | `cohere`, the notice | — |
| 187-267 | `cohere` | the drift report: with no manifest, a bare forest when the folder's skills have no single root, and uncoordinated skills; with one, every drift against it including `extra_node` for undeclared child folders on disk | `write_notifications`, `cli cohere_cmd`, the tests | `discover`, `SkillTree.load`, `assign_coords`, `_discover_node`, `_child_dirs`, `_skills_dir` |
| 268-313 | `_rewrite_node_md` | one node's `SKILL.md` rewritten: the body kept (or carried from its source, or a stub), the description coordinate-prefixed, the index summary and descend block for a branch, the node's row tables, one per kind | `emit`, `rows.add_row` | `compose_summary`, `crumb_path`, `rows_tables`, `skill_name`, `materialize._front`, `_skills_dir` |
| 314-349 | `relink` | every branch's breadcrumb paths rewritten portable or localized, and the portable note put in or taken out | `forest.project`, `cli relink_cmd` | `SkillTree.load`, `crumb_path`, `_skills_dir` |
| 350-451 | `JOURNAL` and `emit` | the in-place re-cohere (moving uncoordinated/drifted node folders into their canonical coordinate identity, journaled, so no strays remain); for a bare forest asked to be rooted, the synthesized root, whole-folder moves and de-symlinks, each journaled, and each row a detector found stored relative to its node's skill folder; uses `_skills_dir` so `.claude` roots land in `.claude/skills` | `cli emit_cmd`, the tests | `discover`, `assign_coords`, `_rewrite_node_md`, `SkillTree.save`, `shutil`, `_skills_dir` |
| 452-460 | `_prune_empty` | removes a folder and its emptied parents, up to the root | `unemit` | — |
| 461-507 | `unemit` | replays the journal backwards: moves back with the original `SKILL.md`, links made again, created nodes and synthesized manifest removed (or prior manifest restored), the journal consumed | `cli unemit_cmd`, the tests | `_prune_empty`, `shutil`, `os.symlink` |
| 508-557 | notice constants and `render_notifications` | severity map, badges, managed-rule heading, and the rule's text from the findings with optional custom `remedy` | `write_notifications` | — |
| 558-575 | `write_notifications` | runs `cohere`, renders (with optional `remedy`), writes the rule into the folder it is given only when the text changed, and reports counts | `watch`, `cli notify_cmd`, the tests | `cohere`, `render_notifications` |
| 576-593 | `watch` | the timed loop, bounded by `iterations`, with optional `remedy` and injectable sleep for tests | `cli watch_cmd`, the tests | `write_notifications` |

