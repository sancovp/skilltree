# The tree — the model, writing a tree, the gate

REFERENCE DETAIL — READ when its topic is the active task; NOT deprecated, NOT skippable

Details `DESIGN.md` §2 and the library's names in ITS INTERFACE. The versions that change these files are in
`the-versions.md` (0.4.2 for the one frontmatter writer, 0.5.0 for a node's rows held per detector's kind, 0.6.0 for the identity
parser in the model, 0.7.0 for versioned nodes).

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
`materialize`'s. Every frontmatter value goes through one quoting function, `_yaml_scalar`, so a description that
opens with a coordinate's `[` or holds `: ` is a quoted YAML scalar. `_front` is the one writer of a node's
frontmatter: coherence's rewrite (and through it `add_row`) calls it. `_read_scalar` is its
inverse for every reader of frontmatter: a quoted value comes back as its text, and a value whose escapes only YAML
reads — another author's — comes back as the text inside its quotes, never as an error.

`validate.py` is the gate on what `materialize` wrote and anything since: it walks the manifest and, at each node, checks
that the skill exists, loads (has `name` and `description`), names a resolvable Read breadcrumb for each child and no
dead one, has no two children of one name, and that the table of a node that holds rows holds every row and every row resolves. Errors
fail; warnings report an unknown kind, an undeclared breadcrumb and an undeclared table row.

`__init__.py` is the library's face: the version, read from the installed distribution or, in a checkout that is not
installed, from `pyproject.toml`, and every public name re-exported from its module.

## `src/skilltree/__init__.py` — 74 lines

The package's entry: every name a caller imports from `skilltree`, and its version. It imports from every module of
the package and is imported by every caller of the library and by the tests.

| lines | what it is | what it does | called by | calls |
|---|---|---|---|---|
| 1-7 | the module's docstring | says what a SkillTree is: skill dirs wired by Read-breadcrumbs, the validator as the system | — | — |
| 8-19 | the version | `__version__` from the installed `agent-skilltree` distribution; when the package is not installed, the version `pyproject.toml` two folders up states, else `0+unknown` | callers of the library; `cli.py`'s `--version` reads the distribution itself | `importlib.metadata`, `tomllib` |
| 20-51 | the re-exports | imports each public name from its module: materialize, model (the version names among them), forest (the ledger of placements among them), the `position` module with `write_maps`, `register_section` and `unregister_section` (its own `write_map` reached as `position.write_map`, since `write_map` is the folder map's), detect, rows, search, mapper, cohere (`place` among them), validate, and the `adapters` package with `adapter` and `ADAPTERS` | every `from skilltree import …` | every module of the package |
| 52-57 | the rows module's earlier name | makes `skilltree.tome`, the name 0.3.0 gave the rows module, answer with `rows`, as an import and as an attribute | the programs that import the module by that name | `sys.modules` |
| 58-74 | `__all__` | the list of public names, the library's interface | `from skilltree import *` | — |

## `src/skilltree/model.py` — 316 lines

The data model and the addressing rules. It imports only the standard library, and every other module of the package
imports it.

| lines | what it is | what it does | called by | calls |
|---|---|---|---|---|
| 1-11 | the module's docstring | the layout: each node in its own folder's `.claude/skills`, descent a Read of the child | — | — |
| 12-24 | imports, `KINDS`, `_COORD_RE` and `_VERSION_RE` | the four kinds of node; `PLAIN`, the kind of a row no detector speaks for and the manifest field it is kept under; `PLAIN_HEADING`, its table's heading; the coordinate-identity pattern and the version-suffix pattern `-v<N>` | — | — |
| 25-63 | `TreeNode` | a node: name, kind, source skill, description, coordinate, children; `rows`, its pointer rows by kind, and `row_meta`, each kind's heading and columns, kept so a table is drawn the same with no detector installed; `versions`, every version of its skill kept on disk, empty for a skill placed once; `frameworks`, the rows of the plain kind as a property; `walk` and `edges` | every module | — |
| 64-79 | `newest`, `base_identity` and `version_identity` | a node's newest version or None; its identity with no version, `<coord>-<name>`; one version's identity, `<coord>-<name>-v<N>` | `skill_name`, cohere, validate, materialize, callers of the library | — |
| 80-92 | `skill_name` | a node's identity: `<coord>-<name>` with a coordinate, else the name, and for a versioned node its newest version's identity, so every breadcrumb, link and check reaches the newest | materialize, validate, cohere, forest, rows, mapper | `newest`, `base_identity`, `version_identity` |
| 93-98 | `parse_identity` | the one parser reading `<coord>-<name>` back into `(coord, name)`, or `(None, ident)` | cohere, search, callers of the library | `_COORD_RE` |
| 99-116 | `parse_version`, `parse_full` and `logical_name` | an identity read back into `(identity, N)`, or `(ident, None)`; into `(coord, name, version)`; the name every version of a skill shares | cohere, search, validate, callers of the library | `_VERSION_RE`, `parse_identity` |
| 117-122 | `node_skills_dir` | where a node keeps its skills (`<.claude>/skills` when `node_dir` is `.claude`, else `<dir>/.claude/skills`) | materialize, validate, cohere, rows, forest | — |
| 123-141 | `compose_summary` | a branch's summary from a template: short (its children with kinds), full (coordinate, kind, children, every reachable descendant) | `materialize._write_node`, `cohere._rewrite_node_md`, `mapper._branches` | `TreeNode.walk` |
| 142-156 | `PORTABLE_NOTE` and `crumb_path` | the sentence that says portable paths are relative to the node's folder; a breadcrumb's path, relative to the node's folder or resolved absolute | `materialize._write_node`, `cohere._rewrite_node_md`, `cohere.relink` | `os.path.relpath` |
| 157-163 | `is_row_name` | whether a row's name is one path segment — not empty, not `.` or `..`, no separator — since a flat projection makes it a folder name | `rows.add_row`, `detect.detect_found`, `forest.project`, `validate._check_rows`, `cohere.place` | — |
| 164-168 | `kind_heading` | the heading text of one kind's table on a node: the plain kind's fixed heading, a detector's heading kept in `row_meta`, else `Rows: <kind>` | `rows_table`, `kind_headings`, `validate._check_rows` | — |
| 169-178 | `kind_headings` | every heading one kind's table can stand under on a node: the current one, then `Rows: <kind>`, then each former one kept in `row_meta`; a writer removes all of them before writing the current one, so a kind never keeps two tables | `cohere._strip_generated`, `validate._check_rows` | `kind_heading` |
| 179-192 | `set_kind_meta` | records a kind's heading and columns on a node and keeps what it held: columns named earlier stay after the ones named now, and a heading that changes is remembered under `former` | `rows.add_row`, `cohere._attach_rows` | — |
| 193-197 | `row_kinds` | the kinds a node holds rows of, the plain kind first, the rest by name | `rows_tables`, `validate._walk`, `forest.project` | — |
| 198-219 | `rows_table` | one kind's table from the node's rows: the plain kind's header as 0.3.0 wrote (`Framework`, `What it's for`, `Framework skill`) it; any other kind's `Name`, `What it's for`, its columns, `Path`; the last cell `name (path)` on every row | `rows_tables`, callers of the library | `kind_heading` |
| 220-224 | `rows_tables` | every table a node holds, in `row_kinds` order, empty when it holds no row | `materialize._write_node`, `cohere._rewrite_node_md` | `rows_table`, `row_kinds` |
| 225-237 | `find_node` | a node by name or coordinate, with the names from the root to it | `rows.add_row`, `forest.project`, `cohere.place` | — |
| 238-247 | `assign_coords` | gives every node its coordinate, root `base` (default `0`) | `materialize`, `cohere.cohere`, `cohere.emit`, `cohere.place`, `mapper.build_map` | — |
| 248-316 | `SkillTree` | the tree and its manifest: `to_manifest` writes the plain kind's rows under `frameworks`, every other kind under `rows` (heading, columns, items) only when there are any, and a versioned node's `versions` and `newest`, so a manifest of plain rows and no versions is the manifest 0.3.0 wrote; `from_manifest` reads all of them; `save` stores each source path relative to the manifest; `load` resolves it back; `nodes`, `edges` | every module, callers of the library | `json`, `os.path`, `newest` |

## `src/skilltree/materialize.py` — 137 lines

Writes a model to disk as nested folders with Read-breadcrumbs. Called by the `build` command and
the tests; it calls the model's addressing and summary functions.

| lines | what it is | what it does | called by | calls |
|---|---|---|---|---|
| 1-14 | the module's docstring | the layout of a node and its children on disk | — | — |
| 15-28 | imports and `_CRUMB` | the breadcrumb line's form: a list item naming the child's identity and kind, then Read and the child's `SKILL.md` path in backticks; why the verb is Read | `_write_node` | — |
| 29-32 | `node_skill_md` | the path of a node's `SKILL.md` in its folder | `cli`, the tests | — |
| 33-43 | `_yaml_scalar` | quotes a frontmatter value bare YAML would misread (one opening with `[`, `{`, `&`, `*`, `!`, a bar, `>`, `%`, `@`, a backtick or a quote; one holding `: `; one opening with `- `) as a JSON string, which is a valid YAML scalar | `_front`, `forest.build_forest` | `json.dumps` |
| 44-59 | `_read_scalar` | the writer's inverse: a double-quoted value as its text through JSON, or as the text inside its quotes when it holds an escape only YAML has; a single-quoted value with its doubled quotes undone; any other value as it is | `cohere._front`, `search._read_skill` | `json.loads` |
| 60-67 | `_front` | a `SKILL.md`'s text: its frontmatter — `name`, `description` and, for a versioned skill, `version` — every value through `_yaml_scalar`, then its body; the one frontmatter writer | `_write_node`, `cohere._rewrite_node_md`, `cohere._rewrite_version_md` | `_yaml_scalar` |
| 68-118 | `_write_node` | one node: its body from its source skill or a stub; for a branch, the index summary and the descend block with one breadcrumb per child; the node's row tables, one per kind last; the coordinate before the description; `version: N` for a versioned node's newest; then each child, recursively | `materialize` | `skill_name`, `newest`, `compose_summary`, `crumb_path`, `rows_tables`, `_front` |
| 119-137 | `materialize` | assigns coordinates when asked, replaces the folder — keeping the tree's ledger of placements, which records places outside the folder — writes the root and, through it, every node, then saves the manifest beside the root | `cli build_cmd`, the tests | `assign_coords`, `_write_node`, `SkillTree.save` |

## `src/skilltree/validate.py` — 162 lines

The gate. Reads the manifest and the disk; writes nothing. Called by the `build` and `validate` commands and the
validator and the tests.

| lines | what it is | what it does | called by | calls |
|---|---|---|---|---|
| 1-21 | the module's docstring | what the gate checks: every node loads, every branch has a breadcrumb per child, every breadcrumb resolves, sibling names are unique, every row table round-trips, each kind's detectors pass each row, and a versioned node keeps its versions | — | — |
| 22-37 | imports and the two patterns | a breadcrumb's backticked `…/SKILL.md` path, whatever the verb; a table line's first cell | — | `detect.check_row`, `detect.for_kind`, the model |
| 38-44 | `Violation` | one finding: severity, where, message | every check | — |
| 45-55 | `_has_frontmatter` and `_skill_md` | whether a `SKILL.md` has `name` and `description`; a node's `SKILL.md` path via `node_skills_dir` | `_walk` | `node_skills_dir` |
| 56-99 | `_walk` | at each node: the skill exists and loads, the kind is known; for a versioned node, a warning when its newest does not say its version or when a recorded older version is not on disk as a loadable skill (the tree is still walked through the newest); no two children share a name, every child has a breadcrumb that resolves, every breadcrumb is a declared child; then the row-table check and each child | `validate` | `skill_name`, `newest`, `version_identity`, `_check_rows` |
| 100-146 | `_check_rows` | one kind's table on one node: every row's name one path segment; the table exists under its heading, no second table stands under a former heading of the kind or under `Rows: <kind>`, holds every manifest row, every row's target exists, a plain row's as a file (relative to the node's skill folder or absolute), an undeclared table row a warning; then, for a kind other than the plain one, every check of every detector of the kind on each row (handed the node's skill folder so relative paths resolve), each finding a violation at its own level, or one warning when no detector of the kind is installed | `_walk` | `kind_heading`, `kind_headings`, `detect.for_kind`, `detect.check_row` |
| 147-158 | `validate` | loads the manifest (or takes a model), refuses a folder with none, walks from the root | `cli`, the tests | `SkillTree.load`, `_walk` |
| 159-162 | `is_valid` | true when no finding is an error | the tests | `validate` |

