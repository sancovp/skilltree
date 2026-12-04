# Navigation — map and search

REFERENCE DETAIL — READ when its topic is the active task; NOT deprecated, NOT skippable

Details `DESIGN.md` §5. The versions that change these files are in `the-versions.md`: 0.4.2 (hidden folders skipped
only below the folder searched, a quoted description read back, the command line searching a tree's skills, any query
answered), 0.6.0 (the identity parser from the model, the map refusing a loaded skills folder), 0.7.0 (newest-version
descent), 1.1.0 (a skill's name, description, version and body read through the skill type), 1.1.2 (what a hit's `version` gives, stated).

## The design of this group

**The map** makes a flat folder navigable without moving anything in it. `build_tree` mirrors the folder's nesting as
nodes (every sub-folder a node, hidden folders skipped), reading each one's description from its `SKILL.md`, read through the skill type, or its
`README.md`'s description line, or else its first line; `build_map` gives them coordinates by the tree's own `assign_coords` and renders
three parts — the folder drawn as a tree, an index table of every node's coordinate, identity, description and path,
and each branch's summary — into one `CLAUDE.md` text, which `write_map` writes into the folder.

**Search** is one FTS5 table per index: name, description, body and tags indexed; coordinate, path, the facet field's value and
version stored. The corpus is every `SKILL.md` under a folder (tree mode) or every text file with a given extension, hidden
files and folders below the folder skipped (folder mode); the command line picks tree mode when the folder holds any
`SKILL.md`. A skill's coordinate comes from a `<coord>-<name>` name; its name, description, version and body are read
through the skill type, so a quoted description reads back as its text and a description over several lines is
indexed whole; a page with no frontmatter `name` takes its first line as its name. A query's words are passed as quoted terms joined as alternatives, so an operator word
is searched as a word and a query with no word finds nothing; the ranking is BM25; a scope keeps a coordinate and everything under it; a facet keeps the hits carrying
one tag, which a caller's tagger made from a frontmatter field the caller names; newest-only keeps each logical skill's highest `-v<N>`; each hit's `version` is the skill's `version` field when it holds a whole number, the number SkillTree writes on a version it places, and 1 otherwise, so an author's release number answers 1.

## `src/skilltree/mapper.py` — 130 lines

Imported by `__init__.py` and the command line's `map`. It imports the model's addressing and the skill type.

| lines | what it is | what it does | called by | calls |
|---|---|---|---|---|
| 1-14 | the module's docstring | the map as progressive disclosure over a flat pile, on the tree's own coordinate code | — | — |
| 15-24 | imports and `_DESC` | the skill type; a `README.md`'s description line | `read_description` | — |
| 25-49 | `read_description` | a folder's one-line description, at most 160 characters: its `SKILL.md`'s description read through the skill type, its line breaks made spaces; else its `README.md`'s description line; else the first line of either, or of its first markdown file | `build_tree` | `Skill.parse` |
| 50-67 | `build_tree` | the folder's nesting as `TreeNode`s, each folder's path carried in `skill_src` | `build_map`, the tests | `read_description` |
| 68-83 | `_folder_map` | the folder drawn as a tree, each node with its coordinate and description | `build_map` | — |
| 84-94 | `_index` | the addressable index table | `build_map` | `skill_name` |
| 95-100 | `_branches` | each branch's short summary | `build_map` | `compose_summary` |
| 101-115 | `build_map` | the whole map text, with the count of skills and the depth | `write_map`, `cli map_cmd`, the tests | `assign_coords`, `build_tree`, `_folder_map`, `_index`, `_branches` |
| 116-130 | `write_map` | writes the map as `CLAUDE.md` in the folder; refuses a platform's loaded `.claude/skills` folder | `cli map_cmd`, the tests | `build_map` |

## `src/skilltree/search.py` — 187 lines

Imported by `__init__.py` and the command line's `search`. It imports the standard library, the model, the positional map's marker and the skill type; a tagger for a facet is passed in by the caller, and SkillTree ships none.

| lines | what it is | what it does | called by | calls |
|---|---|---|---|---|
| 1-13 | the module's docstring | BM25 with coordinate-scoped search, and when a dense layer joins | — | — |
| 14-25 | imports and constants | `parse_identity`, `parse_version` and the two files' names, `TREE_FILE` and `MASK_FILE`, from `model`; `is_map_dir` from `position`; the word pattern, folder mode's default extensions; the skill type | the functions below | `model.parse_identity`, `model.parse_version`, `skill.Skill` |
| 26-34 | `_title` | a non-skill file's title: its first line | `_read_skill` | — |
| 35-46 | `_corpus` | the files indexed, a node's positional map never among them: every `SKILL.md`, or every file of the given extensions whose path below the root has no hidden part | `build_index` | — |
| 47-59 | `_mask_corpus` | a mask's corpus: for every skill the mask points at, its `SKILL.md`, the node's identity and its coordinate, so a hit is named and scoped by the node, not by the skill's own folder | `build_index` | `mask.load_mask`, `mask.pointers`, `skill_name`, `version_identity` |
| 60-74 | `_read_skill` | one file read through the skill type: its coordinate (via `parse_identity`), its name (a page with no frontmatter `name` takes its first line), its description whole, its body, its value of the facet field when one is named, and SkillTree's version (1 when it has none) | `build_index` | `Skill.parse`, `_title`, `parse_identity` |
| 75-80 | `_logical` | the identity every version of a skill shares: its `-v<N>` suffix removed (via `parse_version`), its coordinate kept, so two skills of one name in different branches stay apart | `search` | `parse_version` |
| 81-120 | `build_index` | the FTS5 table, filled from the corpus — on a folder that holds a mask and no `skilltree.json`, in tree mode, the mask's corpus, each hit's coordinate and name its node's: name, description, body and tags indexed; coordinate, path, the facet field's value and version kept; with a tagger and a facet field, each file's value of the field turned into tags by the tagger's `code_tags` | `search_tree`, `search_folder`, callers of the library, the tests | `_corpus`, `_read_skill`, `sqlite3` |
| 121-126 | `_fts_query` | the query's words as quoted terms joined as alternatives, empty when it has no word | `search` | — |
| 127-168 | `search` | the ranked hits for a query: its words as quoted terms, an empty query no hit; kept to a coordinate and everything beneath it when scoped; kept to one facet tag when asked, the tag from the tagger's `tag_for` or the facet as given, matched as one quoted phrase, a facet holding no word no hit; the newest version of each skill by default — only an identity carrying `-v<N>` counts as a version, so unversioned skills of one name in different folders all stand — every version with `newest_only=False` | `search_tree`, `search_folder`, callers of the library, the tests | `_fts_query`, `_logical`, `parse_version` |
| 169-177 | `search_tree` | indexes a tree's skills and searches them in one call, with a tagger and facet field when given, newest versions by default | callers of the library, the tests | `build_index`, `search` |
| 178-187 | `search_folder` | index any folder and search it in one call, newest versions by default | `cli search_cmd`, the tests | `build_index`, `search` |

