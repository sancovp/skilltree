# Navigation — map and search

REFERENCE DETAIL — READ when its topic is the active task; NOT deprecated, NOT skippable

Details `DESIGN.md` §5. The versions that change these files are in `the-versions.md`: 0.4.2 (hidden folders skipped
only below the folder searched, a quoted description read back, the command line searching a tree's skills, any query
answered), 0.6.0 (the identity parser from the model, the map refusing a loaded skills folder), 0.7.0 (newest-version
descent).

## The design of this group

**The map** makes a flat folder navigable without moving anything in it. `build_tree` mirrors the folder's nesting as
nodes (every sub-folder a node, hidden folders skipped), reading each one's description from its `SKILL.md` or
`README.md` frontmatter or first line; `build_map` gives them coordinates by the tree's own `assign_coords` and renders
three parts — the folder drawn as a tree, an index table of every node's coordinate, identity, description and path,
and each branch's summary — into one `CLAUDE.md` text, which `write_map` writes into the folder.

**Search** is one FTS5 table per index: name, description, body and tags indexed; coordinate, path, glyphs and version
stored. The corpus is every `SKILL.md` under a folder (tree mode) or every text file with a given extension, hidden
files and folders below the folder skipped (folder mode); the command line picks tree mode when the folder holds any
`SKILL.md`. A skill's coordinate comes from a `<coord>-<name>` name; a description written as a quoted YAML scalar is
read back as its text. A query's words are passed as quoted terms joined as alternatives, so an operator word
is searched as a word and a query with no word finds nothing; the ranking is BM25; a scope keeps a coordinate and everything under it; a facet keeps the hits carrying
a GlyphSteer tag; newest-only keeps each logical skill's highest `version:`.

## `src/skilltree/mapper.py` — 117 lines

Imported by `__init__.py` and the command line's `map`. It imports the model's addressing.

| lines | what it is | what it does | called by | calls |
|---|---|---|---|---|
| 1-14 | the module's docstring | the map as progressive disclosure over a flat pile, on the tree's own coordinate code | — | — |
| 15-23 | imports and `_DESC` | the frontmatter description pattern | `read_description` | — |
| 24-45 | `read_description` | a folder's one-line description from its `SKILL.md`, its `README.md` or its first markdown file | `build_tree` | — |
| 46-63 | `build_tree` | the folder's nesting as `TreeNode`s, each folder's path carried in `skill_src` | `build_map`, the tests | `read_description` |
| 64-79 | `_folder_map` | the folder drawn as a tree, each node with its coordinate and description | `build_map` | — |
| 80-90 | `_index` | the addressable index table | `build_map` | `skill_name` |
| 91-96 | `_branches` | each branch's short summary | `build_map` | `compose_summary` |
| 97-111 | `build_map` | the whole map text, with the count of skills and the depth | `write_map`, `cli map_cmd`, the tests | `assign_coords`, `build_tree`, `_folder_map`, `_index`, `_branches` |
| 112-117 | `write_map` | writes the map as `CLAUDE.md` in the folder | `cli map_cmd`, the tests | `build_map` |

## `src/skilltree/search.py` — 154 lines

Imported by `__init__.py` and the command line's `search`. It imports only the standard library; a GlyphSteer
vocabulary is passed in by the caller.

| lines | what it is | what it does | called by | calls |
|---|---|---|---|---|
| 1-13 | the module's docstring | BM25 with coordinate-scoped search, and when a dense layer joins | — | — |
| 14-25 | imports and constants | the frontmatter reader from `materialize`; the coordinate-name pattern, the word pattern, folder mode's default extensions | the functions below | — |
| 26-34 | `_title` | a non-skill file's title: its first line | `_read_skill` | — |
| 35-46 | `_corpus` | the files indexed: every `SKILL.md`, or every file of the given extensions whose path below the root has no hidden part | `build_index` | — |
| 47-62 | `_read_skill` | a file's coordinate, name and description (each a quoted scalar read back as its text, through `_read_scalar`, so a quoted name keeps its coordinate), body, glyphs and version | `build_index` | `_title`, `materialize._read_scalar` |
| 63-69 | `_logical` | a skill's identity with its coordinate and any `-vN` suffix removed | `search` | — |
| 70-99 | `build_index` | the FTS5 table, filled from the corpus, glyphs rendered to tags when a vocabulary is given | `search_tree`, `search_folder`, the tests | `_corpus`, `_read_skill`, `sqlite3` |
| 100-105 | `_fts_query` | the query's words as quoted terms joined as alternatives, empty when it has no word | `search` | — |
| 106-139 | `search` | no hits for a query with no word; else the ranked hits, scoped, faceted and newest-only as asked | `search_tree`, `search_folder`, the tests | `_fts_query`, `_logical` |
| 140-147 | `search_tree` | index a tree and search it in one call | callers of the library | `build_index`, `search` |
| 148-154 | `search_folder` | index any folder and search it in one call | `cli search_cmd`, the tests | `build_index`, `search` |
