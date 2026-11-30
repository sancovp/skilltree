# 22-seq — THE POSITIONAL MAP: a node's address, path, branches and siblings written as a skill in its own folder, and every projection recorded in a ledger

<docsys kind="dev-flow" role="instance"/>

TRIGGER:[a change to `position.py`, to what `emit`, `place`, `relink` or `unemit` write, remove or journal, to
`forest.project` or the ledger of placements, to `cohere`'s map and placement findings, to the plugin's
`hooks/hooks.json`, to what the adapters put in a layer, or to any reader of a skill folder that must leave a map out
(`discover`, `cohere`, `search`) · a layer built on SkillTree adding a map section] · a PROCEDURE flow: every stage runs
every time; a version that carries the change is released by `22-seq-release-skilltree.md` · it opens with two
questions: does the base primitive pass its live proof (the suite, and a Read of a node's `SKILL.md` through the hook on
a real tree handing back that node's map)? is it configurable yet (the map names no zone and nothing built on
SkillTree, no machine path is written into a file of a tree that ships, every place written to is an argument)?

## RETRIEVE (in this order)

| what | where |
|---|---|
| the design | `design/position.md` whole · `DESIGN.md` §13, §3, §4, §10, §12 · `design/the-versions.md` `## 1.0.0` · `design/coherence.md` and `design/surfacing-and-rows.md` for `emit`, `place`, `relink`, `project` and the ledger |
| the map and the hook | `src/skilltree/position.py` whole (its rows in `design/position.md`) |
| what writes and removes maps | `src/skilltree/cohere.py` `relink`, `emit`, `_refresh_maps`, `place`, `unemit` (their rows in `design/coherence.md`) · `src/skilltree/cli.py` `position_cmd`, `emit_cmd` · `src/skilltree/adapters/__init__.py` `layer` |
| what must leave a map out | `cohere.py` `_skill_dirs_in` and its callers · `search.py` `_corpus` (both modes) · `validate.py` (walks the manifest, reads no map) |
| the ledger | `src/skilltree/forest.py` `_plan`, `project`, the ledger functions, `restore_placements`, `unproject`, `build_forest` (records nothing) · `materialize.py` `materialize` (keeps the ledger) · `cohere.py` `cohere`'s placement findings and the severity map · `cli.py` `unproject_cmd`, `project_cmd` |
| the hook registration | `hooks/hooks.json` (PostToolUse, matcher `Read`, `skilltree position --hook`) · `.claude-plugin/plugin.json` |
| the tests | `tests/test_position.py` whole · `tests/test_adapters.py` (`ROOT_LAYER`, `DEBUG_LAYER`) · `tests/test_versions.py` (the listings that hold `<coord>-<name>-where-you-are`) · `tests/test_cohere.py`, `tests/test_emit_roundtrip.py`, `tests/test_forest.py`, `tests/test_portable.py` |
| the consumers | the grep of `22-seq-release-skilltree.md`; every program that walks or writes a tree's skill folders reads a folder that now holds a map beside every node, and every caller of `project` or `link_tree` writes the ledger into the tree's folder |
| the stores | (1) the map folders `<node>/.claude/skills/<coord>-<name>-where-you-are/` with `.skilltree-map` · (2) `<tree root>/.skilltree-placements.json` · (3) `.emit-journal.json` entries of op `create` and `restore_file` · (4) the hook's standard output · (5) the links in each place a tree was projected into |
| the platform | what Claude Code loads when a file in a folder is Read: every skill of that folder's `.claude/skills`, by name and description; a skill name is at most 64 characters |

## COHERENCE SET (what else changes because the map or the ledger changed)

- `design/position.md` rows for every moved line of `position.py`; `design/coherence.md`, `design/surfacing-and-rows.md`
  and `design/adapters.md` rows for `emit`, `place`, `relink`, `unemit`, `project`, the ledger and `layer`
- the board: THE VERSIONS row of the version, a THE GAPS row for each difference a run shows
- both build files and `skilltree.__version__`: one number; `CHANGELOG.md`; `site/data.json` by `scripts/update_site.py`
- the plugin's skill `skills/skilltree/SKILL.md`: the `position` and `unproject` rows
- the architecture map `21-architecture-diagrams.md`: the `POS` box and its edges, and this flow in its table
- every reader of a skill folder: a new one takes `is_map_dir`, or it reads a map as a node
- every writer that renames, removes or readdresses a node: the step it is part of ends in `_refresh_maps`, which removes
  the maps no node holds, journaled
- every writer of a projection: it goes through `project`, or its docstring and its row say no ledger records it
- the consumers above: a consumer that commits a tree keeps the ledger and the journal out of what it commits
- a layer above that adds a section: its own project's design, never SkillTree's

## THE CHANGE (what the feature does, in order)

1. A node's map is a generated skill, `<coord>-<name>-where-you-are` (`<coord>-where-you-are` past 64 characters),
   in the node's own `.claude/skills`, beside the node's skill; its folder holds the marker `.skilltree-map`, which
   every reader of a tree's nodes takes as "this is the node's map, not a node".
2. The map body names the node's address and kind; the path from the root down to it; every top-level branch with the
   agent's own marked (past thirty, the others without descriptions); the siblings at each level of the path; what lies
   below; then one section per section plugged in through `skilltree.map_sections` or `register_section`. Its paths
   are relative to the node's folder in a tree that ships and absolute in an installed one.
3. `emit` and `place` write every node's map and remove every map no node holds; a map made new is journaled `create`,
   one rewritten or removed keeps its files as `restore_file`, so `unemit` returns each as it was. `relink` switches the
   maps a tree has to the breadcrumbs' form and makes none.
4. The position hook runs after each Read: for a node's `SKILL.md` it writes the map, headed by the node's folder, to
   standard output as `additionalContext`, and rewrites it on disk where it can; any other event, or any fault, writes
   nothing and exits 0.
5. `project` writes every projection into the ledger of placements, `<tree root>/.skilltree-placements.json`. Each place
   is measured against what the tree projects now: a link absent, dangling or pointing elsewhere is
   `missing_placement`, a link an earlier shape left is `stale_placement`, a link another tree holds is
   `placement_conflict`; `emit` makes each place what the tree projects now and never overwrites another tree's link;
   `unproject` retires a place, removing only this tree's links. A tree with a place recorded is installed, and `emit`
   writes it absolute whatever form it is asked.
6. The adapters' layer carries the node's map, its paths absolute.
7. Nothing a layer above plugs in changes what SkillTree knows of a tree.

## THE PROOF (each run bare; each store measured before the change and after it)

| store | before | after | passes when |
|---|---|---|---|
| the suite | `python -m pytest -q` on the base | the same | every test passes, none skipped |
| (1) the map folders | `find <tree> -name '*-where-you-are'` count; `cohere`, `validate`, `discover`, `search_tree` | after `emit` on a tree of N nodes; after a branch put first and `emit`; after a node removed and `emit` | the count equals the nodes each time and every map's `address` line is its folder's coordinate; `cohere` and `validate` print nothing; no hit of `search_tree` or `search_folder` is a map |
| (1) the maps' reach | a materialized tree never emitted | the hook on a Read of a node's `SKILL.md`, then of one reached through a projected link | the map is handed back for the node read; through the link it names the node's real folder and every path resolves |
| (1) the maps' names | the longest node identity in the tree | the same plus `-where-you-are` | every skill name written is at most 64 characters |
| (2) the ledger | the ledger's JSON (absent) | after `project`; after a hand `rm` of a link; after `emit`; after the coordinates move and `emit`; after a second tree projects into the same place; after `materialize` over the tree; after `unproject` | one entry per place, policy and node; each drift reported once by `cohere` and repaired by `emit`; the place holds exactly what the tree projects now, none dangling; another tree's link never overwritten; the ledger survives the rebuild; `unproject` leaves no entry and no link of this tree |
| (2) the tree's form | the root's breadcrumbs | after `emit` that restored a link, and after `emit` that restored none | both absolute for an installed tree |
| (3) the journal | a byte-for-byte snapshot (`find` with `md5`, links by `readlink`) | after a tree-making `emit`, after `place`, after `unemit` | the snapshot after `unemit` equals the one before; a map the step removed is back, one it made is gone |
| (4) the hook's output | the JSON for a Read of a node's `SKILL.md`; of a map, of `skilltree.json`, of an older version; a Bash event | the same on a tree that is read-only, and on a tree of more than thirty branches | one `PostToolUse` object with the map for the first, nothing for the others; the read-only tree still returns it; the wide tree's far branches are named briefly |
| the readers | `cohere`, `discover`, `validate`, `search --ext md`, `emit --root-forest` on a flat folder holding a map copied in | the same | none reads a map as a node or a hit; the copied map is `stale_map`, and `emit` removes it |
| the page rows | `check_design_covers_code.py` and `check_design_is_whole.py` on `base/skilltree` | the same | every code file named, every line accounted for |
| the consumers | the grep's hits | each consumer's own tests against the new package | every name resolves; no consumer takes a map or a ledger for a file of its own |

NOT:[a map for a node no manifest holds · a map kept after its node left or moved · a hook that blocks, prints a
traceback, or prints anything when it has no map to hand · a path in a map that cannot be resolved from where the agent
read the node · a map section named in SkillTree · a placement called present when its link dangles · a restore that
overwrites another tree's link · an `emit` whose form turns on whether a link was missing · a skill name over 64
characters]
