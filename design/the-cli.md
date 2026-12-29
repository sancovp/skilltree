# The command line

REFERENCE DETAIL — READ when its topic is the active task; NOT deprecated, NOT skippable

Details `DESIGN.md` §7 and the command table in ITS INTERFACE. The versions that change this file are in
`the-versions.md`: 0.4.2 (search picking a tree's skills), 0.5.0 (`detectors`, `fold --kind`, and the `exchange` group, `report-missed`, `mark-problem` and `reports`
removed), 0.6.0 (the notice's remedy option, tests through click's runner), 0.7.0 (`place`), 0.8.0 (the
adapters' commands), 1.0.0 (`position` and `unproject`), 1.1.2 (`tree` reading each node's kind from the manifest), 1.5.0 (`pack`), 1.6.0 (`listing`; `mask --skills` and `--dry-run`; `enter --tool` and `--shell`).

## The design of this group

One click group, `skilltree`, its version read from the `agent-skilltree` distribution. Each command takes its paths
as arguments, calls the library function or functions that do its work — importing most of them when it runs, and
`materialize`, the model and `validate` once at the top — prints what happened, and exits 1 when what it checked or
tried failed. The notice's folder defaults to Claude Code's own folder under
the user's home and takes any other path.

## `src/skilltree/cli.py` — 739 lines

The `skilltree` console script (`pyproject.toml` `[project.scripts]`), and the door the plugin's skill runs.

| lines | what it is | what it does | called by | calls |
|---|---|---|---|---|
| 1-1 | the module's docstring | one line: the command line over the whole library | — | — |
| 2-14 | imports and constants | click, the names every command file-level uses, and `ManifestError`, which the group refuses in a line | — | click, materialize, the model, validate, `skill.Skill` |
| 15-26 | `_Group` | the command group's class: a file read as a tree's manifest that is not one (`ManifestError`), and a place that holds what is someone's (`Refused`), is refused in one line naming the file, exit 1, whichever command read it — `tree`, `cohere`, `validate` and every other — never a traceback | `main` | `model.ManifestError` |
| 27-32 | `main` | the group, made by `_Group`, with `--version` | the console script | — |
| 33-39 | `_show` | a node and everything beneath it, a line each: identity and kind | `discover`, `tree`, `mask` | `skill_name` |
| 40-48 | `discover` | prints the tree on disk, every node by identity and kind | a person or an agent | `cohere.discover` |
| 49-65 | `cohere` | prints each drift finding; exits 1 on any | a person, an agent, a script | `cohere.cohere` |
| 66-71 | `_before_sharing` | the last line of a command that wrote a tree with whole paths: what to do before it leaves this computer | `emit`, `build`, `export` | — |
| 72-101 | `emit` | the in-place re-cohere, `--root-forest`, whose tree gets whole paths, `--name`, `--localize`; prints the count, the root it rooted under — saying `(synthesized root)` only where a root was made over the forest, never for a folder of one skill, which is a tree of one — the moves, the placement links restored and the journal | a person or an agent | `cohere.emit` |
| 102-120 | `relink` | portable or `--localize`d breadcrumb paths | a person, an installer | `cohere.relink` |
| 121-137 | `unemit` | the exact undo of the last journaled step, a tree-making `emit` or a `place`; prints what was kept, and where, and the folders moved back and the folders the step made that were removed; run again, the step before | a person or an agent | `cohere.unemit` |
| 138-171 | `_DEFAULT_RULES`, `_refuse_mask` and `notify` | the one line, exit 1, that refuses a command writing folders on a folder holding a mask (`cohere.refuse_mask`); one check writing the notice into `--rules-dir` over a root, every folder under `--every`, or both, one of them required, with optional `--remedy`; exits 1 on any finding | a scheduled job | `cohere.write_notifications` |
| 172-196 | `watch` | the timed check over a root, every folder under `--every`, or both, `--interval`, `--once`, `--remedy` | a background process | `cohere.watch` |
| 197-220 | `tree` | the coordinate tree on disk, where the root holds a `skilltree.json` each folder it names a node, whatever a detector takes it for, and each node's kind as it records it; a folder holding a mask shows the mask's tree, read with its coordinates | a person or an agent | `cohere.discover`, `SkillTree.load_written`, `placed` |
| 221-244 | `map` | prints the map, or writes it with `--write` (exiting 1 if refused on `.claude/skills`), and names the copy of a file whose map someone wrote in | a person or an agent | `mapper.build_map`, `mapper.write_map` |
| 245-275 | `search` | ranked hits with coordinate, description and path, `--scope`, `--ext`, `--limit`; a mask's skills when the folder holds a mask; a tree's skills when the folder holds any `SKILL.md`, else its text files; the newest version of each skill unless `--all-versions` | a person or an agent | `search.search_folder` |
| 276-316 | `build` | refuses a mask's file in one line; otherwise gives the rows of another tree's manifest the paths to what they led to (`rows.lead_on`), materializes the manifest with whole paths and runs the gate; a manifest holding a row with no `skill_path` refused in one line naming the manifest and the row (`ManifestError`), the folder at the target left as it was; exits non-zero on an error | a person, a script | `materialize`, `validate`, `ManifestError` |
| 317-328 | `validate` | the gate; exits non-zero on an error | a person, a script, a review | `validate` |
| 329-360 | `fold` | adds a pointer row for a target to a node's table: `--kind` names a kind a detector speaks for, else a plain row; the path relative to the node's skill folder unless `--absolute` | a person, an agent | `rows.add_row` |
| 361-393 | `place` | places a skill folder under a node, `--into`, `--tree`, `--name`, `--kind`, `--description`, `--localize`: a new child, or the next version of a child of that name; in a mask it says the pointer was recorded and nothing copied; prints what it placed and the journal; exits 1 on a refusal | a person, an agent | `cohere.place` |
| 394-421 | `adapt` | writes a node's layer for another coding agent, `adapt <agent> <root> [<target>] --node`: `codex` into the node's own folder unless a target is named, printing where Codex is started; `gemini` into the target it requires; prints the skills written; exits 1 on an unknown node or a missing target | a person, an agent under Codex or Gemini | `adapters.adapter`, `codex.write`, `gemini.write` |
| 422-458 | `position` | writes and prints a node's positional map — its body, read through the skill type — `--node`, or every node's with `--all`; on a mask it renders and prints the map and writes nothing; with `--hook` it is the position hook, reading a PostToolUse event on standard input; exits 1 with no root and no `--hook`, or on an unknown node | a person, an agent, the plugin's hook | `position.write_map`, `position.write_maps`, `position.hook`, `Skill.read` |
| 459-470 | `unproject` | refuses a mask in one line (`_refuse_mask`); otherwise retires every placement of a tree into a target, its links removed and its ledger entries dropped; prints how many | a person, an agent | `forest.unproject` |
| 471-486 | `detectors` | lists the detectors installed — SkillTree's own for a Claude Code plugin among them once its package is installed: each kind, its table's heading and columns, and who speaks for it; a plug-in that failed to load is named and the command exits 1; with none registered — a source checkout not installed — a line saying so and how to install the package, exit 0 | a person, an agent | `detect.detectors`, `detect.load_errors` |
| 487-514 | `plugin` | reads the Claude Code plugin in a folder through Claude Code's own validator (`claude_plugin.read_plugin`): prints its name, its version and the line counting its parts, each kind of part with its names (a kind given as a mapping named by its keys, a kind that is neither passed over, each part named by `claude_plugin.part_name`, so a part of any type is named and none makes a traceback), then each finding; `--json` prints the row and the findings whole; exits 1 on an error, or when the folder holds no plugin | a person, an agent, a program that holds a plugin and no tree | `claude_plugin.read_plugin`, `claude_plugin.part_name`, `json`, `dataclasses.asdict` |
| 515-558 | `pack` | packs the skills or the tree in each source folder into a target folder as a Claude Code plugin (`plugin_maker.make_plugin`): `--manifest` gives a JSON file of `plugin.json`'s keys, refused when it is no JSON object, `--name`, `--version`, `--description` and `--author` standing in place of its own, the name the target folder's when nothing gives one; `--parts` a folder whose files go into the plugin beside its skills; prints each finding, then the refusal, exit 1, or what was packed, what Claude Code lists of it, each file packed whose name begins with a dot, and each file there that was kept | a person, an agent | `plugin_maker.make_plugin` |
| 559-581 | `project` | refuses a mask in one line (`_refuse_mask`); otherwise, a refusal of `forest.project` one line, exit 1, links a tree into a skills folder by a policy and a link form | a person, an installer | `forest.project`, `_refuse_mask` |
| 582-604 | `mask` | writes the starting mask over a folder's skills, `--name` for its root over two or more; `--skills` a skills folder kept elsewhere that the mask takes in too; `--dry-run` prints the tree the mask would be and writes nothing; else prints the file, how many skills and nodes, and the commands that arrange it and show it; exits 1, with the reason, on a masked folder or one with no skill | a person, an agent | `mask.mask`, `_show` |
| 605-616 | `unmask` | removes a folder's mask; exits 1 when it holds none | a person, an agent | `mask.unmask` |
| 617-638 | `view` | the list's text for a session standing at a folder — every covering mask's top layer, then the names it stands in place of and each folder no tree covers with its remedy line — or, with `--json`, the whole answer the plugin's mod reads; `--mask` adds a mask, `--also` a folder whose skills Claude Code added, `--remedy` the line | a person, the plugin's mod (`hooks/register.ts`) | `mask.view` |
| 639-661 | `listing` | any program's list of skills, read as JSON on standard input, printed as the entries to show in its place (`mask.listing`); `--mask`, `--also` and `--remedy` as `view`; exits 1 when standard input is no list of objects each with a `name` | a person, a program that draws a list of skills | `mask.listing` |
| 662-680 | `enter` | prints the page for entering a node, `--tree` the mask's folder or a session's folder, `--mask` and `--also` as `view`, `--tool` the tool by which the agent reading the page enters a node, `--shell` for one that enters by running this command; exits 1 when no mask holds the node | a person, the plugin's mod | `mask.enter` |
| 681-700 | `export` | writes the mask as a tree of folders into an empty target, checked by the gate; prints the target and each violation, exiting 1 when one is an error | a person, an agent | `mask.export` |
| 701-737 | `demo` | builds a small tree in a temporary folder, shows the root's body — its breadcrumbs — read through the skill type, a path down, the gate passing, then the gate catching a renamed child | a person trying it | `materialize`, `validate`, `Skill.read` (the root's body) |
| 738-739 | `__main__` | runs the group when the module is run | `python -m skilltree.cli` | `main` |

