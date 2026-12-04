# Surfacing and rows — project, forests, the rows a node holds

REFERENCE DETAIL — READ when its topic is the active task; NOT deprecated, NOT skippable

Details `DESIGN.md` §4. The versions that change these files are in `the-versions.md`: 0.5.0 (detectors, a node's rows
held per kind, `rows.py`), 1.0.0 (the ledger of placements, a missing projection reported and restored).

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

**Detectors** are `detect.py`. SkillTree knows a skill folder and nothing else; a package teaches it another kind by
plugging in a detector, under the entry-point group `skilltree.detectors` or by `register` in a running program. A
detector names its kind, recognizes one in a folder, says what its table shows, and checks a row, returning problems
that are plain records: a kind, a level, a file, what is wrong, why, and the fix. Two detectors may name one kind: the
first defines it and both check it. The installed detectors are read from the entry points once per process and held,
so a `discover` of many folders and a `validate` of many rows read them once; `refresh_detectors` drops what is held so
the next call reads them again, and `load_errors` names the failures of the read it holds. SkillTree ships no
detector and its source names no kind but a skill.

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
| 48-83 | `_plan` | what a projection of the tree into a place links, as the tree is now: progressive, the root and its first-layer branches; flat, what every row of every kind of the chosen node points at (a folder, or the folder that holds the file) and the node itself, never a node into its own folder, never a row whose name is not one path segment | `project`, `missing_placements` | `find_node`, `row_kinds`, `is_row_name`, `_skill_dir` |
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

## `src/skilltree/rows.py` — 117 lines

The one operation that adds a row by hand. Imported by `__init__.py` — which also answers `skilltree.tome`, the name 0.3.0 gave this module, with it — and by the command line's `fold`; the programs outside SkillTree that import it are found by the release flow's search and are written nowhere in this design.

| lines | what it is | what it does | called by | calls |
|---|---|---|---|---|
| 1-13 | the module's docstring | what a row is, the plain kind and a detector's kind, `add_row` as the operation that adds one, and `fold` as `add_row` with the plain kind | — | — |
| 14-20 | imports | the detectors' `for_kind` and `heading_of`; the model, the mask's file name `MASK_FILE` among it | — | — |
| 21-110 | `add_row` | on a folder that holds a mask and no `skilltree.json`, reads the mask, stores the row's path absolute (the mask keeps it relative to itself) and saves the mask, writing nothing into any skill; otherwise refuses a missing manifest, a plain-kind target with no `SKILL.md`, a target that does not exist and an unknown node; points the row at the target's `SKILL.md` when it has one, else at the target; names it from the skill's `name`, read through the skill type, else its folder (a file's folder), and refuses a name that is not one path segment; stores its path relative to the node's skill folder unless asked for absolute; records the kind's heading and columns from its defining detector, or the extra keys given when none is installed, keeping every column the kind already had (`model.set_kind_meta`); upserts by name; saves the manifest; rewrites only the node's `SKILL.md`; reports the row and whether it replaced one | `fold`, `cli fold_cmd`, callers of the library, the tests | `Skill.read`, `cohere._rewrite_node_md`, `find_node`, `SkillTree.load`, `SkillTree.save`, `detect.for_kind`, `model.set_kind_meta` |
| 111-117 | `fold` | `add_row` with the plain kind | callers of the library, the tests | `add_row` |

## `src/skilltree/detect.py` — 165 lines

The detectors: the one way a package teaches SkillTree a kind beyond a skill (`DESIGN.md` §4). Imported by `__init__.py`, `rows.py`, `cohere.py`, `validate.py` and the command line's `detectors`. It imports only the standard library. The entry points are read once per process and held, so a program measuring many folders pays for them once; `refresh_detectors` drops what is held.

| lines | what it is | what it does | called by | calls |
|---|---|---|---|---|
| 1-13 | the module's docstring | what a detector is, the one path every kind takes through SkillTree, how one is registered, that the entry points are read once and held until `refresh_detectors`, and that SkillTree ships none | — | — |
| 14-23 | imports and constants | `GROUP`, the entry-point group `skilltree.detectors`; `LEVELS`, a finding's two levels | — | `importlib.metadata.entry_points` |
| 24-41 | `Problem` | one thing a check found wrong with a row, a plain record: its kind, exactly what is wrong, its level (error or warning), the file, why it is wrong, what fixes it, and the detector it came from; printed as one line | a detector's `check`, `check_row`, `validate._check_rows` | — |
| 42-58 | `Detector` | a detector for one kind: `kind`, `heading`, `columns`, `name`; `detect(folder)` returns a row or nothing; `check(row, node_dir)` returns problems; a package subclasses it or passes any object with the same members | packages that plug a kind in, the tests | — |
| 59-64 | the module's state | `_registered`, the detectors a running program added; `_held`, the detectors the entry points gave, none until the first read; `_load_errors`, the failures of the read `_held` holds; `_refused`, each row a detector offered under a name that is not one path segment | the functions below | — |
| 65-70 | `register` | adds a detector once | a program that plugs a detector in without installing a package, the tests | — |
| 71-75 | `unregister` | removes a registered detector | the tests | — |
| 76-92 | `_from_entry_points` | the first time, loads every entry point of the group in name order, making an instance of a class or a factory, a plug-in that fails to load recorded with its reason and skipped, and holds the result and its failures; every later call answers from what is held | `detectors` | `entry_points` |
| 93-100 | `refresh_detectors` | drops what is held and its failures, so the next call reads the entry points again — after a package registering a detector is installed or removed while the program runs | callers of the library, the tests | — |
| 101-106 | `detectors` | every detector installed (from the held read), then every one registered | `for_kind`, `detect_found`, `cli detectors_cmd`, the tests | `_from_entry_points` |
| 107-113 | `load_errors` | the entry points that failed in the held read, and every row refused for its name | `cli detectors_cmd`, the tests | — |
| 114-118 | `for_kind` | the detectors that speak for a kind, the defining one first | `check_row`, `rows.add_row`, `validate._check_rows` | `detectors` |
| 119-122 | `who` | a detector's name for a finding: its `name`, else its kind | `check_row`, `cli detectors_cmd` | — |
| 123-126 | `heading_of` | a detector's table heading: its `heading`, else its kind capitalized | `rows.add_row`, `cohere._attach_rows`, `cli detectors_cmd` | — |
| 127-150 | `detect_found` | asks every detector about one folder: kind → the row found, by the first detector of the kind to return one, and the kind's defining detector, the first of that kind in the same load; a row whose name is not one path segment is not taken and is kept for `load_errors` | `detect_rows`, `cohere._attach_rows` | `detectors`, `model.is_row_name` |
| 151-155 | `detect_rows` | the same reading as kind → row alone | callers of the library, the tests | `detect_found` |
| 156-165 | `check_row` | every check of every detector of a kind on one row, each problem stamped with the detector it came from and held to the two levels | `validate._check_rows` | `for_kind`, `who` |

