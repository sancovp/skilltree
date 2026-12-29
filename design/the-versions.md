# The versions — each a design of its own

REFERENCE DETAIL — READ when its topic is the active task; NOT deprecated, NOT skippable

Details `DESIGN.md` ITS VERSIONS and §11. Each version is the highest version of the design reachable at its time:
what SkillTree is at its end, what changes in which files, and what proves it. Where a version stands
is the board's; the faults a version mends are said in its stage. A version is built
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
— indexing its first line, or a bare `|`, 37 of them — was to be listed in the proof with its old and its new indexed text, a list that was not kept; each replaced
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

## 1.4.1 — nothing you wrote is lost, and every hint works

**At its end:** `skilltree map <folder> --write` writes its map between two marks, each a line of its own, and replaces only what
is between them, so notes above and below it stay; any file there that does not hold the two marks once each and in order — a
hand-written one, an empty one, one that is not text, one that only quotes them, one with other words between them, a map of an earlier version — is refused by
name, exit 1, with what to do, and is left byte for byte as it was. `cohere` pointed at a skills folder (`<folder>/.claude/skills`) gives
the remedy that works, `skilltree mask <folder>`, and for the user's own `~/.claude/skills` it gives `skilltree mask
~/.claude`, never the whole home; `mask` pointed at one is refused with the same line, and so is `emit --root-forest`,
which made a tree of no skill inside it; and any other folder in which no skill is
found, one reached through a link among them, is refused by `emit --root-forest`, and is told by it and by `cohere` where a
folder's skills are read from. `validate` gives one finding for
a row whose name is not one path segment, its line in the table no second one. A map says of a folder with no `SKILL.md` the
first line of its `README.md`'s text, never its title, which only names the folder again. FIRST USE says which folder a command is
pointed at, the library's list says what it leaves out, and the plugin's skill says what `map --write` writes and refuses.

**What changes:** `mapper.py`'s `write_map`, its `read_description` through the new `_first_line`, `MAP_LINE`, the words a map says of itself, and `BEGINS` and `ENDS`, the two marks; `mask.py`'s new `holder_of`,
which gives the folder a skills folder belongs to, and its `mask`; `cohere.py`'s `cohere`, whose bare forest gives its
remedy through `holder_of` and `remedy_line`, and its `emit`; `validate.py`'s `_check_rows`; a test of each in `tests/test_mapper.py`,
`tests/test_mask.py` and `tests/test_detect.py`; the rows of every changed range in `navigation.md`, `the-mask.md`,
`coherence.md`, `the-tree.md` and `the-tests.md`; `DESIGN.md`'s FIRST USE, ITS INTERFACE, §3 and §5; the plugin's skill, its `map` row; both build files at
1.4.1, `CHANGELOG.md`, the README and the site's data. No name the library gives, no command and no signature changes; a map written into a folder gains the two marks. A script that
relied on `map --write` replacing a hand-written `CLAUDE.md` is refused, and so, once, is one that writes over a map of an
earlier version, which is deleted first.

**Proof:** each new test failing on 1.4.0; the suite; `map --write`, `cohere`, `mask` and `emit` run from the installed command on a
folder with a hand-written `CLAUDE.md` and on a skills folder; and the release flow's checks.

## 1.5.0 — the base plugin maker

**At its end:** SkillTree makes a Claude Code plugin as it reads one, so every layer above it that ships a plugin makes it
through this maker and none through one of its own (`DESIGN.md` §4; `surfacing-and-rows.md`, the base plugin maker).
`make_plugin(source, out, name=, version=, description=, author=, fields=, parts=)`, and `skilltree pack <folder>...
<target>` on the command line, pack a masked folder, a tree in folders, a folder of skills, one skill or a list of these. A
folder of skills is packed as its skills, each byte for byte. A tree is packed as one skill, its root's, with the whole
tree in folders inside that skill's folder, so a session with the plugin lists the root alone; the root's breadcrumbs
name their paths beneath `${CLAUDE_SKILL_DIR}`, and its `allowed-tools` lets its reader read the tree beneath it. What a layer
adds that is no skill it hands in as `parts`. The plugin is made beside its target and read there through the plugin detector: an error, or a skill packed that the
validator does not list, refuses it with the target untouched; with no `claude` it is made and said to be unchecked. No
file of a plugin names the place it was made from, a link that leads out of a skill's folder refuses the plugin, and the report names every file
whose name begins with a dot, since each skill's whole folder goes along. A record at the plugin's root names every file the maker wrote with its checksum, so a plugin made again
replaces those, keeps every other file, and refuses to write over a file changed by hand, a file it did not write, a link, or a
folder it did not make. And a row that points at a skill carries the skill's whole folder wherever a tree is written
from a mask, where `export` copied its `SKILL.md` alone.

**What changes:** a new module `plugin_maker.py`; `mask.py`'s `export`, its placing of rows' targets moved into the new
`row_copies`, which copies a skill's whole folder for a row that points at its `SKILL.md`; `cli.py`'s `pack`; `__init__.py`
exporting `make_plugin`; `tests/test_plugin_maker.py`; the plugin's skill, its `pack` row, its description and its library
table; the pages of each changed file, `surfacing-and-rows.md` gaining `plugin_maker.py` line by line; `DESIGN.md`'s FIRST USE, ITS INTERFACE, ITS VERSIONS and
§4; the architecture map; both build files at 1.5.0, `CHANGELOG.md`, the README and the site's data. The library gains one name and one
command and loses none, and no signature changes; a plugin made holds one new file, `.skilltree-plugin.json`, and no
format of a tree on disk changes.

**Proof:** first, the base primitive: a packed tree walked in a Claude Code session that was allowed the Skill tool
alone — the root listed and no other skill, its breadcrumbs handed over with the plugin's own folder filled in, and a Read of each page down to
the deepest answered; then each new test; the suite; `pack` run from the installed command on FIRST USE's project; and
the release flow's checks.

## 1.6.0 — one list for every agent, and nothing you wrote lost anywhere

**At its end:** any program that shows an agent its skills shows them through the tree. `listing` takes the list the program would
draw and gives the one to draw (`the-mask.md`, Any other program); `mask` takes in skills folders kept elsewhere
(`--skills`), and shows the tree it would lay without writing it (`--dry-run`); `enter` words a node's page for the tool its
reader has (`--tool`, `--shell`). A description of several lines is one line of a list, and the plugin's mod takes a covered
skill out with all the lines of its description. Pieces of text in no folder are searched by the one engine (`index_texts`).

And every fault the late reviews found is mended. *Names:* a folder ending in `-v<N>` is a version only
when the skill says so or another version stands beside it, so `deploy` and `deploy-v2` are two skills, and `place` keeps
the name an author wrote. *Steps:* `place` keeps a tree in the form it is in, refuses before it changes anything, and its undoing
leaves a folder that was there before; `fold` leaves an installed tree's paths absolute. *Places:* a node that left the tree
takes its flat placement with it at the next `emit`; a ledger that cannot be read is one finding, and is written whole or not at all.
*What someone wrote:* every line a person wrote on a node's page is kept by every `emit`, one beneath the list of children, one among them and a
heading of SkillTree's inside a fenced block among them; an adapter writes over nothing it did
not write, and names a marker it cannot read; a tree with no addresses is adapted by its names. *Detectors:* two things of one name
keep a row each; one that fails stops nothing and is named; a plugin put beside a masked folder is named by `cohere`, and
`fold --kind` gives it the row its detector gives. *What is written:* a table's cell holds a bar and a line break without ending; a header's
value is quoted wherever any YAML reader would take it for something else; a header never closed is said to be that. The home page shows the mask first, and the design says
nowhere on which Claude Code a part was tried.

**What changes:** `mask.py` (`listing`, `skills_of`, `top_layer`; `mask`'s `skills` and `write`; `enter`'s `tool`), `model.py`
(`folder_identity`, `own_name`, `table_cell`, `SkillTree.load_written`, a mask's `skills`), `cohere.py`, `forest.py`, `detect.py`,
`rows.py`, `validate.py`, `search.py` (`index_texts`; `search`'s `texts`, and a facet with no query), `skill.py` (`headerless`, for a
program that reads a file with no header as a skill), `position.py`, `adapters/__init__.py`, `cli.py` and `hooks/register.ts`; their pages; new
tests in `tests/test_late_findings.py`, `tests/test_listing.py` and beside the older ones, and
`tests/fixtures/header-cases.json`, the cases any reader of a skill's header is held to; the plugin's skill; `site/index.html`;
both build files at 1.6.0, `CHANGELOG.md`, the README and the site's data. The library gains `listing` and `index_texts` and
loses no name; every new argument has a default that keeps what a call did; one command is added; a mask's manifest may hold `skills`, a list of paths
relative to it, which an older version reads past. What a program built on SkillTree may meet: `discover` gives two nodes where
it gave one for skills named `x` and `x-v2` that no version field joins, and `cohere` may exit 1 for a plugin beside a mask it did not name before.

**Proof:** each fault's run of `workspace/records/2026-12-23-faults-found/`, made on 1.4.1, giving the design's answer; each new test; the mod's tests; the suite; and the
release flow's checks.

## 1.6.1 — only SkillTree's own lines are rewritten

**At its end:** `relink`, and `project`, which relinks the tree it installs, rewrite the paths and the note in a node's descend section and touch no other line, so an
author's own sentence that holds the instruction's words, or a list line shaped as a breadcrumb, stands as written, and a page taken to
absolute paths and back is byte for byte what it was. A page saved with Windows line endings is read as any other: its
generated sections are known for what they are, so `emit` writes them again in their place and the page does not grow.

**What changes:** `cohere.py`'s `relink`, through the new `_relinked`, and `_HEADING`; two tests in `tests/test_late_findings.py`; the rows of
the changed ranges; both build files at 1.6.1, `CHANGELOG.md`, the README and the site's data. No name, command or signature changes, and no format on disk.

**Proof:** each new test failing on 1.6.0; the suite; and the release flow's checks.

## 1.6.2 — the folder you stand in keeps its name

**At its end:** `cohere`, `discover`, `map` and `emit --root-forest` pointed at `.` name the folder by its own name, as they do for its path
written out, so a tree made of the folder one stands in is rooted at `0-<folder>` and a finding names what it is about; and `validate` refuses a tree that an
earlier version rooted at a node with no name, saying how to root it again. And `relink` writes its note
into the instruction's own line alone: a sentence of the author's in the descend section that holds the same words stands as written.

**What changes:** `cohere.py`'s `discover` and `_relinked`; `mapper.py`'s `build_map`; `validate.py`'s `validate`; two new tests and one widened in
`tests/test_late_findings.py`; the rows of the changed ranges; both build files at 1.6.2, `CHANGELOG.md`, the README and the site's data. No name,
command or signature changes, and no format on disk.

**Proof:** each test failing on 1.6.1; the suite; a fresh agent on a real model, given only the plugin and the installed command, that puts a flat pile
of skills under a tree and makes a plugin of it; and the release flow's checks.

## 1.7.0 — a first use you can paste, and a program's own trees

**At its end:** a person with an empty home goes from the README's first line to a plugin Claude Code's own check passes by pasting each block that
stands there whole, in the page's order, and nothing else, in macOS's Terminal as anywhere: every file a command needs is made by a block of the page, the
example's three skills, the Python lines and the example plugin among them; a form to fill in is marked as one; the answers that show where one stands are
shown; the messages that look like faults and are none are explained where they come; and the mask is taken off last. No command carries a remark on its line, since zsh, macOS's shell, takes `#` on a typed line for a part of
the command and an apostrophe after it for an open quotation; the install makes an environment of its own first, which works where there is no `pip`
command and where a Python refuses an install outside one; `--dry-run` is
shown before the mask is made; and Claude Code's check of a packed plugin is a command of the page. The plugin's skill installs with the Python it has,
and says what to do where there is no `pip`, where the Python is too old and where it refuses.

And a program that keeps a tree of its own reaches everything it needs through the library: it writes the tree over the one that stands there with every
remaining folder the same folder and nobody's file lost (`materialize(…, in_place=True, keep=…)`), asks where each node stands (`placed`), keeps keys of its
own on a node and beside the tree (`extra`), gives and takes a manifest whose paths are relative to a folder it names, and reads a page's breadcrumbs back
(`crumbs`).

And the site's program tells what is released from a board of either form: a board of flows, where a version stands in a cell until it is released and
then leaves the board, or a THE VERSIONS table; the publisher's README program reads both the same way.

**What changes:** `DESIGN.md`'s FIRST USE, §2, and the README written from it; the publisher's entry for SkillTree, whose Install lines are the three of
the environment (`readme.install`); `skills/skilltree/SKILL.md`'s setup and its library table; `materialize.py` (`_write_node` becomes `_page`, which gives a
page and writes nothing; `crumbs`, `Crumb`, and the writing in place); `model.py` (`placed`, `Placed`, `TreeNode.extra`, `SkillTree.extra`); `cohere.py`'s
`_sections`; `__init__.py`; `scripts/update_site.py`; `scripts/walk_readme.py` (new), the README's test; `tests/test_in_place.py`, `tests/test_readme.py` and
`tests/test_update_site.py` (new).

**What a program built on SkillTree reads:** new names `placed`, `Placed`, `crumbs`, `Crumb`; `materialize` takes `in_place` and `keep`;
`SkillTree.to_manifest` takes `relative_to` and `SkillTree.from_manifest` takes `base`, each doing without it what it did; a key of a manifest that is not
SkillTree's, dropped by every earlier version, is kept. The form on disk is unchanged. `.skilltree-writing.json` stands in a tree's folder only while it is
written in place.

**Proof:** the suite; a tree written over another in a folder that holds a person's files, named in `keep` and not, broken off before each change to the
disk in turn; and the README walked from its first line to the checked plugin, by `scripts/walk_readme.py`: every block taken
out of the page and pasted whole into an interactive zsh in an empty home.

## 1.7.1 — no slip of a folder's name loses your work

**At its end:** whatever folder a command of SkillTree is pointed at, what a person wrote or put there stands afterwards, or is
kept beside it and named. `materialize`, and `build` with it, writes into a new or an empty folder or over a tree of
SkillTree's own, and refuses any other before anything is changed; what it takes away it takes file by file, each one
SkillTree's, and never by emptying a folder. `unemit` keeps what was done since the step it undoes in `.skilltree-kept`.
`project` refuses to replace what is no link of a tree's. `adapt` and `emit` take away the pages they wrote and leave what
stands beside them; a map someone wrote in is kept beside the new one. `unmask`, `notify` and `build_forest` leave a file of a
person's that has the name of one of theirs. No link is followed into deleting. And `skilltree tree` shows a tree whole: a folder its manifest names is a
node, whatever an installed detector takes it for.

What someone changed is known by the sum of each file as SkillTree wrote it, kept in the tree; a description changed in a page is
taken into the tree; a tree of an older version, which holds no sums, stops nobody, and what may be someone's in it is copied aside.

**What changes:** `wrote.py` (new); `materialize.py` (`_strangers`, `_changed_there`, `_ask`; `materialize` writes through `_rewrite` whether
in place or not); `model.py` (`Refused`); `cohere.py` (`_take_map`, `_held`, `_words`, `_sum`, `_since`, `_set_aside`, `unemit`,
`_write_journal`); `forest.py` (`_projected`, `_not_ours`, `_symlink`, `project`, `missing_placements`); `adapters/__init__.py`
(`_digest`, `write_layer`); `position.py` (`map_changed`, `keep_changed`, `write_map`); `mask.py` (`unmask`); `cli.py`; `tests/test_nothing_lost.py` (new).

**What a program built on SkillTree reads:** `materialize` without `in_place` raises `ValueError` where it emptied the folder
before; a call into a new or empty folder, or over a tree SkillTree wrote and nobody touched, does what it did, but that the
folder stays the same folder. A program that keeps files of its own in the tree's folder calls it with `in_place=True`, which
is unchanged. `discover` takes `nodes`, the folders a manifest names. `project` raises `ValueError` where it replaced a file or a person's link. `unemit`'s answer has `kept_in` and
`kept`, `emit`'s, `place`'s and an adapter's `kept`; `write_notifications` and `build_forest` raise `ValueError` over a file that is not
theirs. A map's mark holds the sum of its page.
A tree in folders holds one file more, `.skilltree-wrote.json`; an older SkillTree leaves it as it is, and a tree written in place
gets none. `materialize` over an older version's tree may give a warning that names what it kept. A journal's entries say what their step made under `made`, and a layer's marker the sums of its pages under `sums`; a
journal or a marker without them, an older version's, is read as before, and for such a journal a file touched since it was
written is kept.

**Proof:** the suite, with every command run on a folder that holds a letter, a photo and a `CLAUDE.md`, or a page a person
wrote in, the folder's bytes compared before and after.

## 1.7.2 — a way on that keeps everything

**At its end:** whoever is told that a tree was changed since SkillTree wrote it can go on at once and lose nothing: each
changed file is copied into the tree's `.skilltree-kept`, named, and the new tree is written. The refusal itself stands as in
1.7.1, no case of it loosened, and says one thing more, that the change may be the work of an older SkillTree at work beside
this one, since nothing tells the two apart. A remark a person wrote beneath a page's name or description, and a version they
wrote into its head, stay theirs through `emit` and `unemit`. And a program asks what SkillTree wrote in a tree, and what
somebody changed since, with one call.

**What changes:** `materialize.py` (`keep_changed`, the refusal's words); `cli.py` (`build --keep-mine-beside`); `wrote.py` (`written`,
`Written`, `AS_WRITTEN`, `numbered`; `said` counts a head's remarks and a person's version); `skill.py` (`remarks`; `set` keeps a remark);
`cohere.py` (`_put_back`); `__init__.py`; `tests/test_written.py` (new).

**What a program built on SkillTree reads:** new names `written`, `Written`, `AS_WRITTEN`, `CHANGED` and `UNKNOWN`. `written(root)`
gives a list, empty where no tree in folders stands: the manifest, then each node's page, the root's first, each with its
`path`, `how` it stands (`AS_WRITTEN`; `CHANGED`, by hand or by an older SkillTree; `UNKNOWN`, where no record tells), its `node`
(the node's folder below the tree's, None for the manifest), the description SkillTree gave it and the one it holds now.
`materialize(..., keep_changed=True)` copies aside where it would refuse a changed page or manifest; every other refusal stands. The record
`.skilltree-wrote.json` is 1.7.1's, unchanged. `standing`, `CHANGED`, `key_of` and `described` stay in `skilltree.wrote` for the programs
that took them there.

**Proof:** the suite, a person's change of every kind in a page or in the manifest with a step of this or of an older SkillTree after it
among its tests: each stops a build, and is kept, byte for byte, by the way on.

## 1.7.3 — nothing lost where nothing told

**At its end:** three things a person puts into a tree or a map, which every earlier version wrote over without a word, are kept
and named. Words written between the two marks of a `map --write`: the file as it was is copied into the folder's
`.skilltree-kept` before the map is written again. A row a `fold` put on a node, where the tree is built again from a manifest that
does not know of it: the tree's own manifest, which holds the row, is copied into the tree's `.skilltree-kept`, the row and its node
are named, and the build goes on. And a version that is no plain number, such as `9.9-mine`, written into an emitted page: `unemit`
puts it back into the skill, as it does a number. A build that is refused is refused before anything is copied aside.

Three more are copied aside whole and named, the first two by whichever of `emit`, `place` and `fold` writes the page. A page whose version somebody wrote over
SkillTree's number, or whose author's version goes when the skill placed so far becomes version 1. A page with a line of somebody's
among those SkillTree writes at its end, a row in a table or a breadcrumb in other words, which writing them again drops. And a
map somebody wrote in, which a `build` takes away with the old tree. The keeping comes before anything is moved, so one that
fails leaves the tree as it was. `search` finds none of the copies.

And two answers are true. `cohere`, and with it the notice, names a branch whose breadcrumb brings nobody to the child: its path leads
to no file; before, only `validate` saw that. One that only says another address than it leads to still brings a reader there: `validate` warns of
it, and it is no drift. And
`build` from the manifest of a tree that stands elsewhere gives each row the path to what it led to there, where every such
build ended in rows that lead nowhere.

**What changes:** `mapper.py` (`_SUM`, `_sum`, `_written_in`, `write_map`); `cohere.py` (`_astray`); `rows.py` (`lead_on`), called by `cli.py`'s `build`; `wrote.py` (`note` and `write` take the folded rows;
`folded_in`, `only_folded`, `free_place`, `own_versions`, `_written_among`, `take_in`); `search.py`; `validate.py` (`walkable`); `rows.py` (`add_row` names its row to the record); `materialize.py` (`_ask`,
`materialize`); `cohere.py` (`_put_back`); `cli.py` (`map --write` names what was kept); `tests/test_kept_too.py` (new).

**What a program built on SkillTree reads:** one name is new, `walkable`: whether a model can walk a tree. `validate` asks the same. No other name, command or signature changes. `cohere` may give a `stale_breadcrumb` where it gave nothing. A map's last line before its end mark is
`<!-- sum: … -->`, the sum of the lines above it; a map without one, an older version's, is copied aside where it says other than the
new one, and an older SkillTree writes over a map with one as before. The record `.skilltree-wrote.json` holds one key more,
`folded`, a list of `[node's folder, kind, row's name]`; a record without it does not say, and every row the new tree lacks is
named then. `materialize` and `write_map` may give a warning that names what they kept.

**Proof:** the suite, with a test of each of the five that fails on 1.7.2.

## 1.7.4 — what is promised of a tree that lives on

**At its end:** the promises of the page and of the paper hold where they did not. The plugin finds SkillTree's command where the Install lines
put it, `~/skilltree-env`, when it is not on the PATH, so nobody steps into the environment in each new terminal; where the command is
nowhere, one line beneath the session's first list of skills says so. A tree written to be walked where it stands, by `export`,
`build` and `emit --root-forest`, names whole paths: with relative ones an agent put the path together wrongly in three of six walks, and
once never found the tree again. A page of a mask names one way into a place, the Skill call, and beside the next step all that lies
deeper, as an index summary in folders does. `unemit` puts a tree back whose folder was renamed, moved or copied since, where it stands
now; before, it said that the step was reversed, moved nothing and threw its record away, and in a copy it undid the tree the copy was made
of. `cohere` names two skills of one folder that bear one name, and a skill whose description has changed while the mask shows the old one;
of a skill gone it says how its place is taken out.

**What changes:** `validate.py` (`_walk`); `materialize.py` (`CAT_LINE`); `cohere.py` (`cats` and `_read_for_cat` new, `relink`, `_cohere_mask`, `_where_it_stands` new, `unemit`, `emit` keeps the form of the paths); `mask.py` (`SAYS`, `says_sum`,
`listed_name` new; `mask`, `place_pointer`, `enter`, `export(localize=)`); `position.py` (`_line`, `render`, `hook`); `plugin_maker.py`; `cli.py` (`build`,
`emit --root-forest`); `hooks/register.ts`, `hooks/hooks.json`; `tests/test_as_promised.py` and `tests/test_final.py` (new).

**What a program built on SkillTree reads:** no command, name or option is new, and `validate` asks what it asked, but for the `cat` breadcrumb, an error now. `emit` no longer turns a tree with
whole paths into a portable one: `relink` does. `export` writes whole paths unless `localize=False`; `materialize` and `emit` write what they
are asked, as before. A mask's node holds one key more, `skill_says`, the sum of its skill's description when the node was made; a node
without it, an older mask's, is asked nothing about its description. `cohere` may give a `same_name` or a `stale_description`, warnings both.
A page of a mask names no `SKILL.md`: the folder in which a skill's files lie stands in its place.

**`validate` refuses a breadcrumb that says `cat`**, as the paper says it does: it loads nothing, so it is no edge. The answer names the `relink` that mends it, which keeps
every other word of the page; `emit` mends it too. Before, any line that held the child's path passed. No tree SkillTree wrote has such a line.

**It closes the list.** One command, one option or one public name more is refused by the suite, and so is anything that would make SkillTree need another
program of its author's (`DESIGN.md` §10). What a layer above wants to add comes in by the detectors' door, which stays open and is tried.

**What it does not do:** a skill of an exported tree that somebody moves needs `relink --localize` in its new place; `validate` refuses it until
then, and `cohere` says that `emit` writes the breadcrumbs again.

**The paper:** `flat-vs-tree.md`, §7, no longer says that the record of its run is included, since it never was. Nothing else in it is touched.

**Proof:** the suite, with a test of each that fails on 1.7.3.

## 1.7.5 — nothing of your computer goes out unsaid

**At its end:** since 1.7.4 `build`, `export` and `emit --root-forest` write whole paths, and whole paths name the folders of the computer the tree
was written on, with them often its owner's name. Whoever puts such a tree online as folders is told so before: the last line of each of the
three gives the very `relink` to run before it goes to GitHub or to anybody, and names a journal or a ledger that goes on holding such a path.
A tree whose pages name no folder of the computer gets no such line. `pack` needs none: a plugin holds no path of the computer. And
`pack` on a tree that names a version of a skill and does not hold it, as `build` leaves one, refuses in a sentence that says what to do,
where it ended in a traceback.

**What changes:** `cohere.py` (`names_this_computer` new); `mask.py` (`export`); `cli.py` (`_before_sharing` new; `build`, `emit`, `export`); `plugin_maker.py` (`_pack_tree`);
`tests/test_as_promised.py`; `tests/test_rows.py`.

**What a program built on SkillTree reads:** `export`'s report holds one key more, `before_sharing`: that sentence, or None. No command, option or public name is new.

**Proof:** the suite, each of the two seen failing on 1.7.4.
