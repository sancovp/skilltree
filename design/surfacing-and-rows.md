# Surfacing and rows — project, forests, the rows a node holds

REFERENCE DETAIL — READ when its topic is the active task; NOT deprecated, NOT skippable

Details `DESIGN.md` §4. The versions that change these files are in `the-versions.md`: 0.5.0 (detectors, a node's rows
held per kind, `rows.py`), 1.0.0 (the ledger of placements, a missing projection reported and restored), 1.4.0 (the
Claude Code plugin detector, `claude_plugin.py`; `refresh_detectors` dropping its refusals; `fold` writing the manifest
only after the node's page), 1.5.0 (the base plugin maker, `plugin_maker.py`). Each file's table below is that file's lines as they are written, and the design of this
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

**The base plugin maker** is `plugin_maker.py`, and `make_plugin` its one door, which the command line's `pack` opens. A
source is a masked folder, a tree in folders, a folder of skills, one skill's folder, or a list of these. A skill with no tree over it is
copied whole to `skills/<its folder's name>/`, byte for byte. A link in what is copied is refused when it leads out of
that folder, since a copy holds what a link leads to and a plugin is given to others; and since a whole folder goes along, the report's `hidden` names
each file whose name begins with a dot. A tree is packed as one skill, `skills/<its root's
identity>/`: that folder holds the root's skill and, in `tree/`, the whole tree in folders, valid by the gate where it
stands. Claude Code lists only what sits directly in `skills/`, so it lists the root alone; the root's breadcrumbs lead
into `tree/` by paths beneath `${CLAUDE_SKILL_DIR}`, which Claude Code fills in with the skill's own folder when it loads
the skill, and each page below names its children relative to its own folder, as in any tree that ships. An installed
plugin stands outside the project, where Claude Code asks before each Read and refuses it in a session with nobody to
ask, so the root's `allowed-tools` lets its reader read the tree beneath it and nothing else, every tool its author allows kept. A
tree in folders is copied by its nodes: their skills, their versions and what their rows point at, never another file of
the folder it stands in. The packed tree's manifest keeps no `skill_src`, so nothing in a plugin names a place it was
made from.

What is not a skill comes from the layer above, as `parts`: a path inside the plugin and its text, its bytes or a file or folder to
copy there — a README, an agent's definition, an icon. The maker carries them unread, refuses one on a path the plugin
already has, and has the validator read them with the rest, so a layer wraps the maker by calling it and never opens
what it made.

The plugin is made in a folder beside the target and read there by `read_plugin`. An error refuses it, the target left as
it was; so does a skill packed that the validator does not list. With no `claude` to ask, the plugin is made and the
report says `checked` false with the detector's warning. The maker leaves its record in the plugin, `.skilltree-plugin.json`: each file
it wrote and its checksum. Made again over a target it made before, it takes away what it wrote and no longer has and
keeps every file it did not write — a changelog, a repository — and it refuses, naming them, a file of its own that was
changed since, a file that is not its own where the plugin needs the path, and a link it would have to write through. A run stopped half-way leaves a record that names both plugins, so the next run
takes its files for the maker's own and finishes. A target that holds anything with no such
record is refused.

## `src/skilltree/forest.py` — 334 lines

Imported by `__init__.py`, the command line's `project` and `unproject`, coherence's `cohere` and `emit` (the ledger of
placements) and `position.installed`. It imports the model, and coherence's `relink`.

| lines | what it is | what it does | called by | calls |
|---|---|---|---|---|
| 1-18 | the module's docstring | why a tree is surfaced by links, and the two policies | — | — |
| 19-29 | imports and `_CRUMB` | `json` for the ledger; the breadcrumb line a forest root writes | `build_forest` | — |
| 30-33 | `_skill_dir` | a node's skill folder | `_plan`, `build_forest` | — |
| 34-51 | `_symlink` | one link made or replaced, absolute or relative; a link onto its own target not made, and a file or a folder in its place refused | `project`, `build_forest` | `os.path.relpath` |
| 52-87 | `_plan` | what a projection of the tree into a place links, as the tree is now: progressive, the root and its first-layer branches; flat, what every row of every kind of the chosen node points at (a folder, or the folder that holds the file) and the node itself, never a node into its own folder, never a row whose name is not one path segment or that holds no path (`row_path`) | `project`, `missing_placements` | `find_node`, `row_kinds`, `is_row_name`, `row_path`, `_skill_dir` |
| 88-136 | `project` | refuses, before anything is changed, a place holding what is a person's (`_not_ours`, `_projected`); localizes the tree's breadcrumbs and maps, then makes every link of the plan but those it is asked to spare, absolute or relative, and records the projection; returns the links made | `link_tree`, `restore_placements`, `cli project_cmd`, callers of the library, the tests | `cohere.relink`, `SkillTree.load`, `_plan`, `_symlink`, `_record` |
| 137-158 | `LEDGER` and `_ledger` | the ledger of placements, `.skilltree-placements.json` beside the manifest, this machine's places and never shipped; read, a file that is no ledger refused with a `ManifestError` naming it and what to do | every ledger function | `json` |
| 159-168 | `_save_ledger` | the ledger written beside itself and put in its place, so a write cut short leaves the old one, or removed when it holds none | `_record`, `unproject` | `json` |
| 169-180 | `_record` | one placement recorded — where, by which policy, link form and node, and each link with what it points at — replacing an earlier one of the same place, policy and node | `project` | `_ledger`, `_save_ledger` |
| 181-185 | `placements` | every placement the ledger holds | `position.installed`, callers of the library, the tests | `_ledger` |
| 186-190 | `_inside` | whether what a path resolves to, a dangling link's target too, lies inside a folder | `missing_placements`, `unproject` | `os.path.realpath` |
| 191-195 | `_projected` | whether a link leads into a tree in folders, so that it is some tree's projection | `project` | `os.path.realpath` |
| 196-210 | `_not_ours` | the names of a projection whose place holds what this tree did not put there: a file, a folder, or a link that leads neither where the tree would lead it, nor into the tree, nor where its ledger says it led | `project`, `missing_placements` | `_inside` |
| 211-238 | `missing_placements` | each placement measured against what the tree projects now: its links absent, dangling or pointing elsewhere in the tree (`missing`), its earlier links the tree no longer projects (`stale`), the names whose place holds what is not this tree's (`taken`), and whether the node it placed flat has left the tree (`node_gone`) | `cohere.cohere`, `restore_placements`, the tests | `_ledger`, `SkillTree.load`, `_plan`, `_inside` |
| 239-259 | `restore_placements` | each placement made what the tree projects now: its stale links removed, its missing ones made, a link another tree holds spared, the place of a node the tree no longer holds retired; returns the links made | `cohere.emit` | `missing_placements`, `unlink`, `project` |
| 260-276 | `unproject` | a place retired: its links that point into this tree removed, never a real folder and never another tree's, and its ledger entries dropped, so `cohere` asks for it no more | `cli unproject_cmd`, callers of the library, the tests | `unlink`, `_ledger`, `_inside`, `_save_ledger` |
| 277-285 | `link_tree` | the progressive, absolute projection | the tests, callers of the earlier name | `project` |
| 286-313 | `build_forest` | refuses a skill of that name that is no forest's page; a forest root whose breadcrumbs lead to each member tree's root, linked into the skills folder; it is no tree's projection, so no ledger records it | the tests | `SkillTree.load`, `Skill.new`, `Skill.write`, `_symlink` |
| 314-324 | `list_links` | every link in a skills folder and whether it resolves | the tests | — |
| 325-334 | `unlink` | removes named links, never a real folder | `restore_placements`, `unproject`, the tests | — |

## `src/skilltree/rows.py` — 153 lines

The one operation that adds a row by hand. Imported by `__init__.py` — which also answers `skilltree.tome`, the name 0.3.0 gave this module, with it — and by the command line's `fold`; the programs outside SkillTree that import it are found by the release flow's search and are written nowhere in this design.

| lines | what it is | what it does | called by | calls |
|---|---|---|---|---|
| 1-13 | the module's docstring | what a row is, the plain kind and a detector's kind, `add_row` as the operation that adds one, and `fold` as `add_row` with the plain kind | — | — |
| 14-23 | imports | the detectors' `for_kind` and `heading_of`; the model, the mask's file name `MASK_FILE` among it | — | — |
| 24-133 | `add_row` | on a folder that holds a mask and no `skilltree.json`, reads the mask, selects the node by its identity, coordinate or name as `place` does (`mask.node_path`), stores the row's path absolute (the mask keeps it relative to itself) and saves the mask, writing nothing into any skill; otherwise refuses a missing manifest, a plain-kind target with no `SKILL.md`, a target that does not exist and an unknown node (selected by name or coordinate); points the row at the target's `SKILL.md` when it has one, else at the target; a row of a kind a detector speaks for is the row that detector gives for the target, with whatever is named here in place of its own; names it from the skill's `name`, read through the skill type, else its folder (a file's folder), and refuses a name that is not one path segment; stores its path relative to the node's skill folder unless asked for absolute; records the kind's heading and columns from its defining detector, or the extra keys given when none is installed, keeping every column the kind already had (`model.set_kind_meta`); upserts by name; rewrites only the node's `SKILL.md`, its paths absolute where the tree is written so, and only then saves the manifest, so a page that cannot be written — a row with no `skill_path` on the node — is refused in words and leaves the manifest as it was; reports the row and whether it replaced one; a description someone changed in that page taken into the node first (`wrote.take_in`), and the record brought up to it (`wrote.note`) | `fold`, `cli fold_cmd`, callers of the library, the tests | `Skill.read`, `cohere._rewrite_node_md`, `find_node`, `mask.load_mask`, `mask.node_path`, `SkillTree.load`, `SkillTree.save`, `detect.for_kind`, `detect.detect_found`, `cohere.is_localized`, `model.set_kind_meta` |
| 134-139 | `fold` | `add_row` with the plain kind | callers of the library, the tests | `add_row` |
| 140-153 | `lead_on` | before a tree read from another tree's manifest is written elsewhere: each row whose relative path would lead nowhere from its new node, and leads to something from where the manifest stands, given the path to that same thing | `cli build_cmd` | `placed` |

## `src/skilltree/detect.py` — 180 lines

The detectors: the one way a package teaches SkillTree a kind beyond a skill (`DESIGN.md` §4). Imported by `__init__.py`, `rows.py`, `cohere.py`, `validate.py` and the command line's `detectors`. It imports only the standard library. The entry points are read once per process and held, so a program measuring many folders pays for them once; `refresh_detectors` drops what is held.

| lines | what it is | what it does | called by | calls |
|---|---|---|---|---|
| 1-14 | the module's docstring | what a detector is, the one path every kind takes through SkillTree, how one is registered, that the entry points are read once and held until `refresh_detectors`, and that SkillTree ships one, for a Claude Code plugin, registered under the same group by its own build file | — | — |
| 15-24 | imports and constants | `GROUP`, the entry-point group `skilltree.detectors`; `LEVELS`, a finding's two levels | — | `importlib.metadata.entry_points` |
| 25-42 | `Problem` | one thing a check found wrong with a row, a plain record: its kind, exactly what is wrong, its level (error or warning), the file, why it is wrong, what fixes it, and the detector it came from; printed as one line | a detector's `check`, `check_row`, `validate._check_rows` | — |
| 43-59 | `Detector` | a detector for one kind: `kind`, `heading`, `columns`, `name`; `detect(folder)` returns a row or nothing; `check(row, node_dir)` returns problems; a package subclasses it or passes any object with the same members | packages that plug a kind in, the tests | — |
| 60-66 | the module's state | `_registered`, the detectors a running program added; `_held`, the detectors the entry points gave, none until the first read; `_load_errors`, the failures of the read `_held` holds; `_refused`, each row a detector offered under a name that is not one path segment | the functions below | — |
| 67-72 | `register` | adds a detector once | a program that plugs a detector in without installing a package, the tests | — |
| 73-77 | `unregister` | removes a registered detector | the tests | — |
| 78-94 | `_from_entry_points` | the first time, loads every entry point of the group in name order, making an instance of a class or a factory, a plug-in that fails to load recorded with its reason and skipped, and holds the result and its failures; every later call answers from what is held | `detectors` | `entry_points` |
| 95-104 | `refresh_detectors` | drops what is held, its failures, the row names refused with it and the folders a detector failed on, so the next call reads the entry points again and `load_errors` names only what the new read refuses — after a package registering a detector is installed or removed while the program runs | callers of the library, the tests | — |
| 105-110 | `detectors` | every detector installed (from the held read), then every one registered | `for_kind`, `detect_found`, `cli detectors_cmd`, the tests | `_from_entry_points` |
| 111-117 | `load_errors` | the entry points that failed in the held read, every row refused for its name, and every folder a detector's `detect` failed on, with why | `cli detectors_cmd`, the tests | — |
| 118-122 | `for_kind` | the detectors that speak for a kind, the defining one first | `check_row`, `rows.add_row`, `validate._check_rows` | `detectors` |
| 123-126 | `who` | a detector's name for a finding: its `name`, else its kind | `check_row`, `cli detectors_cmd` | — |
| 127-130 | `heading_of` | a detector's table heading: its `heading`, else its kind capitalized | `rows.add_row`, `cohere._attach_rows`, `cli detectors_cmd` | — |
| 131-159 | `detect_found` | asks every detector about one folder: kind → the row found, by the first detector of the kind to return one, and the kind's defining detector, the first of that kind in the same load; a row whose name is not one path segment is not taken and is kept for `load_errors`; a detector that raises finds nothing there, is kept for `load_errors`, and stops no other | `detect_rows`, `cohere._attach_rows` | `detectors`, `model.is_row_name` |
| 160-164 | `detect_rows` | the same reading as kind → row alone | callers of the library, the tests | `detect_found` |
| 165-180 | `check_row` | every check of every detector of a kind on one row, each problem stamped with the detector it came from and held to the two levels; a check that raises is itself an error, `check-failed` | `validate._check_rows` | `for_kind`, `who` |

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

## `src/skilltree/plugin_maker.py` — 492 lines

The base plugin maker (`DESIGN.md` §4). Imported by `__init__.py` (`make_plugin`) and by the command line's `pack`. It
imports the plugin detector, `Problem`, the model and the skill type, and, inside the functions that use them, the mask,
`cohere.py`'s page writers, the positional map's and the gate; it writes no page and no manifest of a tree itself. It names no program built on SkillTree.

| lines | what it is | what it does | called by | calls |
|---|---|---|---|---|
| 1-12 | the module's docstring | what the maker makes: a plain skill copied whole, a tree packed as its root's skill with the tree in folders inside that skill's folder, the manifest, the whole read through the detector before it is put in place; that it carries a layer's parts without reading them, and lists nothing | — | — |
| 13-29 | imports | the standard library; `claude_plugin.py`'s `MANIFEST` and `read_plugin`; `Problem`; the model's names; the skill type | — | — |
| 30-34 | the constants | `RECORD`, the file at the plugin's root that names every file the maker wrote with its checksum; `SKILL_DIR`, `${CLAUDE_SKILL_DIR}`, which Claude Code fills in with the skill's own folder; `_LEFT_OUT`, the caches and repositories no copy carries | the functions below | — |
| 35-38 | `_Refused` | what keeps a plugin from being made, in words | every function below | — |
| 39-84 | `make_plugin` | the maker: the manifest checked, the plugin made in a folder beside the target, the parts added, the target's own files copied in, the whole read, and only then put in place; every refusal given as `ok` false with an `error`, the target untouched | `__init__.py`, `cli pack_cmd`, a layer that wraps it, the tests | `_manifest`, `_pack`, `_add_parts`, `_files`, `_against`, `_read`, `_put` |
| 85-103 | `_manifest` | `plugin.json`'s keys: `name`, one word; `version` and `description`, text; the author as a mapping; then the further `fields`, none of which may be one of those four | `make_plugin` | `is_row_name` |
| 104-108 | `_write` | writes text or bytes, making the folder | `make_plugin`, `_add_parts`, `_put` | — |
| 109-134 | `_add_parts` | puts each part a layer hands in at its path — text, bytes, a file or a whole folder — and refuses one outside the plugin, one made from nothing, and one on a path the plugin already has, the manifest and the record among them | `make_plugin` | `_held`, `_write` |
| 135-144 | `_held` | every file under a folder but caches and repositories | `_add_parts` | — |
| 145-173 | `_pack` | each source's skills copied into `skills/`: a tree as one, named by its root's identity, any other folder's skills each by its folder's name; refuses no source, a source that is no folder, two skills of one name, a target inside a folder it would hold, and a link that leads out of one (`_closed`); gives the names Claude Code will list | `make_plugin` | `_tree_of`, `_skills_from`, `_sources`, `_addressed`, `_pack_tree`, `_loads`, `_targets`, `_closed` |
| 174-181 | `_loads` | refuses a skill that would not load, in the skill type's words | `_pack`, `_pack_tree` | `Skill.problems` |
| 182-186 | `_left_out` | whether a path goes through a cache or a repository, which no copy carries | `_closed` | — |
| 187-204 | `_closed` | refuses a folder holding a link that leads out of it, to nothing, into what no copy carries, or to a folder with a link to a folder in it: a copy holds what a link leads to | `_pack`, `_add_parts` | — |
| 205-213 | `_tree_of` | the tree a folder holds and where it stands: its `skilltree.json`, else a mask in it or inside its `.claude`, else none | `_pack` | `SkillTree.load`, `mask.load_mask` |
| 214-226 | `_skills_from` | the skills a folder with no tree gives: itself, else those of its `.claude/skills`, else those it holds directly, its maps left out; refused when there are none | `_pack` | `node_skills_dir`, `position.is_map_dir` |
| 227-234 | `_walk` | each node of a tree in folders with its folder | `_sources`, `_copy_tree` | — |
| 235-239 | `_addressed` | a copy of a tree in the folder form with every coordinate given | `_pack`, `_pack_tree`, `_copy_tree` | `assign_coords` |
| 240-252 | `_sources` | every skill folder a tree holds, its versions' too, where each stands | `_pack`, `_pack_tree` | `mask.pointers`, `version_identity` |
| 253-262 | `_targets` | the folder each row of a tree points at, where it stands | `_pack` | `row_path` |
| 263-315 | `_pack_tree` | a tree packed as its root's skill: refused where `validate` finds an error in it; refused where it names a version of a skill it does not hold; written as a tree in folders (`mask.export` for a mask, `_copy_tree` for one in folders), its manifest's `skill_src` paths left out so it names no place outside it, and passed through the gate again; the root's skill copied to the plugin's `skills/` with that tree in it, under `tree` or the first `tree-<n>` free, its breadcrumbs and rows written beneath `${CLAUDE_SKILL_DIR}`, and its reader let read there; a tree of one skill is that skill alone; the tree's record of what was written left out | `_pack` | `validate`, `mask.export`, `_copy_tree`, `cohere._rewrite_node_md`, `_grant` |
| 316-332 | `_grant` | adds to the skill's `allowed-tools` a `Read` of the tree beneath it, a text staying a text and a list, written either way, a list of lines, every tool the author allows kept and every remark left out | `_pack_tree` | `_items`, `Skill.get`, `Skill.raw`, `Skill.set` |
| 333-368 | `_items` | a YAML list's entries cut where no quotes and no brackets hold them together, its remarks left out | `_grant` | — |
| 369-400 | `_copy_tree` | a tree in folders copied: each node's skill and versions, and what its rows point at, and nothing else of the folder it stands in; then every page and map written portable, by its address, a tree written with no addresses given them | `_pack_tree` | `mask.row_copies`, `cohere._rewrite_node_md`, `cohere._rewrite_version_md`, `position.write_maps` |
| 401-407 | `_files` | every file under a folder with its checksum, a repository's left out | `make_plugin`, `_against` | — |
| 408-415 | `_hidden` | the files packed under a name that begins with a dot, for the report: a whole folder goes along, and a person may not have meant them to | `make_plugin` | — |
| 416-449 | `_against` | what the target holds against the plugin made: the files to keep, and those the maker wrote before that the plugin no longer has; refuses a target that is no folder or holds something with no record of the maker's, a file of the maker's changed since — one written by either run a stopped run's record names is not — and a kept file, a link or a folder standing where the plugin has a path of its own, a name that differs in capitals alone among them | `make_plugin` | `_files` |
| 450-469 | `_read` | what the plugin detector says of the plugin made, each path named as it will stand in the target, and an error for a skill packed that the validator does not list; whether the parts were read at all | `make_plugin` | `claude_plugin.read_plugin` |
| 470-492 | `_put` | the plugin put in place: the maker's files it no longer has removed with the folders they leave empty, each of its files moved there whole; the record first names what was there and what comes, and only at the end the plugin alone, so a run stopped half-way is made again | `make_plugin` | `_write` |
