# Surfacing and rows — project, forests, the rows a node holds

REFERENCE DETAIL — READ when its topic is the active task; NOT deprecated, NOT skippable

Details `DESIGN.md` §4. The versions that change these files are in `the-versions.md`: 0.5.0 (detectors, a node's rows
held per kind, `rows.py`), 1.0.0 (the ledger of placements, a missing projection reported and restored), 1.4.0 (the
Claude Code plugin detector, `claude_plugin.py`; `refresh_detectors` dropping its refusals; `fold` writing the manifest
only after the node's page). Each file's table below is that file's lines as they are written, and the design of this
group states what they are to become; a version's stage names the rows it rewrites — 1.4.0's: `detect.py`'s docstring
and `refresh_detectors`, `rows.py`'s `add_row`, and a table of its own for `claude_plugin.py`; the rest of its
rows, in the other group pages, the stage names by page.

## The design of this group

**Surfacing** is `forest.py`. A platform reads skills from a skills folder one layer deep, so a tree is put in front
of it by linking entry points into that folder, never by copying, so the tree stays the one source. `project` is the
one operation. Its progressive policy links the root and its first-layer branches; its flat policy links the skill
folders a node's rows point at and the node itself, so each is found at the top. Before either, it localizes the
tree's breadcrumbs, because a tree read through a link resolves only absolute paths. `_symlink` makes every link: it
replaces an existing link or file at the same path, refuses to link a path onto itself, and writes the target absolute
or relative. `link_tree` is the progressive projection kept under its first name, `build_forest` one forest root over
several trees, and `list_links` and `unlink` see and remove links, touching no real folder. Every projection is
recorded in the tree's ledger of placements, and measured against what the tree projects now: a link removed by
hand, left dangling or left over by an earlier shape of the tree is a drift `cohere` reports and `emit` repairs; a
link another tree holds in the same place is reported and never overwritten; `unproject` retires a place on purpose,
removing only this tree's links. A forest root is no tree's projection and no ledger records it.

**Detectors** are `detect.py`. A tree's nodes are skill folders; SkillTree knows one other kind, a Claude Code plugin,
through the detector it ships (below), and a package teaches it any other kind by plugging in a detector, under the
entry-point group `skilltree.detectors` or by `register` in a running program. A
detector names its kind, recognizes one in a folder, says what its table shows, and checks a row, returning problems
that are plain records: a kind, a level, a file, what is wrong, why, and the fix. Two detectors may name one kind: the
first defines it and both check it. The installed detectors are read from the entry points once per process and held,
so a `discover` of many folders and a `validate` of many rows read them once; `discover` hands a detector each folder it asks about absolute, whatever path the tree was named by, and reads a row's relative path from that folder, so a row naming the folder it was given points at it from anywhere; `refresh_detectors` drops what is held so
the next call reads them again, and `load_errors` names the failures of the read it holds; it drops the row names it
refused with them, so a refusal is named only by the read that made it. SkillTree ships one detector, the Claude Code
plugin's, and its source names no other kind but a skill.

**The Claude Code plugin detector** is `claude_plugin.py`, registered under `skilltree.detectors` by SkillTree's own
`pyproject.toml`, so `detectors()` finds it the way it finds any other. `PluginDetector` speaks for the kind
`claude-code-plugin`, its heading "Claude Code plugins", its columns `version` and `holds` (a table cell shows a
value as text, so the parts are shown as the line that counts them). Its `detect` answers
for a folder holding `.claude-plugin/plugin.json` and no other, and not for one that keeps skills of its own in
`.claude/skills` (`holds_skills`): those are nodes of the tree, so they stay nodes, as any folder's below do, and the folder
has no row, where a claimed folder would leave the tree (`cohere._is_tree_child`) and its skills with it; it runs `claude plugin validate <folder> --json` once,
with a time limit, and builds the row: the `name` and `version` of `plugin.json` (the report names neither; a plugin
with no `name` takes its folder's), its description as `what_for` when it is text, the folder, made absolute, as `skill_path`, the report's `provides` kept whole as `parts`, and
`holds`, one line counting the parts of each kind (`1 skill · 1 hook · 1 module`). Its `check` runs the validator on the row's folder, resolved from the node's folder, and turns each entry of the
`errors` and `warnings` lists the report gives — under `manifest`, and under each file of `contents` — into a `Problem`
of that level: an entry holds `path` (the field it is about), `message` and `code`, which may be null, so its kind is the
`code`, or `plugin-manifest` where it is null, its detail the `path` and the `message`, and its file the `file` of the
manifest or content entry that holds it; the report's `directory` findings, the plugin directory's checks of a
submission, are not taken. A manifest the validator refuses gives a report whose `provides` is null and whose `contents`
is empty: `detect` returns the row with no `parts` or `holds`, and `check` returns the manifest's errors. A report that
names no parts and gives no error to say why — a Claude Code whose validator does not report a plugin's parts — gives
the same row, and `check` one warning, `plugin-not-read`, naming `claude update` as the fix. Every value of the report
is read as data of any type: a list or a mapping of another shape is passed over, and a part or a field that is not
text is written as its JSON, so no report makes a traceback. Where `claude`
is not on the PATH, or runs past its time limit, `detect` still returns a row — the name and version, no parts — and
`check` returns one warning, `plugin-not-read`, naming Claude Code as what to install. The `name` and `version` come from
`plugin.json` as written, a `plugin.json` that does not parse giving the folder's name and no version. `read_plugin(folder)` is the
same reading for one folder, returning the row and its findings, for a program that holds a plugin and no tree; the
command `skilltree plugin` prints it, naming each part by `part_name`. The module finds no part of a plugin itself and names no program built on
SkillTree.

**Rows on a node** are pointers a node holds, by kind: a name, what the thing is for, where it lives, and whatever its
detector's columns add. `discover` puts on a node the rows the detectors find in the folders beside it; `rows.py`'s
`add_row` adds one by hand, by name, and rewrites only that node's `SKILL.md`; `fold` is `add_row` with the plain kind,
a pointer row no detector speaks for. A node keeps each kind's heading and columns with its rows, so its tables are
written, regenerated and checked for resolving paths the same way when the detector is not installed. A kind has
one table on a node: a heading that changes replaces the table under the earlier one, and columns recorded earlier
are kept after the ones a detector names. A row's name is one path segment, refused anywhere else, since a flat
projection makes it a folder name; where two detectors speak for one kind, the first in load order gives the kind its
heading and columns on every path.

## `src/skilltree/forest.py` — 285 lines

Imported by `__init__.py`, the command line's `project` and `unproject`, coherence's `cohere` and `emit` (the ledger of
placements) and `position.installed`. It imports the model, and coherence's `relink`.

| lines | what it is | what it does | called by | calls |
|---|---|---|---|---|
| 1-18 | the module's docstring | why a tree is surfaced by links, and the two policies | — | — |
| 19-27 | imports and `_CRUMB` | `json` for the ledger; the breadcrumb line a forest root writes | `build_forest` | — |
| 28-31 | `_skill_dir` | a node's skill folder | `_plan`, `build_forest` | — |
| 32-47 | `_symlink` | one link made or replaced, absolute or relative; a link onto its own target refused | `project`, `build_forest` | `os.path.relpath` |
| 48-83 | `_plan` | what a projection of the tree into a place links, as the tree is now: progressive, the root and its first-layer branches; flat, what every row of every kind of the chosen node points at (a folder, or the folder that holds the file) and the node itself, never a node into its own folder, never a row whose name is not one path segment or that holds no path (`row_path`) | `project`, `missing_placements` | `find_node`, `row_kinds`, `is_row_name`, `row_path`, `_skill_dir` |
| 84-124 | `project` | localizes the tree's breadcrumbs and maps, then makes every link of the plan but those it is asked to spare, absolute or relative, and records the projection; returns the links made | `link_tree`, `restore_placements`, `cli project_cmd`, callers of the library, the tests | `cohere.relink`, `SkillTree.load`, `_plan`, `_symlink`, `_record` |
| 125-133 | `LEDGER` and `_ledger` | the ledger of placements, `.skilltree-placements.json` beside the manifest, this machine's places and never shipped; read | every ledger function | `json` |
| 134-141 | `_save_ledger` | the ledger written, or removed when it holds none | `_record`, `unproject` | `json` |
| 142-153 | `_record` | one placement recorded — where, by which policy, link form and node, and each link with what it points at — replacing an earlier one of the same place, policy and node | `project` | `_ledger`, `_save_ledger` |
| 154-158 | `placements` | every placement the ledger holds | `position.installed`, callers of the library, the tests | `_ledger` |
| 159-163 | `_inside` | whether what a path resolves to, a dangling link's target too, lies inside a folder | `missing_placements`, `unproject` | `os.path.realpath` |
| 164-193 | `missing_placements` | each placement measured against what the tree projects now: its links absent, dangling or pointing elsewhere in the tree (`missing`), its earlier links the tree no longer projects (`stale`), and its links another tree holds (`taken`) | `cohere.cohere`, `restore_placements`, the tests | `_ledger`, `SkillTree.load`, `_plan`, `_inside` |
| 194-210 | `restore_placements` | each placement made what the tree projects now: its stale links removed, its missing ones made, a link another tree holds spared; returns the links made | `cohere.emit` | `missing_placements`, `unlink`, `project` |
| 211-227 | `unproject` | a place retired: its links that point into this tree removed, never a real folder and never another tree's, and its ledger entries dropped, so `cohere` asks for it no more | `cli unproject_cmd`, callers of the library, the tests | `unlink`, `_ledger`, `_inside`, `_save_ledger` |
| 228-236 | `link_tree` | the progressive, absolute projection | the tests, callers of the earlier name | `project` |
| 237-262 | `build_forest` | a forest root whose breadcrumbs lead to each member tree's root, linked into the skills folder; it is no tree's projection, so no ledger records it | the tests | `SkillTree.load`, `Skill.new`, `Skill.write`, `_symlink` |
| 263-273 | `list_links` | every link in a skills folder and whether it resolves | the tests | — |
| 274-285 | `unlink` | removes named links, never a real folder | `restore_placements`, `unproject`, the tests | — |

## `src/skilltree/rows.py` — 123 lines

The one operation that adds a row by hand. Imported by `__init__.py` — which also answers `skilltree.tome`, the name 0.3.0 gave this module, with it — and by the command line's `fold`; the programs outside SkillTree that import it are found by the release flow's search and are written nowhere in this design.

| lines | what it is | what it does | called by | calls |
|---|---|---|---|---|
| 1-13 | the module's docstring | what a row is, the plain kind and a detector's kind, `add_row` as the operation that adds one, and `fold` as `add_row` with the plain kind | — | — |
| 14-20 | imports | the detectors' `for_kind` and `heading_of`; the model, the mask's file name `MASK_FILE` among it | — | — |
| 21-116 | `add_row` | on a folder that holds a mask and no `skilltree.json`, reads the mask, selects the node by its identity, coordinate or name as `place` does (`mask.node_path`), stores the row's path absolute (the mask keeps it relative to itself) and saves the mask, writing nothing into any skill; otherwise refuses a missing manifest, a plain-kind target with no `SKILL.md`, a target that does not exist and an unknown node (selected by name or coordinate); points the row at the target's `SKILL.md` when it has one, else at the target; names it from the skill's `name`, read through the skill type, else its folder (a file's folder), and refuses a name that is not one path segment; stores its path relative to the node's skill folder unless asked for absolute; records the kind's heading and columns from its defining detector, or the extra keys given when none is installed, keeping every column the kind already had (`model.set_kind_meta`); upserts by name; rewrites only the node's `SKILL.md`, and only then saves the manifest, so a page that cannot be written — a row with no `skill_path` on the node — is refused in words and leaves the manifest as it was; reports the row and whether it replaced one | `fold`, `cli fold_cmd`, callers of the library, the tests | `Skill.read`, `cohere._rewrite_node_md`, `find_node`, `mask.load_mask`, `mask.node_path`, `SkillTree.load`, `SkillTree.save`, `detect.for_kind`, `model.set_kind_meta` |
| 117-123 | `fold` | `add_row` with the plain kind | callers of the library, the tests | `add_row` |

## `src/skilltree/detect.py` — 167 lines

The detectors: the one way a package teaches SkillTree a kind beyond a skill (`DESIGN.md` §4). Imported by `__init__.py`, `rows.py`, `cohere.py`, `validate.py` and the command line's `detectors`. It imports only the standard library. The entry points are read once per process and held, so a program measuring many folders pays for them once; `refresh_detectors` drops what is held.

| lines | what it is | what it does | called by | calls |
|---|---|---|---|---|
| 1-14 | the module's docstring | what a detector is, the one path every kind takes through SkillTree, how one is registered, that the entry points are read once and held until `refresh_detectors`, and that SkillTree ships one, for a Claude Code plugin, registered under the same group by its own build file | — | — |
| 15-24 | imports and constants | `GROUP`, the entry-point group `skilltree.detectors`; `LEVELS`, a finding's two levels | — | `importlib.metadata.entry_points` |
| 25-42 | `Problem` | one thing a check found wrong with a row, a plain record: its kind, exactly what is wrong, its level (error or warning), the file, why it is wrong, what fixes it, and the detector it came from; printed as one line | a detector's `check`, `check_row`, `validate._check_rows` | — |
| 43-59 | `Detector` | a detector for one kind: `kind`, `heading`, `columns`, `name`; `detect(folder)` returns a row or nothing; `check(row, node_dir)` returns problems; a package subclasses it or passes any object with the same members | packages that plug a kind in, the tests | — |
| 60-65 | the module's state | `_registered`, the detectors a running program added; `_held`, the detectors the entry points gave, none until the first read; `_load_errors`, the failures of the read `_held` holds; `_refused`, each row a detector offered under a name that is not one path segment | the functions below | — |
| 66-71 | `register` | adds a detector once | a program that plugs a detector in without installing a package, the tests | — |
| 72-76 | `unregister` | removes a registered detector | the tests | — |
| 77-93 | `_from_entry_points` | the first time, loads every entry point of the group in name order, making an instance of a class or a factory, a plug-in that fails to load recorded with its reason and skipped, and holds the result and its failures; every later call answers from what is held | `detectors` | `entry_points` |
| 94-102 | `refresh_detectors` | drops what is held, its failures, and the row names refused with it, so the next call reads the entry points again and `load_errors` names only what the new read refuses — after a package registering a detector is installed or removed while the program runs | callers of the library, the tests | — |
| 103-108 | `detectors` | every detector installed (from the held read), then every one registered | `for_kind`, `detect_found`, `cli detectors_cmd`, the tests | `_from_entry_points` |
| 109-115 | `load_errors` | the entry points that failed in the held read, and every row refused for its name | `cli detectors_cmd`, the tests | — |
| 116-120 | `for_kind` | the detectors that speak for a kind, the defining one first | `check_row`, `rows.add_row`, `validate._check_rows` | `detectors` |
| 121-124 | `who` | a detector's name for a finding: its `name`, else its kind | `check_row`, `cli detectors_cmd` | — |
| 125-128 | `heading_of` | a detector's table heading: its `heading`, else its kind capitalized | `rows.add_row`, `cohere._attach_rows`, `cli detectors_cmd` | — |
| 129-152 | `detect_found` | asks every detector about one folder: kind → the row found, by the first detector of the kind to return one, and the kind's defining detector, the first of that kind in the same load; a row whose name is not one path segment is not taken and is kept for `load_errors` | `detect_rows`, `cohere._attach_rows` | `detectors`, `model.is_row_name` |
| 153-157 | `detect_rows` | the same reading as kind → row alone | callers of the library, the tests | `detect_found` |
| 158-167 | `check_row` | every check of every detector of a kind on one row, each problem stamped with the detector it came from and held to the two levels | `validate._check_rows` | `for_kind`, `who` |

## `src/skilltree/claude_plugin.py` — 198 lines

The detector SkillTree ships: a Claude Code plugin, read through Claude Code's own validator (`DESIGN.md` §4). Registered under `skilltree.detectors` by `pyproject.toml`, so `detect._from_entry_points` loads it like any other; imported by `__init__.py` (`PluginDetector`, `read_plugin`) and by the command line's `plugin` (`read_plugin`, `part_name`). It imports `detect.py`'s `Detector` and `Problem`, the model's `is_row_name`, `node_skills_dir` and `row_path`, and the standard library, and runs `claude plugin validate <folder> --json` as a child process; it finds no part of a plugin itself and names no program built on SkillTree. It takes every value of the validator's report as data of any type: a value of the shape it reads is read, any other passed over or written as its JSON, never a traceback.

| lines | what it is | what it does | called by | calls |
|---|---|---|---|---|
| 1-13 | the module's docstring | what the detector is, why SkillTree ships it, that a plugin's parts come from the validator's `provides` and its name and version from `plugin.json`, that its check is the validator's errors and warnings with the `directory` findings left out, and how it is registered | — | — |
| 14-23 | imports | `json`, `shutil`, `subprocess`, `Path`; `detect.py`'s `Detector` and `Problem`; the model's `is_row_name`, `node_skills_dir` and `row_path` | — | — |
| 24-30 | the constants | `KIND`, the kind `claude-code-plugin`; `MANIFEST`, `.claude-plugin/plugin.json`; `TIMEOUT`, the seconds one validator run may take; `INSTALL`, the fix a plugin left unread for want of `claude` names; `UPDATE`, the fix a plugin left unread by a report that names no parts names | the functions below | — |
| 31-36 | `_PART` | how one part of each kind the validator names is called in the line that counts them, in the order that line takes | `holds` | — |
| 37-41 | `is_plugin` | whether a folder holds a plugin's manifest | `read_plugin`, `PluginDetector.detect`, `PluginDetector.check` | — |
| 42-48 | `holds_skills` | whether a folder keeps skills of its own in `.claude/skills` — nodes of a tree, which the detector leaves to the tree rather than claim the folder as a row | `PluginDetector.detect` | `node_skills_dir` |
| 49-57 | `_manifest` | `plugin.json` as written, or nothing when it cannot be read or is not a mapping | `row_for` | `json.loads` |
| 58-77 | `validate_report` | runs the validator on a folder within `TIMEOUT` and returns its report, or none and why: no `claude` on the PATH, a run past its time, a `claude` that cannot be run, or output that is no JSON report | `read_plugin`, `PluginDetector.detect`, `PluginDetector.check` | `shutil.which`, `subprocess.run`, `json.loads` |
| 78-82 | `_text` | a value of the report as text: a text as it is, any other value as its JSON (`42`, `null`, `["a"]`) | `part_name`, `findings` | `json.dumps` |
| 83-87 | `_listed` | a value of the report that should be a list: the list, or nothing when it is any other value | `findings` | — |
| 88-97 | `part_name` | how one part is named in the line naming its kind's parts: a text as it is; a mapping by its `name`, `path` or `event`, the first that holds a value; any other value, or a mapping holding none of the three, by its JSON | `cli plugin_cmd`, the tests | `_text` |
| 98-114 | `holds` | one line counting the parts of each kind (`1 skill · 1 hook · 1 module`), each in its own plural (`2 bin entries`), the kinds of `_PART` first in its order and any other kind after by the report's own key, a kind whose value is no list or mapping counted as none, `no parts` when there are none | `row_for` | — |
| 115-130 | `row_for` | a plugin's row: its `name` from `plugin.json` when it is one path segment, else the folder's; `what_for` its description when that is text, else empty; the folder made absolute as `skill_path`, so a folder named relative to the shell is pointed at from anywhere; its `version` as text; and, only when the report carries `provides` as a mapping, `parts` kept whole and `holds` | `read_plugin`, `PluginDetector.detect` | `_manifest`, `is_row_name`, `holds` |
| 131-162 | `findings` | the validator's verdict as findings: with no report, one warning `plugin-not-read` naming why and `INSTALL` as the fix; else each error and warning listed under `manifest` and under each entry listed in `contents` as a `Problem` of that level — a list that is any other value read as none, an entry or an item that is no mapping passed over — its kind the item's `code` when that is text, else `plugin-manifest`, its detail the `path` and the `message` and its file the entry's `file`, each as text; nothing from `directory`; and, when the report holds no `provides` mapping and no error to say why, one warning `plugin-not-read` with `UPDATE` as the fix | `read_plugin`, `PluginDetector.check` | `Problem`, `_listed`, `_text` |
| 163-175 | `read_plugin` | one plugin read with no tree: `{"ok", "row", "findings"}`, `row` none and one `not-a-plugin` error for a folder with no `plugin.json`, `ok` when no finding is an error | `__init__.py`, `cli plugin_cmd`, callers of the library, the tests | `is_plugin`, `validate_report`, `findings`, `row_for` |
| 176-182 | `PluginDetector` and its `__init__` | the detector for the kind `claude-code-plugin` — a folder holding `plugin.json` and no skills of its own in `.claude/skills`: its heading "Claude Code plugins", its columns `version` and `holds`, its name the kind | the entry point `skilltree.detectors` in `pyproject.toml`, read by `detect._from_entry_points`; the tests | `Detector.__init__` |
| 183-188 | `PluginDetector.detect` | answers only for a folder holding `plugin.json` and keeping no skills of its own in `.claude/skills` (`holds_skills`): runs the validator once and returns the row, with no parts when the report has none or there is no report | `detect.detect_found` | `is_plugin`, `validate_report`, `row_for` |
| 189-198 | `PluginDetector.check` | resolves the row's `skill_path` (`row_path`, so a path that is not text is none) from the node's folder when it is relative; a target that holds no `plugin.json` is one `not-a-plugin` error; else the validator's findings for the target | `detect.check_row` | `row_path`, `is_plugin`, `validate_report`, `findings` |

