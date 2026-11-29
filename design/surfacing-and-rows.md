# Surfacing and rows — project, forests, the rows a node holds

REFERENCE DETAIL — READ when its topic is the active task; NOT deprecated, NOT skippable

Details `DESIGN.md` §4. The versions that change these files are in `the-versions.md`: 0.5.0 (named row tables, the
operation and its module under SkillTree's own names, the earlier names kept as aliases), 0.6.0 (a row's path relative
by default), 1.0.0 (a missing projection restored).

## The design of this group

**Surfacing** is `forest.py`. A platform reads skills from a skills folder one layer deep, so a tree is put in front
of it by linking entry points into that folder, never by copying, so the tree stays the one source. `project` is the
one operation. Its progressive policy links the root and its first-layer branches; its flat policy links the skill
folders a node's rows point at and the node itself, so each is found at the top. Before either, it localizes the
tree's breadcrumbs, because a tree read through a link resolves only absolute paths. `_symlink` makes every link: it
replaces an existing link or file at the same path, refuses to link a path onto itself, and writes the target absolute
or relative. `link_tree` is the progressive projection kept under its first name, `build_forest` one forest root over
several trees, and `list_links` and `unlink` see and remove links, touching no real folder.

**Rows on a node** are one operation, `add_row`, in `rows.py`: it adds one skill folder to a node as a pointer row of a
named table, by name, replacing the row of the same name; the manifest is saved, and only that node's `SKILL.md` is
rewritten, through coherence's single-node rewrite, so each generated table is the manifest's rows. A target folder
without a `SKILL.md` and a node the tree does not hold are refused with nothing written. What a table means is the
caller's, and no name in the module is taken from a program built on SkillTree (`DESIGN.md` §10). The module as
released is `tome.py` and its function `fold`, writing the one table headed "Frameworks"; from 0.5.0 they are aliases
of `rows.py` and `add_row`.

## `src/skilltree/forest.py` — 178 lines

Imported by `__init__.py` and the command line's `project`. It imports the model, and coherence's `relink`.

| lines | what it is | what it does | called by | calls |
|---|---|---|---|---|
| 1-18 | the module's docstring | why a tree is surfaced by links, and the two policies | — | — |
| 19-27 | imports and `_CRUMB` | the breadcrumb line a forest root writes | `build_forest` | — |
| 28-31 | `_skill_dir` | a node's skill folder | `project`, `build_forest` | — |
| 32-47 | `_symlink` | one link made or replaced, absolute or relative; a link onto its own target refused | `project`, `build_forest` | `os.path.relpath` |
| 48-121 | `project` | localizes the tree, then the progressive or the flat projection; a flat projection never links the node into its own folder | `link_tree`, `cli project_cmd`, the tests | `cohere.relink`, `SkillTree.load`, `find_node`, `skill_name`, `_symlink` |
| 122-130 | `link_tree` | the progressive, absolute projection | the tests, callers of the earlier name | `project` |
| 131-156 | `build_forest` | a forest root whose breadcrumbs lead to each member tree's root, linked into the skills folder | the tests | `SkillTree.load`, `_yaml_scalar`, `_symlink` |
| 157-167 | `list_links` | every link in a skills folder and whether it resolves | the tests | — |
| 168-178 | `unlink` | removes named links, never a real folder | the tests | — |

## `src/skilltree/tome.py` — 86 lines

Renamed `rows.py` in 0.5.0. Imported by `__init__.py` and the command line's `fold`; the programs outside SkillTree that import it are found by the release flow's search and are written nowhere in this design.

| lines | what it is | what it does | called by | calls |
|---|---|---|---|---|
| 1-15 | the module's docstring | what a node that holds rows is, and `fold` as the operation that adds one | — | — |
| 16-22 | imports | the model | — | — |
| 23-86 | `fold` | refuses a missing manifest, a folder with no `SKILL.md` and an unknown node; builds the row from the skill folder's frontmatter (name, what it is for) and its path, relative to the node's skill folder or absolute; upserts it by name; saves the manifest; rewrites only the node's `SKILL.md`; reports the row and the count | `cli fold_cmd`, the tests, programs that import SkillTree | `SkillTree.load`, `find_node`, `skill_name`, `cohere._front`, `cohere._rewrite_node_md`, `SkillTree.save` |
