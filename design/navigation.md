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
and each branch's summary — into one `CLAUDE.md` text, which `write_map` writes into the folder between two marks, keeping what a person wrote around them. The last line of a map holds the sum of the lines above it, so words written between the marks are known, and the file is copied aside before the map is written again.

**Search** is one FTS5 table per index: name, description, body and tags indexed; coordinate, path, the facet field's value and
version stored. The corpus is every `SKILL.md` under a folder (tree mode) or every text file with a given extension, hidden
files and folders below the folder skipped (folder mode); the command line picks tree mode when the folder holds any
`SKILL.md`. A skill's coordinate comes from a `<coord>-<name>` name; its name, description, version and body are read
through the skill type, so a quoted description reads back as its text and a description over several lines is
indexed whole; a page with no frontmatter `name` takes its first line as its name. A query's words are passed as quoted terms joined as alternatives, so an operator word
is searched as a word and a query with no word finds nothing; the ranking is BM25; a scope keeps a coordinate and everything under it; a facet keeps the hits carrying
one tag, which a caller's tagger made from a frontmatter field the caller names; newest-only keeps each logical skill's highest `-v<N>`; each hit's `version` is the skill's `version` field when it holds a whole number, the number SkillTree writes on a version it places, and 1 otherwise, so an author's release number answers 1.

## `src/skilltree/mapper.py` — 181 lines

Imported by `__init__.py` and the command line's `map`. It imports the model's addressing and the skill type.

| lines | what it is | what it does | called by | calls |
|---|---|---|---|---|
| 1-14 | the module's docstring | the map as progressive disclosure over a flat pile, on the tree's own coordinate code | — | — |
| 15-28 | imports and `_DESC` | the skill type; a `README.md`'s description line | `read_description` | — |
| 29-57 | `read_description` and `_first_line` | a folder's one-line description, at most 160 characters: its `SKILL.md`'s description read through the skill type, its line breaks made spaces; else its `README.md`'s description line; else the first line of either, or of its first markdown file, that is no heading, and a heading only where there is nothing else | `build_tree` | `Skill.parse` |
| 58-75 | `build_tree` | the folder's nesting as `TreeNode`s, each folder's path carried in `skill_src` | `build_map`, the tests | `read_description` |
| 76-91 | `_folder_map` | the folder drawn as a tree, each node with its coordinate and description | `build_map` | — |
| 92-102 | `_index` | the addressable index table | `build_map` | `skill_name` |
| 103-108 | `_branches` | each branch's short summary | `build_map` | `compose_summary` |
| 109-128 | `MAP_LINE`, `BEGINS` and `ENDS`, `_SUM`, `_sum` and `_written_in` | the words every map says of itself, the two marks it stands between in a file, and the line that holds its sum; the sum of a map's lines, whatever line endings an editor gave them; whether someone may have written between the marks: by the sum, or, in a map of an older SkillTree, which holds none, by its saying other than the new one | `write_map`, the tests | `hashlib` |
| 129-143 | `build_map` | the whole map text, with the count of skills and the depth | `write_map`, `cli map_cmd`, the tests | `assign_coords`, `build_tree`, `_folder_map`, `_index`, `_branches` |
| 144-181 | `write_map` | writes the map and its sum into the folder's `CLAUDE.md` between the two marks, what stands above and below them kept byte for byte; a file whose map someone wrote in copied whole into the folder's `.skilltree-kept` first, and a warning naming it; refuses a platform's loaded `.claude/skills` folder, and a `CLAUDE.md` that does not hold the two marks once each and in order, left as it is | `cli map_cmd`, the tests | `build_map`, `_written_in`, `wrote.free_place` |

## `src/skilltree/search.py` — 218 lines

Imported by `__init__.py` and the command line's `search`. It imports the standard library, the model, the positional map's marker and the skill type; a tagger for a facet is passed in by the caller, and SkillTree ships none.

| lines | what it is | what it does | called by | calls |
|---|---|---|---|---|
| 1-13 | the module's docstring | BM25 with coordinate-scoped search, and when a dense layer joins | — | — |
| 14-26 | imports and constants | `parse_identity`, `parse_version` and the two files' names, `TREE_FILE` and `MASK_FILE`, from `model`; `is_map_dir` from `position`; the word pattern, folder mode's default extensions; the skill type | the functions below | `model.parse_identity`, `model.parse_version`, `skill.Skill` |
| 27-35 | `_title` | a non-skill file's title: its first line | `_read_skill` | — |
| 36-48 | `_corpus` | the files indexed, a node's positional map never among them: every `SKILL.md`, or every file of the given extensions whose path below the root has no hidden part | `build_index` | — |
| 49-61 | `_mask_corpus` | a mask's corpus: for every skill the mask points at, its `SKILL.md`, the node's identity, its coordinate and the version the mask keeps it as, so a hit is named and scoped by the node, not by the skill's own folder | `build_index` | `mask.load_mask`, `mask.pointers`, `skill_name`, `version_identity` |
| 62-76 | `_read_skill` | one file read through the skill type: its coordinate (via `parse_identity`), its name (a page with no frontmatter `name` takes its first line), its description whole, its body, its value of the facet field when one is named, and SkillTree's version (1 when it has none) | `build_index` | `Skill.parse`, `_title`, `parse_identity` |
| 77-82 | `_logical` | the identity every version of a skill shares: its `-v<N>` suffix removed (via `parse_version`), its coordinate kept, so two skills of one name in different branches stay apart | `search` | `parse_version` |
| 83-86 | `build_index` | the FTS5 table, filled from the corpus — on a folder that holds a mask and no `skilltree.json`, in tree mode, the mask's corpus, each hit's coordinate and name its node's: name, description, body and tags indexed; coordinate, path, the facet field's value and version kept, the version the one a skill is kept as, else what its own field says; with a tagger and a facet field, each file's value of the field turned into tags by the tagger's `code_tags` | `search_tree`, `search_folder`, callers of the library, the tests | `_corpus`, `_read_skill`, `folder_identity`, `_index`, `_tags` |
| 87-96 | `_index` | the one FTS5 table every corpus is indexed into, holding the rows given | `build_index`, `index_texts` | `sqlite3` |
| 97-100 | `_tags` | a facet value as the tags a tagger gives for it, none with no tagger | `build_index`, `index_texts` | — |
| 101-146 | `index_texts` | pieces of text that are in no folder — each a name and its text, a description, a path and a facet value where the caller has them — indexed into the same table for `search` to answer from | callers of the library, the tests | `_index`, `_tags`, `parse_identity` |
| 147-152 | `_fts_query` | the query's words as quoted terms joined as alternatives, empty when it has no word | `search` | — |
| 153-199 | `search` | the ranked hits for a query: its words as quoted terms, an empty query no hit; kept to a coordinate and everything beneath it when scoped; kept to one facet tag when asked, the tag from the tagger's `tag_for` or the facet as given, matched as one quoted phrase, a facet holding no word no hit; the newest version of each skill by default — only an identity carrying `-v<N>` that is that version counts as one, so a skill whose author's own name ends so stands, so unversioned skills of one name in different folders all stand — every version with `newest_only=False`; no query with a facet gives everything that carries it, in the order indexed; `texts` gives each hit the text indexed | `search_tree`, `search_folder`, callers of the library, the tests | `_fts_query`, `_logical`, `parse_version` |
| 200-208 | `search_tree` | indexes a tree's skills and searches them in one call, with a tagger and facet field when given, newest versions by default | callers of the library, the tests | `build_index`, `search` |
| 209-218 | `search_folder` | index any folder and search it in one call, newest versions by default | `cli search_cmd`, the tests | `build_index`, `search` |

