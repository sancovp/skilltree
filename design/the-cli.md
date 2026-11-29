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
tried failed. The notice's folder and the reports file default to Claude Code's own folders under
the user's home and take any other path.

## `src/skilltree/cli.py` — 379 lines

The `skilltree` console script (`pyproject.toml` `[project.scripts]`), and the door the plugin's skill runs.

| lines | what it is | what it does | called by | calls |
|---|---|---|---|---|
| 1-12 | the module's docstring and imports | the command line over the whole library | — | click, materialize, the model, validate |
| 13-18 | `main` | the group, with `--version` | the console script | — |
| 19-35 | `discover` | prints the tree on disk, every node by identity and kind | a person or an agent | `cohere.discover` |
| 36-52 | `cohere` | prints each drift finding; exits 1 on any | a person, an agent, a script | `cohere.cohere` |
| 53-74 | `emit` | the in-place re-cohere, `--root-forest`, `--name`, `--localize`; prints the count, the moves and the journal | a person or an agent | `cohere.emit` |
| 75-89 | `relink` | portable or `--localize`d breadcrumb paths | a person, an installer | `cohere.relink` |
| 90-103 | `unemit` | the exact undo | a person or an agent | `cohere.unemit` |
| 104-121 | `_DEFAULT_RULES` and `notify` | one check writing the notice into `--rules-dir`; exits 1 on any finding | a scheduled job | `cohere.write_notifications` |
| 122-137 | `watch` | the timed check, `--interval`, `--once` | a background process | `cohere.watch` |
| 138-153 | `tree` | the coordinate tree on disk | a person or an agent | `cohere.discover` |
| 154-167 | `map` | prints the map, or writes it with `--write` | a person or an agent | `mapper.build_map`, `mapper.write_map` |
| 168-193 | `search` | ranked hits with coordinate, description and path, `--scope`, `--ext`, `--limit`; a tree's skills when the folder holds any `SKILL.md`, else its text files | a person or an agent | `search.search_folder` |
| 194-206 | `report-missed` | files a missed-skill report | an agent | `reports.report_missed` |
| 207-219 | `mark-problem` | files an expected-not-used report | a person | `reports.mark_problem` |
| 220-233 | `reports` | the open reports and their counts | an improver | `reports.summary`, `reports.list_reports` |
| 234-252 | `build` | materializes a manifest and runs the gate; exits non-zero on an error | a person, a script | `materialize`, `validate` |
| 253-264 | `validate` | the gate; exits non-zero on an error | a person, a script, a review | `validate` |
| 265-289 | `fold` | adds a pointer row to a node's table, `--relative` | a person, an agent | `tome.fold` |
| 290-307 | `project` | links a tree into a skills folder by a policy and a link form | a person, an installer | `forest.project` |
| 308-312 | the `exchange` group | many trees under one master | — | — |
| 313-329 | `exchange build` | builds every member and the master, then checks them | a person, a script | `exchange.load_exchange`, `exchange.build`, `exchange.validate` |
| 330-339 | `exchange validate` | prints each finding of a built exchange | a person, a script | `exchange.load_exchange`, `exchange.validate` |
| 340-376 | `demo` | builds a small tree in a temporary folder, shows the root's breadcrumbs, a path down, the gate passing, then the gate catching a renamed child | a person trying it | `materialize`, `validate` |
| 377-379 | `__main__` | runs the group when the module is run | `python -m skilltree.cli` | `main` |
