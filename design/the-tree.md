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
breadcrumb's path, relative to the node's folder or absolute), and `tome_table` (the table of a node that holds rows, from its rows; one table per detector's kind from 0.5.0). In the
design, reading an identity back into its coordinate and name is the model's too (`parse_identity`, 0.6.0), so no
module keeps a pattern of its own for it.

`materialize.py` writes a model to disk: the root's folder is the tree's folder, each node's skill in its own
`.claude/skills/<identity>/`, each child's folder beside the parent's `.claude`, each branch's skill ending with its
generated tail — the index summary, the descend block and, for a node that holds rows, its table — and the manifest beside the
root. It replaces the folder it is given (`overwrite`), which is why repairing a tree in place is `emit`'s, never
`materialize`'s. Every frontmatter value goes through one quoting function, `_yaml_scalar`, so a description that
opens with a coordinate's `[` or holds `: ` is a quoted YAML scalar. `_front` is the one writer of a node's
frontmatter: coherence's rewrite (and through it `fold`) and the exchange builder call it. `_read_scalar` is its
inverse for every reader of frontmatter: a quoted value comes back as its text, and a value whose escapes only YAML
reads — another author's — comes back as the text inside its quotes, never as an error.

`validate.py` is the gate on what `materialize` wrote and anything since: it walks the manifest and, at each node, checks
that the skill exists, loads (has `name` and `description`), names a resolvable Read breadcrumb for each child and no
dead one, has no two children of one name, and that the table of a node that holds rows holds every row and every row resolves. Errors
fail; warnings report an unknown kind, an undeclared breadcrumb and an undeclared table row.

`__init__.py` is the library's face: the version, read from the installed distribution or, in a checkout that is not
installed, from `pyproject.toml`, and every public name re-exported from its module.

## `src/skilltree/__init__.py` — 85 lines

The package's entry: every name a caller imports from `skilltree`, and its version. It imports from every module of
the package and is imported by every caller — ChainCompiler, the bind script, the tests.

| lines | what it is | what it does | called by | calls |
|---|---|---|---|---|
| 1-7 | the module's docstring | says what a SkillTree is: skill dirs wired by Read-breadcrumbs, the validator as the system | — | — |
| 8-19 | the version | `__version__` from the installed `agent-skilltree` distribution; when the package is not installed, the version `pyproject.toml` two folders up states, else `0+unknown` | callers of the library; `cli.py`'s `--version` reads the distribution itself | `importlib.metadata.version`, `tomllib` |
| 20-67 | the re-exports | imports each public name from its module: exchange, materialize, model, registry, forest, tome, reports, search, mapper, cohere, federation, validate | every `from skilltree import …` | every module of the package |
| 68-85 | `__all__` | the list of public names, the library's interface | `from skilltree import *` | — |

## `src/skilltree/model.py` — 188 lines

The data model and the addressing rules. It imports only the standard library, and every other module of the package
imports it.

| lines | what it is | what it does | called by | calls |
|---|---|---|---|---|
| 1-11 | the module's docstring | the layout: each node in its own folder's `.claude/skills`, descent a Read of the child | — | — |
| 12-20 | imports and `KINDS` | the four node kinds: `ac`, `cor`, `sc`, `skill` | `validate._walk` reads `KINDS` | — |
| 21-44 | `TreeNode` | the node: name, kind, `skill_src`, description, coord, children, its pointer rows, in the field `frameworks`; `walk` (pre-order) and `edges` (parent-child pairs) | every module | — |
| 45-54 | `skill_name` | a node's identity: `<coord>-<name>` with a coordinate, else the name | materialize, validate, cohere, forest, tome, mapper | — |
| 55-73 | `compose_summary` | a branch's summary from a template: short (its children with kinds), full (coordinate, kind, children, every reachable descendant) | `materialize._write_node`, `cohere._rewrite_node_md`, `mapper._branches` | `TreeNode.walk` |
| 74-88 | `PORTABLE_NOTE` and `crumb_path` | the sentence that says portable paths are relative to the node's folder; a breadcrumb's path, relative to the node's folder or resolved absolute | `materialize._write_node`, `cohere._rewrite_node_md`, `cohere.relink`, `exchange.build` | `os.path.relpath` |
| 89-108 | `TOME_HEADING` and `tome_table` | the `## Frameworks` heading; the table of a node that holds rows, from its rows, `name (path)` in the last cell | `materialize._write_node`, `cohere._rewrite_node_md`; `validate._check_tome` reads `TOME_HEADING` | — |
| 109-121 | `find_node` | a node by name or coordinate, with the names from the root to it | `tome.fold`, `forest.project` | — |
| 122-131 | `assign_coords` | gives every node its coordinate, root `base` (default `0`) | `materialize`, `cohere.cohere`, `cohere.emit`, `mapper.build_map` | — |
| 132-188 | `SkillTree` | the tree: `to_manifest`/`from_manifest` (the JSON shape), `save` (source paths stored relative to the manifest's folder), `load` (resolved back), `nodes`, `edges` | every module that reads or writes a manifest | `json` |

## `src/skilltree/materialize.py` — 130 lines

Writes a model to disk as nested folders with Read-breadcrumbs. Called by the `build` command, the exchange builder and
the tests; it calls the model's addressing and summary functions.

| lines | what it is | what it does | called by | calls |
|---|---|---|---|---|
| 1-14 | the module's docstring | the layout of a node and its children on disk | — | — |
| 15-29 | imports and `_CRUMB` | the breadcrumb line's form: a list item naming the child's identity and kind, then Read and the child's `SKILL.md` path in backticks; why the verb is Read | `_write_node` | — |
| 30-33 | `node_skill_md` | the path of a node's `SKILL.md` in its folder | `exchange`, `cli`, the tests | — |
| 34-44 | `_yaml_scalar` | quotes a frontmatter value bare YAML would misread (one opening with `[`, `{`, `&`, `*`, `!`, a bar, `>`, `%`, `@`, a backtick or a quote; one holding `: `; one opening with `- `) as a JSON string, which is a valid YAML scalar | `_front`, `forest.build_forest` | `json.dumps` |
| 45-60 | `_read_scalar` | the writer's inverse: a double-quoted value as its text through JSON, or as the text inside its quotes when it holds an escape only YAML has; a single-quoted value with its doubled quotes undone; any other value as it is | `cohere._front`, `search._read_skill` | `json.loads` |
| 61-66 | `_front` | a `SKILL.md`'s text: its frontmatter, every value through `_yaml_scalar`, then its body — the one frontmatter writer | `_write_node`, `cohere._rewrite_node_md`, `exchange.build` | `_yaml_scalar` |
| 67-116 | `_write_node` | one node: its body from its source skill or a stub; for a branch, the index summary and the descend block with one breadcrumb per child; the node's row table last; the coordinate before the description; then each child, recursively | `materialize` | `skill_name`, `compose_summary`, `crumb_path`, `tome_table`, `_front` |
| 117-130 | `materialize` | assigns coordinates when asked, replaces the folder, writes the root and, through it, every node, then saves the manifest beside the root | `cli build_cmd`, `exchange.build`, the tests | `assign_coords`, `_write_node`, `SkillTree.save` |

## `src/skilltree/validate.py` — 127 lines

The gate. Reads the manifest and the disk; writes nothing. Called by the `build` and `validate` commands, the exchange
validator and the tests.

| lines | what it is | what it does | called by | calls |
|---|---|---|---|---|
| 1-17 | the module's docstring | every check the gate makes, and why an error is a kill criterion | — | — |
| 18-32 | imports and the two patterns | a breadcrumb's backticked `…/SKILL.md` path, whatever the verb; a data row of a node's row table | `_walk`, `_check_tome`, `exchange.validate` | — |
| 33-39 | `Violation` | one finding: severity, where, message | every check | — |
| 40-50 | `_has_frontmatter` and `_skill_md` | whether a `SKILL.md` has `name` and `description`; a node's `SKILL.md` path | `_walk` uses both; `exchange.validate` uses `_has_frontmatter` | — |
| 51-85 | `_walk` | at each node: the skill exists and loads, the kind is known, no two children share a name, every child has a breadcrumb that resolves, every breadcrumb is a declared child; then the row-table check and each child | `validate` | `skill_name`, `_check_tome` |
| 86-112 | `_check_tome` | the table exists, holds every row, every row's target resolves (relative to the node's skill folder or absolute), and a table row the manifest lacks is warned on | `_walk` | `TOME_HEADING` |
| 113-124 | `validate` | loads the manifest (or takes a model), refuses a folder with none, walks from the root | `cli`, `exchange.validate`, the tests | `SkillTree.load`, `_walk` |
| 125-127 | `is_valid` | true when no finding is an error | the tests | `validate` |
