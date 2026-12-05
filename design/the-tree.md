# The tree — the model, writing a tree, the gate

REFERENCE DETAIL — READ when its topic is the active task; NOT deprecated, NOT skippable

Details `DESIGN.md` §2 and the library's names in ITS INTERFACE. The versions that change these files are in
`the-versions.md` (0.4.2 for the one frontmatter writer, 0.5.0 for a node's rows held per detector's kind, 0.6.0 for the identity
parser in the model, 0.7.0 for versioned nodes, 1.1.0 for the skill as a type).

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
root. It replaces the folder it is given (`overwrite`), which is why repairing a tree in place is `emit`'s, never
`materialize`'s. Each node's skill is written through the skill type: read whole from its source when it has one, so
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

## `src/skilltree/__init__.py` — 79 lines

The package's entry: every name a caller imports from `skilltree`, and its version. It imports from every module of
the package and is imported by every caller of the library and by the tests.

| lines | what it is | what it does | called by | calls |
|---|---|---|---|---|
| 1-7 | the module's docstring | says what a SkillTree is: skill dirs wired by Read-breadcrumbs, the validator as the system | — | — |
| 8-19 | the version | `__version__` from the installed `agent-skilltree` distribution; when the package is not installed, the version `pyproject.toml` two folders up states, else `0+unknown` | callers of the library; `cli.py`'s `--version` reads the distribution itself | `importlib.metadata`, `tomllib` |
| 20-55 | the re-exports | imports each public name from its module: the skill type `Skill`, materialize, model (the version names among them), forest (the ledger of placements among them), the `position` module with `write_maps`, `register_section`, `unregister_section` and `refresh_sections` (its own `write_map` reached as `position.write_map`, since `write_map` is the folder map's), detect, the Claude Code plugin detector's `PluginDetector` and `read_plugin`, rows, search, mapper, cohere (`place` among them), validate, the mask's seven names (`mask`, `unmask`, `covered`, `view`, `enter`, `export`, `masks_over`), and the `adapters` package with `adapter` and `ADAPTERS` | every `from skilltree import …` | every module of the package |
| 56-61 | the rows module's earlier name | makes `skilltree.tome`, the name 0.3.0 gave the rows module, answer with `rows`, as an import and as an attribute | the programs that import the module by that name | `sys.modules` |
| 62-79 | `__all__` | the list of public names, the library's interface, `Skill` first, the mask's seven names, `refresh_sections`, `PluginDetector` and `read_plugin` among them | `from skilltree import *` | — |

## `src/skilltree/skill.py` — 334 lines

The skill as a type: one skill folder's `SKILL.md`, read and written whole. It imports only the standard library
(`json`, `re`, `pathlib`); `materialize`, `cohere`, `validate`, `rows`, `search`, `mapper`, `adapters`, `position`,
`forest` and `cli` read and write every `SKILL.md` through it, and `__init__` exports it.

| lines | what it is | what it does | called by | calls |
|---|---|---|---|---|
| 1-11 | the module's docstring | the type: read whole, written whole, every field kept in its order, the body as it stands, no YAML library | — | — |
| 12-23 | imports, `SKILL_FILE` and the three patterns | the file's name; a field's opening line (a key at the first column, a colon, the rest); a block scalar's indicator with its chomping; an integer | the functions below | — |
| 24-31 | `_yaml_scalar` | a value as it is written: quoted as a JSON string, which is a YAML double-quoted scalar, when bare YAML would misread it — one opening with `[`, `{`, `&`, `*`, `!`, a bar, `>`, `%`, `@`, a backtick or a quote, one holding `: `, one opening with `- `, one with surrounding whitespace or a newline | `Skill.set`; `materialize` re-exports it | `json.dumps` |
| 32-37 | `_ESCAPES` and `_HEX` | every escape a YAML double-quoted scalar has, and the widths of its hexadecimal escapes | `_unescape` | — |
| 38-65 | `_unescape` | a double-quoted scalar's text with YAML's escapes decoded — JSON's and the ones only YAML has (`\ `, `\x`, `\U`, `\e`, `\N`, `\_`); a backslash before anything else kept as written; a surrogate pair made one character | `_read_scalar`, `_Field.value` | — |
| 66-77 | `_read_scalar` | a one-line value read back as its text: a double-quoted one with its escapes decoded; a single-quoted one with its doubled quotes undone; anything else as it stands | `_Field.value`; `materialize` re-exports it | `_unescape` |
| 78-94 | `_fold_double` | a double-quoted scalar over several lines folded as YAML folds it: an escaped line break joins with nothing, an empty line is a line break, any other a space, each continuation line's leading whitespace dropped | `_Field.value` | — |
| 95-99 | `_line` | a line without its line ending | `Skill.parse` | — |
| 100-131 | `_Field` | one field as written — its key (none for a comment or a line before the first key) and its lines, endings included; `value` reads it as YAML reads a scalar: a block scalar, a double-quoted scalar over several lines (folded, then its escapes decoded), a list or mapping (None, carried and not read), continuation lines folded with spaces, a comment line left out, else the scalar | `Skill` | `_KEY`, `_BLOCK`, `_block_value`, `_fold_double`, `_unescape`, `_read_scalar` |
| 132-155 | `_block_value` | a block scalar's text from its indented lines: `|` keeps the lines, `>` folds them, a blank line a line break; clipped to one final newline, or stripped with `-` | `_Field.value` | — |
| 156-173 | `Skill`, its docstring and `__init__` | the type: its folder, the opening `---` line, the fields, the closing `---` line and the body | every caller | — |
| 174-211 | `parse`, `read` and `new` | a skill from its text (a first line of `---`, a byte-order mark allowed, and a closing `---`; else the whole text is the body; a line at the first column holding a key opens a field, every other line joins the field before it); from a folder's `SKILL.md`, opened without newline translation; a new skill from a name, a description, a version and content | every reader; `materialize._front`, `position.map_text`, `forest.build_forest` | `_line`, `_KEY`, `_Field` |
| 212-227 | `text` and `write` | the text, the inverse of `parse`; the file written into a folder (its own folder when none is given), the folder made, without newline translation | every writer | — |
| 228-250 | `has_frontmatter`, `keys`, `_field`, `get` and `raw` | whether the file has a frontmatter; every key in its order; a field's value as YAML reads it, or a default; a field's lines as written | the readers | `_Field.value` |
| 251-274 | `set` | gives a field a value: kept when it already holds it, written again when it holds another, added after the last of the keys named that it holds (else `name` first, `description` after `name`, anything else at the end), removed with None; a skill with no frontmatter gets one | the properties, the writers | `_yaml_scalar` |
| 275-294 | `name` and `description` | read stripped; set, keeping a field's lines when the value it holds already, so a block scalar's last newline is no change | every reader and writer | `get`, `set` |
| 295-311 | `version` | SkillTree's version of a versioned skill — the field when it holds an integer, never an author's release number; set after `name` and `description`, a number written over whatever the field held — so SkillTree's writers set it only on a node SkillTree versions — and None taking away only an integer version | `materialize._write_node`, `cohere`, `validate._walk`, `search._read_skill` | `_INT`, `get`, `set` |
| 312-322 | `content` | the body without its surrounding blank lines; set in SkillTree's layout, one blank line after the frontmatter, the text, one final newline | the writers, `search._read_skill`, `cli position_cmd` | — |
| 323-332 | `problems` | what keeps the skill from loading: no `name`, no `description` | `validate._has_frontmatter`, the tests | `name`, `description` |
| 333-334 | `__repr__` | the skill's name and folder, for a reader of the object | — | — |

## `src/skilltree/model.py` — 390 lines

The data model and the addressing rules. It imports only the standard library, and every other module of the package
imports it.

| lines | what it is | what it does | called by | calls |
|---|---|---|---|---|
| 1-11 | the module's docstring | the layout: each node in its own folder's `.claude/skills`, descent a Read of the child | — | — |
| 12-27 | imports, `KINDS`, the two files' names, `_COORD_RE` and `_VERSION_RE` | the four kinds of node; `TREE_FILE`, `skilltree.json`, a tree written in folders; `MASK_FILE`, `skilltree-mask.json`, a mask, and `MASK_FORM`, the `form` its manifest carries; `PLAIN`, the kind of a row no detector speaks for and the manifest field it is kept under; `PLAIN_HEADING`, its table's heading; the coordinate-identity pattern and the version-suffix pattern `-v<N>` | — | — |
| 28-36 | `ManifestError` | a file read as a tree's manifest that is not one: it carries the file and the reason, and reads as one line naming both | `SkillTree.load` raises it; `validate.validate` and the command group (`cli._Group`) turn it into a refusal | — |
| 37-77 | `TreeNode` | a node: name, kind, source skill, description, coordinate, children; `rows`, its pointer rows by kind, and `row_meta`, each kind's heading and columns, kept so a table is drawn the same with no detector installed; `versions`, every version of its skill kept on disk, empty for a skill placed once; `version_srcs`, in a mask the path of each version's skill where it lives; `frameworks`, the rows of the plain kind as a property; `walk` and `edges` | every module | — |
| 78-93 | `newest`, `base_identity` and `version_identity` | a node's newest version or None; its identity with no version, `<coord>-<name>`; one version's identity, `<coord>-<name>-v<N>` | `skill_name`, cohere, validate, materialize, callers of the library | — |
| 94-106 | `skill_name` | a node's identity: `<coord>-<name>` with a coordinate, else the name, and for a versioned node its newest version's identity, so every breadcrumb, link and check reaches the newest | materialize, validate, cohere, forest, rows, mapper | `newest`, `base_identity`, `version_identity` |
| 107-112 | `parse_identity` | the one parser reading `<coord>-<name>` back into `(coord, name)`, or `(None, ident)` | cohere, search, callers of the library | `_COORD_RE` |
| 113-130 | `parse_version`, `parse_full` and `logical_name` | an identity read back into `(identity, N)`, or `(ident, None)`; into `(coord, name, version)`; the name every version of a skill shares | cohere, search, validate, callers of the library | `_VERSION_RE`, `parse_identity` |
| 131-136 | `node_skills_dir` | where a node keeps its skills (`<.claude>/skills` when `node_dir` is `.claude`, else `<dir>/.claude/skills`) | materialize, validate, cohere, rows, forest | — |
| 137-155 | `compose_summary` | a branch's summary from a template: short (its children with kinds), full (coordinate, kind, children, every reachable descendant) | `materialize._write_node`, `cohere._rewrite_node_md`, `mapper._branches` | `TreeNode.walk` |
| 156-170 | `PORTABLE_NOTE` and `crumb_path` | the sentence that says portable paths are relative to the node's folder; a breadcrumb's path, relative to the node's folder or resolved absolute | `materialize._write_node`, `cohere._rewrite_node_md`, `cohere.relink` | `os.path.relpath` |
| 171-177 | `is_row_name` | whether a row's name is one path segment — not empty, not `.` or `..`, no separator — since a flat projection makes it a folder name | `rows.add_row`, `detect.detect_found`, `forest.project`, `validate._check_rows`, `cohere.place` | — |
| 178-182 | `kind_heading` | the heading text of one kind's table on a node: the plain kind's fixed heading, a detector's heading kept in `row_meta`, else `Rows: <kind>` | `rows_table`, `kind_headings`, `validate._check_rows` | — |
| 183-192 | `kind_headings` | every heading one kind's table can stand under on a node: the current one, then `Rows: <kind>`, then each former one kept in `row_meta`; a writer removes all of them before writing the current one, so a kind never keeps two tables | `cohere._strip_generated`, `validate._check_rows` | `kind_heading` |
| 193-206 | `set_kind_meta` | records a kind's heading and columns on a node and keeps what it held: columns named earlier stay after the ones named now, and a heading that changes is remembered under `former` | `rows.add_row`, `cohere._attach_rows` | — |
| 207-211 | `row_kinds` | the kinds a node holds rows of, the plain kind first, the rest by name | `rows_tables`, `validate._walk`, `forest.project` | — |
| 212-238 | `rows_table` | one kind's table from the node's rows: a row with no `skill_path` as text (`row_path`) refused first with a `ValueError` naming the row, its kind and its node, since no table can draw it; every cell written as text, whatever a detector or a manifest handed back — a row's name too, in its own cell and in the last, none when it has no name, so a name that is not one path segment is drawn and `validate` refuses it in a line; then the plain kind's header as 0.3.0 wrote (`Framework`, `What it's for`, `Framework skill`) it; any other kind's `Name`, `What it's for`, its columns, `Path`; the last cell `name (path)` on every row | `rows_tables`, callers of the library | `kind_heading`, `skill_name` |
| 239-243 | `rows_tables` | every table a node holds, in `row_kinds` order, empty when it holds no row | `materialize._write_node`, `cohere._rewrite_node_md` | `rows_table`, `row_kinds` |
| 244-250 | `row_path` | a row's `skill_path` when it is text that names a path, else nothing: the one reading every user of a row's path makes, so a path a manifest gives as null, a number or a list is a row with no path, never a traceback | `rows_table`, `pathless_rows`, `SkillTree.load`, `validate`, `cohere`, `forest._plan`, `mask.export`, `claude_plugin` | — |
| 251-257 | `pathless_rows` | every row of a tree that holds no `skill_path` as text (`row_path`), each named with its kind and its node — a row no table can draw, which every writer of a tree refuses before it removes or writes anything | `materialize`, `cohere.emit` | `TreeNode.walk`, `row_path`, `skill_name` |
| 258-270 | `find_node` | a node by name or coordinate, with the names from the root to it | `rows.add_row`, `forest.project`, `cohere.place` | — |
| 271-280 | `assign_coords` | gives every node its coordinate, root `base` (default `0`) | `materialize`, `cohere.cohere`, `cohere.emit`, `cohere.place`, `mapper.build_map` | — |
| 281-390 | `SkillTree` | the tree and its manifest, with its `form` (`"mask"` in a mask, none for a tree in folders) and `is_mask`: `to_manifest` writes the plain kind's rows under `frameworks`, every other kind under `rows` (heading, columns, items) only when there are any, a versioned node's `versions` and `newest`, a node's `version_srcs` when it has any, and the `form` beside the `skilltree` key when there is one, so a manifest of plain rows and no versions is the manifest 0.3.0 wrote; `from_manifest` reads all of them; `save` stores each source path relative to the manifest, and in a mask every version's path and every row's path too, a path that is not text kept as given; `load` refuses with a `ManifestError` naming the file a file that is not JSON, one that holds no `skilltree` key, one whose `skilltree` value is not a mapping, and one with a node `from_manifest` cannot read or a path of a node that is not text, and resolves each of those paths back to absolute; `nodes`, `edges` | every module, callers of the library | `json`, `os.path`, `newest`, `row_path` |

## `src/skilltree/materialize.py` — 115 lines

Writes a model to disk as nested folders with Read-breadcrumbs. Called by the `build` command and
the tests; it calls the model's addressing and summary functions and writes each node through the skill type.

| lines | what it is | what it does | called by | calls |
|---|---|---|---|---|
| 1-14 | the module's docstring | the layout of a node and its children on disk | — | — |
| 15-28 | imports and `_CRUMB` | the skill type, and its `_read_scalar` and `_yaml_scalar` under this module's name for the programs that import them from here; the breadcrumb line's form: a list item naming the child's identity and kind, then Read and the child's `SKILL.md` path in backticks; why the verb is Read | `_write_node`; programs built on SkillTree | `skill.Skill` |
| 29-32 | `node_skill_md` | the path of a node's `SKILL.md` in its folder | `cli`, the tests, programs built on SkillTree | — |
| 33-38 | `_front` | a new skill's `SKILL.md` text — `name`, `description`, `version` for a versioned skill, then the body — written by `Skill.new`, under the name programs built on SkillTree import | programs built on SkillTree, the tests | `Skill.new`, `Skill.text` |
| 39-92 | `_write_node` | one node: its source skill read whole (every field it carries kept) and its body taken, or a stub; for a branch, the index summary and the descend block with one breadcrumb per child; the node's row tables, one per kind last; the coordinate before the description; the node's identity, description and body set, and `version` set to the newest for a node SkillTree versions — on any other node an author's own `version` field is left as written — and the skill written; then each child, recursively | `materialize` | `skill_name`, `newest`, `compose_summary`, `crumb_path`, `rows_tables`, `Skill.read`, `Skill.write` |
| 93-115 | `materialize` | assigns coordinates when asked; refuses with a `ValueError` naming them a tree holding a row with no `skill_path`, before the folder is removed or anything written; replaces the folder — keeping the tree's ledger of placements, which records places outside the folder — writes the root and, through it, every node, then saves the manifest beside the root | `cli build_cmd`, `mask.export`, the tests | `assign_coords`, `pathless_rows`, `_write_node`, `SkillTree.save` |

## `src/skilltree/validate.py` — 225 lines

The gate. Reads the manifest and the disk; writes nothing. Called by the `build` and `validate` commands and the
validator and the tests.

| lines | what it is | what it does | called by | calls |
|---|---|---|---|---|
| 1-21 | the module's docstring | what the gate checks: every node loads, every branch has a breadcrumb per child, every breadcrumb resolves, sibling names are unique, every row table round-trips, each kind's detectors pass each row, and a versioned node keeps its versions | — | — |
| 22-38 | imports and the two patterns | the skill type; the model, the mask's file name `MASK_FILE` among it; a breadcrumb's backticked `…/SKILL.md` path, whatever the verb; a table line's first cell | — | `detect.check_row`, `detect.for_kind`, `skill.Skill`, the model |
| 39-45 | `Violation` | one finding: severity, where, message | every check | — |
| 46-54 | `_has_frontmatter` and `_skill_md` | whether a `SKILL.md` loads — read through the skill type, `Skill.problems()` naming nothing, so a line in the body that looks like a field counts for nothing; a node's `SKILL.md` path via `node_skills_dir` | `_walk`; programs built on SkillTree | `Skill.read`, `Skill.problems`, `node_skills_dir` |
| 55-98 | `_walk` | at each node: the skill exists and loads, the kind is known; for a versioned node, a warning when its newest's SkillTree version (`Skill.version`) is not its newest or when a recorded older version is not on disk as a loadable skill (the tree is still walked through the newest); no two children share a name, every child has a breadcrumb that resolves, every breadcrumb is a declared child; then the row-table check and each child | `validate` | `skill_name`, `newest`, `version_identity`, `Skill.read`, `_check_rows` |
| 99-149 | `_check_rows` | one kind's table on one node: every row's name one path segment; a row with no `skill_path` as text (`row_path`) an error naming it; the table exists under its heading, no second table stands under a former heading of the kind or under `Rows: <kind>`, holds every manifest row, every row's target exists, a plain row's as a file (relative to the node's skill folder or absolute), an undeclared table row a warning; then, for a kind other than the plain one, every check of every detector of the kind on each row (handed the node's skill folder so relative paths resolve), each finding a violation at its own level, or one warning when no detector of the kind is installed | `_walk` | `Skill.read` (the node's body), `kind_heading`, `kind_headings`, `detect.for_kind`, `detect.check_row` |
| 150-204 | `_walk_mask` | at each node of a mask: the kind is known; a node with a pointer reaches a `SKILL.md` that loads, an error naming the path when it does not; each older version's pointer reaches its skill, a warning when it does not; no two children share a name; each row's name is one path segment, a row with no `skill_path` as text an error naming it, and its path resolves, and each detector of its kind checks it, handed the row with its path made absolute and the folder its node stands for (`mask.stands_for`); a grouping node, which has no skill, is checked for its children and rows alone | `validate` | `Skill.read`, `Skill.problems`, `detect.check_row`, `detect.for_kind`, `mask.stands_for`, `is_row_name` |
| 205-221 | `validate` | loads the manifest, else the folder's mask (or takes a model), refuses a folder with neither and a manifest with no `skilltree` key (the `ManifestError` turned into one error naming the file), and walks from the root: a tree in folders by `_walk`, a mask by `_walk_mask` | `cli`, the tests | `SkillTree.load`, `_walk`, `_walk_mask` |
| 222-225 | `is_valid` | true when no finding is an error | the tests | `validate` |

