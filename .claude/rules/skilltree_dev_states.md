# skilltree — DEV BOARD

<docsys kind="states" role="instance"/>

TRIGGER:[work in `base/skilltree`] · N tables, one per workflow type · their states are stated once in
`22-seq-release-skilltree.md` · prose → `../../DESIGN.md`, each row's detail by its pointer.

## THE VERSIONS

Phases: DESIGNED · BUILT · SEEN WORKING · RELEASED (`22-seq-release-skilltree.md`). The README's roadmap reads RELEASED.

| version | what it holds | DESIGNED | BUILT | SEEN WORKING | RELEASED |
|---|---|:-:|:-:|:-:|:-:|
| 0.1.0 | the tree and its gate — `design/the-versions.md` 0.1.0 | ● | ● | | ● |
| 0.2.0 | map and search in one product — 0.2.0 | ● | ● | | ● |
| 0.3.0 | rows on a node — 0.3.0 | ● | ● | | ● |
| 0.4.0 | portable trees — 0.4.0 | ● | ● | | ● |
| 0.4.1 | the install line — 0.4.1 | ● | ● | | ● |
| 0.4.2 | the design and its face — 0.4.2 | ● | ● | | ● |
| 0.5.0 | detectors — 0.5.0 | ● | ● | | ● |
| 0.6.0 | the checks made true — 0.6.0 | ● | ● | | ● |
| 0.7.0 | versioned skills — 0.7.0 | ● | ● | | ● |
| 0.8.0 | adapters for other coding agents — 0.8.0 | ● | ● | | ● |
| 1.0.0 | the positional map — 1.0.0 | ● | ● | | ● |
| 1.1.0 | the skill as a type — 1.1.0 | ● | ● | ● | ● |
| 1.1.1 | a README to start from — 1.1.1 | ● | ● | ● | ● |
| 1.1.2 | what a re-read of 1.1.1 found — 1.1.2 | ● | ● | ● | ● |
| 1.2.0 | detectors read once — 1.2.0 | ● | ● | ● | ● |
| 1.3.0 | the tree in place: the mask, shown by the plugin's mod — 1.3.0 · `design/the-mask.md` | ● | ● | ● | ● |
| 1.4.0 | the Claude Code plugin detector, and every gap the reviews of 1.3.0 found — 1.4.0 · `design/surfacing-and-rows.md` | ● | ● | ● | ● |

## THE GAPS

Phases: FOUND · FIXED · PROVEN (`22-seq-release-skilltree.md`). Each row names its design section and the version
that closes it.

| gap | FOUND | FIXED | PROVEN |
|---|:-:|:-:|:-:|
| `emit` and `fold` wrote a coordinate-prefixed description unquoted, which a strict YAML parser rejects — §2 · 0.4.2 | ● | ● | ● |
| `skilltree search` found nothing on a tree (its skills sit under `.claude/`) or under a hidden ancestor — §5 · 0.4.2 | ● | ● | ● |
| `search` raised on a query holding `"`, `NOT`, `AND`, `***` or no word — §5 · 0.4.2 | ● | ● | ● |
| the folder carried a GitHub workflow (`.github/workflows/test.yml`), a hosted runner running our tests — §8 · §9 · 0.4.2 | ● | ● | ● |
| comments, docstrings, messages and test names said `cat`-breadcrumbs, named a `--root` flag that does not exist, carried dates, plan tags and history words, and claimed unbuilt, shipped or other projects' things; the version fallback read a stale literal — §2 · §3 · §9 · 0.4.2 | ● | ● | ● |
| the site said "56 tests passing", described an older roadmap, and its script read the retired roadmap files and cut wrapped changelog lines — §9 · 0.4.2 | ● | ● | ● |
| the plugin credits the author under a different name from the package and the papers — §9 · 0.4.2 | ● | ● | ● |
| the publisher's entry names no README template, and the folder's README links the deleted roadmap files — §9 · 0.4.2 | ● | ● | ● |
| `tome.py`, `fold`, `tome_table`, `_check_tome`, `TOME_HEADING` and the model's `frameworks` field carry the words of a program built on SkillTree, in the code and its docstrings — §4 · §10 · 0.5.0 | ● | ● | ● |
| `exchange validate` prints its errors and exits 0; closed by `exchange.py` leaving SkillTree — §6 · 0.5.0 | ● | ● | ● |
| the row operation stores a row's path absolute unless `--relative` is passed — §4 · 0.5.0 | ● | ● | ● |
| a YAML exchange manifest needs PyYAML, which the package does not declare; closed by `exchange.py` leaving SkillTree — §6 · 0.5.0 | ● | ● | ● |
| `cohere` names `extra_node` and never reports a node the manifest lacks — §3 · 0.6.0 | ● | ● | ● |
| `emit` giving an uncoordinated tree its coordinates leaves the old skill folders behind as strays — §3 · 0.6.0 | ● | ● | ● |
| `cohere.py` and `search.py` each parse a `<coord>-<name>` identity with a pattern of their own — §2 · 0.6.0 | ● | ● | ● |
| the notice's remedy is `emit` in place only, wrong where the skills folder is a read-only release — §3 · 0.6.0 | ● | ● | ● |
| `exchange.py`, `reports.py`, `registry.py`, `federation.py` and `marketplace.py` hold what the papers give to a later layer or do not name; they leave SkillTree — §6 · 0.5.0 | ● | ● | ● |
| the federation's parent check passes any parent whose name holds `github`; closed by `federation.py` leaving SkillTree — §6 · 0.5.0 | ● | ● | ● |
| `search.py` names GlyphSteer and reads a `glyphs` field, the words of a system built on SkillTree — §5 · §10 · 0.5.0 | ● | ● | ● |
| the plugin's skill and the command's help say `fold` binds a framework into a volume's tome table — §4 · §9 · 0.5.0 | ● | ● | ● |
| a detector's check is handed the node's folder while a row's path is relative to the node's skill folder, so a check cannot find its row's target without searching — §4 · 0.6.0 | ● | ● | ● |
| `discover` never asks a detector about a folder that carries its own `.claude/skills` (it is read as a node), so a kind that lives in such folders, an AIOS among them, is found only when added by name — §4 · 0.6.0 | ● | ● | ● |
| `map --write` writes a `CLAUDE.md` into any folder it is given, a loaded skills folder too — §5 · 0.6.0 | ● | ● | ● |
| the command line and `demo` have no test — §8 · 0.6.0 | ● | ● | ● |
| the stylesheet holds rules no page uses (the GlyphSteer band, the proof grid, the section heads, the last call, `.btn-gold`, `.legacy`, `.bb`) and none for `checklist` and `cta-band`, which the home page uses — §9 · 0.6.0 | ● | ● | ● |
| `emit`, `cohere`, `relink`, `validate`, `materialize`, `rows` and `forest` hardcoded `.claude/skills` instead of using `node_skills_dir`, causing `emit --root-forest` on a user-level `.claude` folder to nest `.claude/.claude/skills` — §2 · §3 · 0.6.0 | ● | ● | ● |
| maps left after their node moved, placements called present while dangling, relative map paths through links, a hook that wrote before it showed, form flips, two trees' links overwritten, the ledger lost on rebuild, names past 64, maps read as hits — §13 · §4 · 1.0.0 | ● | ● | ● |
| the source distribution left out `CHANGELOG.md` and `assets/header.svg`, which the README links to, so its long description's links resolved to nothing inside it — §9 · 1.1.0 | ● | ● | ● |
| a search hit's `version` is SkillTree's version — 1 for a skill whose frontmatter holds an author's release number, where 1.0.0 read its leading digits — and the design does not say what a hit's `version` gives a caller (the review of pull request 2921) — §5 · 1.1.2 | ● | ● | ● |
| the plugin's root carries the project's `CLAUDE.md`, which an install copies into the plugin (measured: `skilltree@sancrev-marketplace` 1.1.0's installed copy holds it), where a plugin's root carries none — §9 · §1 · 1.1.2, by scalable-publishing 2.0.2 | ● | ● | ● |
| `skilltree tree` prints `(skill)` for every node of a materialized tree, its `sc` root and `cor` branches among them, because `discover` gives each node the kind `skill` and never reads the manifest's kinds (a fresh run on Sonnet and on Haiku, 1.1.1) — §3 · §7 · 1.1.2 | ● | ● | ● |
| `design/CLAUDE.md` names `the-versions.md` as every version from 0.1.0 to 1.1.0, where the page holds 1.1.1 (the review of pull request 2936) — §9 · 1.1.2 | ● | ● | ● |
| FIRST USE's `search … --scope 0.1` finds nothing on the tree its own `emit --root-forest` builds, which numbers the skills by name, so the skill the line means lands elsewhere (the review of pull request 2936) — the README's FIRST USE · 1.1.2 | ● | ● | ● |
| `detectors()` reads every installed package's entry points on each call, once per folder `discover` reads and per row `validate` checks (105 of 110 s of ChainCompiler's adoption of the monorepo root); a cache needs a refresh name, a minor version — §4 · 1.2.0 | ● | ● | ● |
| `emit --root-forest` on a folder of one skill says `emitted 1 node(s) under 0-x (synthesized root)` while the skill itself is the root, a tree of one (the README's seventh reading, 1.1.2) — §3 · 1.2.0 | ● | ● | ● |
| `SkillTree.load` on a `skilltree.json` that is JSON but holds no `skilltree` key raises an uncaught `KeyError`, so `tree`, `cohere` and `validate` exit 1 with a traceback where a refusal naming the file belongs (the review of pull request 2940) — §3 · 1.2.0 | ● | ● | ● |
| `design/the-public-face.md` names the versions changing its files only up to 1.1.1, and `design/the-versions.md`'s 1.1.2 "At its end" sentence repeats its clauses and does not parse — 1.2.0 | ● | ● | ● |
| the plugin skill's description lists `discover`, which its command table has no row for, and leaves out `tree`, `relink` and `notify`, which have rows (the 1.2.0 pages reader) — §9 · 1.3.0 | ● | ● | ● |
| the plugin skill's setup line, `skilltree --help … || pip install agent-skilltree`, says nothing of Python 3.11 or of a Python that refuses a system-wide install, which FIRST USE says (the 1.2.0 pages reader) — §9 · 1.3.0 | ● | ● | ● |
| the plugin skill's command table has no row for `discover`, `build` or `demo`, while §9 says its body names every command (the 1.2.0 pages reader) — §9 · 1.3.0 | ● | ● | ● |
| a `skilltree.json` that is not JSON makes `tree`, `cohere` and `validate` print a `json.JSONDecodeError` traceback, where a refusal naming the file belongs (the review of pull request 2951) — §3 · 1.4.0 | ● | ● | ● |
| a manifest whose `skilltree` value is not a mapping (`{"skilltree": 5}`) raises an `AttributeError` traceback from `from_manifest`, past the keyless guard's own boundary (the review of pull request 2951) — §3 · 1.4.0 | ● | ● | ● |
| `refresh_detectors()` drops the held read's load failures but not a row refused for its name, so `load_errors()` still names it and `skilltree detectors` keeps exiting 1 (the review of pull request 2951) — §4 · 1.4.0 | ● | ● | ● |
| a manifest row with no `skill_path` (a row of an older shape: `chapter_path`, `skills`) makes `emit` raise `KeyError: 'skill_path'` from `rows_table`, where a refusal naming the row and its node belongs (the CI's tome gate on pull request 2954) — §3 · §4 · 1.4.0 | ● | ● | ● |
| `fold` writes the manifest before it regenerates the node's page, so a page that fails (the row above) leaves a row the page lacks and `validate` refusing the tree; the manifest is to be written only once the page is — §4 · 1.4.0 | ● | ● | ● |
| `position.py`'s `sections()` reads the entry points on every call (every map written), the cost class 1.2.0 closed for `detectors()` (the sprint review's second C6 reader) — §4 · 1.4.0 | ● | ● | ● |
| the term registry `design/terms.md` holds only the mask; the terms SkillTree owns from before — coordinate, breadcrumb, node, kind, bare forest, the notice, the positional map — are defined across its pages, not once there — §2 · §3 · 1.3.0 | ● | ● | ● |
| 1.3.0's stage does not say which folder a detector's check is handed for a mask's node (the folder form hands the node's folder, which a row's path resolves from) nor a map section's tree root in a mask — §4 · §13 · §14 · 1.3.0 | ● | ● | ● |
| the mask's page said Claude Code lists a nested folder's skill as `<folder>:<name>`, where it lists it by its plain name (`workspace/proofs/1.3.0/05-nested-names`), and the mod read no prefixed name whole — §14 · 1.3.0 | ● | ● | ● |
| on a mask, `cohere` said "the breadcrumbs agree" and `validate` "every breadcrumb resolves", where a mask has pointers (`workspace/proofs/1.3.0/06-the-readme-reading`) — §7 · §14 · 1.3.0 | ● | ● | ● |
| `mask` rooted a folder whose own skills sit beside folders of skills at its first own skill, `--name` naming nothing, where the owner ruled one root over all, named by the folder or `--name` (`workspace/proofs/1.3.0/08-the-rulings`) — §14 · 1.3.0 | ● | ● | ● |
| `export` left a row's target where it was, the export pointing back at it, where the owner ruled it travels with the export (`workspace/proofs/1.3.0/08-the-rulings`) — §14 · 1.3.0 | ● | ● | ● |
| the plugin found no mask inside a project's `.claude` unless its settings named it, where the owner ruled it looks inside each folder's `.claude` (`workspace/proofs/1.3.0/08-the-rulings`) — §14 · 1.3.0 | ● | ● | ● |
| `mask` wrote a mask beside a `skilltree.json`, the folder then two shapes of one set of skills (the review of pull request 2961, `workspace/proofs/1.3.0/09-the-review`) — §14 · 1.3.0 | ● | ● | ● |
| the design, FIRST USE and the plugin skill said a folder below a masked one becomes one branch, nesting kept, where its skills are branches of the root (the review of pull request 2961, `09-the-review`) — §14 · 1.3.0 | ● | ● | ● |
| `enter` on a version identity renders a map naming the newest version as where the agent is (the review of pull request 2961) — §13 · §14 · 1.4.0 | ● | ● | ● |
| `fold` on a mask selects its node by name or address, not by identity as `place` does (the review of pull request 2961) — §4 · §14 · 1.4.0 | ● | ● | ● |
| `mask()`'s docstring still says the folders below keep their nesting, where a folder of several skills adds each as a branch of the root (the review of pull request 2961's merged tip) — §14 · 1.4.0 | ● | ● | ● |
| `mask` refusing a folder below a tree in folders names `skilltree tree <folder>`, which shows that folder's subtree, not the tree that covers it (the review of pull request 2961's merged tip) — §14 · 1.4.0 | ● | ● | ● |
| `discover` on a tree named by a relative path hands a detector that folder relative and reads a relative row path from it, so a row naming the folder it was given points at `<folder>/<folder>` and `validate` refuses the tree (`workspace/proofs/1.4.0/03-the-release-checks`) — §4 · 1.4.0 | ● | ● | ● |
| `build` and `export` on a row with no `skill_path` print a traceback, `build` after removing its target; `enter` on a version names it, with its description, only in the map's header (`workspace/proofs/1.4.0/06-the-review`) — §4 · §13 · 1.4.0 | ● | ● | ● |
| a plugin's `description` that is not text, a node's path or a row's `skill_path` that is not text, each a traceback; `2 bin entrys`; `skilltree detectors` silent with none registered (`workspace/proofs/1.4.0/07-the-second-review`) — §4 · §2 · 1.4.0 | ● | ● | ● |
| the plugin detector claimed a plugin folder keeping skills of its own, and its skills left the tree unseen; `plugin` skipped a kind given as a mapping; `save` raised on a row's path that is not text (`workspace/proofs/1.4.0/08-the-third-review`) — §4 · §2 · 1.4.0 | ● | ● | ● |
| `skilltree plugin` named a part by `.get` on whatever was not text, `findings` read the report's lists as given, and a report naming no parts and no error gave no warning (`workspace/proofs/1.4.0/09-the-fourth-review`) — §4 · 1.4.0 | ● | ● | ● |
| `rows_table` wrote a row's name raw, so a name that is not text or no name ended `emit` and `build` in a traceback, where `validate` refused it in a line (`workspace/proofs/1.4.0/10-the-fifth-review`) — §2 · §4 · 1.4.0 | ● | ● | ● |
| `emit --root-forest` on a folder holding skill folders directly says it emitted a tree and moves nothing (`cohere` then coherent), and on a `.claude/skills` folder nests a root inside it (1.4.0's twelfth README reading) — §3 · the next version | ● | | |
| `cohere` on a skills folder names `skilltree mask <that folder>` as its remedy, which refuses it: "holds no skill to mask" (1.4.0's twelfth README reading) — §3 · §14 · the next version | ● | | |
| FIRST USE never says a skills folder is no argument to `mask`, `cohere` or `emit`, and the library list, read as complete, names 49 of `skilltree.__all__`'s 69 names (1.4.0's twelfth README reading) — FIRST USE · ITS INTERFACE · the next version | ● | | |
| `validate` reports a row whose name is not one path segment twice: the error, and a warning that its table row is undeclared, the raw name compared with the table's text (the final review of pull request 2986) — §2 · the next version | ● | | |
| `mask` roots a folder whose skills are links (an AIOS kept as releases) at its first own skill, `--name` naming nothing: it compares that skill's folder and the skills folder each resolved through its links (`workspace/prototypes/setup-dashboard/`) — §14 · 1.4.0 | ● | ● | ● |

## OPEN

Phases: RAISED · PUT · RULED · CLEARED. Questions only the owner can answer.

| question | RAISED | PUT | RULED | CLEARED |
|---|:-:|:-:|:-:|:-:|
| The two papers: kept in the folder as part of its program text (`DESIGN.md` §9) | ● | ● | ● | ● |
| The roadmap files: ROADMAP.md, roadmap.json and the roadmap picture deleted, the site's data generated from the design (§9) | ● | ● | ● | ● |
| Do named row tables with `add_row`, the 0.3.0 names kept as aliases, stand as 0.5.0 (`design/the-versions.md` 0.5.0)? | ● | ● | ● | ● |
| Do `registry.py`, `federation.py` and `marketplace.py` leave in 0.6.0, or sooner (`DESIGN.md` §6)? | ● | ● | ● | ● |
| Is what SkillTree detects beyond a skill added by detectors plugged into it, in place of a fork of it (`DESIGN.md` §4)? | ● | ● | ● | ● |
| Do the exchange and the reports queue, which the papers do not name, stay in SkillTree or leave with the rows (`design/the-versions.md` 0.5.0)? | ● | ● | ● | ● |
| At 1.0.0, does SkillTree's positional map show the zones of a layer built on it, or stand on its own (`design/the-versions.md` 1.0.0)? | ● | ● | ● | ● |
| At 1.1.0, does `search` read a multi-line description whole through the skill type, changing which hits 33 corpus searches return, or keep 1.0.0's first-line reading so the hits stay the same (`design/the-versions.md` 1.1.0)? | ● | ● | ● | ● |
| At 1.3.0, is a mask's file named `skilltree.json` (the term's own sentence), which five readers built on SkillTree take as a tree written in folders, or a name of its own they never read (`design/the-mask.md`, The mask on disk)? | ● | ● | ● | ● |
| A mask over a folder whose own skills sit beside folders of skills below it is rooted, as `discover` reads it, at its first own skill, and `--name` names nothing: is that the root, or one made over them all, named by the folder or `--name` (`design/the-mask.md`)? | ● | ● | ● | ● |
| `export` copies every skill, but leaves a row's target (a file a detector found, not a skill) where it is, pointed at from the export: does a row's target travel with the export (`design/the-mask.md`, Every command)? | ● | ● | ● | ● |
| A mask made over a project's `.claude` folder itself is written inside it, where the plugin finds it only when its `masks` setting names it (a user's own `~/.claude` excepted): should the plugin also look inside each folder's `.claude` (`design/the-mask.md`)? | ● | ● | ● | ● |
