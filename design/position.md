# The positional map — where the agent is, shown wherever it stands

REFERENCE DETAIL — READ when its topic is the active task; NOT deprecated, NOT skippable

Details `DESIGN.md` §13, the `position` and `unproject` rows of ITS INTERFACE, and the hook the plugin installs. The
version that brings this group is in `the-versions.md`: 1.0.0. The ledger of placements it stands beside is
`forest.py`'s, in `surfacing-and-rows.md`; how `emit`, `place`, `relink` and `cohere` use both is in `coherence.md`.
Changing this group follows the dev flow `.claude/rules/22-seq-positional-map.md`.

## The design of this group

A branch's skill says what lies below it. The positional map says what lies above and around: the node's address and
kind, the path from the root down to it, every top-level branch (the one the agent is in marked), the siblings at each
level of that path, and what lies below. Every line names its skill's identity, kind and description and the path to
its `SKILL.md`, so the agent can Read straight to any of them. Past thirty top-level branches the map names the others
without their descriptions, so a wide tree does not cost the agent its whole index on every step.

The map is a generated skill, `<coord>-<name>-where-you-are` (or `<coord>-where-you-are` where that would pass the
platform's limit of 64 characters on a skill name), kept in the node's own skills folder beside the node's skill, so a
Read into a node loads its map with it — the same injection that loads the node, asked for by nobody. A marker file in
the map's folder, `.skilltree-map`, is how every reader of a tree's nodes (`discover`, `cohere`, `emit`, `search`) knows
to leave it out.

A tree has exactly its nodes' maps. `emit` and `place` write every node's map, since a node added or moved changes what
each shows, and remove every map no node holds — one left by a node removed, moved or readdressed, or copied in from
elsewhere; `cohere` reports such a map as `stale_map`. A nested tree with a manifest of its own keeps its own maps. A
map's paths take the tree's form: relative to the node's folder in a tree that ships, absolute in a tree that is
installed — one with a place recorded in its ledger — since an installed tree is read through links, from which a
relative path cannot be joined. `relink` switches the maps it finds with the breadcrumbs and makes none.

The position hook runs after every Read. When the file read is a node's `SKILL.md`, it hands the agent that node's map as
added context, headed by the node's folder so every path resolves wherever the agent read it from, and rewrites the
map on disk where the tree can be written; a tree it cannot write, a read-only release among them, still shows the agent
its map. Anything else, or any fault, writes nothing and returns 0, so the hook never blocks. The adapters for Codex
and Gemini carry the node's map in the layer they write, its paths absolute (`adapters.md`).

A layer built on SkillTree adds a section of its own to every map — a navigation system's zones, say — by plugging a
section into the entry-point group `skilltree.map_sections`, or by `register_section` in a running program: a callable
given the tree root, the node and the path, returning a heading and a body, or nothing. SkillTree ships no section and
names none; a section that fails to load or to run is left out of the map and recorded, and never stops the map.

## `src/skilltree/position.py` — 330 lines

Imported by `cohere.py` (the maps `emit`, `place` and `relink` write or remove, the marker `discover` skips, the form an
installed tree keeps), `search.py` (the marker), `adapters/__init__.py` (the map a layer carries), `__init__.py` and the
command line's `position`. It imports the model; `materialize`'s frontmatter writer and `forest`'s ledger where it uses
them.

| lines | what it is | what it does | called by | calls |
|---|---|---|---|---|
| 1-13 | the module's docstring | what the map shows, where it lives, who writes and removes it, the marker, and the plug-in point | — | — |
| 14-32 | imports and constants (the skill type every map is written through among them) | `MAP_SUFFIX`, the map skill's name ending; `MAP_MARK`, the marker file; `GROUP`, the entry-point group; `NAME_LIMIT`, the longest skill name; `FULL_BRANCHES`, how many top-level branches keep their descriptions; the sections registered here and the errors of the last map | every function below | the model, `importlib.metadata.entry_points` |
| 33-37 | `is_map_dir` | whether a skill folder is a map SkillTree wrote: it holds the marker | `cohere._skill_dirs_in`, `search._corpus`, `tree_of`, the tests | — |
| 38-46 | `map_identity` | a node's map identity, its coordinate and name with `-where-you-are`, or its coordinate alone with it where the name would pass the limit | `write_map`, `write_maps`, `expected_maps`, `map_text`, `cohere._refresh_maps`, `cohere.relink`, the adapters | `base_identity` |
| 47-55 | `register_section` | adds a section in a running program, once | a layer above, the tests | — |
| 56-60 | `unregister_section` | removes a registered section | the tests | — |
| 61-72 | `sections` | every section installed by entry point, in name order, then every one registered; one that fails to load is recorded and skipped | `render` | `entry_points` |
| 73-77 | `section_errors` | the sections that failed to load or to run at the last map | callers of the library | — |
| 78-82 | `_desc` | a node's description, or its composed summary | `render`, `_line` | `compose_summary` |
| 83-89 | `_node_dir` | a node's folder from the nodes of its path | `render`, `_line`, `write_map`, `write_maps`, `expected_maps`, `hook` | — |
| 90-103 | `_path_to` | the nodes from the root down to the node a name, coordinate or identity selects, the root when none | `write_map`, `hook`, the adapters | `skill_name` |
| 104-116 | `_line` | one line of the map: identity, kind, description (left out when brief) and the path to its `SKILL.md`, relative to the node's folder or absolute, marked where the agent is; in a mask, the Skill call by its identity and, for a node with a skill, the Read of that skill's absolute path where it lives | `render` | `node_skills_dir`, `crumb_path`, `skill_name`, `_desc` |
| 117-165 | `render` | the map's body — in a mask its paths always absolute and its lines in the mask's form, each map section handed the mask's folder as the tree's root: where the node is and in which form its paths are, the path down, the top-level branches with the agent's own marked (brief past `FULL_BRANCHES`, its own branch always in full), the siblings at each level, what lies below, then each section's heading and body; a section that raises is recorded and left out | `map_text`, `hook` | `_line`, `_node_dir`, `sections`, `skill_name` |
| 166-173 | `map_text` | a node's whole map skill: its identity, a coordinate-prefixed description and the body | `write_map`, the adapters | `map_identity`, `render`, `Skill.new`, `Skill.text` |
| 174-186 | `_load` | the tree from its manifest, coordinates assigned, else the folder's mask; refuses a folder with neither | `write_map`, `write_maps`, `hook` | `SkillTree.load`, `assign_coords` |
| 187-206 | `write_map` | one node's map written into its own skills folder, in the form asked: the marker, then `SKILL.md`; refuses a node the tree lacks, and a mask, whose map is rendered when a node is entered and never written | `write_maps`, `hook`, `cohere._refresh_maps`, `cohere.relink`, `cli position_cmd`, the tests | `_load`, `_path_to`, `map_identity`, `map_text`, `Skill.parse`, `Skill.write` |
| 207-225 | `write_maps` | every node's map written; returns the map folders that did not exist before | `cli position_cmd`, callers of the library, the tests | `_load`, `write_map`, `map_identity` |
| 226-239 | `expected_maps` | the map folder each node of the tree should have, and no other | `stale_maps` | `map_identity`, `node_skills_dir` |
| 240-257 | `stale_maps` | every map folder under the tree that is no node's map — never entering a nested tree with a manifest of its own; with no tree, every map under the folder | `cohere.cohere`, `cohere._refresh_maps`, the tests | `expected_maps`, `os.walk` |
| 258-263 | `installed` | whether the tree has a place recorded in its ledger, and so is written absolute | `hook`, `cohere.emit` | `forest.placements` |
| 264-288 | `tree_of` | for a file a Read named, the tree root above it and the node's identity when it is a node's `SKILL.md`, never a map's; else, for a skill a mask points at where it lives, the mask's folder and that node's identity, the masks found by walking up from the file and from the session's folder | `hook` | `is_map_dir`, `mask.masks_over`, `mask.load_mask`, `mask.pointers` |
| 289-330 | `hook` | the position hook: reads a PostToolUse event; for a Read of a node's `SKILL.md`, renders the map in the tree's form, rewrites it where the tree can be written, and writes it to standard output as added context headed by the node's folder; for a skill a mask points at, renders that node's map (`mask.node_path`) and hands it over headed by the mask's folder, writing nothing; anything else, or any fault, writes nothing and returns 0 | `cli position_cmd --hook`, the plugin's `hooks/hooks.json`, the tests | `tree_of`, `_load`, `_path_to`, `installed`, `render`, `write_map`, `json` |
