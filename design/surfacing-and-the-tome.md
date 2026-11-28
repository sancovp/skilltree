# Surfacing and the tome — project, forests, volumes, fold

REFERENCE DETAIL — READ when its topic is the active task; NOT deprecated, NOT skippable

Details `DESIGN.md` §4. The versions that change these files are in `the-versions.md`: 0.5.0 (the typed volume: four
kinds of row and a fold for each), 0.6.0 (a row's path relative by default), 1.0.0 (a missing projection restored).

## The design of this group

**Surfacing** is `forest.py`. A platform reads skills from a skills folder one layer deep, so a tree is put in front
of it by linking entry points into that folder, never by copying, so the tree stays the one source. `project` is the
one operation. Its progressive policy links the root and its first-layer branches; its flat policy links a volume's
held skills and the volume itself, so each held framework is found at the top. Before either, it localizes the tree's
breadcrumbs, because a tree read through a link resolves only absolute paths. `_symlink` makes every link: it replaces
an existing link or file at the same path, refuses to link a path onto itself, and writes the target absolute or
relative. `link_tree` is the progressive projection kept under its first name, `build_forest` one forest root over
several trees, and `list_links` and `unlink` see and remove links, touching no real folder.

**The bind** is `tome.py`: `fold` adds one framework to a volume as a row, by name, replacing the row of the same name;
the manifest is saved, and only that volume's `SKILL.md` is rewritten, through coherence's single-node rewrite, so the
generated table is the manifest's rows. A target folder without a `SKILL.md` and a volume the tree does not hold are
refused with nothing written.

## `src/skilltree/forest.py` — 178 lines

Imported by `__init__.py` and the command line's `project`. It imports the model, and coherence's `relink`.

| lines | what it is | what it does | called by | calls |
|---|---|---|---|---|
| 1-18 | the module's docstring | why a tree is surfaced by links, and the two policies | — | — |
| 19-27 | imports and `_CRUMB` | the breadcrumb line a forest root writes | `build_forest` | — |
| 28-31 | `_skill_dir` | a node's skill folder | `project`, `build_forest` | — |
| 32-47 | `_symlink` | one link made or replaced, absolute or relative; a link onto its own target refused | `project`, `build_forest` | `os.path.relpath` |
| 48-121 | `project` | localizes the tree, then the progressive or the flat projection; a flat projection never links the volume into its own folder | `link_tree`, `cli project_cmd`, the tests | `cohere.relink`, `SkillTree.load`, `find_node`, `skill_name`, `_symlink` |
| 122-130 | `link_tree` | the progressive, absolute projection | the tests, callers of the earlier name | `project` |
| 131-156 | `build_forest` | a forest root whose breadcrumbs lead to each member tree's root, linked into the skills folder | the tests | `SkillTree.load`, `_yaml_scalar`, `_symlink` |
| 157-167 | `list_links` | every link in a skills folder and whether it resolves | the tests | — |
| 168-178 | `unlink` | removes named links, never a real folder | the tests | — |

## `src/skilltree/tome.py` — 86 lines

Imported by `__init__.py`, the command line's `fold`, ChainCompiler's `skill2framework.fold.fold_into_tome` (which passes `relative=True`), scalable-publishing's bind script and its `manualcore/publish_tome.py` (which also calls `fold_skill`, a fold 0.5.0 brings), and CartON's substrate projector (`fold_skill` too).

| lines | what it is | what it does | called by | calls |
|---|---|---|---|---|
| 1-15 | the module's docstring | the SkillVolume and the SkillTome, and `fold` as the bind operator | — | — |
| 16-22 | imports | the model | — | — |
| 23-86 | `fold` | refuses a missing manifest, a folder with no `SKILL.md` and an unknown volume; builds the row from the framework's frontmatter (name, what it is for) and its path, relative to the volume's skill folder or absolute; upserts it by name; saves the manifest; rewrites only the volume's `SKILL.md`; reports the row and the count | `cli fold_cmd`, `skill2framework.fold_into_tome`, the bind script, `publish_tome.py`, the tests | `SkillTree.load`, `find_node`, `skill_name`, `cohere._front`, `cohere._rewrite_node_md`, `SkillTree.save` |
