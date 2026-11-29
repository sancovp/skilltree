# The command line

REFERENCE DETAIL — READ when its topic is the active task; NOT deprecated, NOT skippable

Details `DESIGN.md` §7 and the command table in ITS INTERFACE. The versions that change this file are in
`the-versions.md`: 0.4.2 (search picking a tree's skills), 0.5.0 (`detectors`, `fold --kind`, and the `exchange` group, `report-missed`, `mark-problem` and `reports`
removed), 0.6.0 (the notice's remedy option, tests through click's runner), 0.7.0 (`place`), 0.8.0 (the
adapters' commands).

## The design of this group

One click group, `skilltree`, its version read from the `agent-skilltree` distribution. Each command takes its paths
as arguments, calls the library function or functions that do its work — importing most of them when it runs, and
`materialize`, the model and `validate` once at the top — prints what happened, and exits 1 when what it checked or
tried failed. The notice's folder defaults to Claude Code's own folder under
the user's home and takes any other path.

## `src/skilltree/cli.py` — 334 lines

The `skilltree` console script (`pyproject.toml` `[project.scripts]`), and the door the plugin's skill runs.

| lines | what it is | what it does | called by | calls |
|---|---|---|---|---|
| 1-1 | the module's docstring | one line: the command line over the whole library | — | — |
| 2-11 | imports and constants | click, and the three names every command file-level uses | — | click, materialize, the model, validate |
| 12-17 | `main` | the group, with `--version` | the console script | — |
| 18-34 | `discover` | prints the tree on disk, every node by identity and kind | a person or an agent | `cohere.discover` |
| 35-51 | `cohere` | prints each drift finding; exits 1 on any | a person, an agent, a script | `cohere.cohere` |
| 52-73 | `emit` | the in-place re-cohere, `--root-forest`, `--name`, `--localize`; prints the count, the moves and the journal | a person or an agent | `cohere.emit` |
| 74-88 | `relink` | portable or `--localize`d breadcrumb paths | a person, an installer | `cohere.relink` |
| 89-102 | `unemit` | the exact undo | a person or an agent | `cohere.unemit` |
| 103-122 | `_DEFAULT_RULES` and `notify` | one check writing the notice into `--rules-dir`, with optional `--remedy`; exits 1 on any finding | a scheduled job | `cohere.write_notifications` |
| 123-140 | `watch` | the timed check, `--interval`, `--once`, `--remedy` | a background process | `cohere.watch` |
| 141-156 | `tree` | the coordinate tree on disk | a person or an agent | `cohere.discover` |
| 157-174 | `map` | prints the map, or writes it with `--write` (exiting 1 if refused on `.claude/skills`) | a person or an agent | `mapper.build_map`, `mapper.write_map` |
| 175-200 | `search` | ranked hits with coordinate, description and path, `--scope`, `--ext`, `--limit`; a tree's skills when the folder holds any `SKILL.md`, else its text files | a person or an agent | `search.search_folder` |
| 201-219 | `build` | materializes a manifest and runs the gate; exits non-zero on an error | a person, a script | `materialize`, `validate` |
| 220-231 | `validate` | the gate; exits non-zero on an error | a person, a script, a review | `validate` |
| 232-259 | `fold` | adds a pointer row for a target to a node's table: `--kind` names a kind a detector speaks for, else a plain row; the path relative to the node's skill folder unless `--absolute` | a person, an agent | `rows.add_row` |
| 260-275 | `detectors` | lists the detectors installed: each kind, its table's heading and columns, and who speaks for it; a plug-in that failed to load is named and the command exits 1 | a person, an agent | `detect.detectors`, `detect.load_errors` |
| 276-293 | `project` | links a tree into a skills folder by a policy and a link form | a person, an installer | `forest.project` |
| 294-330 | `demo` | builds a small tree in a temporary folder, shows the root's breadcrumbs, a path down, the gate passing, then the gate catching a renamed child | a person trying it | `materialize`, `validate` |
| 331-334 | `__main__` | runs the group when the module is run | `python -m skilltree.cli` | `main` |

