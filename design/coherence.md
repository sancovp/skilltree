# Coherence — discover, cohere, emit, unemit, relink, the notice

REFERENCE DETAIL — READ when its topic is the active task; NOT deprecated, NOT skippable

Details `DESIGN.md` §3. The versions that change this file are in `the-versions.md`: 0.4.2 (its frontmatter through
`materialize._front`), 0.5.0 (`discover` asking each detector, and one table per kind in the generated tail), 0.6.0 (`extra_node` reported, no strays from
`emit`, the identity parser from the model, the notice's remedy fitted to the installation), 0.7.0 (`place`, versions
in discover, cohere and emit, and the journal stack), 1.0.0 (the positional map
and restoring projections), 1.1.0 (every `SKILL.md` read and written through the skill type).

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
generated heading (`## Index summary` or a row table's heading) — and every field its frontmatter carries, read and
written again through the skill type (`skill.py`), its identity and coordinate-prefixed description given fresh, its
`version` given SkillTree's number where SkillTree versions the node and left as the author wrote it on any other node,
and a fresh tail. When the
folder is a bare forest and rooting it is asked for, the forest is discovered, a root synthesized, and each skill folder
moved whole into its node's folder (a symlinked skill copied from what it points at and the link dropped); every act is
journaled, each file the journal keeps held as its exact text, line endings included — a copy of the file, never a
reading of the skill — and `unemit` replays the journal backwards to the exact prior state, byte for byte. `relink`
rewrites only the breadcrumb paths, reading and writing each branch's skill through the type and matching each
breadcrumb line by its child's identity and kind, so its frontmatter and line endings stay as they were.

**Versions.** `place` puts a skill folder under a node. A name the node has no child of becomes a new child. A name it
has becomes that child's next version: the skill placed so far is kept as `<identity>-v1`, the new one written as the
next number, the manifest records every version and the newest, and the parent's breadcrumb leads to the newest, so a
descent reaches the newest while every older version stays on disk under its own identity. `discover` reads the
versions of one skill as one node, `cohere` reports a breadcrumb that leads to any version but the newest
(`stale_version`), and `emit` moves every version when it gives coordinates. Each step that moves or creates folders
writes a journal and keeps the journal before it, so `unemit` undoes one step at a time, back to the first.

**The notice.** `write_notifications` renders `cohere`'s findings into one rule file, `00-system-notifications.md` (a
name that sorts first in a rules folder), headed as managed by SkillTree and not to be edited: errors first, then
warnings, each with its badge, then how to fix them; or that the tree is nominal. It writes only when the text changed.
`watch` repeats it on an interval, bounded for tests. Neither writes to the tree.

**Maps and placements.** Every node's skills folder also holds its positional map (`DESIGN.md` §13), marked so that
`discover`, `cohere` and `emit` never take it for a node or a stray. `emit` and `place` write every map again, because a
node added or moved changes what each map shows, remove every map no node holds, and journal both with the step, so
`unemit` returns each to what it was; `cohere` reports a map no node holds as `stale_map`. A tree with a place recorded
in its ledger is installed: `emit` writes its breadcrumbs and maps absolute whatever form it is asked, so the form never
depends on whether a link happened to be missing, and `relink` switches the maps a tree has with its breadcrumbs. Each
recorded place is measured against what the tree projects now: a link absent, dangling or pointing elsewhere is
`missing_placement` (an error), a link an earlier shape left is `stale_placement`, a link another tree holds is
`placement_conflict` (an error, never overwritten), and `emit` makes each place what the tree projects now.

## `src/skilltree/cohere.py` — 799 lines

Imported by `rows.py` (the single-node rewrite), `forest.py` (`relink`), `__init__.py` and the command line. It
imports the model, the skill type from `skill.py`, `detect`, and `position` for the maps;
`forest` for the ledger of placements it imports where it is used.

| lines | what it is | what it does | called by | calls |
|---|---|---|---|---|
| 1-18 | the module's docstring | discover, cohere and emit, and the no-bare-forest law | — | — |
| 19-37 | imports and `_SKIP` | the skill type every `SKILL.md` is read and written through; the detectors' `detect_found` and `heading_of`; the positional map's `MAP_MARK`, `installed`, `is_map_dir`, `map_identity`, `stale_maps` and `write_map`; the model's addressing (`parse_identity`, `parse_version`, `parse_full`, `logical_name`, `base_identity`, `version_identity`, `newest`), `find_node`, `is_row_name` and `node_skills_dir`; folders never nodes | every function below | `skill.Skill`, the model |
| 38-51 | `_strip_generated`, patterns and aliases | a `SKILL.md` body with its generated tail removed; breadcrumb patterns; `_parse_ident` and `_skills_dir` aliases to the model | `_rewrite_node_md`, `_discover_node`, `cohere` | `model.kind_headings`, `model.parse_identity`, `model.node_skills_dir` |
| 52-79 | `_skill_dirs_in`, `_is_tree_child`, `_child_dirs` | skill folders in a node's skills folder, its positional map left out; plain sub-folders that are child nodes of this tree (excluding standalone trees carrying `skilltree.json`, empty `.claude/skills` scaffolds, and uncoordinated folders claimed by an installed detector) | `_discover_node`, `discover`, `cohere`, `emit` | `_skills_dir`, `parse_identity`, `detect.detect_found`, `position.is_map_dir` |
| 80-95 | `_attach_rows` | asks every detector about each non-skipped folder beside a node that is not a child node of this tree (including folders carrying `.claude/skills`), putting each row on the node with an absolute path and its kind's heading and columns | `_discover_node`, `discover` | `detect.detect_found`, `detect.heading_of`, `model.set_kind_meta` |
| 96-151 | `_discover_node` | rebuilds the node or nodes rooted at a folder, and the strays sharing a skills folder, by the owning rule above; the `<identity>-v<N>` folders of one skill are grouped as one skill, its newest the node and every number found its versions, so no version is a stray; asked to detect, gives each node that owns its folder the rows the detectors find beside it | `discover`, `cohere` | `_skill_dirs_in`, `_child_dirs`, `parse_identity`, `parse_version`, `parse_full`, `Skill.read` (a leaf's description), `_attach_rows` |
| 152-167 | `discover` | the tree on disk, detectors asked about every folder it reads; a forest wrapped in a synthesized `sc` root that takes the rows found beside it | `cohere`, `emit`, `cli discover_cmd`, `cli tree_cmd` | `_discover_node`, `_attach_rows`, `_child_dirs` |
| 168-188 | `Finding` and `_node_dir` | one drift finding (kind, coordinate, name, detail); a node's folder from its path of names | `cohere`, `place`, the notice | — |
| 189-298 | `cohere` | the drift report: with no manifest, a bare forest when the folder's skills have no single root, and uncoordinated skills; with one, every drift against it — names compared by `logical_name`, a breadcrumb to a version other than the child's newest reported as `stale_version`, `extra_node` for undeclared child folders on disk, `stale_map` for every map no node holds (and, with no manifest, every map under the folder), and, for each recorded placement measured against what the tree projects now, `missing_placement` for a link absent, dangling or pointing elsewhere, `stale_placement` for a link an earlier shape left, and `placement_conflict` for a link another tree holds | `write_notifications`, `cli cohere_cmd`, the tests | `discover`, `SkillTree.load`, `assign_coords`, `_discover_node`, `_child_dirs`, `_skills_dir`, `parse_full`, `newest`, `Skill.read` (a branch's body, for its breadcrumbs), `position.stale_maps`, `forest.missing_placements` |
| 299-345 | `_rewrite_node_md` | one node's `SKILL.md` read whole and rewritten: the body and every field kept (or carried from its source, or a stub), the description coordinate-prefixed, `version: N` for a versioned node's newest and an author's own `version` field left as written on a node SkillTree never versioned, the index summary and descend block for a branch, the node's row tables, one per kind | `emit`, `place`, `rows.add_row` | `compose_summary`, `crumb_path`, `rows_tables`, `skill_name`, `newest`, `Skill.read`, `Skill.write`, `_skills_dir` |
| 346-359 | `_rewrite_version_md` | an older version's `SKILL.md` given the frontmatter of its identity — `<coord>-<name>-v<N>`, its coordinate in the description, `version: N` — its body and every other field kept as they are | `emit`, `place` | `Skill.read`, `Skill.write`, `version_identity` |
| 360-404 | `relink` | every branch's skill read through the skill type, its body's breadcrumb paths rewritten portable or localized and the portable note put in or taken out, and the skill written back, its frontmatter and line endings as they were; every map the tree has rewritten in the same form, and none made | `forest.project`, `cli relink_cmd` | `SkillTree.load`, `crumb_path`, `_skills_dir`, `Skill.read`, `Skill.write`, `position.map_identity`, `position.write_map` |
| 405-506 | `JOURNAL` and `emit` | the in-place re-cohere: every version of a node moved into its canonical coordinate identity, journaled, so no strays remain, each older version's frontmatter refreshed; for a bare forest asked to be rooted, the synthesized root over two or more skills (a folder of one skill is a tree of one, rooted at that skill, and its report's `synthesized_root` is false), whole-folder moves and de-symlinks of the newest and each older version, each journaled, and each row a detector found stored relative to its node's skill folder; a tree with a place recorded is installed and is written localized whatever form is asked, and the report says so; then every node's positional map written and every map no node holds removed, journaled when the step is; every recorded placement made what the tree projects now, the links made reported as `restored`; the journal written over the one before it | `cli emit_cmd`, the tests | `position.installed`, `discover`, `assign_coords`, `_relocate`, `_rewrite_node_md`, `_rewrite_version_md`, `_refresh_maps`, `forest.restore_placements`, `_write_journal`, `SkillTree.save`, `_skills_dir` |
| 507-521 | `_file_text` and `_put_file_text` | a file's text exactly as it is on disk, line endings included — the journal's copy of a file, never a reading of the skill — and that copy written back with no line ending translated | `_refresh_maps`, `_relocate`, `place`, `unemit` | `open` with `newline=""` |
| 522-543 | `_refresh_maps` | every map no node holds removed, then every node's positional map written in the tree's form; when the step is journaled, a map removed keeps its files as `restore_file`s, a map made new is a `create`, and a map rewritten keeps its former text as a `restore_file`, so `unemit` returns each map as it was | `emit`, `place` | `position.stale_maps`, `position.map_identity`, `position.write_map`, `_skills_dir`, `_file_text`, `shutil.rmtree` |
| 544-559 | `_relocate` | one skill folder moved whole, its `SKILL.md`'s exact text journaled, or a symlinked one copied from what it points at and the link removed, each journaled so `unemit` restores it byte for byte | `emit`, `place` | `_file_text`, `shutil`, `os.readlink` |
| 560-577 | `_stacked` and `_write_journal` | the earlier journals kept below the current one, oldest first; a new journal written with the one it replaces kept as `.emit-journal.<n>.json`, so each `unemit` undoes one step | `emit`, `place`, `unemit` | — |
| 578-649 | `place` | a skill folder placed under a node: a new name a new child, copied whole into its own node folder; a name the node has its next version — the skill placed so far kept as version 1 — with the manifest recording every version and the newest, the parent's breadcrumb led to the newest, every map redrawn, since a new node changes the branches and siblings each one shows; every change journaled, the parent's `SKILL.md` by its exact text; the source copied, never moved | `cli place_cmd`, the tests | `SkillTree.load`, `assign_coords`, `find_node`, `is_row_name`, `Skill.read` (the source's name and description), `_file_text`, `_relocate`, `_rewrite_version_md`, `_rewrite_node_md`, `_refresh_maps`, `_write_journal`, `shutil.copytree` |
| 650-658 | `_prune_empty` | removes a folder and its emptied parents, up to the root | `unemit` | — |
| 659-712 | `unemit` | replays the journal backwards: moves back with the original `SKILL.md`, links made again, created nodes, versions and maps removed, rewritten files restored byte for byte — a removed map's folder made again for its files — the synthesized manifest removed or the prior manifest restored; then the journal of the step before becomes the current one | `cli unemit_cmd`, the tests | `_put_file_text`, `_prune_empty`, `_stacked`, `shutil`, `os.symlink` |
| 713-763 | notice constants and `render_notifications` | severity map (`stale_version`, `stale_map` and `stale_placement` warnings, `missing_placement` and `placement_conflict` errors), badges, managed-rule heading, and the rule's text from the findings with optional custom `remedy` | `write_notifications` | — |
| 764-781 | `write_notifications` | runs `cohere`, renders (with optional `remedy`), writes the rule into the folder it is given only when the text changed, and reports counts | `watch`, `cli notify_cmd`, the tests | `cohere`, `render_notifications` |
| 782-799 | `watch` | the timed loop, bounded by `iterations`, with optional `remedy` and injectable sleep for tests | `cli watch_cmd`, the tests | `write_notifications` |

