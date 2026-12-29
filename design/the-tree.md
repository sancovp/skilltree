# The tree — the model, writing a tree, the gate

REFERENCE DETAIL — READ when its topic is the active task; NOT deprecated, NOT skippable

Details `DESIGN.md` §2 and the library's names in ITS INTERFACE. The versions that change these files are in
`the-versions.md` (0.4.2 for the one frontmatter writer, 0.5.0 for a node's rows held per detector's kind, 0.6.0 for the identity
parser in the model, 0.7.0 for versioned nodes, 1.1.0 for the skill as a type, 1.7.0 for writing in place, `placed`, `crumbs` and a program's own keys).

## The design of this group

The tree is one data model and two operations on it. `model.py` holds the model and every rule of addressing: a
`TreeNode` (name, kind, source skill, description, coordinate, children, rows), a `SkillTree` around its root that
saves and loads the manifest with its source paths relative to itself, `assign_coords` (root `0`, child *i* `c.i`),
`skill_name` (`<coord>-<name>` with a coordinate, the plain name without), `find_node` (by name or coordinate, with
the path of names to it), `compose_summary` (a branch's short and full summary, a template), `crumb_path` (a
breadcrumb's path, relative to the node's folder or absolute), and `rows_tables` (the tables of a node that holds rows, one per kind, from its rows; one table per detector's kind from 0.5.0). In the
design, reading an identity back into its coordinate and name is the model's too (`parse_identity`, 0.6.0), so no
module keeps a pattern of its own for it. A node may hold several versions of its skill (0.7.0): each in its own
`<coord>-<name>-v<N>` folder beside the others, `versions` listing them and the newest the highest, `skill_name`
naming the newest so every writer and the gate reach it, and `parse_version`, `parse_full` and `logical_name` reading a
versioned identity back.

`materialize.py` writes a model to disk: the root's folder is the tree's folder, each node's skill in its own
`.claude/skills/<identity>/`, each child's folder beside the parent's `.claude`, each branch's skill ending with its
generated tail — the index summary, the descend block and, for a node that holds rows, its table — and the manifest beside the
root. It replaces the folder it is given (`overwrite`), or, with `in_place`, writes over the tree that stands there and
takes away only what SkillTree wrote (`DESIGN.md` §2); repairing a tree from its own pages is `emit`'s, never
`materialize`'s. Each node's folder is `placed`'s answer, and `crumbs` reads a page's breadcrumbs back. Each node's skill is written through the skill type: read whole from its source when it has one, so
every field the source carries is kept, then given the node's identity, its coordinate-prefixed description, its
version and its body. `_front` stays as the name a program built on SkillTree imports for a new skill's text, and is
`Skill.new(...).text()`.

`skill.py` holds the kind a tree's nodes are as a type, `Skill`: a skill folder's `SKILL.md`, its
frontmatter kept field by field as written — each field's key and lines, a comment and a list or mapping carried line
for line — and its body as it stands. `Skill.parse` and `Skill.read` are the one reader, `Skill.text` and
`Skill.write` the one writer, each the inverse of the other, so a skill read and written again is byte for byte what it
was. A field's value is read as YAML reads a scalar, with no YAML library: plain, single- or double-quoted, a block
scalar (`|` keeps its lines, `>` folds them), or a plain scalar folded over several lines. Setting a field to the value
it holds changes nothing; setting another value writes that one field again through `_yaml_scalar`, which quotes a
value bare YAML would misread — one opening with a coordinate's `[`, one holding `: ` — and `_read_scalar` reads a
double-quoted value back as YAML does, its escapes decoded and, over several lines, folded. `name`,
`description` and `version` — SkillTree's version of a versioned skill, the field when it holds an integer, never an
author's own release number — may be read and set; `content` is the body without its surrounding blank lines, set in
SkillTree's layout; `problems()` names what keeps a skill from loading, which the gate asks. Every module of the package
that reads or writes a `SKILL.md` does it through this type.

`validate.py` is the gate on what `materialize` wrote and anything since: it walks the manifest and, at each node, checks
that the skill exists, loads (`Skill.problems()` names nothing: its frontmatter has `name` and `description`), names a resolvable Read breadcrumb for each child and no
dead one, has no two children of one name, and that the table of a node that holds rows holds every row and every row resolves. Errors
fail; warnings report an unknown kind, an undeclared breadcrumb and an undeclared table row.

`__init__.py` is the library's face: the version, read from the installed distribution or, in a checkout that is not
installed, from `pyproject.toml`, and every public name re-exported from its module.

## `src/skilltree/__init__.py` — 85 lines

The package's entry: every name a caller imports from `skilltree`, and its version. It imports from every module of
the package and is imported by every caller of the library and by the tests.

| lines | what it is | what it does | called by | calls |
|---|---|---|---|---|
| 1-7 | the module's docstring | says what a SkillTree is: skill dirs wired by Read-breadcrumbs, the validator as the system | — | — |
| 8-20 | the version | `__version__` from the installed `agent-skilltree` distribution; when the package is not installed, the version `pyproject.toml` two folders up states, else `0+unknown` | callers of the library; `cli.py`'s `--version` reads the distribution itself | `importlib.metadata`, `tomllib` |
| 21-59 | the re-exports | imports each public name from its module: the skill type `Skill`, materialize, model (the version names among them), forest (the ledger of placements among them), the `position` module with `write_maps`, `register_section`, `unregister_section` and `refresh_sections` (its own `write_map` reached as `position.write_map`, since `write_map` is the folder map's), detect, the Claude Code plugin detector's `PluginDetector` and `read_plugin`, the base plugin maker's `make_plugin`, rows, search (`index_texts` among them), mapper, cohere (`place` among them), validate, the mask's eight names (`mask`, `unmask`, `covered`, `view`, `listing`, `enter`, `export`, `masks_over`), and the `adapters` package with `adapter` and `ADAPTERS` | every `from skilltree import …` | every module of the package |
| 60-65 | the rows module's earlier name | makes `skilltree.tome`, the name 0.3.0 gave the rows module, answer with `rows`, as an import and as an attribute | the programs that import the module by that name | `sys.modules` |
| 66-85 | `__all__` | the list of public names, the library's interface, `Skill` first, `placed`, `Placed`, `crumbs` and `Crumb`, the mask's eight names, `index_texts`, `refresh_sections`, `PluginDetector`, `read_plugin` and `make_plugin` among them | `from skilltree import *` | — |

## `src/skilltree/skill.py` — 379 lines

The skill as a type: one skill folder's `SKILL.md`, read and written whole. It imports only the standard library
(`json`, `re`, `pathlib`); `materialize`, `cohere`, `validate`, `rows`, `search`, `mapper`, `adapters`, `position`,
`forest` and `cli` read and write every `SKILL.md` through it, and `__init__` exports it.

| lines | what it is | what it does | called by | calls |
|---|---|---|---|---|
| 1-11 | the module's docstring | the type: read whole, written whole, every field kept in its order, the body as it stands, no YAML library | — | — |
| 12-25 | imports, `SKILL_FILE` and the three patterns | the file's name; a field's opening line (a key at the first column, a colon, the rest); a block scalar's indicator with its chomping; an integer | the functions below | — |
| 26-41 | `_NOT_TEXT` and `_yaml_scalar` | a value as it is written: quoted as a JSON string, which is a YAML double-quoted scalar, where any YAML reader would take the bare value for something else — a list, a mapping or another of YAML's signs at its start, a comment (` #`), a colon before a space or at its end, a truth value, nothing, a number or a date (`_NOT_TEXT`), surrounding whitespace, a character that is not printed | `Skill.set`; `materialize` re-exports it | `json.dumps` |
| 42-47 | `_ESCAPES` and `_HEX` | every escape a YAML double-quoted scalar has, and the widths of its hexadecimal escapes | `_unescape` | — |
| 48-75 | `_unescape` | a double-quoted scalar's text with YAML's escapes decoded — JSON's and the ones only YAML has (`\ `, `\x`, `\U`, `\e`, `\N`, `\_`); a backslash before anything else kept as written; a surrogate pair made one character | `_read_scalar`, `_Field.value` | — |
| 76-87 | `_read_scalar` | a one-line value read back as its text: a double-quoted one with its escapes decoded; a single-quoted one with its doubled quotes undone; anything else as it stands | `_Field.value`; `materialize` re-exports it | `_unescape` |
| 88-104 | `_fold_double` | a double-quoted scalar over several lines folded as YAML folds it: an escaped line break joins with nothing, an empty line is a line break, any other a space, each continuation line's leading whitespace dropped | `_Field.value` | — |
| 105-109 | `_line` | a line without its line ending | `Skill.parse` | — |
| 110-121 | `_remarks` | the remarks in a one-value field as written: the one beside its value, and the lines of remark beneath it; an indented `#` in a block scalar, or one inside quotes, is text | `Skill.remarks`, `Skill.set` | — |
| 122-153 | `_Field` | one field as written — its key (none for a comment or a line before the first key) and its lines, endings included; `value` reads it as YAML reads a scalar: a block scalar, a double-quoted scalar over several lines (folded, then its escapes decoded), a list or mapping (None, carried and not read), continuation lines folded with spaces, a comment line left out, else the scalar | `Skill` | `_KEY`, `_BLOCK`, `_block_value`, `_fold_double`, `_unescape`, `_read_scalar` |
| 154-177 | `_block_value` | a block scalar's text from its indented lines: `|` keeps the lines, `>` folds them, a blank line a line break; clipped to one final newline, or stripped with `-` | `_Field.value` | — |
| 178-195 | `Skill`, its docstring and `__init__` | the type: its folder, the opening `---` line, the fields, the closing `---` line and the body; the `name` and `description` read from a file with no frontmatter when asked for, and whether the frontmatter is opened and never closed | every caller | — |
| 196-239 | `parse`, `read` and `new` | a skill from its text (a first line of `---`, a byte-order mark allowed, and a closing `---`; else the whole text is the body, and, with `headerless`, a file with no opening `---` gives the `name:` and `description:` lines it holds as those two, its text kept as it was; a line at the first column holding a key opens a field, every other line joins the field before it); from a folder's `SKILL.md`, opened without newline translation; a new skill from a name, a description, a version and content | every reader; `materialize._front`, `position.map_text`, `forest.build_forest` | `_line`, `_KEY`, `_Field` |
| 240-255 | `text` and `write` | the text, the inverse of `parse`; the file written into a folder (its own folder when none is given), the folder made, without newline translation | every writer | — |
| 256-290 | `has_frontmatter`, `keys`, `_field`, `get`, `raw` and `remarks` | whether the file has a frontmatter; every key in its order; a field's value as YAML reads it, or what a file with no frontmatter was read for, or a default; a field's lines as written; every remark in the head, in no field, or beneath or beside the name or beneath the description | the readers | `_Field.value` |
| 291-315 | `set` | gives a field a value: kept when it already holds it, written again when it holds another, added after the last of the keys named that it holds (else `name` first, `description` after `name`, anything else at the end), removed with None; a remark beneath the name or the description kept; a skill with no frontmatter gets one; SkillTree's version written as the number it is | the properties, the writers | `_yaml_scalar` |
| 316-336 | `name` and `description` | read stripped; set, keeping a field's lines when the value it holds already, so a block scalar's last newline is no change; one read from a file with no frontmatter is written when it is set | every reader and writer | `get`, `set` |
| 337-353 | `version` | SkillTree's version of a versioned skill — the field when it holds an integer, never an author's release number; set after `name` and `description`, a number written over whatever the field held — so SkillTree's writers set it only on a node SkillTree versions — and None taking away only an integer version | `materialize._page`, `cohere`, `validate._walk`, `search._read_skill` | `_INT`, `get`, `set` |
| 354-364 | `content` | the body without its surrounding blank lines; set in SkillTree's layout, one blank line after the frontmatter, the text, one final newline | the writers, `search._read_skill`, `cli position_cmd` | — |
| 365-377 | `problems` | what keeps the skill from loading: a frontmatter opened and never closed, said alone, else no `name`, no `description` in it | `validate._has_frontmatter`, the tests | `name`, `description` |
| 378-379 | `__repr__` | the skill's name and folder, for a reader of the object | — | — |

## `src/skilltree/model.py` — 487 lines

The data model and the addressing rules. It imports only the standard library, and every other module of the package
imports it.

| lines | what it is | what it does | called by | calls |
|---|---|---|---|---|
| 1-11 | the module's docstring | the layout: each node in its own folder's `.claude/skills`, descent a Read of the child | — | — |
| 12-33 | imports, `KINDS`, the two files' names, `_COORD_RE` and `_VERSION_RE` | the four kinds of node; `TREE_FILE`, `skilltree.json`, a tree written in folders; `MASK_FILE`, `skilltree-mask.json`, a mask, and `MASK_FORM`, the `form` its manifest carries; `PLAIN`, the kind of a row no detector speaks for and the manifest field it is kept under; `PLAIN_HEADING`, its table's heading; the coordinate-identity pattern and the version-suffix pattern `-v<N>` | — | — |
| 34-42 | `ManifestError` | a file read as a tree's manifest that is not one: it carries the file and the reason, and reads as one line naming both | `SkillTree.load` raises it; `validate.validate` and the command group (`cli._Group`) turn it into a refusal | — |
| 43-47 | `Refused` | what a step would write over or take away is someone's: the step is not taken, nothing has changed, and the message names what stands there and what to do | `materialize`, `forest.project`; `cli._Group` prints it as one line | — |
| 48-89 | `TreeNode` | a node: name, kind, source skill, description, coordinate, children; `rows`, its pointer rows by kind, and `row_meta`, each kind's heading and columns, kept so a table is drawn the same with no detector installed; `versions`, every version of its skill kept on disk, empty for a skill placed once; `version_srcs`, in a mask the path of each version's skill where it lives; `extra`, the keys a manifest gives the node that are not SkillTree's; `frameworks`, the rows of the plain kind as a property; `walk` and `edges` | every module | — |
| 90-104 | `newest`, `base_identity` and `version_identity` | a node's newest version or None; its identity with no version, `<coord>-<name>`; one version's identity, `<coord>-<name>-v<N>` | `skill_name`, cohere, validate, materialize, callers of the library | — |
| 105-117 | `skill_name` | a node's identity: `<coord>-<name>` with a coordinate, else the name, and for a versioned node its newest version's identity, so every breadcrumb, link and check reaches the newest | materialize, validate, cohere, forest, rows, mapper | `newest`, `base_identity`, `version_identity` |
| 118-123 | `parse_identity` | the one parser reading `<coord>-<name>` back into `(coord, name)`, or `(None, ident)` | cohere, search, callers of the library | `_COORD_RE` |
| 124-141 | `parse_version`, `parse_full` and `logical_name` | an identity read back into `(identity, N)`, or `(ident, None)`; into `(coord, name, version)`; the name every version of a skill shares | cohere, search, validate, callers of the library | `_VERSION_RE`, `parse_identity` |
| 142-159 | `folder_identity` | a skill folder's `(coord, name, version)`: `<identity>-v<N>` is that version when the skill's own `version` says so or another version of the identity stands beside it, and never when a folder of the identity with no version does; any other name ending so is the skill's whole name | cohere, search, `mask.mask` | `parse_version`, `parse_identity`, `Skill.read` |
| 160-167 | `own_name` | the name a skill is placed under: its frontmatter's, else its folder's, its coordinate left out, and its `-v<N>` only when the skill says it is that version | `cohere.place`, `mask.place_pointer` | `parse_identity`, `parse_version` |
| 168-173 | `node_skills_dir` | where a node keeps its skills (`<.claude>/skills` when `node_dir` is `.claude`, else `<dir>/.claude/skills`) | materialize, validate, cohere, rows, forest | — |
| 174-192 | `compose_summary` | a branch's summary from a template: short (its children with kinds), full (coordinate, kind, children, every reachable descendant) | `materialize._page`, `cohere._rewrite_node_md`, `mapper._branches` | `TreeNode.walk` |
| 193-207 | `PORTABLE_NOTE` and `crumb_path` | the sentence that says portable paths are relative to the node's folder; a breadcrumb's path, relative to the node's folder or resolved absolute | `materialize._page`, `cohere._rewrite_node_md`, `cohere.relink` | `os.path.relpath` |
| 208-214 | `is_row_name` | whether a row's name is one path segment — not empty, not `.` or `..`, no separator — since a flat projection makes it a folder name | `rows.add_row`, `detect.detect_found`, `forest.project`, `validate._check_rows`, `cohere.place` | — |
| 215-219 | `kind_heading` | the heading text of one kind's table on a node: the plain kind's fixed heading, a detector's heading kept in `row_meta`, else `Rows: <kind>` | `rows_table`, `kind_headings`, `validate._check_rows` | — |
| 220-229 | `kind_headings` | every heading one kind's table can stand under on a node: the current one, then `Rows: <kind>`, then each former one kept in `row_meta`; a writer removes all of them before writing the current one, so a kind never keeps two tables | `cohere._strip_generated`, `validate._check_rows` | `kind_heading` |
| 230-243 | `set_kind_meta` | records a kind's heading and columns on a node and keeps what it held: columns named earlier stay after the ones named now, and a heading that changes is remembered under `former` | `rows.add_row`, `cohere._attach_rows` | — |
| 244-248 | `row_kinds` | the kinds a node holds rows of, the plain kind first, the rest by name | `rows_tables`, `validate._walk`, `forest.project` | — |
| 249-253 | `table_cell` | a value as one cell of a table: text on one line, a bar in it escaped | `rows_table`, `validate._check_rows` | — |
| 254-280 | `rows_table` | one kind's table from the node's rows: a row with no `skill_path` as text (`row_path`) refused first with a `ValueError` naming the row, its kind and its node, since no table can draw it; every cell written as text on one line, its bars escaped (`table_cell`), whatever a detector or a manifest handed back — a row's name too, in its own cell and in the last, none when it has no name, so a name that is not one path segment is drawn and `validate` refuses it in a line; then the plain kind's header as 0.3.0 wrote (`Framework`, `What it's for`, `Framework skill`) it; any other kind's `Name`, `What it's for`, its columns, `Path`; the last cell `name (path)` on every row | `rows_tables`, callers of the library | `table_cell`, `kind_heading`, `skill_name` |
| 281-285 | `rows_tables` | every table a node holds, in `row_kinds` order, empty when it holds no row | `materialize._page`, `cohere._rewrite_node_md` | `rows_table`, `row_kinds` |
| 286-292 | `row_path` | a row's `skill_path` when it is text that names a path, else nothing: the one reading every user of a row's path makes, so a path a manifest gives as null, a number or a list is a row with no path, never a traceback | `rows_table`, `pathless_rows`, `SkillTree.load`, `validate`, `cohere`, `forest._plan`, `mask.export`, `claude_plugin` | — |
| 293-299 | `pathless_rows` | every row of a tree that holds no `skill_path` as text (`row_path`), each named with its kind and its node — a row no table can draw, which every writer of a tree refuses before it removes or writes anything | `materialize`, `cohere.emit` | `TreeNode.walk`, `row_path`, `skill_name` |
| 300-312 | `find_node` | a node by name or coordinate, with the names from the root to it | `rows.add_row`, `forest.project`, `cohere.place` | — |
| 313-322 | `assign_coords` | gives every node its coordinate, root `base` (default `0`) | `materialize`, `cohere.cohere`, `cohere.emit`, `cohere.place`, `mapper.build_map` | — |
| 323-348 | `Placed` and `placed` | one node's place — the node, the node it is under, its depth, its folder, its skill's folder — and every node's, the root first, worked out from the tree alone: a node's folder its parent's plus its name, its skill's folder its identity in that folder's skills; for a mask, the skill the node points at and the folder it stands for | `materialize`, programs built on SkillTree | `node_skills_dir`, `skill_name`, `mask.stands_for` |
| 349-362 | `_NODE_KEYS`, `_TREE_KEYS` and `_others` | the keys SkillTree writes for a node and beside the tree; a copy of a mapping's entries under any other key | `SkillTree.to_manifest`, `SkillTree.from_manifest` | — |
| 363-383 | `_each_path` | hands each path a manifest's data holds to a function and keeps what it gives back: every `skill_src`, the skills folders a mask takes in, and in a mask every version's and row's path | `SkillTree.to_manifest`, `SkillTree.from_manifest` | `row_path` |
| 384-487 | `SkillTree` | the tree and its manifest, with its `form` (`"mask"` in a mask, none for a tree in folders), `is_mask`, and `extra`, the keys beside the tree that are not SkillTree's: `to_manifest` writes the plain kind's rows under `frameworks`, every other kind under `rows` (heading, columns, items) only when there are any, a versioned node's `versions` and `newest`, a node's `version_srcs` when it has any, each node's `extra` as it was given and never over a key of SkillTree's, and the `form` beside the `skilltree` key when there is one, so a manifest of plain rows and no versions is the manifest 0.3.0 wrote, its paths relative to the folder `relative_to` when one is named; `from_manifest` reads all of them and leaves the data as it was, relative paths made absolute from the folder `base` when one is named; `save` stores each source path relative to the manifest, and in a mask every version's path and every row's path too, a path that is not text kept as given; `load` refuses with a `ManifestError` naming the file a file that is not JSON, one that holds no `skilltree` key, one whose `skilltree` value is not a mapping, and one with a node `from_manifest` cannot read or a path of a node that is not text, and resolves each of those paths back to absolute; `load_written` reads a tree in folders addressed as it was written, by coordinates where its root holds one and by plain names where it holds none; in a mask, `skills` holds the skills folders it takes in from elsewhere, stored and resolved as every path is; `nodes`, `edges` | every module, callers of the library | `json`, `os.path`, `newest`, `row_path`, `_each_path`, `_others` |

## `src/skilltree/materialize.py` — 445 lines

Writes a model to disk as nested folders with Read-breadcrumbs, into a new folder or over the tree that stands there, and reads a
page's breadcrumbs back. Called by the `build` command, `mask.export` and programs built on SkillTree; it calls the
model's addressing and summary functions and writes each node through the skill type.

| lines | what it is | what it does | called by | calls |
|---|---|---|---|---|
| 1-14 | the module's docstring | the layout of a node and its children on disk | — | — |
| 15-40 | imports, `_CRUMB`, `_CRUMB_LINE`, `CAT_LINE`, and `WRITING` | the skill type, and its `_read_scalar` and `_yaml_scalar` under this module's name for the programs that import them from here; the breadcrumb line's form — a list item naming the child's identity and kind, then Read and the child's `SKILL.md` path in backticks — why the verb is Read, and the pattern that reads such a line back; the same line with a shell's `cat`, in the three ways a hand writes it; the name of the note that stands in a folder while a tree is written over the one there | `_page`, `crumbs`; programs built on SkillTree | `skill.Skill` |
| 41-44 | `node_skill_md` | the path of a node's `SKILL.md` in its folder | `cli`, the tests, programs built on SkillTree | — |
| 45-50 | `_front` | a new skill's `SKILL.md` text — `name`, `description`, `version` for a versioned skill, then the body — written by `Skill.new`, under the name programs built on SkillTree import | programs built on SkillTree, the tests | `Skill.new`, `Skill.text` |
| 51-77 | `Crumb` and `crumbs` | one breadcrumb — the identity it names, the kind, the `SKILL.md` it leads to — and every one of a skill folder's page in its order, each path absolute: from the folder that holds the skill's `.claude`, from the `.claude` itself where the tree is rooted there, or from the skill's own folder where it sits in no `.claude`, as a packed tree's root does; a line in a fenced block is none | programs built on SkillTree | `Skill.read`, `cohere._sections` |
| 78-128 | `_page` | one node's page: its source skill read whole (every field it carries kept) and its body taken, or a stub; for a branch, the index summary and the descend block with one breadcrumb per child; the node's row tables, one per kind last; the coordinate before the description; the node's identity, description and body set, and `version` set to the newest for a node SkillTree versions — on any other node the author's `version` stays | `materialize`, `_rewrite` | `Skill`, `skill_name`, `compose_summary`, `crumb_path`, `rows_tables` |
| 129-133 | `_folders` | each node's place as a folder of a tree in folders, for a mask handed in too, so nothing is ever written where a mask's skills live | `materialize`, `_rewrite`, `_standing` | `placed` |
| 134-150 | `_by_name` and `_under` | the names `keep` gives as paths below the tree's folder, any other refused; whether a path is one of some names or lies beneath one, in whatever capitals | `_rewrite`, `_in_the_way` | — |
| 151-174 | `_standing` | every file SkillTree wrote for the tree standing in a folder, by its manifest: the nodes' pages, the maps beside them, the journals, the record of what was written and the manifest — and every file the note of a writing broken off names, a path out of the folder left out; a note or a manifest that is none is refused by name | `_rewrite` | `SkillTree.load_written`, `position.is_map_dir`, `cohere._stacked` |
| 175-199 | `_strangers` | what stands in a folder that SkillTree did not write — each file, link and folder, a folder holding nothing of SkillTree's by its own name alone; no link followed, Finder's `.DS_Store`, the ledger of placements and `.skilltree-kept` left out | `_ask` | `_file_id` |
| 200-248 | `_changed_there` | what someone changed in the tree standing there that the new one would not hold: a line for each page or manifest that stops the writing — changed by hand, or a page whose skill is gone — and, in a tree an older SkillTree wrote, whose record tells nothing, the files to copy aside instead; and, last, that a change may be an older SkillTree's work and how to go on with all of it kept; asked to keep them beside, each changed file among those to copy aside, no refusal | `_ask` | `wrote.standing`, `wrote.said` |
| 249-260 | `_broken_off` | the sums of what a writing broken off had begun to write, so its next run takes them for its own | `_changed_there` | — |
| 261-283 | `_ask` | refuses, before anything is changed, a link in the folder's place, a folder holding what SkillTree did not write (the first five named), what `_changed_there` names, and what `_in_the_way` names, so that a refusal comes before anything is copied aside; else gives the files to copy aside first, and the rows a `fold` put there that the new tree does not hold | `materialize` | `_strangers`, `_changed_there`, `_in_the_way`, `wrote.only_folded` |
| 284-301 | `_link_on` and `_file_id` | the first link on the way from the folder to a file; what the disk knows a file by, so two spellings of one file are one | `_in_the_way`, `_rewrite` | — |
| 302-333 | `_in_the_way` | every reason a tree cannot be written over what stands there, a line each: a page under a kept name, a link on its way, a person's file or folder in its place, a node made from a page of the tree standing there, a journal that says skills were moved into it | `_rewrite` | `_under`, `_link_on`, `_file_id` |
| 334-348 | `_part` and `_put` | a file written whole beside its place and moved there, so a run broken off leaves the old one or the new | `_rewrite` | `os.replace` |
| 349-389 | `_rewrite` | a tree written over the one that stands there: the reasons against it asked first and refused with nothing changed, the note of every file of both trees, with the sums of what it is about to write, the new pages, the manifest, the record of both (`wrote.py`) where the tree has one or is to have one, then what is gone with the folders it leaves empty — never a kept name, a link, or a file that is a new page's under another spelling — and the note taken away last | `materialize` | `_page`, `_standing`, `_in_the_way`, `_put` |
| 390-445 | `materialize` | assigns coordinates when asked; refuses with a `ValueError` naming them a tree holding a row with no `skill_path`, before anything is asked of the folder; without `in_place`, asks what would be lost there (`_ask`), and copies aside what may be someone's in a tree an older SkillTree wrote, a warning naming it, and with `keep_changed` what was changed by hand too, in place of the refusal, and the manifest standing there where only it holds a row a `fold` added, the row named; then writes over what stands there through the one writer (`_rewrite`), so what is taken away is taken file by file, each SkillTree's; without `overwrite`, writes the pages and the manifest and takes nothing away | `cli build_cmd`, `mask.export`, the tests, programs built on SkillTree | `_ask`, `_rewrite`, `_page`, `assign_coords`, `pathless_rows` |

## `src/skilltree/wrote.py` — 311 lines

What SkillTree wrote in a tree in folders, and what someone changed there since: the sum of each page and of the manifest,
kept in the tree. Imported by `materialize.py`, `cohere.py`, `rows.py` and `plugin_maker.py`, so no step takes a page someone
changed for its own.

| lines | what it is | what it does | called by | calls |
|---|---|---|---|---|
| 1-11 | the module's docstring | what the record holds, and what a tree without one means, and the one call that asks it | — | — |
| 12-37 | imports, `WROTE`, `KEPT`, `CHANGED`, `UNKNOWN`, `LEAF` and the patterns | the record's name, `.skilltree-wrote.json`, and the folder things are kept in, `.skilltree-kept`; what stands in a sum's place; the line a leaf's page ends with, a stub's sentence, and a description SkillTree composes | `materialize.py`, `cohere.py`, `plugin_maker.py` | the model, `skill.Skill` |
| 38-58 | `digest`, `described`, `_ours` and `description_of` | a checksum; a page's description without its address; every description SkillTree itself gives one node; a page's description, empty for one of those or one in the form of a summary, whole | every function below, `cohere._put_back` | `hashlib` |
| 59-63 | `numbered` | whether a page's version is the one SkillTree numbered it with, which its name ends in; any other is someone's | `said`, `cohere._put_back` | — |
| 64-73 | `said` | what someone wrote in a page: its description, its other fields but the name and SkillTree's version, the remarks in its head, and its body without what SkillTree puts into one; empty for a page SkillTree wrote whole | `_as_made`, `materialize._changed_there`, `cohere._words` | `cohere._strip_generated` |
| 74-82 | `read` | the record, or None where there is none that can be read | `standing` | `json` |
| 83-96 | `Standing` and `key_of` | a tree as it stands: its record, and each page and the manifest that is not as SkillTree wrote it, known or only possible; a node's name in the record, its folder | `standing`, `note`, `take_in` | — |
| 97-120 | `standing` | each page held against the sum in the record; where there is none, against what this version would write there | `materialize._changed_there`, `cohere.relink`, `cohere.emit`, `cohere.place`, `rows.add_row` | `read`, `placed`, `_as_made` |
| 121-129 | `_as_made` | whether a page says what this version would write there, its description the very one it would give that node, never one that only sounds like it | `standing` | `materialize._page`, `said` |
| 130-134 | `entry` | a page's part of the record: its sum, and the description SkillTree gave it | `note`, `materialize._rewrite` | `digest`, `description_of` |
| 135-165 | `note` and `write` | the record brought up to a step, the row a `fold` put on a node among it: a page that was changed by hand before it holds someone's words still, and stays marked, and the description SkillTree had given it stays beside, so a later step still sees whose the page's is; the file written whole beside its place and moved there | `cohere.relink`, `cohere.emit`, `cohere.place`, `rows.add_row`, `materialize` | `entry`, `os.replace` |
| 166-187 | `folded_in` and `only_folded` | the rows a record names as put on a node by a `fold`, None where an older SkillTree's record does not say; those a new tree does not hold as they are, a row that points at the same file by another path being the same, and where the record does not say, every row the new tree lacks | `note`, `materialize._ask` | `placed`, `row_path` |
| 188-192 | `free_place` | the next folder below `.skilltree-kept` that is not there yet | `set_aside`, `mapper.write_map` | — |
| 193-209 | `set_aside` | paths put below a new `.skilltree-kept/<n>`, each at the path it had, copied or moved | `take_in`, `materialize`, `cohere._set_aside` | `shutil` |
| 210-219 | `own_versions` | the pages of a skill, in all its versions, whose version somebody wrote and SkillTree's number is about to replace | `take_in`, `cohere.place` | `numbered`, `folder_identity` |
| 220-238 | `_written_among` | whether a line of somebody's stands among those SkillTree writes at a page's end: any line not its own on a page known to be changed, a breadcrumb or a row under a name the node lacks on one that may be | `take_in` | `_strip_generated`, `cohere._tail`, `materialize._page` |
| 239-283 | `take_in` | a description someone changed in a page taken into its node, told by the one the record holds; in a tree with no record, on the step that begins it, every node's, and a summary that is not the one SkillTree would write there copied aside; the page copied aside where the manifest's was changed too, or its name was | `cohere.emit`, `cohere.place`, `rows.add_row` | `standing`'s record, `set_aside` |
| 284-311 | `Written`, `AS_WRITTEN` and `written` | one file SkillTree wrote in a tree, as it stands now: its path, `how` it stands (`AS_WRITTEN`, `CHANGED` or `UNKNOWN`), its node's folder, the description SkillTree gave it and the one it holds; and the list of them for a tree, the manifest first, then each page, the root's first; empty where no tree in folders stands | programs built on SkillTree | `standing`, `placed`, `key_of`, `described` |

## `src/skilltree/validate.py` — 271 lines

The gate. Reads the manifest and the disk; writes nothing. Called by the `build` and `validate` commands and the
validator and the tests.

| lines | what it is | what it does | called by | calls |
|---|---|---|---|---|
| 1-21 | the module's docstring | what the gate checks: every node loads, every branch has a breadcrumb per child, every breadcrumb resolves, sibling names are unique, every row table round-trips, each kind's detectors pass each row, and a versioned node keeps its versions | — | — |
| 22-39 | imports and the two patterns | the skill type; the model, the mask's file name `MASK_FILE` among it; a breadcrumb's backticked `…/SKILL.md` path, whatever the verb; a table line's first cell | — | `detect.check_row`, `detect.for_kind`, `skill.Skill`, the model |
| 40-46 | `Violation` | one finding: severity, where, message | every check | — |
| 47-66 | `_has_frontmatter`, `_why_not`, `_twice` and `_skill_md` | whether a `SKILL.md` loads — read through the skill type, `Skill.problems()` naming nothing, so a line in the body that looks like a field counts for nothing; what keeps it from loading, in the skill type's words; the names two rows of a kind on a node share; a node's `SKILL.md` path via `node_skills_dir` | `_walk`; programs built on SkillTree | `Skill.read`, `Skill.problems`, `node_skills_dir` |
| 67-124 | `_walk` | at each node: the skill exists and loads, the error saying why it does not, the kind is known; for a versioned node, a warning when its newest's SkillTree version (`Skill.version`) is not its newest or when a recorded older version is not on disk as a loadable skill (the tree is still walked through the newest); no two children share a name, every child has a breadcrumb that resolves, one that says `cat` alone an error that names the `relink` for it (`cohere.cats`, `cohere.is_localized`), every breadcrumb is a declared child; then the row-table check and each child | `validate` | `skill_name`, `newest`, `version_identity`, `Skill.read`, `_check_rows` |
| 125-181 | `_check_rows` | one kind's table on one node: every row's name one path segment, and no two rows of the kind one name; a row with no `skill_path` as text (`row_path`) an error naming it; the table exists under its heading, no second table stands under a former heading of the kind or under `Rows: <kind>`, holds every manifest row, every row's target exists, a plain row's as a file (relative to the node's skill folder or absolute), an undeclared table row a warning, the line of a row refused for its name no undeclared one; then, for a kind other than the plain one, every check of every detector of the kind on each row (handed the node's skill folder so relative paths resolve), each finding a violation at its own level, or one warning when no detector of the kind is installed | `_walk` | `_twice`, `table_cell`, `Skill.read` (the node's body), `kind_heading`, `kind_headings`, `detect.for_kind`, `detect.check_row` |
| 182-238 | `_walk_mask` | at each node of a mask: the kind is known; a node with a pointer reaches a `SKILL.md` that loads, an error naming the path when it does not; each older version's pointer reaches its skill, a warning when it does not; no two children share a name; each row's name is one path segment and no two rows of a kind share one, a row with no `skill_path` as text an error naming it, and its path resolves, and each detector of its kind checks it, handed the row with its path made absolute and the folder its node stands for (`mask.stands_for`); a grouping node, which has no skill, is checked for its children and rows alone | `validate` | `Skill.read`, `Skill.problems`, `detect.check_row`, `detect.for_kind`, `mask.stands_for`, `is_row_name` |
| 239-244 | `validate` | what `walkable` finds, and no more in this version | `cli.py`, programs | `walkable` |
| 245-269 | `walkable` | loads the manifest, else the folder's mask (or takes a model), refuses a folder with neither and a manifest with no `skilltree` key (the `ManifestError` turned into one error naming the file), and walks from the root: a tree in folders by `_walk`, a mask by `_walk_mask`; a tree whose root has no name an error that says how to root it again | `cli`, the tests | `SkillTree.load`, `_walk`, `_walk_mask` |
| 270-271 | `is_valid` | true when no finding is an error | the tests | `validate` |

