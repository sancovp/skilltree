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

## `tests/test_cohere.py` — 299 lines

Discover, cohere and emit (`cohere.py`).

| lines | what it is | what it proves |
|---|---|---|
| 1-17 | docstring and imports | — |
| 18-26 | `_flat_forest` | writes a flat skills folder |
| 27-47 | `test_bare_forest_is_flagged_then_rooted` | a flat folder is a bare, uncoordinated forest; rooted, its skills move into nested folders with their bodies, and it is coherent |
| 48-63 | `test_discover_reconstructs_a_nested_tree` | a written tree read back has its shape and coordinates, and is coherent |
| 64-79 | `test_cohere_catches_drift` | a skill dropped into a coherent tree's root is a stray |
| 80-94 | `test_emit_in_place_refreshes_breadcrumbs` | a branch stripped of its breadcrumbs is stale; `emit` restores coherence |
| 95-108 | `test_mixed_coord_flat_forest_is_still_a_bare_forest` | a flat folder where a few skills carry coordinates is still a bare forest |
| 109-138 | `test_emit_is_lossless_and_reversible` | moves are journaled, extra files carried, and undone with `SKILL.md` restored verbatim and the scaffold pruned |
| 139-174 | `test_emit_handles_symlinked_skills` | a symlinked skill is copied with its extra files and its link restored exactly on undo, the link's target never touched |
| 175-191 | `test_breadcrumbs_instruct_the_read_tool_not_cat` | the descend block says Read and never a literal `cat` |
| 192-206 | `test_emit_reads_a_quoted_description_back_and_quotes_it_once` | a forest whose skills carry quoted descriptions is rooted with each read back as its text and quoted once |
| 207-222 | `test_cohere_reports_extra_node_not_in_manifest` | an undeclared node folder on disk is reported as `extra_node` |
| 223-247 | `test_emit_on_uncoordinated_tree_moves_without_strays_and_reverses` | giving an uncoordinated tree its coordinates moves folders in place leaving no strays, and `unemit` restores it |
| 248-270 | `test_emit_and_cohere_on_dotclaude_root_use_skills_dir_not_nested_dotclaude` | rooting a `.claude` folder places the root skill in `.claude/skills/`, never `.claude/.claude/skills/`, and round-trips |
| 271-283 | `test_a_breadcrumb_that_brings_nobody_to_the_child_is_a_drift_and_emit_mends_it` | its path leads to no file, by the folder or by the address |
| 284-293 | `test_a_breadcrumb_that_says_another_name_and_leads_to_the_child_is_a_notice_and_no_drift` | `cohere` says nothing, `validate` warns, `emit` keeps the page aside and writes it again |
| 294-299 | `test_a_line_of_a_persons_that_looks_like_a_breadcrumb_is_no_drift` | a line of the same form that names no child is left alone |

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

## `tests/test_portable.py` — 111 lines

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
| 76-88 | `test_emit_keeps_the_form_and_relink_switches_it` | `emit` localizes, a second `emit` keeps that, `relink` makes it portable, passing each way |
| 89-99 | `test_project_localizes_the_projected_tree` | a projected tree read through its link has absolute breadcrumbs that resolve |
| 100-111 | `test_relink_switches_paths_and_touches_nothing_else` | `relink` changes only paths, both ways |

## `tests/test_rows.py` — 260 lines

Rows of the plain kind (`rows.fold`, `model.rows_table`, `validate._check_rows`, `forest.project`, `cohere.emit`).

| lines | what it is | what it proves |
|---|---|---|
| 1-22 | docstring and imports | — |
| 23-30 | `_framework` | writes a skill folder a row will point at |
| 31-39 | `_volume_tree` | a root with one node that will hold rows |
| 40-57 | `test_fold_adds_row_and_emits_table` | the row in the manifest and the generated table, the gate passing |
| 58-68 | `test_fold_is_idempotent_one_row_per_framework` | a second `fold` of the same skill folder updates its one row |
| 69-77 | `test_fold_bad_targets_are_reported` | an unknown node and a folder with no skill are refused |
| 78-90 | `test_every_writer_quotes_a_coordinate_description` | after `fold` and `emit`, every coordinate-prefixed description is a quoted scalar that reads back as its text |
| 91-104 | `test_emit_regenerates_table_from_model` | a re-cohere keeps one table, regenerated |
| 105-121 | `test_validate_round_trip_catches_drift` | a vanished target and a stripped table fail the gate |
| 122-130 | `test_validate_warns_on_undeclared_table_row` | a table row the manifest lacks is a warning |
| 131-146 | `test_project_flat_symlinks_rows_and_holder` | a flat projection links every row and the node that holds them, as links to the originals |
| 147-158 | `test_project_flat_relative_links_and_reruns_cleanly` | relative links, and a clean re-run |
| 159-168 | `test_project_flat_self_clobber_guard` | projecting into the node's own folder never links it onto itself |
| 169-191 | `test_relative_fold_survives_relocation` | a tree with relative rows, moved whole, re-coheres, passes and projects |
| 192-200 | `test_project_progressive_matches_link_tree` | the progressive projection and `link_tree` link the same |
| 201-213 | `test_a_manifest_of_the_plain_kind_loads_and_saves_equal` | a manifest holding plain rows alone carries no key a 0.3.0 reader lacks, and loads and saves equal |
| 214-221 | `test_the_rows_module_answers_to_its_earlier_name` | importing the module by the name 0.3.0 gave it returns the rows module |
| 222-236 | `test_fold_writes_the_manifest_only_once_the_nodes_page_is_written` | `fold` onto a node holding a row with no `skill_path` is refused naming that row, and the manifest is byte for byte as it was (1.4.0) |
| 237-254 | `test_a_tree_built_from_another_trees_manifest_keeps_its_rows_leading_to_their_targets` | built at another depth, a row leads to the very file it led to; built over itself it is as it was; a target that is gone is still said |
| 255-260 | `test_build_names_the_page_of_the_root_that_stands_there` | the page `build` ends by naming is there, its address in its name |

## `tests/test_forest.py` — 59 lines

Surfacing (`forest.link_tree`, `build_forest`, `list_links`, `unlink`).

| lines | what it is | what it proves |
|---|---|---|
| 1-15 | docstring and imports | — |
| 16-22 | `_tree` | the fixture |
| 23-37 | `test_link_tree_surfaces_root_and_branches` | the root and first-layer branches are linked, the deep leaf not |
| 38-49 | `test_build_forest_makes_one_top_entry_over_many_trees` | one forest root breadcrumbs, by Read, into each tree |
| 50-59 | `test_list_and_unlink` | links listed as resolving, then removed |

## `tests/test_mapper.py` — 115 lines

The map (`mapper.py`).

| lines | what it is | what it proves |
|---|---|---|
| 1-9 | docstring and imports | — |
| 10-14 | `_skill` | writes a skill |
| 15-30 | `test_map_renders_the_three_sections_and_canonical_coords` | the three parts, the coordinates, the identities and the descriptions |
| 31-43 | `test_build_tree_uses_skilltree_coordinate_code` | the map's coordinates come from the model |
| 44-51 | `test_write_map_creates_one_claude_md` | one `CLAUDE.md` written |
| 52-60 | `test_write_map_refuses_loaded_dotclaude_skills_folder` | `write_map` refuses a loaded `.claude/skills` folder |
| 61-86 | `test_write_map_refuses_a_claude_md_it_did_not_write_and_rewrites_its_own` | `write_map` and `map --write` refuse a hand-written, an empty and an unreadable `CLAUDE.md`, one that quotes the map's line and marks, one with a mark missing, doubled or out of order, and a map of an earlier version, each left byte for byte, and bring a map of their own up to date (1.4.1) |
| 87-108 | `test_write_map_keeps_what_a_person_wrote_around_its_map` | what stands above and below the marks comes back byte for byte when the map is written again, text that is not UTF-8 and lines that end in CRLF among it; the two marks put into a person's own file take the map (1.4.1) |
| 109-115 | `test_the_map_says_what_a_readme_says_not_its_title` | a folder's `README.md` gives the map its first line of text, and its title only when it holds nothing else (1.4.1) |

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

## `tests/test_facet_search.py` — 83 lines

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
| 51-63 | `test_with_no_tagger_no_field_is_read` | with no tagger no field is read and no facet matches |
| 64-71 | `test_pieces_of_text_in_no_folder_are_searched_and_given_back` | `index_texts`: pieces of text searched, each hit given its text when asked and none otherwise |
| 72-77 | `test_a_facet_alone_finds_everything_that_carries_it_in_the_order_indexed` | no query and a facet gives what carries it, in order, with no score; no query alone gives nothing |
| 78-83 | `test_a_skill_whose_authors_name_ends_like_a_version_is_found_beside_its_namesake` | `ship` and `ship-v2`, two skills, both found |

## `tests/test_summaries.py` — 45 lines

Branch summaries (`model.compose_summary`, `materialize`, `search`).

| lines | what it is | what it proves |
|---|---|---|
| 1-8 | docstring and imports | — |
| 9-15 | `_tree` | the fixture |
| 16-25 | `test_compose_summary_packs_coord_and_reachable` | the full summary's coordinate and descendants; the short one's children |
| 26-36 | `test_branch_is_retrievable_by_a_descendant_term` | a descendant's term finds its branch, not the sibling |
| 37-45 | `test_internal_node_description_defaults_to_summary` | a branch with no description gets its summary |

## `tests/test_detect.py` — 510 lines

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
| 474-496 | `test_a_row_refused_for_its_name_is_one_finding_not_two` | a row named by a path, by dots, by nothing or by no text, its table drawn, gives one error from `validate` and no warning (1.4.1) |
| 497-510 | `test_the_tree_command_takes_what_the_manifest_names_for_a_node_whatever_a_detector_says` | a tree with no addresses, a branch of which a detector claims: `skilltree tree` shows it with its kind and what is beneath it, and a claimed folder the manifest does not name stays out |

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

## `tests/test_skill.py` — 240 lines

The skill as a type (1.1.0): `skill.py`, its export from `__init__.py`, and the writers and the gate that moved onto
it. Every test here fails on 1.0.0, which has no `skilltree.skill` to import; with the type alone added to 1.0.0, the
three on the writers and the gate still fail, each on what its name states.

| lines | what it is | what it proves |
|---|---|---|
| 1-11 | docstring and imports | — |
| 12-33 | `AUTHORED` | the fixture: an authored skill with a block-scalar description, a field SkillTree does not interpret, a nested mapping with a list, a comment, a boolean field and a body with trailing spaces |
| 34-38 | `test_exported_by_the_library` | `skilltree.Skill` is the type and `Skill` is in `__all__` |
| 39-49 | `test_read_then_written_is_byte_for_byte` | the fixture read from a folder and written to another is byte for byte what it was |
| 50-54 | `test_crlf_and_no_trailing_newline_are_kept` | Windows line endings and a missing final newline survive a parse and a write |
| 55-63 | `test_every_field_kept_in_order` | every key in its order; a field's value read, a mapping carried and not read, its lines kept |
| 64-71 | `test_block_and_folded_scalars_read_as_yaml_reads_them` | `|` keeps its lines, `>-` folds them with a blank line a break, a plain scalar over two lines folds with a space |
| 72-80 | `test_quoted_scalars_read_back_as_their_text` | a double-quoted, a single-quoted with a doubled quote, and a path whose escape only YAML reads each come back as their text |
| 81-86 | `test_a_double_quoted_scalar_over_lines_reads_as_yaml_reads_it` | a double-quoted description over three lines — an escaped line break, an escaped space, a `\n` and a plain fold — reads as YAML reads it; a surrogate pair, a `\x` and a `\e` escape decode |
| 87-95 | `test_new_writes_what_the_frontmatter_writer_wrote` | `Skill.new` writes the frontmatter 1.0.0's writer wrote, its quoting included, and reads back to the same values |
| 96-102 | `test_setting_an_unchanged_value_changes_nothing` | setting the name and the block description they already hold leaves every byte |
| 103-111 | `test_setting_another_value_rewrites_only_that_field` | a new description rewrites that field alone, every other field and the body kept |
| 112-117 | `test_a_new_field_lands_after_its_neighbours` | a version added lands after `name` and `description`, before an author's field |
| 118-128 | `test_version_is_skilltrees_integer_only` | an author's `2.0.0` is no SkillTree version and is never taken away; SkillTree's integer version is read and removed |
| 129-136 | `test_a_file_without_frontmatter_is_all_body` | a page with no frontmatter is all body, and setting a name and description gives it one |
| 137-154 | `test_emit_keeps_every_field_an_authored_skill_carries` | `emit --root-forest` over authored skills keeps each skill's `allowed-tools` and its mapping |
| 155-163 | `test_materialize_keeps_the_sources_fields` | a node written from a source skill keeps the source's `model` field |
| 164-172 | `_crlf_forest` | the fixture: a flat folder of two skills written with Windows line endings |
| 173-181 | `test_emit_then_unemit_returns_a_crlf_skill_byte_for_byte` | `emit --root-forest` then `unemit` gives back every CRLF `SKILL.md` byte for byte — the journal keeps each file's exact text (`cohere._file_text`, `_put_file_text`) |
| 182-193 | `test_relink_keeps_a_crlf_skills_line_endings` | `relink` to the localized form rewrites a CRLF branch's breadcrumb and keeps every line ending CRLF — the skill read and written through the type |
| 194-206 | `test_emit_keeps_an_authors_version_on_a_node_it_never_versioned` | `emit --root-forest` keeps an author's integer `version: 3` and release number `version: 2.0.0` on nodes SkillTree never versioned (`materialize._page`, `cohere._rewrite_node_md`) |
| 207-214 | `test_the_gate_reads_only_the_frontmatter` | a body line that looks like a field makes no skill load |
| 215-221 | `test_problems_name_what_keeps_a_skill_from_loading` | no name, no description, or neither, each named |
| 222-234 | `_header_cases` and `test_a_header_is_read_as_the_shared_cases_say_and_its_text_kept` | the cases of `fixtures/header-cases.json`: how a header is read, for this reader and for any that runs where SkillTree is not installed; each read as it says and its text kept |
| 235-240 | `test_a_name_read_from_a_file_with_no_header_is_written_when_it_is_set` | a name read from a file with no header is written into a new one when it is set |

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
| 48-55 | `test_materialize_strips_the_source_frontmatter_and_writes_its_own` | the leaf's `SKILL.md` is exactly the node's frontmatter, the source's body and the leaf's line (`materialize._page`) |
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

## `tests/test_mask.py` — 692 lines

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
| 549-573 | `test_a_rows_target_travels_with_the_export_and_the_tree_works_moved_away` | a row's target is copied where its node stood, beside the node's `.claude`, and the row points at the copy by a relative path; the export moved away and the masked folder removed, it is still valid and coherent and every row's file is found |
| 574-586 | `test_a_tree_of_1_2_0_is_read_emitted_and_unchanged` | a tree in folders is read with no form, emitted byte for byte unchanged, gains no mask and no `form`, and is no mask to `view` or `enter` |
| 587-602 | `test_enter_on_a_version_names_that_version_as_where_you_are` | `enter` on `0.1.1-deploy-v1` maps the agent as at version 1 — the header, the line marked where it is (its identity, version 1's own description, its Skill call and the Read of version 1's own skill) and its level's line — and on `-v2` at version 2, neither map naming the other version (1.4.0) |
| 603-614 | `test_fold_on_a_mask_selects_its_node_by_identity_as_place_does` | `fold` into `0.1-alpha`, a mask node's identity, puts the row on that node (1.4.0) |
| 615-619 | `test_masks_own_words_say_each_skill_below_is_a_branch_of_the_root` | `mask`'s docstring says each skill of a folder below is a branch of the root, never that nesting is kept (1.4.0) |
| 620-627 | `test_mask_under_a_tree_in_folders_names_that_tree_and_the_command_that_shows_it` | `mask` on a folder inside a tree in folders is refused naming that tree's `skilltree.json` and `skilltree tree` on its folder (1.4.0) |
| 628-640 | `test_a_folder_whose_own_skills_are_links_is_rooted_over_all_its_skills` | a folder whose own skills are links to skills kept elsewhere, beside a folder of skills, is masked under one root named by the folder, every skill a branch (1.4.0) |
| 641-657 | `test_a_mask_holding_a_row_path_that_is_not_text_is_written_without_a_traceback` | `place` on a mask whose row's path is a number writes the mask with no traceback, and `validate` then names the row (the third review of pull request 2986) |
| 658-692 | `test_cohere_mask_and_emit_on_a_skills_folder_name_the_folder_it_belongs_to` | `cohere`'s remedy, `mask`'s refusal and `emit`'s on a skills folder give the line that works, nothing written there, the project's folder or `~/.claude`, by an absolute and by a relative path; `emit` refuses an empty folder and a skills folder reached through a link, writing nothing; a folder with no skill is told where skills are read from (1.4.1) |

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

## `tests/test_plugin_maker.py` — 427 lines

The base plugin maker (`plugin_maker.py`, `cli.py`'s `pack`). A stand-in `claude` on the PATH answers as the validator does:
it lists each folder of `skills/` that holds a `SKILL.md`, and refuses a version `bad`.

| lines | what it is | what it proves |
|---|---|---|
| 1-36 | docstring, imports, the stand-in's program and the manifest every test gives | — |
| 37-42 | `_skill` | one skill folder |
| 43-51 | `claude` | the stand-in `claude`, first on the PATH in every test |
| 52-63 | `proj` | a project of three skills, one with a script, and a `.env` beside them |
| 64-67 | `_shot` | every file and folder under a root, with its bytes |
| 68-75 | `_descend` | where a page's breadcrumbs lead, resolved as an agent resolves them |
| 76-90 | `test_a_folder_of_skills_is_packed_whole_and_read_before_it_is_given` | the manifest written as asked, each skill byte for byte and its script still runnable, nothing else of the project taken, the project unchanged, nothing left of the making |
| 91-97 | `test_one_skill_a_folder_holding_skills_and_a_list_are_packed` | one skill, a skills folder itself, and a list, each packed |
| 98-108 | `_arranged` | the project masked, `rollback` under `deploy` |
| 109-139 | `test_a_tree_is_listed_as_its_root_and_walked_down_from_it_wherever_it_is_moved` | from a mask and from a tree in folders: one skill listed, and, the plugin moved and its source gone, the breadcrumbs walked to the deepest skill; the packed tree valid and coherent; no file naming the machine, and no file beside the tree taken |
| 140-165 | `test_the_packed_root_lets_its_reader_read_the_tree_and_what_its_author_allowed_stays` | the `Read` rule added to fifteen ways of writing `allowed-tools`, an empty list, remarks, quotes and folded text among them, each read by a YAML reader as the author's tools and the rule; no page below holds it |
| 166-186 | `test_a_trees_versions_and_what_its_rows_point_at_go_with_it` | an older version, a row's skill beside the tree and one outside it with the file beside its page, all in the plugin; the source unchanged |
| 187-194 | `test_a_tree_with_a_placement_and_absolute_paths_is_packed_portable` | a tree installed with absolute paths is packed with none |
| 195-201 | `test_a_tree_written_with_no_addresses_is_packed_with_them` | a tree written with no coordinates is packed valid, by its addresses |
| 202-210 | `test_a_tree_of_one_skill_is_packed_as_that_skill` | no `tree` folder for a tree of one |
| 211-224 | `test_a_tree_that_cannot_be_walked_is_refused` | a mask whose skill is gone, a mask of one node with no skill, and a tree in folders missing a page, each refused with nothing written |
| 225-238 | `test_a_layer_wraps_the_maker_and_its_parts_are_read_with_the_rest` | text, bytes, a file and a folder put in place, a cache left out, a script still runnable |
| 239-245 | `test_a_part_outside_the_plugin_or_on_a_path_it_has_is_refused` | eight such paths, nothing written |
| 246-257 | `test_what_the_validator_refuses_is_never_given_out` | a refused plugin leaves a new target unmade and an old one byte for byte, its finding naming the target; a skill the validator does not list is refused |
| 258-263 | `test_with_no_claude_the_plugin_is_made_and_said_to_be_unread` | made, `checked` false, one `plugin-not-read` warning |
| 264-279 | `test_a_source_that_gives_no_plugin_is_refused_in_words` | no skill, no folder, nothing, a skill that would not load, two of one name, a bad name, version, description or field, a target inside the skill: each refused, nothing written |
| 280-308 | `test_what_a_link_leads_to_outside_the_skill_never_gets_into_a_plugin` | a link to a private folder, a file of it, nothing, or the folder it is in, at the top of a skill, deeper, and in a part, each refused by name from skills and from a mask; one that stays inside goes along as its file |
| 309-314 | `test_a_skill_kept_elsewhere_and_linked_into_the_folder_is_packed` | the skill's folder itself may be a link |
| 315-323 | `test_what_a_row_points_at_is_held_to_the_same` | a target inside what a row points at, and a link in it |
| 324-332 | `test_files_whose_names_begin_with_a_dot_are_named` | an `.env` in a skill named in the report and by `pack`, a tree's own files not |
| 333-348 | `test_made_again_it_takes_away_only_what_it_wrote_and_keeps_the_rest` | a skill gone from the source leaves the plugin; a changelog and a repository there stay; made twice it is the same |
| 349-366 | `test_nothing_a_person_wrote_is_written_over` | a target of someone else's, a page changed by hand and a file on a part's path, each refused by name and left as it was |
| 367-374 | `test_a_persons_file_whose_name_differs_in_capitals_alone_stands_in_the_way` | `Readme.md` against a part `README.md` |
| 375-402 | `test_a_run_stopped_half_way_is_made_again` | stopped twice after one, three and five moves, the next run finishes, a person's file kept |
| 403-411 | `test_nothing_is_written_through_a_link` | a target whose `skills` is a link is refused, what it leads to unchanged |
| 412-427 | `test_the_command_packs_and_says_what_claude_code_lists` | `pack` with options, with `--manifest` and `--parts`, and its refusals, exit 1 |

## `tests/test_late_findings.py` — 351 lines

The faults the late reviews found, each held on a real folder.

| lines | what it is | what it proves |
|---|---|---|
| 1-16 | docstring, imports | — |
| 17-20 | `_skill` | a skill folder |
| 21-26 | `tree` | a tree of a root, two branches and a leaf |
| 27-30 | `_files` | every file under a root, with its bytes |
| 31-46 | `detector` | registers detectors for one test |
| 47-60 | `test_two_skills_whose_names_differ_by_a_version_ending_are_two_nodes` | `deploy` and `deploy-v2` written by hand are two nodes for `discover`, `mask` and `emit`, and `unemit` gives the folder back |
| 61-68 | `test_a_skill_placed_keeps_the_ending_its_author_wrote` | `place` keeps `deploy-v2` whole, and a second `deploy` is version 2 of `deploy` beside it |
| 69-77 | `test_unplacing_a_skill_leaves_a_folder_that_was_there_as_it_was` | `unemit` after a `place` into a folder already there |
| 78-85 | `test_a_placement_refused_has_changed_nothing` | either version's folder standing there refuses the step, every file as it was |
| 86-93 | `test_a_placement_keeps_the_trees_form` | maps absolute under `--localize`, and breadcrumbs absolute after it without being asked again |
| 94-101 | `test_a_tree_written_with_no_coordinates_is_placed_into_and_adapted_by_its_names` | `adapt` and `place` on such a tree, no coordinate given to it |
| 102-113 | `test_the_place_of_a_node_the_tree_no_longer_holds_is_reported_and_retired` | `cohere` names it, `emit` takes its links away and is then coherent |
| 114-123 | `test_a_ledger_cut_short_is_one_finding_and_emit_changes_nothing` | `cohere` gives `unreadable_ledger`, `emit` is refused naming the file and what to do |
| 124-134 | `test_a_section_written_after_the_generated_ones_is_kept` | a person's sections, a code block that looks like a heading among them, kept through two `emit`s |
| 135-157 | `test_every_line_someone_wrote_on_a_page_outlives_every_emit` | a line under the summary, one among the children, a `###` part, words under a table, a table with a generated one's head, a generated heading inside a fenced block and one over a person's own words: each there once after one `emit` and byte for byte after three more |
| 158-166 | `test_a_table_whose_rows_are_gone_goes_with_them` | a table SkillTree wrote is not taken for a person's |
| 167-182 | `test_an_adapter_writes_over_nothing_that_is_not_its_own` | a link and a folder of a layer's name each refuse it, nothing changed |
| 183-191 | `test_an_adapters_broken_marker_is_named` | three broken markers, each refused naming the file |
| 192-205 | `test_two_things_of_one_name_keep_a_row_each_and_both_are_linked` | the second takes its folder's name after its own, and a flat projection links both |
| 206-213 | `test_two_rows_of_one_name_in_a_manifest_are_refused` | `validate` names the two |
| 214-227 | `test_a_detector_that_fails_stops_nothing_and_says_so` | the other detectors' rows still found, the failure in `load_errors`, a failed check an error of `validate` |
| 228-245 | `test_a_thing_put_beside_a_masked_node_is_named_with_the_line_that_adds_it_whole` | `cohere` names it, and the row `fold` adds holds its detector's columns |
| 246-251 | `test_a_row_added_to_an_installed_tree_leaves_its_paths_absolute` | `fold` into an installed tree |
| 252-260 | `test_a_header_never_closed_is_the_one_fault_the_gate_names` | one fault, said as what it is |
| 261-268 | `test_a_row_whose_words_hold_a_bar_or_a_line_break_is_one_row` | the bars escaped, the break a space, and `validate` finds the row |
| 269-285 | `test_a_header_value_is_read_back_the_same_by_a_yaml_reader` | every value a YAML reader misreads bare is quoted, one it reads right is not, an emoji among both, and both SkillTree and PyYAML give each back |
| 286-290 | `test_skilltrees_version_stays_a_number` | SkillTree's own `version` is not quoted |
| 291-307 | `test_relink_writes_into_no_sentence_of_the_author` | a page whose author's own words are ours — the instruction's phrase, a breadcrumb's shape, our heading in a fenced block — comes through `relink` to absolute and back byte for byte, a sentence beneath the children among them |
| 308-317 | `test_a_page_saved_with_windows_line_endings_does_not_grow` | our sections there once after three `emit`s, the line someone added kept |
| 318-334 | `test_a_folder_named_as_the_shell_names_it_keeps_its_own_name` | `cohere`, `discover`, `map` and `emit --root-forest` pointed at `.`, and `discover` and `map` at `..` and at a link, give the folder by its own name |
| 335-351 | `test_a_tree_rooted_with_no_name_is_refused_with_the_way_out` | a tree as 1.6.1 rooted it when pointed at `.` is an error of `validate` naming what to do, and doing it gives a valid tree under the folder's name |

## `tests/test_listing.py` — 144 lines

One list for every agent (`mask.py`'s `listing`, `enter`'s `tool`, a mask over skills kept elsewhere, a mask shown and not
written).

| lines | what it is | what it proves |
|---|---|---|
| 1-14 | docstring, imports | — |
| 15-19 | `_skill` | a skill folder |
| 20-30 | `proj` | a project with two skills in `.claude/skills` and two in `.agent/skills` |
| 31-35 | `_given` | what a program would list: each skill by its path, one by its name alone |
| 36-39 | `_names` | the names or the remedies of what came back |
| 40-46 | `test_with_no_mask_every_skill_stays_and_each_bare_folder_says_what_roots_it` | a note under each folder, its remedy `mask`, or `mask --skills` for the folder kept elsewhere |
| 47-59 | `test_a_masks_top_layer_stands_where_its_first_skill_stood_and_the_rest_is_handed_back_as_given` | the very mappings handed in come back, the nodes with path, kind and description |
| 60-65 | `test_a_skill_known_only_by_name_is_covered_by_its_name` | a skill given with no path is covered by the name the mask lists it under |
| 66-71 | `test_a_mask_none_of_whose_skills_is_shown_gives_nothing_unless_it_is_named` | a list with none of its skills is handed back as it was; the mask named with `extra` is shown at the end |
| 72-77 | `test_a_mask_that_cannot_be_read_leaves_its_skills_as_they_were` | the mask named among the errors |
| 78-90 | `test_a_mask_takes_in_a_skills_folder_kept_elsewhere_and_remembers_it` | `mask --skills`: four branches, the folder stored relative, a skill put there later found by `cohere` |
| 91-101 | `test_a_folder_with_no_skills_of_its_own_and_one_with_a_single_skill_are_rooted_over_the_skills_kept_elsewhere` | one root named by the folder, with no skill of its own, over them all |
| 102-106 | `test_a_skills_folder_that_holds_none_is_refused_and_nothing_is_written` | `skills` naming a folder that holds none |
| 107-114 | `test_a_dry_run_gives_the_tree_and_writes_nothing` | the tree given with its coordinates, and `mask --dry-run` prints it |
| 115-125 | `test_a_node_whose_skill_is_gone_is_not_listed_and_every_description_is_one_line` | a description of several lines is one line in the list, on a node's page and in search, and a node whose skill is gone leaves the list |
| 126-134 | `test_the_page_says_how_the_agent_reading_it_enters_a_node` | Claude Code's Skill tool, another program's tool by its name, or the command |
| 135-144 | `test_the_command_reads_a_programs_list_and_prints_what_to_show` | `skilltree listing`, and its refusal of what is no list |

## `tests/mod/register.test.mjs` — 255 lines

The plugin's mod (`hooks/register.ts`), driven by a stand-in engine under `node --test`: the hooks it registers, and a `$`
that answers the session's folder, the process call and a folder's existence, recording each command. The view and the
page are the real command's output over a scratch folder, recorded.

| lines | what it is | what it proves |
|---|---|---|
| 1-67 | docstring, imports and the recorded data | — |
| 68-94 | `engine`, `asMade`, `reachedClaudeCode` | the stand-in engine; an attachment and a Skill call as Claude Code would answer them |
| 95-103 | the list is rewritten | every covered line out, the top layer in their place, the unmasked line under its folder's skill, every other line as it was; one `skilltree view … --json` run |
| 104-110 | an attachment that is not the list | left as it is, and no command runs |
| 111-126 | `inAHome` | the real shell in a home of its own, with a `skilltree` in `~/skilltree-env/bin` or without, and none on the PATH |
| 127-137 | in a terminal that never stepped into the environment | the command is found where the Install lines put it: the list rewritten, a place entered |
| 138-149 | found nowhere | the list stands with the one line that says so, once; a Skill call reaches Claude Code |
| 150-156 | where the command fails | the list stands as Claude Code made it |
| 157-162 | every hook that runs the command answers with Claude Code its own if it throws | the list's hook and the Skill hook each registered with a `catch` |
| 163-170 | the settings' masks and remedy line | each mask the settings name reaches the command as `--mask`, the remedy as `--remedy` |
| 171-181 | a folder entered below the session | after a Read below the session, the folder between that holds skills reaches the next view as `--also`, and the tool's own result stands |
| 182-189 | a Skill call for a node's identity | answered with the page `skilltree enter` printed |
| 190-196 | a Skill call for any other skill | reaches Claude Code untouched, and no command runs |
| 197-203 | a node no mask holds | reaches Claude Code untouched |
| 204-217 | the pure parts | identities, the folders between, the settings list, a later list given no top layer again, and a first list given it at its end |
| 218-229 | a name listed with a prefix | a plugin's skill and a nested folder's prefixed skill are read whole, a nested folder's plain listing by its name, and each taken out when a mask covers it |
| 230-255 | a description that runs over several lines | the covered skill goes with all its lines, and an unmasked folder's line stands under the whole of its last skill |

## `tests/test_in_place.py` — 289 lines

A tree written over the one that stands there, `placed`, a program's own keys, and `crumbs` (`materialize.py`, `model.py`).

| lines | what it is | what it proves |
|---|---|---|
| 1-16 | docstring and imports | — |
| 17-21 | `_source` | writes one skill and gives its folder |
| 22-32 | `_tree` | the fixture: a root over the branches named, `a/b` a child `b` of `a` |
| 33-41 | `_held` | every file's bytes under a folder |
| 42-51 | `_with_a_persons_things` | `PERSONS` and `KEEP`'s fixture: files of a person's put into a tree, some under kept names, some not, one beside a node that goes and one in its skill's folder |
| 52-65 | `test_in_place_gives_the_tree_a_new_folder_would_hold_and_every_file_of_a_persons` | a tree written over another holds what a new folder would and every file of a person's, named in `keep` or not; each folder that remains is the same folder; one left empty goes |
| 66-75 | `test_in_place_makes_a_folder_that_is_not_there_and_writes_the_same_twice` | a folder that is not there is made, and the same call again changes nothing |
| 76-117 | `test_a_writing_broken_off_at_any_step_loses_nothing_and_the_next_finishes_it` | broken off before each change to the disk in turn, no file of a person's is lost, the manifest is the old one or the new, and the same call again gives what an unbroken one gives |
| 118-123 | `test_a_page_under_a_kept_name_stays_when_its_node_goes` | nothing is taken away under a kept name |
| 124-130 | `_refused` | a call refused in words that leaves every file as it was |
| 131-152 | `test_a_place_a_person_holds_is_refused_before_anything_changes` | a page under a kept name, a person's file where a folder goes, a person's skill where a page goes, a link on the way, a name in `keep` that leads out, and `keep` without `in_place` |
| 153-161 | `test_a_link_where_a_node_that_goes_stood_is_never_followed` | a link put where a node stood is left, and what it leads to is not touched |
| 162-173 | `test_pages_that_may_be_the_only_ones_are_refused` | a tree whose skills `emit` moved into it, and a node made from a page of the tree standing there |
| 174-187 | `test_a_manifest_that_is_none_and_a_note_that_is_none_are_refused` | a `skilltree.json` and a note that are none are refused by name; a note's path out of the folder is left alone |
| 188-198 | `test_a_mask_written_as_folders_never_writes_where_its_skills_live` | a mask handed to `materialize` is written as folders, its skills untouched |
| 199-213 | `test_placed_says_where_each_node_stands_without_a_folder_there` | each node's parent, depth, folder and skill folder, with nothing on the disk, and the pages are there once written |
| 214-223 | `test_placed_on_a_mask_gives_the_skills_where_they_live` | on a mask, the skill pointed at and the folder it stands for |
| 224-240 | `test_keys_that_are_not_skilltrees_are_kept` | a program's own keys on a node and beside the tree through reading, writing, `emit` and loading; never over a key of SkillTree's |
| 241-252 | `test_a_manifests_paths_are_taken_from_and_given_to_the_folder_named` | `base` and `relative_to`, the data and the tree handed in left as they were |
| 253-264 | `test_crumbs_reads_back_what_a_branchs_page_leads_to` | each branch's children, in both forms of path |
| 265-272 | `test_crumbs_leaves_out_what_is_no_breadcrumb` | a sentence that names a `SKILL.md`, a fenced block and a plain list line are none; a line of another program's kind is |
| 273-283 | `test_crumbs_in_a_tree_rooted_at_a_claude_folder_and_in_a_packed_plugin` | paths from a `.claude` that is the root, and from a packed root's own folder |
| 284-289 | `test_a_standing_manifest_broken_in_a_node_is_refused` | a node not in a tree's shape is refused |

## `tests/test_readme.py` — 73 lines

The README's blocks, held without Claude Code or a network, and the page's own test (`scripts/walk_readme.py`).

| lines | what it is | what it proves |
|---|---|---|
| 1-21 | docstring, imports and constants | — |
| 22-26 | `_commands` | a block's own command lines, the files it writes left out |
| 27-34 | `test_no_command_carries_a_remark_and_no_block_a_name_to_fill_in` | no `#` on a command's line and no placeholder in a block to paste |
| 35-42 | `test_every_block_is_whole_for_the_shell_that_takes_it` | zsh and bash each read every block to its end |
| 43-48 | `test_the_page_is_the_designs` | the README holds the design's blocks, so neither moves alone |
| 49-73 | `test_the_walk_sees_what_a_page_lacks` | a whole page passes, every line that would open a session of Claude Code left out; a file no block makes, a failure in a block's middle, an answer shown and not given, a quotation left open and a plugin never checked are each told |

## `tests/test_update_site.py` — 102 lines

What the site's program reads as released (`scripts/update_site.py`), from made-up boards of either form.

| lines | what it is | what it proves |
|---|---|---|
| 1-17 | docstring, imports and constants | — |
| 18-39 | `_flows` | a board of two flows |
| 40-48 | `_things` | a board with a THE VERSIONS table |
| 49-57 | `test_a_version_on_a_board_of_flows_is_not_released_and_one_that_left_it_is` | a version in any flow's cell is not released, one that left is, one beyond the build file is not begun; a phase's name and a mark's act name no thing there |
| 58-64 | `test_a_board_of_things_is_read_by_its_rows_as_before` | the RELEASED cell tells, and a version with no row is refused |
| 65-72 | `test_two_boards_that_disagree_are_refused_and_two_that_agree_are_not` | a board of each form: the same answer passes, another is refused naming the version, either way round |
| 73-80 | `test_what_no_board_can_tell_is_refused_saying_why` | no board, two of one form, a version in two cells |
| 81-102 | `test_the_program_writes_the_same_data_from_either_form` | the whole program on a made-up project, the same data from both forms, the data a version goes out with, and nothing written on a refusal |

## `tests/test_nothing_lost.py` — 567 lines

No command loses what a person wrote or put there (`materialize.py`, `cohere.py`, `forest.py`, `adapters/__init__.py`, `cli.py`).

| lines | what it is | what it proves |
|---|---|---|
| 1-19 | docstring, imports and constants | — |
| 20-77 | `_persons`, `_all`, `_tree`, `_page`, `_write_in`, `_flat`, `_run`, `_refused` | the letter, the photo and the `CLAUDE.md`; a folder's every byte; a tree, a page of it, a sentence written into one; a flat folder; a command run, never a traceback; a refusal that says the words asked and changes nothing |
| 78-91 | `test_a_folder_that_holds_a_persons_files_is_refused_before_anything_changes` | in a plain folder, deep inside a tree of SkillTree's, beside a page, and an empty folder of a person's: each refused and named |
| 92-98 | `test_many_things_are_named_by_the_first_five` | the first five named, the rest counted |
| 99-114 | `test_a_tree_made_anew_over_its_own_is_the_new_one_and_nothing_else` | over a tree of its own with its maps, the ledger and Finder's file there, the new tree and nothing else of the old; a skill changed since is taken over |
| 115-120 | `test_an_empty_folder_and_a_new_one_take_a_tree` | an empty folder, a new one, and one whose parent is new |
| 121-139 | `test_words_that_stand_only_in_the_tree_are_refused` | a sentence written into a page with a skill beside the tree and with none, a page whose skill is gone, skills `emit` moved in; what the refusal says to do lets the tree be made |
| 140-156 | `test_a_link_is_never_followed_into_deleting` | a link in the folder's place, one put into the tree, a node's folder moved away and linked back: refused, what they lead to untouched |
| 157-165 | `test_without_overwrite_no_page_of_a_persons_is_written_over` | a person's skill in a page's place refused, their other files left |
| 166-181 | `test_a_writing_broken_off_is_finished_by_the_next` | a run stopped half-way does not make the folder a stranger's |
| 182-194 | `test_build_says_it_in_one_line` | the refusal at the command line, one line, exit 1; built twice into one folder, both pass |
| 195-198 | `_kept` | what an undo kept |
| 199-215 | `test_unemit_with_nothing_done_since_keeps_nothing_and_gives_the_folder_back` | an `emit` and a `place` undone, a linked skill and files beside one among them, byte for byte; pages SkillTree wrote again count for nothing |
| 216-237 | `test_unemit_keeps_what_was_done_since_the_step` | a sentence in a moved skill and in the root's page, files beside a copied skill, a new skill where an old one stood: kept and named, the rest as before the step |
| 238-249 | `test_unemit_of_a_place_keeps_what_was_put_in_and_what_was_written_above` | files put into a placed node, a sentence in its parent's page |
| 250-259 | `test_a_journal_of_an_older_skilltree_is_undone_and_what_came_later_kept` | a journal that does not say what its step made |
| 260-272 | `test_a_link_put_where_a_step_made_a_folder_is_refused` | nothing changed on either side of the link |
| 273-284 | `test_emit_takes_an_old_maps_two_files_and_no_other` | a person's files in an old map's folder, and a skill a mark was copied into, stay |
| 285-302 | `test_project_replaces_nothing_that_is_a_persons` | a file, a folder, a link and a link to nothing under a link's name: one line, exit 1, target and tree unchanged |
| 303-315 | `test_project_takes_its_own_links_again_and_emit_leaves_what_came_in_their_place` | projected twice; a folder put in a link's place reported and left, another link restored |
| 316-337 | `test_a_layer_written_again_leaves_a_persons_files_and_refuses_a_changed_page` | files beside a layer's page stay through two layers; a page changed by hand refused; with an older version's marker, the page that differs kept beside its place, once, and named |
| 338-357 | `test_words_written_into_a_map_stay_beside_it_and_are_named` | a map written again and one taken away, one of them with an older version's mark: the words kept beside, named by `emit`, and nothing kept a second time |
| 358-369 | `test_unemit_keeps_words_written_into_a_map` | a map the undone step made and those it wrote again |
| 370-390 | `test_a_file_of_a_persons_under_a_name_skilltree_writes_is_left` | `unmask` over a file that is no mask, `notify` over a rule of theirs, `build_forest` over a skill of theirs |
| 391-402 | `_describe`, `_older` | a description changed in a page; a tree left as an older SkillTree leaves it |
| 403-420 | `test_a_description_changed_in_a_page_is_taken_in_and_comes_back` | after `emit` moved a skill, with a record and without: in the page, the manifest and the map above, nothing kept twice, and in the skill `unemit` gives back |
| 421-432 | `test_a_description_changed_in_the_page_and_in_the_manifest_keeps_both` | changed in the manifest alone, it is written; changed in both, the manifest's is written and the page kept and named |
| 433-444 | `test_place_and_fold_take_a_changed_description_in_too` | each on the page it writes; and an undo of the `place` keeps one written after it |
| 445-464 | `test_a_page_changed_by_hand_is_refused_though_its_skill_changed_later` | a sentence, a description, a field; refused still after an `emit` that kept them; once the page is deleted, written anew |
| 465-475 | `test_a_manifest_changed_by_hand_is_refused` | before and after an `emit`; the same tree with the change in it is written |
| 476-496 | `test_a_tree_of_an_older_skilltree_stops_nobody_and_loses_nothing` | untouched, nothing said and nothing kept; changed, and its skill later, built with what was there kept and named, once |
| 497-506 | `ACTS` | every command that is given a standing tree, with what it is given |
| 507-512 | `test_every_command_is_among_the_acts_or_writes_no_page_of_a_standing_tree` | a command added later has to be put among them, or named as one that writes no page there |
| 513-528 | `test_a_changed_description_outlives_every_act` | a description changed in a page, then each act twice, then `emit`: in the page and in the manifest, in a tree with a record and in one without |
| 529-537 | `test_a_changed_description_outlives_an_undone_step` | a `place` elsewhere, undone, then `emit` |
| 538-553 | `test_a_description_that_sounds_like_ours_is_theirs` | "Restart node exporters" and three more, taken in by `emit` and given back by `unemit` |
| 554-567 | `test_a_summary_is_ours_by_the_record_and_copied_aside_where_there_is_none` | a summary out of date is written anew; with no record it is copied aside first, and the very one we would write is not |

## `tests/test_written.py` — 212 lines

What SkillTree wrote and what somebody changed since; the way on that keeps it all; and that only the record tells what is SkillTree's (`wrote.py`, `materialize.py`).

| lines | what it is | what it proves |
|---|---|---|
| 1-17 | the docstring, the imports | — |
| 18-51 | `_skill`, `_tree`, `_made`, `_older`, `_how`, `_page` and `_files` | a made-up tree of four nodes; a step as an older SkillTree takes it, the record left as it was; what `written` says; a tree's files, byte for byte |
| 52-69 | the one question, `test_written_says_what_somebody_changed` | nothing where no tree stands; all as written after a build; a changed description named with the one given and the one there now, kept through `relink` and `emit`; unknown with no record |
| 70-75 | `test_the_question_and_its_answers_are_public` | the names a program imports, and the fields in their order |
| 76-88 | `test_four_names_programs_took_from_wrote_before_there_was_a_public_call_stand` | what programs built on 1.7.1 import from `skilltree.wrote` and read in the record is there |
| 89-125 | `HEAD`, `_in_the_page`, `_in_the_list` and `AFTER` | nine changes in a page, four in the manifest; no step, or one of this or of an older SkillTree, after it |
| 126-153 | `test_a_change_of_a_persons_stops_a_build_and_is_kept_by_the_way_on` | each change with each step: `build` refuses and changes nothing, says that it may be an older SkillTree's and how to go on; `--keep-mine-beside` keeps the changed file byte for byte, names it, and writes over nothing else that isn't as SkillTree wrote it |
| 154-166 | `test_the_way_on_opens_no_other_refusal` | a letter in the tree, a page whose skill is gone and `in_place` are refused with it too |
| 167-174 | `test_a_page_with_no_skill_of_its_own_says_where_its_words_go` | the refusal's words for a node with no skill beside the tree |
| 175-192 | `test_a_remark_and_a_version_of_a_persons_outlive_emit_and_unemit` | a remark in the head or beneath the name, and a version, there after `emit`, changed there, and back in the skill after `unemit` |
| 193-202 | `test_a_remark_in_a_tree_with_no_record_is_kept_aside_by_a_build` | the same in a tree an older SkillTree wrote: copied aside, and said |
| 203-212 | `test_what_is_a_remark_and_what_is_text` | a `#` in quotes, in a block scalar or with no space before it is text; a remark beneath a field outlives a new value |

## `tests/test_kept_too.py` — 289 lines

What a person put where SkillTree writes again and nothing told: between the marks of a map, on a node by a `fold`, in a page's version (`mapper.py`, `wrote.py`, `materialize.py`, `cohere.py`).

| lines | what it is | what it proves |
|---|---|---|
| 1-28 | the docstring, the imports, `_skill` and `_told` | a made-up skill; the warnings a call gave |
| 29-37 | `mapped` | a folder with its map written |
| 38-48 | `test_words_between_the_marks_of_a_map_are_kept_and_named` | the file as it was, byte for byte, below `.skilltree-kept`, named by `map --write`; said once |
| 49-54 | `test_a_line_taken_out_of_a_map_counts_too` | a line someone took out is a change |
| 55-63 | `test_a_map_nobody_wrote_in_is_written_again_without_a_word` | a skill added, and an editor's line endings, are nobody's words |
| 64-73 | `test_an_older_map_says_no_sum_and_is_kept_only_where_it_differs` | a map with no sum in it is kept where it says other than the new one, and only there |
| 74-79 | `test_nothing_between_the_marks_is_nothing_to_keep` | two marks a person put into their file take the map, nothing kept |
| 80-92 | `made` | a tree, a skill beside it, and the call that makes the tree anew |
| 93-102 | `test_a_folded_row_the_new_tree_lacks_is_kept_and_named` | the tree's manifest with the row, byte for byte, below `.skilltree-kept`; the row and its node named; said once |
| 103-115 | `test_a_folded_row_the_new_tree_holds_is_no_loss` | the same row, by the same path or another to the same file, is no loss; other words in it are |
| 116-122 | `test_a_row_of_the_built_manifest_taken_out_there_is_nobodys_loss` | a row a person took out of the manifest they build from is not kept for them |
| 123-130 | `test_a_fold_is_remembered_through_the_steps_after_it` | `relink` after `fold` leaves the row known |
| 131-142 | `test_a_record_of_an_older_skilltree_does_not_say_which_rows_were_folded` | every row the new tree lacks is named there, also after a `fold` of this version |
| 143-154 | `test_a_build_refused_leaves_nothing_behind` | a refused build makes no `.skilltree-kept` |
| 155-166 | `test_a_version_someone_wrote_comes_back_by_unemit` | a version written into an emitted page, a number or not, stands in the skill after `unemit` |
| 167-177 | `versioned` | a tree whose node has two versions, a third beside it |
| 178-184 | `_own` | somebody's version in a page |
| 185-192 | `_kept` | every kept copy, one text |
| 193-201 | `test_a_version_someone_wrote_over_skilltrees_number_is_kept_and_named` | by `emit` in both versions and by `fold`; said once |
| 202-208 | `test_a_version_of_the_skill_placed_so_far_is_kept_when_it_becomes_version_1` | an author's `1.4.0`, when a second version is placed |
| 209-216 | `test_placing_touches_no_older_version_and_keeps_nothing_it_does_not_write_over` | no copy where nothing is written over |
| 217-230 | `test_a_map_someone_wrote_in_is_kept_by_a_build_and_named` | one nobody wrote in goes without a word |
| 231-239 | `test_search_finds_no_kept_copy` | the tree is searched, its kept copies are not |
| 240-252 | `test_a_keeping_that_fails_stops_the_step_before_anything_is_moved` | a full disk: every byte as it was |
| 253-269 | `test_a_line_of_yours_among_the_lines_skilltree_writes_is_kept_and_named` | a row added to the table, a breadcrumb in other words |
| 270-277 | `test_walkable_asks_what_validate_asks` | on a whole tree and on a broken one |
| 278-289 | `test_in_a_tree_with_no_record_a_row_and_a_breadcrumb_under_a_name_of_yours_are_kept` | an older SkillTree's tree; its own older words are nobody's |

## `tests/test_as_promised.py` — 337 lines

| lines | what it is | what it proves |
|---|---|---|
| 1-50 | docstring, imports and helpers | `_shop`, a folder of three skills with a letter; `_sums`, the sum of every file; `_run`, the command as typed |
| 51-59 | `test_a_project_renamed_since_is_put_back_whole` | a folder renamed after `emit --root-forest`: `unemit` moves all three back, every sum as before (1.7.4) |
| 60-68 | `test_an_undo_in_a_copy_leaves_the_tree_it_was_copied_from_alone` | the copy is undone, the tree it came from stands |
| 69-78 | `test_every_step_beneath_is_undone_too_after_a_move` | a `place` over an `emit`, the folder renamed: both undone, one after the other |
| 79-86 | `test_a_step_done_from_inside_the_folder_is_undone_from_anywhere` | `emit .` from within, `unemit` from elsewhere |
| 87-100 | `test_where_the_way_back_is_not_sure_nothing_is_touched_and_the_record_stays` | a path of the journal that leads out of the tree: refused by name, nothing changed, the journal kept |
| 101-109 | `test_two_skills_of_one_name_are_told_with_both_folders` | `same_name`, exit 1 |
| 110-120 | `test_one_name_in_two_folders_of_skills_or_in_two_versions_is_no_finding` | nor one skill reached from two places |
| 121-135 | `test_of_a_skill_gone_the_answer_says_how_its_place_is_taken_out_and_that_way_works` | the detail names it, and the page's lines give a mask both checks pass |
| 136-150 | `test_a_description_changed_since_is_named_until_the_mask_takes_it_over` | `stale_description` with the new words, gone once the node has them |
| 151-162 | `test_words_somebody_gave_a_place_are_no_drift` | a description given by `place` or in Python stands, until the skill's own changes |
| 163-183 | `test_a_mask_of_an_older_skilltree_is_asked_nothing_it_cannot_answer` | a node without the sum gives no finding |
| 184-190 | `test_a_page_of_a_mask_names_one_way_into_a_place` | no `Read` and no `SKILL.md` on the page of any place, the Skill call on each |
| 191-200 | `test_a_page_of_a_mask_names_all_that_lies_below` | two steps down is named; where one step is all, it stands once |
| 201-211 | `test_a_tree_written_where_it_stands_tells_whole_paths_and_keeps_them` | `export`, `build` and `emit --root-forest`, and an `emit` after |
| 212-221 | `test_relink_makes_it_ready_to_be_copied_and_brings_it_right_in_its_new_place` | portable, moved, valid; then whole again |
| 222-226 | `_whole_lines` | the lines of an answer that speak of this computer's folders |
| 227-246 | `test_whoever_writes_a_tree_with_whole_paths_is_told_last_what_to_do_before_it_goes_online` | `export`, `build` and `emit --root-forest`, a name with a space, one skill alone, a path typed the long way round: the last line, whose command run as it stands leaves the folder's path in no file but the journal it names; the library's report holds the sentence, or None (1.7.5) |
| 247-252 | `test_a_tree_without_whole_paths_is_told_nothing` | `emit` and `relink` on a relative tree |
| 253-270 | `test_pack_says_in_a_sentence_which_version_is_not_there_and_what_to_do` | a tree `build` wrote from one with two versions: one line, exit 1, nothing made; both ways it names lead to a plugin (1.7.5) |
| 271-284 | `_catted` | `CATS`, the three ways a hand writes it; every breadcrumb of a tree turned into one, a person's words around it |
| 285-307 | `test_a_cat_breadcrumb_is_refused_and_the_remedy_named_makes_the_tree_valid_with_every_word_kept` | three spellings, relative and whole paths: refused, the named `relink` run, valid, and but for the person's words each page is the one it was, by its sum |
| 308-316 | `test_emit_too_writes_a_cat_breadcrumb_as_read_and_keeps_the_form_of_the_paths` | one line for the child, whole as before |
| 317-328 | `test_a_sentence_with_cat_in_it_a_fenced_line_and_a_read_beside_it_are_no_fault` | valid, and `relink` changes nothing |
| 329-337 | `test_the_position_hook_finds_the_command_in_the_pages_environment` | the line in `hooks.json` run by `sh`: found in `~/skilltree-env/bin`, and silent where it is nowhere |

## `tests/test_final.py` — 170 lines

| lines | what it is | what it proves |
|---|---|---|
| 1-64 | docstring, imports, `FINAL`, `COMMANDS`, `NAMES` | the sentence, and the closed lists |
| 65-75 | `reaches` | what a module's text imports beside Python's own |
| 76-84 | `asked_for` | what a page has somebody install |
| 85-91 | `test_no_line_of_it_reaches_for_another_program` | the package imports Python's own and `click`, the mod Claude Code's; a made-up line that imports another is seen |
| 92-97 | `test_an_install_brings_click_and_nothing_else` | the requirements in the build file, and none in the plugin's |
| 98-106 | `test_no_step_of_its_pages_asks_for_another_thing` | every install line of the README, the design and the plugin's skill names SkillTree, or the catalogue its plugin is listed in |
| 107-112 | `refused` | what is said of a list that is not the whole one |
| 113-117 | `spelt` | a command's arguments and options as one types them |
| 118-140 | `test_one_command_one_option_or_one_public_name_more_is_refused` | `COMMANDS` and `NAMES` are the whole of it: each command with its arguments and options; one more of any is refused with the sentence of `DESIGN.md` §10, one gone is named |
| 141-170 | `test_a_kind_from_outside_comes_in_is_shown_is_checked_and_goes_with_no_line_of_skilltree_changed` | a package made up on the spot: `detectors` lists it, a node's page shows its row, `validate` says no by its check, and without it the row stays with a warning; every source file's sum as before |
