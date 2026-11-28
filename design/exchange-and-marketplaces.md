# Many trees — exchanges, the registry, federation, the reports queue

REFERENCE DETAIL — READ when its topic is the active task; NOT deprecated, NOT skippable

Details `DESIGN.md` §6. The versions that change these files are in `the-versions.md`: 0.4.2 (the exchange master's
frontmatter through `materialize._front`), 0.6.0 (the one registry, the parent check by name, PyYAML declared for YAML
exchange manifests, the exchange check failing on an error).

## The design of this group

**An exchange** (`exchange.py`) holds several trees in one repository: its manifest names each member's tree manifest
and the master's name; building writes each member with `materialize` under `trees/<name>/` and a master skill whose
breadcrumbs lead to each member's root, portable unless localized, and a lock file naming each root; validating runs
the tree gate on each member and checks the master's frontmatter and that each member's root has a breadcrumb that
resolves.

**The registry** (`registry.py`) is a marketplace's data, never code it runs: a `registry.json` with a name, a parent
(null at the root) and entries, each with a name, a kind, a repository, a manifest path, a version, a trust and its
provenance. `validate_registry` checks that shape; `validate_contribution` compares a pull request's registry with its
base and refuses what only a maintainer may do; `promote` is that maintainer's act, recording who and when; `search`
reads entries above a trust floor. **Federation** (`federation.py`) treats an entry of kind `registry` as a child
marketplace: `walk_federation` nests the tree of registries through a resolver, `flatten_federation` lists every leaf
entry with the path of registries it came through, `validate_federation` checks each child's schema, cycles and that
each child names its parent, and `register_child` adds a child link, unverified. The local publish list
(`marketplace.py`) — `publish` with an upsert by name and a notify hook fired for a public entry, `search`, and a
notifier that appends to a log — is the earliest form of the same registry, and folds into it.

**The reports queue** (`reports.py`) is a JSON file of reports, each with an id, a kind (`missed_skill` or
`expected_not_used`), who filed it, when, its status and its fields; `list_reports` filters by kind and status,
`summary` counts the open ones by kind, and `resolve` closes one with its resolution, who and when. The file defaults to
`~/.claude/skill-reports.json` and every function takes another path.

## `src/skilltree/exchange.py` — 123 lines

Imported by `__init__.py` and the command line's `exchange` group. It imports materialize, the model and validate.

| lines | what it is | what it does | called by | calls |
|---|---|---|---|---|
| 1-18 | the module's docstring | the exchange manifest's shape and what build and validate do | — | — |
| 19-30 | imports | materialize (the one frontmatter writer among it), the model, validate's patterns and gate | — | — |
| 31-44 | `Member` and `Exchange` | a member (name, manifest); the exchange (name, master, members, the folder the manifest paths resolve against) | the functions below | — |
| 45-60 | `load_exchange` | reads a JSON manifest, or a YAML one through PyYAML | `cli exchange_build`, `cli exchange_validate`, the tests | `json`, `yaml` |
| 61-92 | `build` | every member materialized, the master's skill with its breadcrumbs, the lock file | `cli exchange_build`, the tests | `SkillTree.load`, `materialize`, `node_skill_md`, `crumb_path`, `materialize._front` |
| 93-120 | `validate` | each member through the tree gate; the master's presence, frontmatter and breadcrumbs | `is_valid`, the command line, the tests | `validate.validate`, `_has_frontmatter`, `_CRUMB_RE` |
| 121-123 | `is_valid` | true when no finding is an error | the tests | `validate` |

## `src/skilltree/federation.py` — 109 lines

Imported by `__init__.py`; called by its tests. ChainCompiler's design names it as how its marketplaces federate.

| lines | what it is | what it does | called by | calls |
|---|---|---|---|---|
| 1-10 | the module's docstring | federation as a walk over child registries, the resolver pluggable | — | — |
| 11-21 | imports and `Resolver` | the resolver's type: an entry to a registry or none | — | — |
| 22-31 | `local_resolver` | a resolver from a map of names to registries or registry files | the tests | `load_registry` |
| 32-35 | `_children` | a registry's child-registry entries | the walkers | — |
| 36-57 | `walk_federation` | the nested tree of registries, a cycle marked, an unresolved child marked | `flatten_federation`, the tests | `_children`, the resolver |
| 58-72 | `flatten_federation` | every leaf entry, tagged with its path of registries | the tests | `walk_federation` |
| 73-95 | `validate_federation` | each registry's schema, cycles, unresolved children and each child's parent name | the tests | `validate_registry`, the resolver |
| 96-109 | `register_child` | appends an unverified child-registry entry with provenance | callers of the library | `load_registry` |

## `src/skilltree/registry.py` — 120 lines

Imported by `__init__.py` and `federation.py`.

| lines | what it is | what it does | called by | calls |
|---|---|---|---|---|
| 1-13 | the module's docstring | the registry as data, the contribution gate, the maintainer's promotion | — | — |
| 14-25 | imports and constants | the entry kinds, the trust levels, the required fields | the functions below | — |
| 26-36 | `Entry` | one entry | `promote` | — |
| 37-44 | `load_registry` and `_by_name` | reads a registry; its entries by name | every function | `json` |
| 45-70 | `validate_registry` | the schema: a name, a parent, a list of entries, each with its required fields, a known kind and trust, no name twice | `validate_contribution`, `validate_federation`, the tests | — |
| 71-94 | `validate_contribution` | the pull request's gate: valid schema, same name and parent, new entries unverified with provenance, no entry removed, no trust changed | the tests, a marketplace repository's check | `validate_registry`, `_by_name` |
| 95-111 | `promote` | raises an entry's trust, recording who and when | the tests | `load_registry` |
| 112-120 | `search` | entries at or above a trust floor, filtered by name | the tests | `load_registry` |

## `src/skilltree/marketplace.py` — 86 lines

Not re-exported by `__init__.py`; imported by its tests.

| lines | what it is | what it does | called by | calls |
|---|---|---|---|---|
| 1-10 | the module's docstring | a local publish list, and the notify hook a hosted service plugs into | — | — |
| 11-20 | imports and `KINDS` | the kinds it lists: skill, tree, exchange | `publish` | — |
| 21-31 | `Entry` | one published entry, with its public flag, time and tags | `publish`, `log_notify` | — |
| 32-40 | `_load` and `_save` | the list's JSON file | `publish`, `search` | `json` |
| 41-67 | `publish` | adds or replaces an entry by name and fires the hook when it is public | the tests | `_load`, `_save` |
| 68-77 | `search` | entries by name or tag, public only when asked | the tests | `_load` |
| 78-86 | `log_notify` | a hook that appends each public entry to a log file | the tests | — |

## `src/skilltree/reports.py` — 95 lines

Imported by `__init__.py` and the command line's `report-missed`, `mark-problem` and `reports`.

| lines | what it is | what it does | called by | calls |
|---|---|---|---|---|
| 1-14 | the module's docstring | the observe-then-improve queue and its two kinds | — | — |
| 15-23 | imports and `DEFAULT_REPORTS` | the default file under the user's `.claude` | the command line | — |
| 24-36 | `_now`, `_load`, `_save` | the time stamp and the file | every function | `json` |
| 37-47 | `file_report` | appends a report with the next id, open | `report_missed`, `mark_problem` | `_load`, `_save` |
| 48-54 | `report_missed` | a needed skill that did not exist | `cli report_missed_cmd`, the tests | `file_report` |
| 55-61 | `mark_problem` | a skill that should have been used and was not | `cli mark_problem_cmd`, the tests | `file_report` |
| 62-71 | `list_reports` | reports by kind and status, open by default | `cli reports_cmd`, the tests | `_load` |
| 72-80 | `summary` | the counts, open by kind | `cli reports_cmd`, the tests | `_load` |
| 81-95 | `resolve` | closes a report with its resolution | the tests, an improver | `_load`, `_save` |
