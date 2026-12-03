# The command line

REFERENCE DETAIL — READ when its topic is the active task; NOT deprecated, NOT skippable

Details `DESIGN.md` §7 and the command table in ITS INTERFACE. The versions that change this file are in
`the-versions.md`: 0.4.2 (search picking a tree's skills), 0.5.0 (`detectors`, `fold --kind`, and the `exchange` group, `report-missed`, `mark-problem` and `reports`
removed), 0.6.0 (the notice's remedy option, tests through click's runner), 0.7.0 (`place`), 0.8.0 (the
adapters' commands), 1.0.0 (`position` and `unproject`), 1.1.2 (`tree` reading each node's kind from the manifest).

## The design of this group

One click group, `skilltree`, its version read from the `agent-skilltree` distribution. Each command takes its paths
as arguments, calls the library function or functions that do its work — importing most of them when it runs, and
`materialize`, the model and `validate` once at the top — prints what happened, and exits 1 when what it checked or
tried failed. The notice's folder defaults to Claude Code's own folder under
the user's home and takes any other path.

## `src/skilltree/cli.py` — 436 lines

The `skilltree` console script (`pyproject.toml` `[project.scripts]`), and the door the plugin's skill runs.

| lines | what it is | what it does | called by | calls |
|---|---|---|---|---|
| 1-1 | the module's docstring | one line: the command line over the whole library | — | — |
| 2-12 | imports and constants | click, and the four names every command file-level uses | — | click, materialize, the model, validate, `skill.Skill` |
| 13-18 | `main` | the group, with `--version` | the console script | — |
| 19-35 | `discover` | prints the tree on disk, every node by identity and kind | a person or an agent | `cohere.discover` |
| 36-52 | `cohere` | prints each drift finding; exits 1 on any | a person, an agent, a script | `cohere.cohere` |
| 53-75 | `emit` | the in-place re-cohere, `--root-forest`, `--name`, `--localize`; prints the count, the moves, the placement links restored and the journal | a person or an agent | `cohere.emit` |
| 76-90 | `relink` | portable or `--localize`d breadcrumb paths | a person, an installer | `cohere.relink` |
| 91-104 | `unemit` | the exact undo of the last journaled step, a tree-making `emit` or a `place`; prints the folders moved back and the folders the step made that were removed; run again, the step before | a person or an agent | `cohere.unemit` |
| 105-124 | `_DEFAULT_RULES` and `notify` | one check writing the notice into `--rules-dir`, with optional `--remedy`; exits 1 on any finding | a scheduled job | `cohere.write_notifications` |
| 125-142 | `watch` | the timed check, `--interval`, `--once`, `--remedy` | a background process | `cohere.watch` |
| 143-164 | `tree` | the coordinate tree on disk, each node's kind as the manifest beside it records it where the root holds a `skilltree.json` | a person or an agent | `cohere.discover`, `SkillTree.load`, `assign_coords` |
| 165-182 | `map` | prints the map, or writes it with `--write` (exiting 1 if refused on `.claude/skills`) | a person or an agent | `mapper.build_map`, `mapper.write_map` |
| 183-212 | `search` | ranked hits with coordinate, description and path, `--scope`, `--ext`, `--limit`; a tree's skills when the folder holds any `SKILL.md`, else its text files; the newest version of each skill unless `--all-versions` | a person or an agent | `search.search_folder` |
| 213-231 | `build` | materializes a manifest and runs the gate; exits non-zero on an error | a person, a script | `materialize`, `validate` |
| 232-243 | `validate` | the gate; exits non-zero on an error | a person, a script, a review | `validate` |
| 244-271 | `fold` | adds a pointer row for a target to a node's table: `--kind` names a kind a detector speaks for, else a plain row; the path relative to the node's skill folder unless `--absolute` | a person, an agent | `rows.add_row` |
| 272-297 | `place` | places a skill folder under a node, `--into`, `--tree`, `--name`, `--kind`, `--description`, `--localize`: a new child, or the next version of a child of that name; prints what it placed and the journal; exits 1 on a refusal | a person, an agent | `cohere.place` |
| 298-323 | `adapt` | writes a node's layer for another coding agent, `adapt <agent> <root> [<target>] --node`: `codex` into the node's own folder unless a target is named, printing where Codex is started; `gemini` into the target it requires; prints the skills written; exits 1 on an unknown node or a missing target | a person, an agent under Codex or Gemini | `adapters.adapter`, `codex.write`, `gemini.write` |
| 324-350 | `position` | writes and prints a node's positional map — its body, read through the skill type — `--node`, or every node's with `--all`; with `--hook` it is the position hook, reading a PostToolUse event on standard input; exits 1 with no root and no `--hook`, or on an unknown node | a person, an agent, the plugin's hook | `position.write_map`, `position.write_maps`, `position.hook`, `Skill.read` |
| 351-361 | `unproject` | retires every placement of a tree into a target, its links removed and its ledger entries dropped; prints how many | a person, an agent | `forest.unproject` |
| 362-377 | `detectors` | lists the detectors installed: each kind, its table's heading and columns, and who speaks for it; a plug-in that failed to load is named and the command exits 1 | a person, an agent | `detect.detectors`, `detect.load_errors` |
| 378-395 | `project` | links a tree into a skills folder by a policy and a link form | a person, an installer | `forest.project` |
| 396-432 | `demo` | builds a small tree in a temporary folder, shows the root's body — its breadcrumbs — read through the skill type, a path down, the gate passing, then the gate catching a renamed child | a person trying it | `materialize`, `validate`, `Skill.read` (the root's body) |
| 433-436 | `__main__` | runs the group when the module is run | `python -m skilltree.cli` | `main` |

