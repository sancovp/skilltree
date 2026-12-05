# The versions — each a design of its own

REFERENCE DETAIL — READ when its topic is the active task; NOT deprecated, NOT skippable

Details `DESIGN.md` ITS VERSIONS and §11. Each version is the highest version of the design reachable at its time:
what SkillTree is at its end, what changes in which files, and what proves it. Whether a version is designed, built or
released is the board's THE VERSIONS; every gap a version closes is a row of the board's THE GAPS. A version is built
and released by `.claude/rules/22-seq-release-skilltree.md`. The numbers follow semantic versioning: a patch changes
no interface, a minor version adds one.

## 0.1.0 — the tree and its gate

**At its end:** a tree is written from a manifest as nested folders, each node's skill in its own folder's
`.claude/skills/`, each branch ending with its index summary and its Read breadcrumbs; `validate` refuses a tree a model
could not walk; `discover` reads the tree on disk, `cohere` reports drift from the manifest, `emit` repairs in place and
roots a bare forest by moving skills whole and journaling every move, `unemit` undoes it exactly; `watch` writes the
verdict into one notice; one command line over all of it. **Files:** `model.py`, `materialize.py`, `validate.py`,
`cohere.py`, `forest.py`, `exchange.py`, `registry.py`, `federation.py`, `marketplace.py`, `reports.py`, `cli.py`, the
first tests, the site and its Dev Log. **Proof:** the suite on a real temporary folder, the round trip byte for byte,
and the runtime facts observed by planting a marker skill.

## 0.2.0 — one product

**At its end:** the map and search, two separate tools before, are commands of SkillTree on its own coordinate code: `map`
renders any folder as one addressed `CLAUDE.md`; `search` is one FTS5 engine over a tree or any folder, scoped by a
coordinate; `tree` shows the tree by addresses. The `<coord>-<name>` identity and the breadcrumb line keep their form,
so every tree written before reads the same. **Files:** `mapper.py`, `search.py`, `cli.py`, their tests. **Proof:** the
map's coordinates equal the model's; a scope keeps one branch.

## 0.3.0 — rows on a node

**At its end:** a node can hold pointer rows to skill folders, kept in the manifest and rendered as the node's
generated table by every writer of the node, so a re-cohere regenerates it; one operation adds a row, by name,
rewriting only its node; `project` is the one deployment, progressive or flat, absolute or relative links; the gate
checks the table's round trip. A committed tree whose rows are relative is checked in a fresh checkout by `emit`, then
`validate`. This version's names are `fold` for the operation, `tome.py` for its module, `## Frameworks` for the table
and `frameworks` for the manifest field. **Files:** `model.py` (rows, `tome_table`, `find_node`), `tome.py`,
`forest.py` (`project`), `validate.py` (`_check_tome`), `cohere.py` (the table in the generated tail), `cli.py`
(`fold`, `project`), `tests/test_tome.py`. **Proof:** a row added, added again, refused, regenerated; a tree projected
flat and progressive; a tree with relative rows moved whole; and a table SkillTree wrote parsed by a second, separate
reader of such tables into the same projection.

## 0.4.0 — portable trees

**At its end:** a tree names no machine — each breadcrumb relative to its node's folder, each manifest source relative
to the manifest — and localizes only where it is installed or projected; `relink` switches the two forms; frontmatter
values bare YAML would misread are quoted where `materialize` writes them. **Files:** `model.py` (`crumb_path`, relative
save and load), `materialize.py`, `cohere.py` (`relink`, localized `emit`), `exchange.py`, `forest.py`,
`tests/test_portable.py`. **Proof:** a tree copied elsewhere passes with no step; projecting localizes.

## 0.4.1 — the install line

**At its end:** the README installs `agent-skilltree`, the name `skilltree` on PyPI being another project's.
**Files:** `README.md`, both build files. **Proof:** the published page's line installs this package.

## 0.4.2 — the design and its face

**At its end:** SkillTree has its design — `DESIGN.md` with the README's sections, one section per feature, a page per
group of files accounting for every line, and this page of versions — its board, its architecture map, its release dev
flow and its notes beside the folder. The README is written by the publisher from the design through the `package`
template, with `assets/header.svg` at its head and its roadmap built from ITS VERSIONS and the board; there is one
roadmap, so `ROADMAP.md`, `roadmap.json` and the roadmap picture are gone and the site's `data.json` — and every line
the home page writes about versions — come from the same design, board and changelog. Every comment, docstring,
message and test name says what the code does. The package's version, installed or not, is the build files'. The papers
are kept as program text. And the two faults that make the README's own first use fail are fixed, which changes no
interface: `materialize._front` is the one frontmatter writer — `emit`, `fold` and the exchange builder call it — so
every node a writer produces parses as YAML; and `skilltree search` finds a tree's skills, hidden folders being skipped
only below the folder searched, and reads a quoted description back as its text. Every reader of frontmatter goes through `materialize._read_scalar`, the writer's inverse, so a value whose escapes only YAML reads (another author's `C:\\Users`) comes back as the text inside its quotes, never an error. By the owner's ruling two more join
it: `search._fts_query` passes each word as a quoted FTS5 term, so `"`, `NOT`, `AND`, `OR`, `NEAR`, `***` and an empty
query are answered — a query with no word with no hits — and never raise; and the folder's GitHub workflow is retired,
the suite running in the release flow on our own machine, no hosted runner running anything of ours.

**What changes:** `DESIGN.md` and `design/` (new); `.claude/rules/` (the board, the map, the dev flow); `CHANGELOG.md`
(the release history carried from the README, and this version); `CLAUDE.md` and every folder's scaffold;
`scripts/update_site.py`; `site/data.json`, `site/app.js`, `site/blog.js`, `site/index.html`, `site/style.css`
(wording only); `assets/header.svg` (new); `src/skilltree/` (wording, the version fallback, `cohere.py` and
`exchange.py` through `materialize._front`, `search.py`'s hidden-folder rule and quoted descriptions, `cli.py`'s search
mode, and its quoted query terms); `.github/workflows/test.yml` removed; the tests for the version, the quoting, the
search, any query and the absence of a workflow; `pyproject.toml` and `.claude-plugin/plugin.json` at
0.4.2, the plugin crediting the author as the package does; the publisher's entry for SkillTree naming the `package`
template, this design, the header image and the links; the README written by the generator.

**Proof:** the suite; the design's FIRST USE run on a scratch folder, every command answering as it says; the
wholeness, coverage and read-order checks on the folder, and the reachability check from the design; the board's gate;
`generate_unit_readme.py --check` on the folder answering `README CHECKED`; the site script writing every version, its
output equal to the committed file; a fresh reader, given only the design, answering where any file's lines are and
what they do.

## 0.5.0 — detectors

**At its end:** SkillTree knows one kind of thing, a skill folder, and any package teaches it another by plugging in a
detector. Nothing in the package names a thing built on it (`DESIGN.md` §4 · §10).

- **The detector.** `detect.py` defines it: a `Detector` has a `kind` (its name), `detect(folder)` returning a row or
  nothing, `heading` (its table's heading), `columns` (what a row shows beyond name, purpose and path) and
  `check(row, node_dir)` returning findings, each a plain record with its kind, its level (an error or a warning, the
  two severities the notice already writes), the file it is in, what is wrong, why, and the fix. Detectors are found through the entry-point group `skilltree.detectors`,
  and `register(detector)` adds one in a running program; `detectors()` lists them.
- **The rows.** `TreeNode.rows` maps a detector's kind to its rows; the manifest stores them under that kind. A
  manifest's `frameworks` field is read as the rows of the plain kind and written back under the same field, so a
  manifest of 0.3.0 loads and saves unchanged.
- **One path for every kind.** `discover` asks each detector about each folder it reads and puts what it returns on
  the node; `materialize` and coherence's rewrite render one table per kind that has rows; `validate` checks every
  row's path and runs its detector's check; `project`'s flat policy links every row of every kind. A row whose
  detector is not installed is kept, shown and checked for its path, and reported once on its node as of an unknown kind. A kind has one table on a node: its heading and columns are recorded with its rows, columns recorded earlier are kept when a detector names its own, and when the heading changes — a detector arriving for rows added without one — every writer removes the table under the earlier heading before it writes the current one, and the gate refuses a node that carries both. Where two detectors speak for one kind, the first in load order defines it: its heading and columns are the kind's wherever a row of it is written, whichever detector found the row. A row's name is one path segment — it becomes a folder name in a flat projection — so a detector's row, a row added by hand and a row in a manifest are each refused under any other name, and a flat projection links nothing outside its target.
- **One kind, several detectors.** A detector names the kind it speaks for; when two name the same kind, the rows
  are one set, found by the first, and every check of both runs on each row, each finding naming the detector it
  came from.
- **By hand.** `add_row(target, into=, tree_root=, kind=, relative=True)` adds one row; `fold` is `add_row` with the
  plain kind, and the module `tome` imports as `rows`. The command line gains `detectors` and `fold --kind`.
- **What SkillTree ships.** No detector. Its own source names no agent, chapter, volume or tome.
- **Five modules leave.** `exchange.py`, `reports.py`, `registry.py`, `federation.py` and `marketplace.py`, their
  five test files, their names in `__init__.py`, and the commands `exchange build`, `exchange validate`,
  `report-missed`, `mark-problem` and `reports` are removed. The papers, read whole, name exchange and federation as
  a later layer and name no reports queue and no registry, so SkillTree holds none of the five. `pyproject.toml` and
  WHAT IT NEEDS name no PyYAML.
- **Search names no steering system.** `build_index` takes `tagger=` (anything with `code_tags(text)`) and
  `facet_field=` (the frontmatter field it reads), and `search` takes `tagger=` with `facet=`; with neither, no field
  is read and no facet exists. `search.py` names no GlyphSteer and no `glyphs` field, and the hit's key for the
  field's value is `facet_value`. `tests/test_glyph_search.py` becomes a test of a tagger written in the test.

**What changes:** `detect.py` (new), `model.py`, `tome.py` renamed `rows.py` with its alias, `materialize.py`,
`cohere.py`, `validate.py`, `forest.py`, `search.py`, `cli.py`, `__init__.py`, `pyproject.toml`; `exchange.py`,
`reports.py`, `registry.py`, `federation.py`, `marketplace.py` and their five test files removed;
`tests/test_glyph_search.py` renamed `tests/test_facet_search.py`; `tests/test_tome.py` renamed `tests/test_rows.py`, and a new test file for detectors;
the plugin's skill `skills/skilltree/SKILL.md`; their group pages, `design/many-trees.md` removed. **Proof:** a test detector registered both ways
finds its kind in a folder, its rows land on the node, its table is written and regenerated, its check fails a bad
row; two detectors on one tree each see only their own kind; a row of an uninstalled detector is kept and reported; a
manifest of 0.3.0 loads, saves and is equal; and a search of the package's source for the name of anything built on
it finds nothing.

## 0.6.0 — the checks made true

**At its end:** every check SkillTree makes tells the truth, and every default is portable.

- **`extra_node` reported.** `cohere` reports a node folder on disk, with its own `.claude/skills/`, that the manifest
  does not hold.
- **No strays from `emit`.** Giving an uncoordinated tree its coordinates moves each node's skill folder to its new
  identity, journaled, instead of writing a second one beside it.
- **One rule of addressing.** `model.parse_identity` reads `<coord>-<name>` back into its coordinate and name;
  `cohere._parse_ident`, `search._COORD_NAME` and `search._logical` use it.
- **A remedy that fits.** `write_notifications` and the `notify`/`watch` commands take a remedy (`--remedy`, a line the
  notice prints under its findings); the default is `skilltree emit <root>`; an installation whose skills folder is a
  read-only release passes the line that re-makes it in a new release. The plugin's skill says both.
- **The map writes only where it may.** `write_map` refuses a folder that is a platform's loaded skills folder (named
  `skills` inside a `.claude`) and says where to write instead.
- **Every surface tested.** The command line (through click's runner) and `demo` get tests.
- **The stylesheet** keeps only the rules its pages use, and has one for every class they use.

**What changes:** `model.py`, `cohere.py`, `search.py`, `mapper.py`, `cli.py`, `skills/skilltree/SKILL.md`, `site/style.css`,
a test per item, and every group page that covers a changed file. **Proof:** a test per item, each failing on the code
of 0.5.0.

## 0.7.0 — versioned skills

**At its end:** placing a skill again where one of its name is keeps the earlier one as a version: the node's skill
folder is `<identity>-v<N>`, its frontmatter carries `version: N`, the manifest records every version of the node and
which is newest, and the parent's breadcrumb leads to the newest — so descent goes forward to the newest version — while
the older ones stay on disk, reachable by their identities. `search` answers with the newest version of each skill by
default, every version when asked; `cohere` reports a breadcrumb to a version that is not the newest.

**What changes:** `model.py` (a node's versions), `materialize.py`, `cohere.py` (`emit` placing a new version, the
drift kind), `search.py` (newest by default), `validate.py`, `cli.py` (`place`), their tests and pages. **Proof:** a skill
placed twice has two versions on disk, a breadcrumb to the second, a search answering the second, and `unemit` undoing the
placement.

## 0.8.0 — adapters for other coding agents

**At its end:** the same tree is walked under coding agents that load skills differently, each by an adapter that
emulates descent its own way, never by linking the tree in: the filesystem is the weakest substrate that supports a
tree, so each agent needs its own emulation of the edge its platform omits, and that each fails differently — Codex
hides too much, Gemini hides nothing — is the reason, not an exception. The portable foundation is the `SKILL.md` format
and an `.agents/skills/` folder, which the adapters write, and the index summaries, so routing by metadata works
everywhere. **Codex**, which reads skills once from where it starts: its adapter writes the skills of the node the
agent stands at, flattened, into the folder Codex starts from, and to descend restarts Codex at the child's folder.
**Gemini**, which loads the whole tree at once: its adapter writes only the current layer into the folder Gemini reads
and moves it as the agent descends, so the rest stays out — the gate on the eager load that Gemini's own issue #11488
asks for and its platform does not ship.

**What changes:** a new `adapters/` package in `src/skilltree/` (one module per agent, each with its own write and
descend), `cli.py` (`adapt <agent> <root> <target>`), the plugin skill, tests that run each adapter against a recorded
copy of what that agent reads, and a page for the adapters. **Proof:** for each agent, an adapter's output for a node is
exactly that node's layer and its summaries, and descending changes it to the child's.

## 1.0.0 — the positional map

**At its end:** wherever an agent stands in a tree, it is shown, without asking, the map of where it is: every top-level
branch, and every sibling at each level of the path it came down, so the map shifts as it moves. SkillTree writes that map
as a generated skill in the folder the agent is in — its address, its path, the branches around it — rewritten whenever
the agent's position changes, so the map arrives by the same injection that loads a node. And where an installation keeps
every skill in one store and places it into projects, every place is a SkillTree projection recorded in a ledger of
placements, and `cohere` reports a placement gone missing, which `emit` restores.

**What changes:** a new module for the positional map, written by `emit` and by a position hook the plugin installs;
`forest.py` (the ledger of placements); `cohere.py` (the missing placement and its repair); `cli.py`; the plugin skill;
their tests and pages. The map shows only the tree; a layer built above SkillTree — a navigation system with zones of
its own — adds its own section to every map through one plug-in point, an entry-point group as the detectors have, so
SkillTree names no zone and nothing above it. **Proof:** an agent moved through a tree is shown, at each step, the
branches above and around it; a placement removed by hand is reported and restored.

## 1.1.0 — the skill as a type

**At its end:** SkillTree holds its one kind of thing as a type. `Skill` is one skill folder read and written whole:
its folder, `name`, `description`, `version` when versioned, every other frontmatter field kept as written and in its
order — the optional fields Claude Code reads (`allowed-tools`, `model`, `context`, `agent`, `hooks`, `user-invocable`,
`disable-model-invocation`, `argument-hint`) and any field a layer above adds — and its body. `Skill.read(folder)` is
the one reader, `Skill.text()` and `Skill.write(folder)` the one writer, each the inverse of the other: a value written
as a quoted scalar reads back as its text, a field SkillTree does not interpret is carried line for line, so read then
written a skill is byte for byte what it was, and the package still depends on `click` alone. `Skill.problems()` names
what keeps a skill from loading (no `name`, no `description`). Every reader and writer of a `SKILL.md` inside SkillTree
goes through it: the frontmatter writer and `_write_node`'s body strip in `materialize.py`, `_front` and the rewrites in
`cohere.py`, `_has_frontmatter` in `validate.py`, `rows.py`, `_read_skill` in `search.py`, `read_description` in
`mapper.py` for a `SKILL.md`, `adapters/__init__.py` and `position.py`. A tree written by 1.0.0 is read the same and,
emitted again, changes not one byte.

**What changes:** a new module `skill.py` (the type, its reader and writer); `__init__.py` exporting `Skill`; the
modules above, each reading and writing through it and losing its own parsing; the plugin skill's library line; a test
module for the type; every group page covering a changed file, and §2. The library gains one name and loses none, and
no command and no format on disk changes. **Proof:** every `SKILL.md` of a corpus of skills SkillTree did not write
(this machine's skills folder and two other projects' shipped skills, copied) read and written again equals itself
byte for byte, every field kept; a 1.0.0 tree emitted by 1.1.0 is unchanged byte for byte; `search` over the corpus
is unchanged for every skill whose description 1.0.0 read correctly, and every skill whose description 1.0.0 cut off
— indexing its first line, or a bare `|` — is listed in the proof with its old and its new indexed text; each replaced
reader's behaviour pinned by a test that passes on 1.0.0's code and on 1.1.0's; the gate refusing a skill with no `name`
or no `description` through `Skill.problems()`.

## 1.1.1 — a README to start from

**At its end:** a newcomer can start from the README alone. Its FIRST USE says how to install the plugin in Claude
Code — the marketplace that lists it and the plugin's name — and what the plugin brings: the skill that teaches Claude
SkillTree and the position hook; which folder a command is pointed at (the folder that holds a `.claude/skills` folder,
or a `.claude` folder itself); and that the Install line, `pip install agent-skilltree`, installs the command alone. Its
Python example says what each kind of node means (`skill`, `sc`, `cor`, `ac`), and the Marketplace link is named for
what it is, the catalog of its author's plugins, under Links. The plugin's skill says how to build a nested tree from
code — described with `SkillTree` and `TreeNode`, written whole by `materialize` with coordinates, checked by `validate` —
so an agent given only the skill can make a tree in Python as the README's example does. The README is written by the template flow from the design's README
sections, as every README of SkillTree is, and read whole by a fresh reader before the version's pull request.

**What changes:** the design's FIRST USE and ITS VERSIONS; the plugin's skill `skills/skilltree/SKILL.md`, its library
section, and its page `design/the-public-face.md`; the README written again from them; the release flow, which
gains the README's reading among its proofs, before the pull request; both build files at 1.1.1, `CHANGELOG.md` and
the site's data. No code, no command and no format on disk changes. **Proof:** the generated README checked and equal
to the generator's output; each command its FIRST USE names run as written in a clean Claude Code configuration and on
a scratch folder; a fresh reader's verdict, before the pull request, that the README says what the design says and
lacks nothing a newcomer needs to start; a fresh agent on each model that runs it, given only the plugin's skill and
1.1.1 installed, running FIRST USE on a scratch folder and building a nested tree from Python, each step as the skill
says; the publish dry run showing the README the public repository receives.

## 1.1.2 — what a re-read of 1.1.1 found

**At its end:** `skilltree tree` shows each node's kind as the tree's manifest records it: it reads the tree on disk, as
`discover` does, and where the root holds a `skilltree.json` it takes each node's kind from the manifest's node at the
same coordinate, so a materialized tree shows its `sc` root and `cor` branches where `discover`, which reads the folders
alone, says `skill`. FIRST USE's search lines mean what they say on the tree its own `emit --root-forest` builds: the
first ranks every skill and the root and shows each hit's address, the second keeps the ranking to the branch at an
address `tree` printed, which on that tree, every skill one branch of the root, is one skill. The design says what a
search hit's `version` gives a caller: the skill's `version` field when it holds a whole number — the number SkillTree
writes on a version it places (§3) — and 1 otherwise, so an author's release number answers 1 and stays in the skill as
written; which hit is a skill's newest is decided by the `-v<N>` of its identity, never by this field. WHAT IT IS names
Python 3.11, so the requirement stands above the Install section. FIRST USE also says how to install the command where a
Python refuses a system-wide install; that the plugin's skill installs it when it is missing; how to see the plugin
installed — `claude plugin list` showing it enabled, a new session's skills holding `skilltree:skilltree` — and that
`skilltree --version` answers once the command is installed; what a skill folder holds — a `SKILL.md` with a `name` and
a `description`, a skill missing either never loading — and what such a `SKILL.md` looks like; that `~/my-project`
stands for the reader's own folder; to run its commands in order, and to commit or copy the project before `emit`; what
`emit --root-forest` moves, journals and writes — the node folders beside `.claude`, or inside it when a `.claude`
folder is pointed at — what it names the root, that a folder of one skill is a tree of one, rooted at that skill, and
which kinds its tree holds; that search shows the best ten unless `--limit` asks for more; that `cohere` exits 1 while
it finds a drift, and reports the flat pile again after `unemit`; how a user-level `~/.claude` is pointed at; what
Claude Code offers once the tree is made, the root's skill and its map; and to run the Python snippet from an empty
folder in the Python that holds the package, where it prints nothing when the tree is valid. The plugin's skill names
`emit`'s `--name`. And the publisher leaves the folder's scaffold `CLAUDE.md` out of the public repository
(scalable-publishing 2.0.2), so an installed plugin carries no root `CLAUDE.md`.

**What changes:** `cli.py` (`tree_cmd`), its rows in `design/the-cli.md`, a test in `tests/test_cli.py`; the plugin's
skill (its `tree` row and `emit`'s `--name`) and `design/the-public-face.md`; the design's FIRST USE, ITS INTERFACE's `discover`/`tree` row, §5 and ITS VERSIONS; `design/navigation.md`'s `search` row;
`design/CLAUDE.md`; `.claude/rules/design_toc.md`, the table of contents this design owes past five hundred lines; the README written again from them; both build files at 1.1.2, `CHANGELOG.md` and the site's data.
The library's names, every other command and the format on disk are unchanged. **Proof:** the suite, the new test
failing on 1.1.1's code; FIRST USE run as written on a scratch folder of flat skills, every command answering as the
README says; the README read whole by a fresh reader until it names nothing; the publish dry run; after the publish,
the public repository's README read back and its root holding no `CLAUDE.md`.

## 1.2.0 — detectors read once

**At its end:** the installed detectors are found once per process and held: `detectors()` reads the entry points of the
group `skilltree.detectors` the first time it is called and answers from what it holds after that, beside the detectors
`register` adds; one new name, `refresh_detectors()`, drops what it holds so the next call reads the entry points again,
and `load_errors()` names the failures of the read it holds. A program that measures many folders — `discover` once per
folder, `validate` once per row, a viewer measuring a whole root — pays for the entry points once. `SkillTree.load` on a
`skilltree.json` that is JSON but holds no `skilltree` key refuses in words, naming the file, and `tree`, `cohere` and
`validate` exit 1 with that line and no traceback, as §2 and §3 say a missing manifest is refused. `emit --root-forest`
on a folder of one skill, which roots it as a tree of one with no root made, says so, and names no synthesized root. The
1.1.2 stage's sentence is written once, each of its clauses stated a single time, and `the-public-face.md` names 1.1.2's
changes to the plugin's skill (the `tree` row, `emit`'s `--name`) among the versions that change its files.

**What changes:** `detect.py` (the held read, `refresh_detectors`); `__init__.py` exporting it; `model.py`'s `load`,
which raises the model's `ManifestError`, a `ValueError` naming the file, for a manifest with no `skilltree` key;
`validate.py`, turning it into one error; the command group in `cli.py`, turning it into one line and exit 1 for every
command; the report `cohere.emit` gives, whose `synthesized_root` is true only where a root was made, which the `emit`
message reads; the plugin skill's `emit` row; their tests, each failing on 1.1.2; the group pages of every changed
line; DESIGN.md's ITS INTERFACE, §2 and §4; this page's 1.1.2 stage and `the-public-face.md`. The package's names gain
one, `refresh_detectors`, and lose none; the model module gains `ManifestError`; no command and no format on disk
changes.
**Proof:** a counter on the entry-point read shows one read across a `discover` of a tree of many folders and a
`validate` of many rows, and a second read after `refresh_detectors()`; a detector installed after the first call is
found only after `refresh_detectors()`; a `skilltree.json` with no `skilltree` key refused by `tree`, `cohere` and
`validate`, each a line naming the file and exit 1, no traceback; `emit --root-forest` on a folder of one skill printing
no synthesized root; the suite and the release flow's checks.

## 1.3.0 — the tree in place

**At its end:** a tree can be laid over a folder's skills where they are — a [mask](terms.md) — and Claude Code shows
it, with no skill moved, copied, linked or written into (`DESIGN.md` §14, `the-mask.md`). A mask is a file of its own
in the folder, `skilltree-mask.json`, `"form": "mask"` beside its `skilltree` key, each node a pointer to its skill where
it lives; `skilltree mask <folder>` writes the starting mask — one root over the folder's skills, its own and those of
the folders below it, named by the folder or `--name` — which its author or an agent arranges with `place` and the
library, and `unmask` removes it. SkillTree's plugin carries a mod: Claude Code's list of skills is rewritten so every skill a mask
covers is taken out and the mask's top layer stands in its place, the masks found walking up from the session, inside
each folder's `.claude` as well as beside it; a Skill call for a node's identity is answered with
the node's skill, its rows, its children and its positional map; every skill no mask covers is shown as Claude Code shows it, and
without the plugin nothing a mask covers is hidden. A folder of skills no tree covers is a bare forest: `notify` and
`watch` report every one under a folder with `--every`, the remedy line `skilltree mask <folder>` or the installation's
own, and the mod adds the same line under such a folder's skills where Claude Code lists them. Every command works on a
mask (`the-mask.md`, the table), and the folder form stays as the form a tree is shipped in to a reader with no mod,
written from a mask by `export`, every skill and every row's target copied into it, so it is whole wherever it is
moved. A tree of 1.2.0 — a `skilltree.json` — is read and written as before, and that name
means a tree written in folders and nothing else (`DESIGN.md` §2). A program built on SkillTree reaches a mask through the
doors it already uses and is handed what it is handed for a tree in folders: a detector's check gets a row, its path
made absolute, and the folder its node stands for; a map section gets the mask's folder as the tree's root; so nothing
built on SkillTree changes for masks to exist (`the-mask.md`, what a layer built on SkillTree is handed).

**What changes:** a new module `mask.py`; `model.py` (the mask's file `skilltree-mask.json` and the manifest's `form`
key, and a node's `version_srcs`, a pointer per version); `cohere.py` (a mask's drift,
`unmasked_skill`, `--every`, the remedy line `skilltree mask`); `validate.py`, `search.py`, `position.py` and
`adapters/__init__.py`, each reading a mask's nodes from their pointers, `validate.py` handing each row to its
detectors' checks with the folder its node stands for and `position.py` handing each map section the mask's folder; `cli.py` (`mask`, `unmask`, `view`, `enter`,
`export`, `--every` on `notify` and `watch`, and one line refusing a mask on `emit`, `unemit`, `relink`, `project`,
`unproject` and `build`); `__init__.py` exporting `mask`, `unmask`, `covered`, `view`, `enter`, `export` and
`masks_over`; the plugin: the mod's module `hooks/register.ts` beside the position hook in `hooks/hooks.json`, and its
settings in `.claude-plugin/plugin.json`; the plugin's skill, which teaches masking first and the folder form as the
export; `tests/test_mask.py` and the mod's tests; the design's README sections — WHAT IT IS, THE PROBLEM IT SOLVES,
FIRST USE (a mask in place of `emit --root-forest`), ITS INTERFACE, HOW IT WORKS and ITS VERSIONS — and the group page
of every changed file, `the-mask.md` gaining each new file line by line; both build files at 1.3.0, `CHANGELOG.md` and
the site's data. The library gains seven names and loses none; the manifest gains two keys, `form` and a node's `version_srcs`, both
read only in a mask, and the mask is a new file, `skilltree-mask.json`, which no reader of a 1.2.0 tree opens; five
commands are added, one flag is added to two, and six refuse a mask; no format on disk a tree of 1.2.0 uses changes.

**Proof:** first, before any other part is built — the base primitive (rule `00-the-work-loop`, step 0a) — the mod's
two acts in a fresh Claude Code session with the plugin installed: the list of skills replaced by text built from a
mask over a scratch folder, and a Skill call for a node's identity, which no skill folder holds, answered by the mod;
both are known only from Claude Code's mod types until this proof, and a failure of either rewrites this stage before
anything else is built. Then the plugin installed in a clean configuration running both its mod and its position hook;
`mask`, `view` and `enter` on a scratch folder of flat skills, the folder byte for byte what it was before but the one
file `mask` adds, `skilltree-mask.json` (a snapshot of every file and link, before and after), and no command on a mask
writing a `skilltree.json` anywhere; a detector registered in the test, its check run by `validate` on a masked node's
row, handed the row's absolute path and the folder that holds the node's skill folder's `.claude`, and finding the
row's file; a map section registered in the test, handed the mask's folder as the tree's root; a skill renamed by hand reported by `cohere` and refused by `validate`; a
skill added beside the masked ones reported as `unmasked_skill`; `notify --every` over a folder of three projects, one
masked, naming the other two; the mod's line under an unmasked folder's skills; a folder whose own skills sit beside a
folder of skills masked under one root named by the folder, and by `--name` when given; a mask made over a project's
`.claude` found from the project with no setting naming it, and a project and its `.claude` masked once between them;
`export` written and passing `validate` as a folder tree, and, moved away with the masked folder gone, still valid,
every row's target copied into it; a tree of 1.2.0 read, emitted and unchanged; the suite; and a fresh agent, given only the
plugin's skill and 1.3.0 installed, masking a scratch folder of skills, arranging it, and walking it from the list.

## 1.4.0 — the Claude Code plugin detector

**At its end:** SkillTree recognizes a Claude Code plugin itself, so every program built on SkillTree — each of which
ships as a plugin — reads plugins through it and none through a reader of its own (`DESIGN.md` §4, the Claude Code
plugin; `surfacing-and-rows.md`). The detector ships in SkillTree's own package, registered under
`skilltree.detectors`, and speaks for the kind `claude-code-plugin`: a folder holding `.claude-plugin/plugin.json` is
one; its row holds the name and version `plugin.json` gives, the parts by kind that `claude plugin validate <folder>
--json` reports under `provides`, and the line counting them, which its table shows; its check gives each error and warning that report names for the manifest and for each file it read, and leaves out
the plugin directory's submission findings; a manifest the validator refuses gives no `provides`, so the row holds no
parts and the check gives the manifest's errors; with no `claude` command the row holds no parts and the check gives one
warning naming Claude Code as what to install, and a report that names no parts and gives no error to say why gives the
same row and one warning naming `claude update`; never a plugin with no parts; and every value of the report is read
as data of any type, a list or a mapping of another shape passed over and a part or a field that is not text written as
its JSON, so no report makes a traceback. `read_plugin(folder)` reads one plugin with no tree, and `skilltree plugin <folder>` prints it, exit 1 on
an error. And every fault the reviews of 1.3.0 found is fixed: a `skilltree.json` that is not JSON, and one whose
`skilltree` value is not a mapping, refused like a manifest with no `skilltree` key, a line naming the file and exit 1;
a manifest row with no `skill_path` refused by `emit`, `build` and `export`, naming the row and its node, before
anything is removed or written, where a `KeyError` came out of `rows_table` (and `build` had already removed the
folder at its target); `refresh_detectors()` dropping the row names it refused with the read it drops, so `load_errors()` and
`skilltree detectors` answer from the new read; `fold` writing the manifest only once the node's page is written, so a
page that fails leaves the manifest as it was; the map sections read from their entry points once per process and held,
with `refresh_sections()` dropping what is held, as 1.2.0 did for the detectors (`DESIGN.md` §13); `enter` on a version
identity naming that version as where the agent is, in every line of its map that names the node — the header, its
line in the path and the top-level branches, with that version's own description and the Read of its own skill, and its level's line; `fold` on a mask selecting its node by identity as `place` does;
`mask()`'s docstring saying a folder of several skills adds each as a branch of the root; `mask` refusing a folder below
a tree in folders naming the `skilltree.json` that covers it and `skilltree tree` on that tree's folder; and `mask` over a
folder whose skills are links rooting one root over them all, named by the folder or `--name`, as it does for any folder
whose own skills sit beside folders of skills. And `discover` hands every detector the folder it asks about absolute,
whatever path the tree was named by, so a row naming the folder it was given resolves: a tree named by a relative path,
a plugin beside it, `emit`s and validates. And a value of the wrong type is refused, never a traceback: a
plugin's description that is not text gives no `what_for`, every table cell is written as text whatever a detector
or a manifest hands back, a row's name among them, which `validate` then refuses in a line, a row's path given as null, a number or a list is a row with no path (`row_path`), refused in a line by
`validate` as by `emit`, `build` and `export`, and a node's path that is not text makes `load` refuse the manifest;
`holds` writes each kind in its own plural; and `skilltree detectors` with none registered says so and how to install.
The plugin detector leaves a folder that keeps skills of its own in `.claude/skills` to the tree, its skills nodes as
any folder's below are and the folder no row, since a claimed folder leaves the tree and its skills with it; `skilltree plugin` names a kind the
validator gives as a mapping by its keys, and each part, whatever its type, by its text or its JSON; and a mask whose
row's path is not text is written without a traceback.

**What changes:** a new module `claude_plugin.py` (`PluginDetector`, which claims no folder that keeps skills of its own, `read_plugin`, and `part_name`, which names a part of any type); `pyproject.toml`'s entry point
`claude-code-plugin` under `skilltree.detectors`; `detect.py`'s docstring and `refresh_detectors`; `model.py`'s `load`
and `from_manifest`, raising `ManifestError` for a manifest that is not JSON, whose `skilltree` value is not a mapping, or whose node's path is not text,
and its `rows_table`, refusing a row with no `skill_path` by naming the row and its node and writing every cell, a row's name among them, as text, and the new `row_path` and `pathless_rows`,
which names every such row of a tree; `materialize.py`'s `materialize`, refusing such a tree before it removes or
writes anything; `cli.py`'s `build` and `mask.py`'s `export`, each turning that into one refusal, as `cohere.py`'s
`emit` does, and `cohere.py`'s `_attach_rows`, handing each detector the folder absolute; `rows.py`'s `add_row`, which `fold` calls, selecting a mask's node by identity as `place` does
and writing the manifest only once the node's page is written; `position.py`'s `sections` and the new
`refresh_sections`, and its `render` and `_line` naming the entered version, with its own description, through the new `_ident` and
`_desc_at`; `mask.py`'s `mask` (its docstring, its refusal under a tree in folders, its root over linked skills)
and `enter`; `cli.py`'s `plugin` command, and its `detectors` command, whose line for no detector installed says SkillTree's own registers when its package is installed (a source checkout not installed registers none); `__init__.py` exporting `PluginDetector`, `read_plugin` and
`refresh_sections`; the plugin's skill, its command table gaining `plugin` and its `detectors` row naming the detector
SkillTree ships; `tests/test_claude_plugin.py`, reading a report recorded from a real `claude plugin validate --json`
through a `claude` placed on the PATH by the test, and the same folder with no `claude` on the PATH, and each gap's test, each failing on 1.3.0; `tests/test_detect.py`
and `tests/test_cli.py`, whose assertions that no detector is installed (`detectors() == []`, the entry points' order,
the command's "no detector installed") name SkillTree's own detector instead; and the row of every changed range in its group page — `the-tree.md` (`model.py`'s `load`,
`from_manifest`, `rows_table` and `pathless_rows`; `materialize.py`'s `materialize`; `__init__.py`'s exports), `surfacing-and-rows.md` (`detect.py`'s docstring and
`refresh_detectors`; `rows.py`'s `add_row`; `claude_plugin.py` line by line, a table of its own), `coherence.md`
(`cohere.py`'s `_attach_rows` and `emit`, and every row below them, one line on), `position.md` (`position.py`'s `sections`, `render` and `_line`, and new rows for `refresh_sections`, `_ident` and `_desc_at`),
`the-mask.md` (`mask.py`'s `mask`, `enter` and `export`), `the-cli.md` (`cli.py`'s `plugin` and `build`), `the-tests.md` (every new test, and every test whose assertion changes)
and `the-public-face.md` (the plugin's skill and the build files); both build files at 1.4.0, `CHANGELOG.md` and the
site's data; `pyproject.toml`'s licence given as the SPDX expression `MIT`, its file named under `license-files`, built
by setuptools 77 or later, where the table it was given as is one setuptools deprecates and will stop building; and
`MANIFEST.in` carrying the recorded reports under `tests/fixtures/` into the source distribution, so `tests/test_claude_plugin.py` runs
from it. The library gains three names, `PluginDetector`, `read_plugin` and `refresh_sections`, and loses none; one
command is added; a tree's manifest may hold rows of the kind `claude-code-plugin`, kept and read as any kind's rows; no
other format on disk changes.

**Proof:** first, before any other part is built — the base primitive (rule `00-the-work-loop`, step 0a) — `claude
plugin validate <folder> --json` run on SkillTree's own folder and on a folder holding a broken `plugin.json`, its report
read, the keys this stage names (`provides`, the `errors` and `warnings` of `manifest` and of each `contents` entry, and
`directory`) found where it says; a report that holds them elsewhere rewrites this stage before anything else is built.
Then `read_plugin` on SkillTree's own folder with the installed `claude`: the name `skilltree`, version 1.4.0, its one
skill, its PostToolUse hook on `Read` and its module `hooks/register.ts`; the same with `claude` taken off the PATH: one
warning naming Claude Code, no parts, no error; the broken plugin: the validator's errors as findings and `skilltree
plugin` exiting 1; `discover` over a folder of plugins giving each plugin's node its row, and `validate` running the
check on each; `skilltree detectors` naming `claude-code-plugin` with no package but SkillTree installed; each gap
row's named run, failing on 1.3.0 and passing on 1.4.0; the suite; and the release flow's checks.
