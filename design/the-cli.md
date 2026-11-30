# The command line

REFERENCE DETAIL — READ when its topic is the active task; NOT deprecated, NOT skippable

Details `DESIGN.md` §7 and the command table in ITS INTERFACE. The versions that change this file are in
`the-versions.md`: 0.4.2 (search picking a tree's skills), 0.5.0 (`detectors`, `fold --kind`, and the `exchange` group, `report-missed`, `mark-problem` and `reports`
removed), 0.6.0 (the notice's remedy option, tests through click's runner), 0.7.0 (`place`), 0.8.0 (the
adapters' commands), 1.0.0 (`position` and `unproject`).

## The design of this group

One click group, `skilltree`, its version read from the `agent-skilltree` distribution. Each command takes its paths
as arguments, calls the library function or functions that do its work — importing most of them when it runs, and
`materialize`, the model and `validate` once at the top — prints what happened, and exits 1 when what it checked or
tried failed. The notice's folder defaults to Claude Code's own folder under
the user's home and takes any other path.

## `src/skilltree/cli.py` — 429 lines

The `skilltree` console script (`pyproject.toml` `[project.scripts]`), and the door the plugin's skill runs.

| lines | what it is | what it does | called by | calls |
|---|---|---|---|---|
| 1-1 | the module's docstring | one line: the command line over the whole library | — | — |
| 2-11 | imports and constants | click, and the three names every command file-level uses | — | click, materialize, the model, validate |
| 12-17 | `main` | the group, with `--version` | the console script | — |
| 18-34 | `discover` | prints the tree on disk, every node by identity and kind | a person or an agent | `cohere.discover` |
| 35-51 | `cohere` | prints each drift finding; exits 1 on any | a person, an agent, a script | `cohere.cohere` |
| 52-74 | `emit` | the in-place re-cohere, `--root-forest`, `--name`, `--localize`; prints the count, the moves, the placement links restored and the journal | a person or an agent | `cohere.emit` |
| 75-89 | `relink` | portable or `--localize`d breadcrumb paths | a person, an installer | `cohere.relink` |
| 90-103 | `unemit` | the exact undo of the last journaled step, a tree-making `emit` or a `place`; prints the folders moved back and the folders the step made that were removed; run again, the step before | a person or an agent | `cohere.unemit` |
| 104-123 | `_DEFAULT_RULES` and `notify` | one check writing the notice into `--rules-dir`, with optional `--remedy`; exits 1 on any finding | a scheduled job | `cohere.write_notifications` |
| 124-141 | `watch` | the timed check, `--interval`, `--once`, `--remedy` | a background process | `cohere.watch` |
| 142-157 | `tree` | the coordinate tree on disk | a person or an agent | `cohere.discover` |
| 158-175 | `map` | prints the map, or writes it with `--write` (exiting 1 if refused on `.claude/skills`) | a person or an agent | `mapper.build_map`, `mapper.write_map` |
| 176-205 | `search` | ranked hits with coordinate, description and path, `--scope`, `--ext`, `--limit`; a tree's skills when the folder holds any `SKILL.md`, else its text files; the newest version of each skill unless `--all-versions` | a person or an agent | `search.search_folder` |
| 206-224 | `build` | materializes a manifest and runs the gate; exits non-zero on an error | a person, a script | `materialize`, `validate` |
| 225-236 | `validate` | the gate; exits non-zero on an error | a person, a script, a review | `validate` |
| 237-264 | `fold` | adds a pointer row for a target to a node's table: `--kind` names a kind a detector speaks for, else a plain row; the path relative to the node's skill folder unless `--absolute` | a person, an agent | `rows.add_row` |
| 265-290 | `place` | places a skill folder under a node, `--into`, `--tree`, `--name`, `--kind`, `--description`, `--localize`: a new child, or the next version of a child of that name; prints what it placed and the journal; exits 1 on a refusal | a person, an agent | `cohere.place` |
| 291-316 | `adapt` | writes a node's layer for another coding agent, `adapt <agent> <root> [<target>] --node`: `codex` into the node's own folder unless a target is named, printing where Codex is started; `gemini` into the target it requires; prints the skills written; exits 1 on an unknown node or a missing target | a person, an agent under Codex or Gemini | `adapters.adapter`, `codex.write`, `gemini.write` |
| 317-343 | `position` | writes and prints a node's positional map, `--node`, or every node's with `--all`; with `--hook` it is the position hook, reading a PostToolUse event on standard input; exits 1 with no root and no `--hook`, or on an unknown node | a person, an agent, the plugin's hook | `position.write_map`, `position.write_maps`, `position.hook` |
| 344-354 | `unproject` | retires every placement of a tree into a target, its links removed and its ledger entries dropped; prints how many | a person, an agent | `forest.unproject` |
| 355-370 | `detectors` | lists the detectors installed: each kind, its table's heading and columns, and who speaks for it; a plug-in that failed to load is named and the command exits 1 | a person, an agent | `detect.detectors`, `detect.load_errors` |
| 371-388 | `project` | links a tree into a skills folder by a policy and a link form | a person, an installer | `forest.project` |
| 389-425 | `demo` | builds a small tree in a temporary folder, shows the root's breadcrumbs, a path down, the gate passing, then the gate catching a renamed child | a person trying it | `materialize`, `validate` |
| 426-429 | `__main__` | runs the group when the module is run | `python -m skilltree.cli` | `main` |

