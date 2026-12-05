# The proofs — what each test proves, and of which file

REFERENCE DETAIL — READ when its topic is the active task; NOT deprecated, NOT skippable

Details `DESIGN.md` §8. Every version in `the-versions.md` names the tests it adds.

## The design of this group

Each test builds what it checks on a real temporary folder (pytest's `tmp_path`), runs the real operation, and reads
what changed on disk — the files written, the findings returned, the text a command printed. One file per behaviour. The suite runs with
`pytest` from the project's folder, with the package installed; `test_detect.py` registers detectors of its own and
removes each after its test. A test never touches a real `~/.claude`.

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

## `tests/test_coords.py` — 67 lines

Coordinates (`model.assign_coords`, `skill_name`, `parse_identity`, `materialize`, `forest.link_tree`).

| lines | what it is | what it proves |
|---|---|---|
| 1-15 | docstring and imports | — |
| 16-22 | `_tree` | the fixture |
| 23-30 | `test_assign_coords_addresses_every_node` | every node's coordinate, and the root's identity `0-root` |
| 31-41 | `test_materialize_with_coords_prefixes_skill_names` | each skill folder and frontmatter `name` carries its coordinate, and the tree passes the gate |
| 42-51 | `test_link_tree_surfaces_coord_named_symlinks` | the surfaced links carry the coordinates |
| 52-59 | `test_coords_off_is_unchanged` | without coordinates, plain names |
| 60-67 | `test_parse_identity_is_the_single_address_parser` | `model.parse_identity` parses valid `<coord>-<name>` identities and rejects malformed ones |

## `tests/test_emit_roundtrip.py` — 82 lines

The lossless round trip (`cohere.emit`, `cohere.unemit`, `cohere.cohere`).

| lines | what it is | what it proves |
|---|---|---|
| 1-13 | docstring and imports | — |
| 14-19 | `_skill` | writes one skill |
| 20-33 | `_snapshot` | every file's bytes, every link's target, every folder |
| 34-82 | `test_emit_then_unemit_is_byte_identical` | a forest with extra files and a symlinked skill is tree-made — extra files carried, the link copied, the root synthesized, the tree coherent, Read breadcrumbs — and undone to a byte-identical snapshot, the link a link again |

## `tests/test_cohere.py` — 266 lines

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
| 188-203 | `test_emit_reads_a_quoted_description_back_and_quotes_it_once` | a forest whose skills carry quoted descriptions is rooted with each read back as its text and quoted once |
| 204-219 | `test_cohere_reports_extra_node_not_in_manifest` | an undeclared node folder on disk is reported as `extra_node` |
| 220-244 | `test_emit_on_uncoordinated_tree_moves_without_strays_and_reverses` | giving an uncoordinated tree its coordinates moves folders in place leaving no strays, and `unemit` restores it |
| 245-266 | `test_emit_and_cohere_on_dotclaude_root_use_skills_dir_not_nested_dotclaude` | rooting a `.claude` folder places the root skill in `.claude/skills/`, never `.claude/.claude/skills/`, and round-trips |

## `tests/test_notifications.py` — 74 lines

The notice (`cohere.write_notifications`, `cohere.watch`).

| lines | what it is | what it proves |
|---|---|---|
| 1-13 | docstring and imports | — |
| 14-21 | `_flat` | writes a flat skills folder |
| 22-32 | `test_nominal_tree_writes_systems_nominal` | a coherent tree's notice says nominal and that SkillTree manages it |
| 33-44 | `test_decohered_tree_writes_error_and_fix_instruction` | a bare forest's notice carries the error and how to fix it, its remedy `skilltree mask <the folder>`, a mask laid where the skills are |
| 45-52 | `test_write_is_idempotent_when_unchanged` | an unchanged verdict does not rewrite the file |
| 53-62 | `test_watch_one_iteration_writes_the_rule` | one bounded tick writes the notice without sleeping |
| 63-74 | `test_custom_remedy_replaces_default_fix_line` | a custom `remedy` replaces the default in-place emit line |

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

## `tests/test_rows.py` — 232 lines

Rows of the plain kind (`rows.fold`, `model.rows_table`, `validate._check_rows`, `forest.project`, `cohere.emit`).

| lines | what it is | what it proves |
|---|---|---|
| 1-19 | docstring and imports | — |
| 20-27 | `_framework` | writes a skill folder a row will point at |
| 28-36 | `_volume_tree` | a root with one node that will hold rows |
| 37-54 | `test_fold_adds_row_and_emits_table` | the row in the manifest and the generated table, the gate passing |
| 55-65 | `test_fold_is_idempotent_one_row_per_framework` | a second `fold` of the same skill folder updates its one row |
| 66-74 | `test_fold_bad_targets_are_reported` | an unknown node and a folder with no skill are refused |
| 75-87 | `test_every_writer_quotes_a_coordinate_description` | after `fold` and `emit`, every coordinate-prefixed description is a quoted scalar that reads back as its text |
| 88-101 | `test_emit_regenerates_table_from_model` | a re-cohere keeps one table, regenerated |
| 102-118 | `test_validate_round_trip_catches_drift` | a vanished target and a stripped table fail the gate |
| 119-127 | `test_validate_warns_on_undeclared_table_row` | a table row the manifest lacks is a warning |
| 128-143 | `test_project_flat_symlinks_rows_and_holder` | a flat projection links every row and the node that holds them, as links to the originals |
| 144-155 | `test_project_flat_relative_links_and_reruns_cleanly` | relative links, and a clean re-run |
| 156-165 | `test_project_flat_self_clobber_guard` | projecting into the node's own folder never links it onto itself |
| 166-188 | `test_relative_fold_survives_relocation` | a tree with relative rows, moved whole, re-coheres, passes and projects |
| 189-197 | `test_project_progressive_matches_link_tree` | the progressive projection and `link_tree` link the same |
| 198-210 | `test_a_manifest_of_the_plain_kind_loads_and_saves_equal` | a manifest holding plain rows alone carries no key a 0.3.0 reader lacks, and loads and saves equal |
| 211-218 | `test_the_rows_module_answers_to_its_earlier_name` | importing the module by the name 0.3.0 gave it returns the rows module |
| 219-232 | `test_fold_writes_the_manifest_only_once_the_nodes_page_is_written` | `fold` onto a node holding a row with no `skill_path` is refused naming that row, and the manifest is byte for byte as it was (1.4.0) |

## `tests/test_forest.py` — 59 lines

Surfacing (`forest.link_tree`, `build_forest`, `list_links`, `unlink`).

| lines | what it is | what it proves |
|---|---|---|
| 1-15 | docstring and imports | — |
| 16-22 | `_tree` | the fixture |
| 23-37 | `test_link_tree_surfaces_root_and_branches` | the root and first-layer branches are linked, the deep leaf not |
| 38-49 | `test_build_forest_makes_one_top_entry_over_many_trees` | one forest root breadcrumbs, by Read, into each tree |
| 50-59 | `test_list_and_unlink` | links listed as resolving, then removed |

## `tests/test_mapper.py` — 60 lines

The map (`mapper.py`).

| lines | what it is | what it proves |
|---|---|---|
| 1-9 | docstring and imports | — |
| 10-14 | `_skill` | writes a skill |
| 15-30 | `test_map_renders_the_three_sections_and_canonical_coords` | the three parts, the coordinates, the identities and the descriptions |
| 31-43 | `test_build_tree_uses_skilltree_coordinate_code` | the map's coordinates come from the model |
| 44-51 | `test_write_map_creates_one_claude_md` | one `CLAUDE.md` written |
| 52-60 | `test_write_map_refuses_loaded_dotclaude_skills_folder` | `write_map` refuses a loaded `.claude/skills` folder |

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

## `tests/test_facet_search.py` — 58 lines

A facet on search (`search.py`), with a tagger written in the test.

| lines | what it is | what it proves |
|---|---|---|
| 1-4 | imports and the skip | — |
| 5-13 | `Grades` | a tagger: a grade becomes the tag `grade_<value>` |
| 14-21 | `_skill` | writes a skill with a `grade` field |
| 22-29 | `_corpus` | three skills, two trusted and one draft |
| 30-37 | `test_a_facet_keeps_only_the_files_with_its_tag` | a facet keeps only the files with its tag, through the tagger or given as the tag itself |
| 38-43 | `test_a_facet_with_no_word_or_with_search_syntax_finds_nothing_and_raises_nothing` | a facet that holds no word, or holds the search engine's own syntax, returns no hit and raises nothing |
| 44-50 | `test_an_unfaceted_search_is_unaffected_and_returns_the_field` | a search with no facet returns everything and each hit's value of the field |
| 51-58 | `test_with_no_tagger_no_field_is_read` | with no tagger no field is read and no facet matches |

## `tests/test_summaries.py` — 45 lines

Branch summaries (`model.compose_summary`, `materialize`, `search`).

| lines | what it is | what it proves |
|---|---|---|
| 1-8 | docstring and imports | — |
| 9-15 | `_tree` | the fixture |
| 16-25 | `test_compose_summary_packs_coord_and_reachable` | the full summary's coordinate and descendants; the short one's children |
| 26-36 | `test_branch_is_retrievable_by_a_descendant_term` | a descendant's term finds its branch, not the sibling |
| 37-45 | `test_internal_node_description_defaults_to_summary` | a branch with no description gets its summary |

## `tests/test_detect.py` — 473 lines

Detectors (`detect.py`, and every path a kind takes: `cohere.discover`, `cohere.emit`, `rows.add_row`, `validate`, `forest.project`).

| lines | what it is | what it proves |
|---|---|---|
| 1-14 | docstring and imports | — |
| 15-34 | `Recipes` | a test kind: a folder holding `recipe.txt` is a recipe, and a row must name who it serves |
| 35-45 | `StrictRecipes` | a second detector of the same kind that adds a requirement and defines nothing |
| 46-53 | `Tools` | a second kind: a folder holding `tool.sh` |
| 54-66 | `plugged` | registers a detector for one test and removes it after |
| 67-73 | `_tree` | a two-node tree |
| 74-80 | `_recipe` | a folder holding a recipe |
| 81-84 | `test_skilltree_ships_only_its_own_detector` | with nothing plugged in, the one detector installed is SkillTree's own, for a Claude Code plugin (1.4.0) |
| 85-108 | `test_a_registered_detector_finds_its_kind_and_its_rows_land_on_the_node` | `discover` finds the kind beside a bare forest and skips a folder that holds none; a tree-making `emit` stores the row relative, writes its table with its columns, passes the gate, and a re-cohere regenerates the table once |
| 109-124 | `_plugged_package` | writes a package on disk whose metadata registers one detector under the entry-point group, as an installed package would |
| 125-136 | `test_a_detector_installed_after_the_first_read_is_found_only_after_refresh` | the entry points are read once and held: a package registering a detector, put on the path after the first `detectors()` call, is not found until `refresh_detectors()`, and then is found with its heading, after SkillTree's own (1.2.0; 1.4.0) |
| 137-162 | `test_the_entry_points_are_read_once_across_many_folders_and_rows_and_again_after_refresh` | a counter on the entry-point read counts one read across a `discover` of twenty folders and a `validate` of eight rows, and a second after `refresh_detectors()` (1.2.0) |
| 163-175 | `test_load_errors_names_the_failures_of_the_held_read` | a plug-in that fails on import is skipped and named by `load_errors()` with its reason, SkillTree's own detector still found, asking again reads nothing new, and `refresh_detectors()` drops the held failures (1.2.0) |
| 176-191 | `test_a_row_added_by_hand_is_checked_by_its_detector` | a row that fails its detector's check fails the gate with the finding's fix and its detector's name; fixed, it passes and a flat projection links it |
| 192-203 | `test_two_detectors_of_one_kind_both_check_each_row` | two detectors of one kind share one table, and each one's check runs on each row |
| 204-216 | `test_two_kinds_on_one_tree_each_see_only_their_own` | two kinds on one folder each get only their own rows |
| 217-232 | `test_a_row_whose_detector_is_gone_is_kept_shown_and_reported_once` | rows whose detector is not installed survive a re-cohere, keep their table, pass the gate and are reported once |
| 233-256 | `test_a_kind_keeps_one_table_and_its_columns_when_its_detector_arrives` | a row added with no detector stands under `Rows: <kind>`; once the detector is installed and the row is added again the node holds one table, under the detector's heading, with the earlier column kept after the detector's; a second table written by hand under the old heading is an error of the gate, and the next write of the node removes it |
| 257-272 | `test_the_package_names_nothing_built_on_it` | no line of the package's source holds a name of a thing built on it, the one alias line excepted |
| 273-287 | `test_a_plain_row_must_name_a_file_and_a_detectors_row_may_name_a_folder` | a row of a detector's kind may point at a folder and passes the gate; a plain row whose path is a folder is an error of the gate |
| 288-296 | `Escaping` | a test detector that names its row with a path out of any folder |
| 297-325 | `test_a_row_name_that_is_not_one_folder_name_is_refused_everywhere` | a row named with a path is not taken by `discover` and is listed with its detector, is refused by `add_row`, is an error of the gate when a manifest holds it, and is never linked by a flat projection, which links nothing outside its target |
| 326-334 | `Cookbook` | a second test detector of the kind `recipe`, with a heading and a column of its own, finding what the first does not |
| 335-354 | `test_a_kind_takes_its_heading_from_its_defining_detector_on_every_path` | with two detectors of one kind, the kind's heading on a node is the defining detector's after `discover` and still after `add_row`, with no former heading recorded, and the tree passes its gate |
| 355-373 | `RelativePathCheckingDetector` | a test detector whose `check` resolves relative `skill_path` directly against the directory handed to it |
| 374-385 | `test_detector_check_receives_holder_skill_dir_for_relative_paths` | `validate` hands a detector's `check` the node's skill folder so relative row paths resolve directly |
| 386-421 | `test_discover_asks_detectors_about_folders_carrying_dotclaude_skills` | `discover` asks detectors about empty `.claude/skills` scaffolds, standalone trees with `skilltree.json`, and uncoordinated detected folders while preserving tree children |
| 422-432 | `test_refresh_detectors_drops_the_row_names_it_refused` | a row name refused for not being one path segment is named by `load_errors()` until `refresh_detectors()`, and not after it (1.4.0) |
| 433-454 | `test_every_folder_is_handed_to_a_detector_absolute_so_a_row_naming_it_resolves` | a detector that hands back exactly the folder it is given, run on a tree named by a path relative to the shell's folder: `discover` gives its row that folder absolute, and the tree `emit` writes validates — `cohere._attach_rows`'s absolute folder, which closes the fault for every detector (1.4.0) |
| 455-473 | `test_a_detectors_cell_that_is_not_text_is_written_as_text` | a detector that hands back numbers for a row's `what_for` and a column has them written in the table as text, `emit` succeeding — `model.rows_table`, which closes the fault for every detector (the second review of pull request 2986) |

## `tests/test_cli.py` — 278 lines

The command line (`cli.py`) and stylesheet hygiene (`site/style.css`).

| lines | what it is | what it proves |
|---|---|---|
| 1-10 | docstring and imports | — |
| 11-18 | `_flat` | writes a flat skills folder |
| 19-55 | `test_cli_first_use_lifecycle_and_relink` | `cohere`, `emit --root-forest`, `tree`, `discover`, `validate`, `search --scope`, `relink` and `unemit` through click's runner |
| 56-67 | `test_cli_tree_shows_each_node_kind_as_the_manifest_records_it` | `tree` on the README's Python tree prints its `sc` root and `cor` branches, each node's kind as the manifest records it, while a folder with no manifest prints the kinds `discover` reads |
| 68-99 | `test_cli_build_validate_fold_detectors_and_project` | `build`, `fold`, `detectors` (naming SkillTree's own detector), `project` (`progressive` and `flat`) and `validate` failure exit code |
| 100-128 | `test_cli_notify_watch_remedy_and_map_refusal` | `notify --remedy`, `watch --once --remedy`, `map` stdout, `map --write` refusal on `.claude/skills` and success on plain folders |
| 129-135 | `test_cli_demo_runs_and_catches_corruption` | `demo` runs end to end and catches the corrupted breadcrumb |
| 136-147 | `test_site_stylesheet_has_no_unused_or_missing_page_classes` | `site/style.css` drops unused rules and defines `.checklist` and `.cta-band` |
| 148-160 | `test_cli_a_manifest_with_no_skilltree_key_is_refused_in_a_line_by_tree_cohere_and_validate` | a `skilltree.json` that is JSON but holds no `skilltree` key is refused by `tree`, `cohere` and `validate`, each exiting 1 with a line naming the file and no traceback (1.2.0) |
| 161-171 | `test_cli_emit_root_forest_on_one_skill_names_no_synthesized_root` | `emit --root-forest` on a folder of one skill roots it at that skill and names no synthesized root, while a folder of two says it made one (1.2.0) |
| 172-186 | `test_cli_a_manifest_not_json_or_not_a_tree_is_refused_in_a_line_by_tree_cohere_and_validate` | a `skilltree.json` that is not JSON, one whose `skilltree` value is not a mapping, and one with a node that is not a mapping, each refused by `tree`, `cohere` and `validate` in a line naming the file, exit 1, no traceback (1.4.0) |
| 187-201 | `test_cli_emit_refuses_a_row_with_no_skill_path_naming_it_and_its_node` | a manifest row of an older shape, with no `skill_path`, makes `emit` exit 1 naming the row and its node, no traceback, the manifest byte for byte as it was (1.4.0) |
| 202-226 | `test_cli_build_and_export_refuse_a_row_with_no_skill_path_in_a_line_removing_nothing` | `build` of a manifest holding such a row over a tree already built exits 1 in one line naming the manifest and the row, no traceback, the tree there left whole; `export` of a mask holding one exits 1 naming it (1.4.0) |
| 227-233 | `test_cli_detectors_says_when_none_is_installed` | with no detector registered — a source checkout not installed — `skilltree detectors` says so and how to install it, exit 0 (the second review of pull request 2986) |
| 234-255 | `test_cli_a_path_that_is_not_text_is_refused_in_a_line_by_load_and_validate` | a manifest whose node's `skill_src` is a number is refused by `tree` in a line naming the file; a row whose `skill_path` is nulled after its table is written makes `validate` exit 1 naming the row, no traceback (the second review of pull request 2986) |
| 256-278 | `test_cli_a_row_name_that_is_not_text_is_written_as_text_and_refused_by_validate` | a folded row whose name is then a number, and then absent: `emit` writes the table and `build` exits 1, neither with a traceback, and `validate` refuses the row in a line, a row's name being one path segment (the fifth review of pull request 2986) |

## `tests/test_versions.py` — 204 lines

Versioned skills (0.7.0): `cohere.place`, versions in `discover`, `cohere` and `emit`, the journal stack in `unemit`,
the model's version names, the manifest's `versions`, `validate`'s version warnings, `search`'s newest-by-default, and
the `place` and `search --all-versions` commands. Every test here fails on 0.6.0, which has no `place` and no version
names to import.

| lines | what it is | what it proves |
|---|---|---|
| 1-14 | docstring and imports | — |
| 15-22 | `_skill` | writes a skill folder with a `SKILL.md` and any extra files |
| 23-31 | `_tree` | the fixture: a coordinated tree, a root with `debug` (from a source skill) and `explain` |
| 32-44 | `_snapshot` | every path under a folder with its bytes, its link target or `dir`, to compare two states byte for byte |
| 45-50 | `test_identity_reads_back_with_its_version` | `parse_version` and `logical_name` read `<coord>-<name>-v<N>` back |
| 51-75 | `test_a_skill_placed_twice_has_two_versions_and_the_breadcrumb_leads_to_the_second` | the earlier skill kept as version 1 and the placed one written as version 2, each with its name and `version:`, the extra files carried, the parent's breadcrumb to version 2 only, the manifest's `versions` and `newest`, `cohere` coherent, the gate clean, the source left in place |
| 76-85 | `test_a_third_placement_is_version_three` | a third placement is version 3, and the tree stays coherent |
| 86-96 | `test_search_answers_the_newest_by_default_and_every_version_when_asked` | `search_tree` answers version 2 only, and both with `newest_only=False` |
| 97-102 | `test_newest_only_leaves_unversioned_skills_of_one_name_apart` | two unversioned skills of one name in different folders are both answered by the default search |
| 103-112 | `test_unemit_undoes_the_placement_byte_for_byte` | `unemit` returns the tree to its state before the placement, byte for byte |
| 113-124 | `test_a_new_name_becomes_a_new_child_and_unemit_removes_it` | a new name becomes the next child at its coordinate, coherent, and `unemit` removes it exactly |
| 125-136 | `test_each_unemit_undoes_one_step_and_the_one_before_stays_undoable` | two placements undone one at a time, each `unemit` returning the state before its step |
| 137-147 | `test_cohere_reports_a_breadcrumb_to_an_older_version` | a breadcrumb edited back to version 1 is a `stale_version` finding, and `emit` repairs it |
| 148-156 | `test_discover_reads_the_versions_of_one_skill_as_one_node` | `discover` reads the versions as one node with both numbers, and no version is a stray |
| 157-173 | `test_emit_gives_every_version_its_coordinate` | rooting a forest that holds two versions of one skill moves both into its node under their coordinated identities, coherent, and `unemit` restores the forest byte for byte |
| 174-183 | `test_validate_warns_when_a_recorded_version_is_gone` | an older version deleted by hand is a warning, never an error |
| 184-191 | `test_the_manifest_keeps_its_versions_across_a_load_and_save` | a manifest's `versions` survive a save and a load unchanged |
| 192-204 | `test_the_command_line_places_and_searches_every_version` | `place` through click's runner, `search` answering the newest and `--all-versions` every version, and `place` into a node that does not exist exiting 1 |

## `tests/test_adapters.py` — 134 lines

The adapters (0.8.0): `adapters/__init__.py`, `adapters/codex.py`, `adapters/gemini.py` and the `adapt` command. Each
agent's reader is recorded as code: Codex loads each skill folder one level under `.agents/skills` in the folder it
starts in, Gemini every `SKILL.md` under `.agents/skills` at any depth. Every test here fails on 0.7.0, which has no
`skilltree.adapters` to import.

| lines | what it is | what it proves |
|---|---|---|
| 1-17 | docstring and imports | — |
| 18-26 | `codex_reads` | the recorded Codex reader: the skills one level under a start folder's `.agents/skills` |
| 27-32 | `gemini_reads` | the recorded Gemini reader: every `SKILL.md` under a folder's `.agents/skills`, however deep |
| 33-43 | `_tree` | the fixture: a coordinated tree, a root with `debug` (two leaves) and `explain` |
| 44-47 | `ROOT_LAYER` and `DEBUG_LAYER` | the identities each layer holds: the node's own, each child's, and the node's positional map |
| 48-66 | `test_codex_reads_exactly_the_root_layer_and_descends_by_restarting_at_the_child` | Codex started at the root reads exactly the root's layer with its index summaries, each descend line naming `skilltree adapt codex` and a restart and no Read-tool line; descending writes the child's layer into the child's folder, and a leaf carries no descend block |
| 67-82 | `test_gemini_holds_one_layer_at_a_time_in_one_folder` | Gemini's folder holds the root's layer and nothing below it, each descend line naming `skilltree adapt gemini` and a reload; descending replaces it with the child's layer, the root's skills gone |
| 83-94 | `test_an_adapter_removes_only_what_it_wrote` | a skill of the folder's own survives every layer change, and the marker names what was written |
| 95-105 | `test_the_tree_itself_is_never_changed_by_an_adapter` | every file of the tree outside the `.agents` folders is byte for byte the same after the Gemini and Codex adapters wrote layers from it, and the tree is still coherent and valid with Codex's layer in a node's folder |
| 106-121 | `test_an_unknown_node_or_agent_is_refused` | a node the tree lacks and an agent with no adapter each raise, naming what is missing |
| 122-134 | `test_the_command_line_adapts_and_descends` | `adapt codex` and `adapt gemini --node` through click's runner write the layers the readers then load, and `adapt gemini` with no target exits 1 |


## `tests/test_position.py` — 326 lines

The positional map and the ledger of placements (1.0.0): `position.py`, the maps in `cohere.emit`, `cohere.place` and
`cohere.relink`, the marker in `discover` and `search`, `forest.py`'s ledger with `cohere`'s placement findings and
`emit`'s repair, `materialize` keeping the ledger, and the `position` and `unproject` commands. Every test here fails on
0.8.0, which has no `skilltree.position` to import; the nine after the line that names the review fail on the first
build of 1.0.0 as well, each on the defect its name states.

| lines | what it is | what it proves |
|---|---|---|
| 1-19 | docstring and imports | — |
| 20-35 | `_tree` | the fixture: a coordinated tree of three branches, two with leaves, materialized then emitted so every node has its map |
| 36-41 | `_map` | a node's map text, found by its folder path and identity |
| 42-68 | `test_an_agent_moved_through_the_tree_is_shown_the_branches_above_and_around_it_at_each_step` | at the root, a branch and a leaf, each map shows the top-level branches, the path down with the agent's place marked, the siblings at every level of the path and what lies below; every path a leaf's map names resolves from the leaf's own folder |
| 69-78 | `test_the_maps_are_never_taken_for_nodes` | one map per node, each with its marker; `cohere` and `validate` clean, `discover` finding the seven nodes only, and `search` answering no map |
| 79-96 | `test_the_position_hook_rewrites_and_hands_over_the_map_of_the_node_just_read` | a Read of a node's `SKILL.md` rewrites its stale map and returns it as PostToolUse added context; a Bash call, a Read of the manifest, a Read of a map and a malformed event each write nothing and return 0 |
| 97-116 | `test_a_layer_above_adds_its_own_section_and_skilltree_names_none` | no section appears with none installed; a registered section's heading and body appear in the map, and one that raises is left out |
| 117-129 | `test_placing_a_skill_redraws_every_map_and_unemit_undoes_it` | a skill placed at the root appears in a leaf's map, and `unemit` returns that map byte for byte |
| 130-146 | `test_a_placement_removed_by_hand_is_reported_and_restored` | a progressive projection is recorded in the ledger; a link removed by hand is `cohere`'s `missing_placement`, `emit` restores it and `cohere` is clean again; `unproject` removes the links and the ledger |
| 147-166 | `test_the_command_line_shows_writes_and_hooks` | `position --node` prints the map, `--all` writes every map, `--hook` through click's runner answers a Read event, a missing root and an unknown node exit 1, and `unproject` retires a place |
| 167-174 | the review's line and `_readdress` | a new branch put first in the manifest, so every other branch's coordinate moves |
| 175-178 | `_maps` | every map folder under a tree |
| 179-197 | `test_a_map_whose_node_moved_or_left_is_reported_and_removed` | after every coordinate moves and `emit` runs, the tree has exactly one map per node, each naming its own address, the old ones gone; a map copied in by hand is `cohere`'s only finding, `stale_map`, and `emit` removes it |
| 198-210 | `test_a_projection_follows_the_tree_when_its_coordinates_move` | after the coordinates move, `cohere` reports the placement; `emit` makes the place hold exactly what the tree projects now, no link dangling, and `cohere` is clean |
| 211-230 | `test_a_projected_tree_keeps_its_installed_form_and_its_maps_resolve` | a projected tree keeps absolute breadcrumbs through `emit` whether or not a link was missing; the hook, read through a link, names the node's real folder and every path it gives is absolute and resolves |
| 231-247 | `test_the_hook_shows_the_map_in_a_tree_it_cannot_write` | with the map's folder and files read-only, the hook still hands back the node's map |
| 248-262 | `test_two_trees_in_one_place_never_overwrite_each_other` | two trees projected into one place: the first reports `placement_conflict` and the second is clean; `emit` on the first leaves the second's links as they are; `unproject` of the first removes only its own links |
| 263-270 | `test_a_rebuilt_tree_keeps_its_ledger` | `materialize` over a projected tree keeps its ledger |
| 271-280 | `test_a_map_name_never_passes_the_platform_limit` | a node whose map identity would pass 64 characters gets `<coord>-where-you-are`, and the tree stays coherent |
| 281-302 | `test_no_reader_takes_a_map_and_a_map_left_in_a_flat_folder_goes` | folder search answers no map; a map left in a flat folder is `stale_map`, `emit --root-forest` removes it, and `unemit` returns the folder byte for byte |
| 303-311 | `test_a_wide_tree_names_its_far_branches_briefly` | past thirty top-level branches, a map keeps its own branch's description and names the others briefly |
| 312-326 | `test_the_map_sections_are_read_once_across_every_map_and_again_after_refresh` | a counter on the entry-point read counts one read across `write_maps` of a seven-node tree and a second after `refresh_sections()` (1.4.0) |

## `tests/test_skill.py` — 217 lines

The skill as a type (1.1.0): `skill.py`, its export from `__init__.py`, and the writers and the gate that moved onto
it. Every test here fails on 1.0.0, which has no `skilltree.skill` to import; with the type alone added to 1.0.0, the
three on the writers and the gate still fail, each on what its name states.

| lines | what it is | what it proves |
|---|---|---|
| 1-7 | docstring and imports | — |
| 8-29 | `AUTHORED` | the fixture: an authored skill with a block-scalar description, a field SkillTree does not interpret, a nested mapping with a list, a comment, a boolean field and a body with trailing spaces |
| 30-34 | `test_exported_by_the_library` | `skilltree.Skill` is the type and `Skill` is in `__all__` |
| 35-45 | `test_read_then_written_is_byte_for_byte` | the fixture read from a folder and written to another is byte for byte what it was |
| 46-50 | `test_crlf_and_no_trailing_newline_are_kept` | Windows line endings and a missing final newline survive a parse and a write |
| 51-59 | `test_every_field_kept_in_order` | every key in its order; a field's value read, a mapping carried and not read, its lines kept |
| 60-67 | `test_block_and_folded_scalars_read_as_yaml_reads_them` | `|` keeps its lines, `>-` folds them with a blank line a break, a plain scalar over two lines folds with a space |
| 68-76 | `test_quoted_scalars_read_back_as_their_text` | a double-quoted, a single-quoted with a doubled quote, and a path whose escape only YAML reads each come back as their text |
| 77-82 | `test_a_double_quoted_scalar_over_lines_reads_as_yaml_reads_it` | a double-quoted description over three lines — an escaped line break, an escaped space, a `\n` and a plain fold — reads as YAML reads it; a surrogate pair, a `\x` and a `\e` escape decode |
| 83-91 | `test_new_writes_what_the_frontmatter_writer_wrote` | `Skill.new` writes the frontmatter 1.0.0's writer wrote, its quoting included, and reads back to the same values |
| 92-98 | `test_setting_an_unchanged_value_changes_nothing` | setting the name and the block description they already hold leaves every byte |
| 99-107 | `test_setting_another_value_rewrites_only_that_field` | a new description rewrites that field alone, every other field and the body kept |
| 108-113 | `test_a_new_field_lands_after_its_neighbours` | a version added lands after `name` and `description`, before an author's field |
| 114-124 | `test_version_is_skilltrees_integer_only` | an author's `2.0.0` is no SkillTree version and is never taken away; SkillTree's integer version is read and removed |
| 125-132 | `test_a_file_without_frontmatter_is_all_body` | a page with no frontmatter is all body, and setting a name and description gives it one |
| 133-150 | `test_emit_keeps_every_field_an_authored_skill_carries` | `emit --root-forest` over authored skills keeps each skill's `allowed-tools` and its mapping |
| 151-159 | `test_materialize_keeps_the_sources_fields` | a node written from a source skill keeps the source's `model` field |
| 160-168 | `_crlf_forest` | the fixture: a flat folder of two skills written with Windows line endings |
| 169-177 | `test_emit_then_unemit_returns_a_crlf_skill_byte_for_byte` | `emit --root-forest` then `unemit` gives back every CRLF `SKILL.md` byte for byte — the journal keeps each file's exact text (`cohere._file_text`, `_put_file_text`) |
| 178-189 | `test_relink_keeps_a_crlf_skills_line_endings` | `relink` to the localized form rewrites a CRLF branch's breadcrumb and keeps every line ending CRLF — the skill read and written through the type |
| 190-202 | `test_emit_keeps_an_authors_version_on_a_node_it_never_versioned` | `emit --root-forest` keeps an author's integer `version: 3` and release number `version: 2.0.0` on nodes SkillTree never versioned (`materialize._write_node`, `cohere._rewrite_node_md`) |
| 203-210 | `test_the_gate_reads_only_the_frontmatter` | a body line that looks like a field makes no skill load |
| 211-217 | `test_problems_name_what_keeps_a_skill_from_loading` | no name, no description, or neither, each named |

## `tests/test_readers_pinned.py` — 160 lines

Every reader and writer of a `SKILL.md` that moved onto the skill type in 1.1.0, its behaviour pinned: every test here
passes on 1.0.0's code and on 1.1.0's, so the move changed nothing these tests hold — the frontmatter written, the
body kept, an emitted tree left byte for byte, the names and descriptions read back.

| lines | what it is | what it proves |
|---|---|---|
| 1-16 | docstring and imports | — |
| 17-19 | `SOURCE` | the fixture source skill: a single-quoted description holding `: ` and a body |
| 20-25 | `_src` | writes a skill folder |
| 26-34 | `_tree` | the fixture: a coordinated tree of a root and two leaves, one carrying the source skill, materialized |
| 35-39 | `_leaf_md` | the leaf's `SKILL.md` |
| 40-47 | `_snapshot` | every file, link and folder under a tree, by its bytes |
| 48-55 | `test_materialize_strips_the_source_frontmatter_and_writes_its_own` | the leaf's `SKILL.md` is exactly the node's frontmatter, the source's body and the leaf's line (`materialize._write_node`) |
| 56-63 | `test_emit_on_an_emitted_tree_changes_no_byte` | an emitted tree emitted again is byte for byte the same (`cohere._rewrite_node_md`) |
| 64-78 | `test_place_twice_then_emit_changes_no_byte_and_validates` | a skill placed twice is versioned, its description the newest's; `emit` then changes no byte and the gate finds no error and no version warning (`place`, `_rewrite_version_md`, `validate`) |
| 79-85 | `test_discover_reads_each_description_without_its_coordinate` | `discover` reads each leaf's description, its coordinate left out |
| 86-94 | `test_validate_refuses_a_skill_with_no_description` | a node's skill with no description is an error (`validate._has_frontmatter`) |
| 95-102 | `test_add_row_takes_its_name_and_what_for_from_the_target` | a row is named and described from its target's frontmatter, a quoted description read as its text (`rows.add_row`) |
| 103-110 | `test_place_takes_the_name_and_description_from_the_source` | `place` names and describes a new child from its source's frontmatter |
| 111-120 | `test_search_reads_a_skill_and_a_page` | `_read_skill` gives a skill's coordinate, name, description, body, facet value and version, and a page's first line as its name |
| 121-126 | `test_search_over_a_tree_finds_the_leaf` | `search_tree` over the fixture finds the leaf first |
| 127-133 | `test_the_map_reads_a_skills_description` | `read_description` reads a quoted description, and with none falls to the first line |
| 134-144 | `test_an_adapter_layer_carries_the_leaf_as_written` | a layer's leaf is the leaf's `SKILL.md` as written, and the root's frontmatter and descend lines are the adapter's (`adapters.layer`) |
| 145-160 | `test_a_map_and_a_forest_root_are_written_with_their_frontmatter` | a positional map's frontmatter, the `position` command printing its body, and a forest root's frontmatter and breadcrumbs (`position.map_text`, `cli position_cmd`, `forest.build_forest`) |

## `tests/test_mask.py` — 655 lines

The mask (`mask.py`, and every module that reads one: `cohere.py`, `validate.py`, `search.py`, `position.py`, `rows.py`,
the adapters and the command line), each test on a real folder whose snapshot of every file and link, taken before and
after, is the oracle: nothing but the one file `mask` adds is ever written into a masked folder, and no command on a
mask writes a `skilltree.json`. The user's own folder is pointed into the test's, so its `~/.claude` is never read.

| lines | what it is | what it proves |
|---|---|---|
| 1-29 | docstring and imports | — |
| 30-73 | `home`, `_skill`, `_flat`, `_snapshot`, `_tree_files` | the user's folder inside the test's; one skill written; a flat folder of skills, one with an extra file; every file, folder and link with its digest or target; every `skilltree.json` under a folder |
| 74-90 | `test_mask_writes_one_file_and_leaves_every_skill_where_it_is` | `mask` adds `skilltree-mask.json` and nothing else, every path in it relative to it, the form `mask` beside its `skilltree` key |
| 91-100 | `test_a_mask_reads_back_absolute_with_its_coordinates` | a grouping root with no pointer and no description; every child coordinated and pointing at its skill, absolute |
| 101-113 | `test_a_mask_keeps_the_folders_nesting_and_points_at_every_skill` | the folder's own skills beside a folder of skills below it: one root made over all of them, a skill chain named by the folder, every branch in name order, the mask coherent and valid |
| 114-123 | `test_name_names_the_root_made_over_own_skills_beside_folders_of_skills` | in that case `--name` names the root, and the root is a skill chain |
| 124-138 | `test_a_folder_named_from_the_working_folder_is_masked_relative_to_the_mask` | a mask made, read, arranged and saved by paths from the working folder keeps every pointer relative to the mask, coherent and valid |
| 139-146 | `test_a_folder_of_one_skill_is_a_mask_of_one_node` | a lone skill is the mask's root |
| 147-156 | `test_mask_refuses_a_masked_folder_and_a_folder_of_no_skill` | both refused, the first naming `skilltree view` |
| 157-167 | `test_mask_refuses_a_folder_a_tree_in_folders_covers` | a folder holding a `skilltree.json`, and a folder below it, are refused naming the file and `skilltree tree`, and nothing is written anywhere |
| 168-176 | `test_unmask_leaves_the_folder_as_it_was_before_the_mask` | the snapshot after `unmask` equals the one before `mask` |
| 177-185 | `test_a_file_that_is_no_mask_is_refused_in_words` | a manifest without the mask form is refused by `load_mask` and is `not_a_mask` in `cohere` |
| 186-199 | `test_view_shows_the_top_layer_and_names_every_covered_skill` | `view`'s lines are the root and its children; the names covered and the mask found |
| 200-208 | `test_view_names_a_skill_of_a_folder_below_the_session_with_its_folder_prefix` | a skill of a folder below the session is covered under its name and its folder's prefix |
| 209-223 | `test_view_announces_a_folder_no_tree_covers_with_the_remedy_line` | an unmasked folder's line names the folder and `skilltree mask <folder>`, or the installation's line; the user's own skills are announced as its `.claude`, never its home |
| 224-232 | `test_a_folder_the_masks_cover_is_not_announced` | neither a masked folder nor a tree in folders is announced |
| 233-244 | `test_masks_over_finds_a_mask_above_the_session_and_one_the_settings_name` | a mask above the session is found, and one the settings name by its folder or its file, each once |
| 245-262 | `test_a_mask_inside_a_projects_claude_is_found_with_no_setting_naming_it` | a mask made over a project's `.claude` is found from the project and below it, shown and entered with no setting; a project and its `.claude` are masked once between them, either way round |
| 263-279 | `test_enter_answers_a_node_with_its_skill_its_children_and_its_map` | the root's page lists its children; a node's page carries its body and its skill's absolute path and its map; a node no mask holds answers None; a folder below the mask finds it |
| 280-289 | `test_entering_and_viewing_write_nothing` | the snapshot is unchanged after `view` and every `enter` |
| 290-302 | `test_the_position_hook_shows_a_masked_skills_map_and_writes_nothing` | a Read of a masked skill hands back its node's map from the mask, and nothing is written |
| 303-344 | `Recipes`, `recipes`, `_kitchen` | a detector that records what its check is handed and resolves a row's path against the folder it is handed; a project with a skill of its own, a folder below it holding a skill and a recipe beside its `.claude` |
| 345-368 | `test_a_detectors_check_gets_the_rows_absolute_path_and_the_folder_its_node_stands_for` | the row is stored relative to the mask; `validate` hands the check the row's absolute path and the folder holding the node's `.claude`; the row is shown when entered and never written; a row whose file is gone is refused |
| 369-385 | `test_a_map_section_gets_the_masks_folder_as_the_trees_root` | a section plugged in is handed the mask's folder and shows in the entered page |
| 386-398 | `test_a_skill_renamed_by_hand_is_reported_by_cohere_and_refused_by_validate` | a renamed skill is `missing_node` and its new name `unmasked_skill`; `validate` refuses the node |
| 399-407 | `test_a_skill_added_beside_the_masked_ones_is_an_unmasked_skill` | the one finding, naming the `place` command |
| 408-428 | `test_notify_every_names_each_folder_no_tree_covers` | over three projects, one masked, the notice names the other two with the remedy, or the installation's line, and is nominal once all three are masked |
| 429-450 | `_run` and `test_the_command_line_masks_views_enters_and_unmasks` | `mask`, `view` (and `--json`), `enter`, `tree`, `cohere`, `validate` and `unmask` on the command line, the folder as it was at the end |
| 451-467 | `test_the_commands_that_write_folders_refuse_a_mask_in_one_line` | `emit`, `unemit`, `relink`, `project`, `unproject` and `build` each exit 1 in one line naming the mask and `export`, writing nothing |
| 468-493 | `test_place_records_a_pointer_and_its_next_version_and_copies_nothing` | `place` records a new child pointer, then a second skill of the same name as version 2, each version entered by its identity; nothing copied |
| 494-508 | `test_fold_keeps_the_row_in_the_mask_and_writes_no_skill` | the row is kept in the mask, absolute when read, shown when entered, and no skill written |
| 509-518 | `test_search_ranks_the_skills_a_mask_points_at_by_their_coordinates` | hits carry the node's identity; `--scope` keeps one branch |
| 519-532 | `test_adapt_writes_a_masked_nodes_layer_read_where_each_skill_lives` | the Codex layer of a mask's root carries each skill's body, and nothing is written into the masked folder |
| 533-548 | `test_export_writes_the_folder_form_and_it_passes_validate` | the export holds a `skilltree.json` and no mask, is valid and coherent, leaves the mask untouched, refuses a target that holds anything |
| 549-571 | `test_a_rows_target_travels_with_the_export_and_the_tree_works_moved_away` | a row's target is copied where its node stood, beside the node's `.claude`, and the row points at the copy by a relative path; the export moved away and the masked folder removed, it is still valid and coherent and every row's file is found |
| 572-584 | `test_a_tree_of_1_2_0_is_read_emitted_and_unchanged` | a tree in folders is read with no form, emitted byte for byte unchanged, gains no mask and no `form`, and is no mask to `view` or `enter` |
| 585-600 | `test_enter_on_a_version_names_that_version_as_where_you_are` | `enter` on `0.1.1-deploy-v1` maps the agent as at version 1 — the header, the line marked where it is (its identity, version 1's own description, its Skill call and the Read of version 1's own skill) and its level's line — and on `-v2` at version 2, neither map naming the other version (1.4.0) |
| 601-612 | `test_fold_on_a_mask_selects_its_node_by_identity_as_place_does` | `fold` into `0.1-alpha`, a mask node's identity, puts the row on that node (1.4.0) |
| 613-617 | `test_masks_own_words_say_each_skill_below_is_a_branch_of_the_root` | `mask`'s docstring says each skill of a folder below is a branch of the root, never that nesting is kept (1.4.0) |
| 618-625 | `test_mask_under_a_tree_in_folders_names_that_tree_and_the_command_that_shows_it` | `mask` on a folder inside a tree in folders is refused naming that tree's `skilltree.json` and `skilltree tree` on its folder (1.4.0) |
| 626-638 | `test_a_folder_whose_own_skills_are_links_is_rooted_over_all_its_skills` | a folder whose own skills are links to skills kept elsewhere, beside a folder of skills, is masked under one root named by the folder, every skill a branch (1.4.0) |
| 639-655 | `test_a_mask_holding_a_row_path_that_is_not_text_is_written_without_a_traceback` | `place` on a mask whose row's path is a number writes the mask with no traceback, and `validate` then names the row (the third review of pull request 2986) |

## `tests/test_claude_plugin.py` — 240 lines

The Claude Code plugin detector SkillTree ships (`claude_plugin.py`, `cli.py`'s `plugin` and `detectors`). A stand-in
`claude` on the PATH replays the two reports `fixtures/claude-plugin-validate/` holds, recorded from Claude Code's own
`claude plugin validate --json` (`workspace/proofs/1.4.0/01-base-primitive/`), so the suite reads the report's real shape
with no Claude Code installed.

| lines | what it is | what it proves |
|---|---|---|
| 1-23 | docstring, imports and the recorded reports | — |
| 24-33 | `_plugin` | a plugin folder: its manifest and one skill |
| 34-52 | `claude` | the stand-in `claude`, first on the PATH: the refused report, exit 1, for a folder named `broken…` or holding `BROKEN`; else the accepted one |
| 53-60 | `no_claude` | a PATH with no `claude` on it |
| 61-66 | `test_skilltree_ships_one_detector_the_claude_code_plugin` | the one detector installed is `PluginDetector`, its heading and its columns `version` and `holds` |
| 67-78 | `test_a_plugin_is_read_through_the_validator_its_name_and_version_from_its_manifest` | the row's name, version and purpose from `plugin.json`, its parts the report's `provides` whole, its `holds` line, its folder; the report's one warning a finding, the directory's findings left out |
| 79-89 | `test_a_manifest_the_validator_refuses_gives_no_parts_and_its_errors` | a refused manifest gives a row with no `parts` or `holds`, three errors of kind `plugin-manifest` with their field, message and file, and no directory finding |
| 90-97 | `test_with_no_claude_the_plugin_is_unread_never_a_plugin_with_no_parts` | with no `claude`, the row still holds the name and version and no parts, and one warning names Claude Code as what to install |
| 98-103 | `test_a_folder_with_no_manifest_is_no_plugin` | a folder holding no `plugin.json` gives no row and a `not-a-plugin` error |
| 104-125 | `test_discover_gives_each_plugin_beside_a_node_its_row_and_validate_runs_the_validators_check` | `discover` puts one row on the node for the plugin beside it, `emit` draws the `Claude Code plugins` table, `validate` passes; the validator refusing the plugin makes `validate` give its three errors, each naming the detector |
| 126-139 | `test_the_command_line_reads_a_plugin_and_lists_the_detector` | `skilltree plugin` prints the name, version, parts and finding, exit 0; `--json` on a refused plugin, exit 1; a folder with no plugin, exit 1; `detectors` lists the kind |
| 140-152 | `test_a_plugin_found_from_a_relative_folder_is_rowed_absolute_and_its_tree_validates` | `read_plugin` on a plugin named by a relative path gives its folder absolute, and a tree named by a relative path, a plugin beside it, `emit`s and validates — `claude_plugin.row_for`'s absolute folder |
| 153-168 | `test_a_description_that_is_not_text_gives_no_what_for_and_no_traceback` | a `plugin.json` whose `description` is a number, a list or a mapping gives a row with no `what_for`, and the tree beside the plugin is written with its table, no `TypeError` (the second review of pull request 2986) |
| 169-175 | `test_holds_counts_each_kind_in_its_own_plural` | `holds` writes each kind in its own plural (`2 bin entries`, `2 MCP servers`) and a kind it does not name by the report's own key (the second review of pull request 2986) |
| 176-193 | `test_a_plugin_folder_keeping_skills_of_its_own_stays_a_branch_and_loses_none` | a plugin folder that keeps a skill of its own in `.claude/skills` is read by `read_plugin` as a plugin, but in a tree it is a branch with that skill a node, never a row that drops it: `discover`, `tree`, `emit` (two nodes), `cohere` and `validate` (the third review of pull request 2986) |
| 194-203 | `_claude_replaying` | a stand-in `claude`, first on the PATH, that answers every call with a report the test gives |
| 204-210 | `test_the_command_line_names_a_kind_the_validator_gives_as_a_mapping` | a kind the validator gives as a mapping is counted and listed by its keys (`mcpServers: db, web`) (the third review of pull request 2986) |
| 211-230 | `test_a_report_holding_values_of_any_type_is_read_whole_and_never_a_traceback` | a report whose parts are a number, `null`, a list, a true or false value and mappings with and without a `name`, whose kind is no list, whose errors are no list and whose `contents` is text, a mapping, a number or a list of no mappings: the row counts the parts, the one well-shaped warning is read with every field as text, `skilltree plugin` names each part by its text or JSON and exits 0, and nothing raises (the fourth review of pull request 2986) |
| 231-240 | `test_a_report_naming_no_parts_and_no_error_says_the_parts_were_not_read` | a report with no `provides` and no error gives a row with no parts and one `plugin-not-read` warning naming `claude update`, which `skilltree plugin` prints under `its parts unread` (the README's tenth reading) |

## `tests/mod/register.test.mjs` — 186 lines

The plugin's mod (`hooks/register.ts`), driven by a stand-in engine under `node --test`: the hooks it registers, and a `$`
that answers the session's folder, the process call and a folder's existence, recording each command. The view and the
page are the real command's output over a scratch folder, recorded.

| lines | what it is | what it proves |
|---|---|---|
| 1-63 | docstring, imports and the recorded data | — |
| 64-90 | `engine`, `asMade`, `reachedClaudeCode` | the stand-in engine; an attachment and a Skill call as Claude Code would answer them |
| 91-99 | the list is rewritten | every covered line out, the top layer in their place, the unmasked line under its folder's skill, every other line as it was; one `skilltree view … --json` run |
| 100-106 | an attachment that is not the list | left as it is, and no command runs |
| 107-113 | where the command fails | the list stands as Claude Code made it |
| 114-119 | every hook that runs the command answers with Claude Code its own if it throws | the list's hook and the Skill hook each registered with a `catch` |
| 120-127 | the settings' masks and remedy line | each mask the settings name reaches the command as `--mask`, the remedy as `--remedy` |
| 128-138 | a folder entered below the session | after a Read below the session, the folder between that holds skills reaches the next view as `--also`, and the tool's own result stands |
| 139-146 | a Skill call for a node's identity | answered with the page `skilltree enter` printed |
| 147-153 | a Skill call for any other skill | reaches Claude Code untouched, and no command runs |
| 154-160 | a node no mask holds | reaches Claude Code untouched |
| 161-174 | the pure parts | identities, the folders between, the settings list, a later list given no top layer again, and a first list given it at its end |
| 175-186 | a name listed with a prefix | a plugin's skill and a nested folder's prefixed skill are read whole, a nested folder's plain listing by its name, and each taken out when a mask covers it |
