# The proofs — what each test proves, and of which file

REFERENCE DETAIL — READ when its topic is the active task; NOT deprecated, NOT skippable

Details `DESIGN.md` §8. Every version in `the-versions.md` names the tests it adds.

## The design of this group

Each test builds what it checks on a real temporary folder (pytest's `tmp_path`), runs the real operation, and reads
what changed on disk — the files written, the findings returned, the text a command printed. One file per behaviour. The suite runs with
`pytest` from the project's folder, with the package installed; `test_glyph_search.py` needs GlyphSteer and is skipped
without it. A test never touches a real `~/.claude`.

## `tests/test_skilltree.py` — 91 lines

The tree written and the gate (`materialize.py`, `validate.py`, `model.py`, `__init__.py`).

| lines | what it is | what it proves |
|---|---|---|
| 1-8 | docstring and imports | — |
| 9-15 | `_tree` | the fixture: a root, a branch with two leaves, a leaf |
| 16-26 | `test_materialize_nested_dirs_and_valid` | a written tree passes the gate, each child a folder beside its parent's `.claude` |
| 27-37 | `test_root_body_has_read_breadcrumbs_for_each_child` | the root names the Read tool and one portable breadcrumb per child, and no machine path |
| 38-47 | `test_dead_breadcrumb_is_caught` | a child folder moved away fails the gate |
| 48-54 | `test_missing_skill_md_is_caught` | a deleted `SKILL.md` fails the gate |
| 55-68 | `test_leaf_carries_actual_skill_content` | a leaf carries its source skill's body |
| 69-78 | `test_version_is_the_build_files` | both build files state one version, and the package reports one |
| 79-84 | `test_the_folder_carries_no_github_workflow` | no hosted runner's workflow is in the folder |
| 85-91 | `test_json_round_trip_reorganizes_tree` | the manifest written beside a tree loads back with its shape |

## `tests/test_coords.py` — 58 lines

Coordinates (`model.assign_coords`, `skill_name`, `materialize`, `forest.link_tree`).

| lines | what it is | what it proves |
|---|---|---|
| 1-15 | docstring and imports | — |
| 16-22 | `_tree` | the fixture |
| 23-30 | `test_assign_coords_addresses_every_node` | every node's coordinate, and the root's identity `0-root` |
| 31-41 | `test_materialize_with_coords_prefixes_skill_names` | each skill folder and frontmatter `name` carries its coordinate, and the tree passes the gate |
| 42-51 | `test_link_tree_surfaces_coord_named_symlinks` | the surfaced links carry the coordinates |
| 52-58 | `test_coords_off_is_unchanged` | without coordinates, plain names |

## `tests/test_emit_roundtrip.py` — 82 lines

The lossless round trip (`cohere.emit`, `cohere.unemit`, `cohere.cohere`).

| lines | what it is | what it proves |
|---|---|---|
| 1-13 | docstring and imports | — |
| 14-19 | `_skill` | writes one skill |
| 20-33 | `_snapshot` | every file's bytes, every link's target, every folder |
| 34-82 | `test_emit_then_unemit_is_byte_identical` | a forest with extra files and a symlinked skill is tree-made — extra files carried, the link copied, the root synthesized, the tree coherent, Read breadcrumbs — and undone to a byte-identical snapshot, the link a link again |

## `tests/test_cohere.py` — 202 lines

Discover, cohere and emit (`cohere.py`).

| lines | what it is | what it proves |
|---|---|---|
| 1-15 | docstring and imports | — |
| 16-23 | `_flat_forest` | writes a flat skills folder |
| 24-44 | `test_bare_forest_is_flagged_then_rooted` | a flat folder is a bare, uncoordinated forest; rooted, its skills move into nested folders with their bodies, and it is coherent |
| 45-60 | `test_discover_reconstructs_a_nested_tree` | a written tree read back has its shape and coordinates, and is coherent |
| 61-76 | `test_cohere_catches_drift` | a skill dropped into a coherent tree's root is a stray |
| 77-91 | `test_emit_in_place_refreshes_breadcrumbs` | a branch stripped of its breadcrumbs is stale; `emit` restores coherence |
| 92-105 | `test_mixed_coord_flat_forest_is_still_a_bare_forest` | a flat folder where a few skills carry coordinates is still a bare forest |
| 106-135 | `test_emit_is_lossless_and_reversible` | moves are journaled, extra files carried, and undone with `SKILL.md` restored verbatim and the scaffold pruned |
| 136-171 | `test_emit_handles_symlinked_skills` | a symlinked skill is copied with its extra files and its link restored exactly on undo, the link's target never touched |
| 172-187 | `test_breadcrumbs_instruct_the_read_tool_not_cat` | the descend block says Read and never a literal `cat` |
| 188-202 | `test_emit_reads_a_quoted_description_back_and_quotes_it_once` | a forest whose skills carry quoted descriptions is rooted with each read back as its text and quoted once |

## `tests/test_notifications.py` — 60 lines

The notice (`cohere.write_notifications`, `cohere.watch`).

| lines | what it is | what it proves |
|---|---|---|
| 1-13 | docstring and imports | — |
| 14-21 | `_flat` | writes a flat skills folder |
| 22-32 | `test_nominal_tree_writes_systems_nominal` | a coherent tree's notice says nominal and that SkillTree manages it |
| 33-43 | `test_decohered_tree_writes_error_and_fix_instruction` | a bare forest's notice carries the error and how to fix it, naming the real `--root-forest` flag |
| 44-51 | `test_write_is_idempotent_when_unchanged` | an unchanged verdict does not rewrite the file |
| 52-60 | `test_watch_one_iteration_writes_the_rule` | one bounded tick writes the notice without sleeping |

## `tests/test_portable.py` — 109 lines

Portable and localized trees (`model.crumb_path`, `SkillTree.save`/`load`, `materialize`, `cohere.emit`, `cohere.relink`,
`forest.project`).

| lines | what it is | what it proves |
|---|---|---|
| 1-18 | docstring and imports | — |
| 19-25 | `_src` | writes a source skill |
| 26-32 | `_tree` | the fixture, two leaves with sources |
| 33-37 | `_all_text` | every markdown and JSON file's text |
| 38-41 | `_errors` | the gate's errors |
| 42-48 | `test_default_tree_names_no_machine_path_and_validates` | no absolute path anywhere, and the gate passes |
| 49-57 | `test_portable_tree_validates_after_a_move_with_no_step` | a copied tree passes with its original gone |
| 58-67 | `test_manifest_stores_skill_src_relative_and_load_resolves_it` | the manifest's source path is relative and loads back to the source |
| 68-75 | `test_localize_writes_absolute_and_still_validates` | localized breadcrumbs are absolute and pass |
| 76-86 | `test_emit_switches_between_forms` | `emit` localizes and back, passing both ways |
| 87-97 | `test_project_localizes_the_projected_tree` | a projected tree read through its link has absolute breadcrumbs that resolve |
| 98-109 | `test_relink_switches_paths_and_touches_nothing_else` | `relink` changes only paths, both ways |

## `tests/test_tome.py` — 197 lines

Rows on a node (`tome.fold`, `model.tome_table`, `validate._check_tome`, `forest.project`, `cohere.emit`).

| lines | what it is | what it proves |
|---|---|---|
| 1-20 | docstring and imports | — |
| 21-28 | `_framework` | writes a skill folder a row will point at |
| 29-37 | `_volume_tree` | a root with one node that will hold rows |
| 38-55 | `test_fold_adds_row_and_emits_table` | the row in the manifest and the generated table, the gate passing |
| 56-66 | `test_fold_is_idempotent_one_row_per_framework` | a second `fold` of the same skill folder updates its one row |
| 67-75 | `test_fold_bad_targets_are_reported` | an unknown node and a folder with no skill are refused |
| 76-88 | `test_every_writer_quotes_a_coordinate_description` | after `fold` and `emit`, every coordinate-prefixed description is a quoted scalar that reads back as its text |
| 89-102 | `test_emit_regenerates_table_from_model` | a re-cohere keeps one table, regenerated |
| 103-119 | `test_validate_round_trip_catches_drift` | a vanished target and a stripped table fail the gate |
| 120-128 | `test_validate_warns_on_undeclared_table_row` | a table row the manifest lacks is a warning |
| 129-144 | `test_project_flat_symlinks_rows_and_holder` | a flat projection links every row and the node that holds them, as links to the originals |
| 145-156 | `test_project_flat_relative_links_and_reruns_cleanly` | relative links, and a clean re-run |
| 157-166 | `test_project_flat_self_clobber_guard` | projecting into the node's own folder never links it onto itself |
| 167-189 | `test_relative_fold_survives_relocation` | a tree with relative rows, moved whole, re-coheres, passes and projects |
| 190-197 | `test_project_progressive_matches_link_tree` | the progressive projection and `link_tree` link the same |

## `tests/test_forest.py` — 59 lines

Surfacing (`forest.link_tree`, `build_forest`, `list_links`, `unlink`).

| lines | what it is | what it proves |
|---|---|---|
| 1-15 | docstring and imports | — |
| 16-22 | `_tree` | the fixture |
| 23-37 | `test_link_tree_surfaces_root_and_branches` | the root and first-layer branches are linked, the deep leaf not |
| 38-49 | `test_build_forest_makes_one_top_entry_over_many_trees` | one forest root breadcrumbs, by Read, into each tree |
| 50-59 | `test_list_and_unlink` | links listed as resolving, then removed |

## `tests/test_exchange.py` — 56 lines

Exchanges (`exchange.py`), a module that leaves SkillTree in 0.5.0 with this test.

| lines | what it is | what it proves |
|---|---|---|
| 1-9 | docstring and imports | — |
| 10-27 | `_two_tree_exchange` | two member manifests and the exchange manifest |
| 28-44 | `test_build_exchange_master_and_members` | the master's portable breadcrumbs into each member, and each member written |
| 45-56 | `test_dead_master_breadcrumb_caught` | a removed member is an error |

## `tests/test_federation.py` — 69 lines

Federation (`federation.py`), a module that leaves SkillTree in 0.5.0 with this test.

| lines | what it is | what it proves |
|---|---|---|
| 1-10 | docstring and imports | — |
| 11-14 | `_reg` | a registry |
| 15-19 | `_skill` | a skill entry |
| 20-24 | `_child_ref` | a child-registry entry |
| 25-33 | `_world` | a root with two children and a grandchild, and their resolver |
| 34-43 | `test_walk_nests_the_federation` | the nested shape |
| 44-50 | `test_flatten_tags_each_entry_with_its_path` | each leaf with its path of registries |
| 51-58 | `test_unresolved_child_is_flagged` | an unresolvable child is marked and reported |
| 59-65 | `test_cycle_is_caught` | a cycle is reported |
| 66-69 | `test_validate_federation_clean_world` | a clean federation passes |

## `tests/test_registry.py` — 77 lines

The registry (`registry.py`), a module that leaves SkillTree in 0.5.0 with this test.

| lines | what it is | what it proves |
|---|---|---|
| 1-13 | docstring and imports | — |
| 14-19 | `ROOT` | a root registry with one verified entry |
| 20-25 | `_add` | the root with one entry added |
| 26-31 | `test_schema_valid_and_invalid` | the schema passes and an unknown kind fails |
| 32-37 | `test_valid_contribution_adds_unverified` | an unverified entry with provenance passes |
| 38-43 | `test_contribution_cannot_self_promote` | a new verified entry fails |
| 44-48 | `test_contribution_needs_provenance` | an entry without provenance fails |
| 49-61 | `test_contribution_cannot_tamper_others` | changing another's trust, removing an entry, re-parenting fail |
| 62-70 | `test_promote_is_the_gated_step` | promotion raises trust and records who |
| 71-77 | `test_search_trust_floor` | the trust floor filters |

## `tests/test_marketplace.py` — 33 lines

The local publish list (`marketplace.py`), a module that leaves SkillTree in 0.5.0 with this test.

| lines | what it is | what it proves |
|---|---|---|
| 1-7 | docstring and imports | — |
| 8-16 | `test_publish_and_search` | entries found by name and tag, public ones alone when asked |
| 17-24 | `test_upsert_by_name` | a second publish of a name replaces it |
| 25-33 | `test_notify_fires_only_when_public` | the hook fires for a public entry only |

## `tests/test_reports.py` — 32 lines

The reports queue (`reports.py`), a module that leaves SkillTree in 0.5.0 with this test.

| lines | what it is | what it proves |
|---|---|---|
| 1-7 | docstring and imports | — |
| 8-15 | `test_report_missed_and_list` | a missed-skill report filed and listed |
| 16-21 | `test_mark_problem` | an expected-not-used report filed and listed by kind |
| 22-32 | `test_summary_and_resolve` | the counts, and a resolved report leaving the open list |

## `tests/test_mapper.py` — 50 lines

The map (`mapper.py`).

| lines | what it is | what it proves |
|---|---|---|
| 1-9 | docstring and imports | — |
| 10-14 | `_skill` | writes a skill |
| 15-30 | `test_map_renders_the_three_sections_and_canonical_coords` | the three parts, the coordinates, the identities and the descriptions |
| 31-43 | `test_build_tree_uses_skilltree_coordinate_code` | the map's coordinates come from the model |
| 44-50 | `test_write_map_creates_one_claude_md` | one `CLAUDE.md` written |

## `tests/test_search.py` — 81 lines

Search over a tree (`search.py`).

| lines | what it is | what it proves |
|---|---|---|
| 1-7 | docstring and imports | — |
| 8-18 | `_tree` | the fixture, with descriptions |
| 19-25 | `test_search_finds_by_description` | a description's words find the skill |
| 26-32 | `test_search_ranks_relevant_first` | the most relevant first |
| 33-41 | `test_coordinate_scope_restricts_to_subtree` | a scope keeps one branch |
| 42-47 | `test_coords_are_carried_in_results` | hits carry coordinates |
| 48-59 | `test_any_query_is_answered_and_never_raises` | quotes, operator words, punctuation and an empty query are answered without raising; an operator word is searched as a word; a query with no word finds nothing |
| 60-72 | `test_a_yaml_only_escape_in_a_description_never_raises` | a description holding a backslash, or an escape only YAML has, is read back and the search answers |
| 73-81 | `test_a_quoted_name_keeps_its_coordinate` | a name the writer quoted is read back as its text, so a scoped search finds it under its coordinate |

## `tests/test_folder_search.py` — 62 lines

Search over any folder (`search.py`).

| lines | what it is | what it proves |
|---|---|---|
| 1-8 | docstring and imports | — |
| 9-17 | `test_foldersearch_plain_folder_is_coordinate_free` | a plain folder is searched, with no coordinates |
| 18-36 | `test_skillsearch_scope_restricts_to_a_coordinate_subtree` | a scope keeps a coordinate and its descendants |
| 37-54 | `test_cli_searches_a_tree_and_a_folder_under_a_hidden_ancestor` | the command line finds a tree's skills inside one branch, and a folder's files though the folder sits inside a hidden one |
| 55-62 | `test_one_engine_same_search_function` | one index and one search for both modes |

## `tests/test_glyph_search.py` — 52 lines

GlyphSteer facets (`search.py`); skipped without GlyphSteer.

| lines | what it is | what it proves |
|---|---|---|
| 1-9 | imports and the skip | — |
| 10-17 | `_skill` | writes a skill with glyphs |
| 18-30 | `_corpus` | a vocabulary and three graded skills |
| 31-39 | `test_facet_by_glyph_filters_skills` | a facet keeps only the skills with its glyph |
| 40-47 | `test_unfaceted_search_unaffected_and_returns_glyphs` | without a facet every hit returns, with its glyphs |
| 48-52 | `test_works_without_vocab_backward_compatible` | an index without a vocabulary searches the same |

## `tests/test_summaries.py` — 45 lines

Branch summaries (`model.compose_summary`, `materialize`, `search`).

| lines | what it is | what it proves |
|---|---|---|
| 1-8 | docstring and imports | — |
| 9-15 | `_tree` | the fixture |
| 16-25 | `test_compose_summary_packs_coord_and_reachable` | the full summary's coordinate and descendants; the short one's children |
| 26-36 | `test_branch_is_retrievable_by_a_descendant_term` | a descendant's term finds its branch, not the sibling |
| 37-45 | `test_internal_node_description_defaults_to_summary` | a branch with no description gets its summary |
