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

## 0.3.0 — the tome's bind operations

**At its end:** a node can hold frameworks as rows of the manifest, rendered as its generated `## Frameworks` table by
every writer of the node, so a re-cohere regenerates it; `fold` binds one framework, by name, rewriting only its volume;
`project` is the one deployment, progressive or flat, absolute or relative links; the gate checks the table's round trip.
A committed tome folded with relative rows is checked in a fresh checkout by `emit`, then `validate`. **Files:**
`model.py` (rows, `tome_table`, `find_node`), `tome.py`, `forest.py` (`project`), `validate.py` (`_check_tome`),
`cohere.py` (the table in the generated tail), `cli.py` (`fold`, `project`), `tests/test_tome.py`. **Proof:** fold,
re-fold, refuse, regenerate, project flat and progressive, a relative tome moved whole, and a table SkillTree wrote
parsed by the reference flat projector into the same projection.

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

## 0.5.0 — the typed volume

**At its end:** a volume holds the four kinds of entry a tome is made of — skills, frameworks, AIOSes and apps — each kind
in its own rows of the manifest and its own generated table, written by its own fold and checked by the gate. The row
shapes are the ones SkillTree's callers already use (scalable-publishing's `manualcore/publish_tome.py`, CartON's
substrate projector, paia-builder's tome specs).

- **The rows.** `TreeNode` gains `skills`, `aioses` and `apps` beside `frameworks`. A skill row: `name`, `what_for`,
  `skill_path` (its skill folder's `SKILL.md`) — skills are for agents. A framework row: `name`, `what_for`,
  `chapter_path` (a chapter's markdown file), `skills` (the names of the skill rows it is the manual for), and `aios`
  (the name of the AIOS row it is the manual of), optional — frameworks are for people. An AIOS row: `name`, `what_for`,
  `aios_path` (its folder, which must hold a `CLAUDE.md`), `formation` (`solo`, `cog` or `custom`), `faces` (any of
  `dir`, `agent`, `app`, `plugin`), and `skills`, derived from a `gba.json` at its root when one is there, else from its
  `.claude/skills/` listing, a folder with neither refused. An app row: `name`, `what_for`, the skill that starts it.
- **The tables.** `tome_table` renders `## AIOSes`, `## Frameworks`, `## Skills` and `## Apps`, in that order, each only
  when it has rows; coherence's generated tail and its regenerating pattern know all four headings.
- **The folds.** `fold(chapter, into=, tree_root=, name=, skills=, aios=, what_for=, relative=)` binds a framework from
  its chapter: a markdown file, or a folder holding `chapter.md` (the name ChainCompiler's chapter step writes); a file
  named `SKILL.md` is refused, since a skill is a skill row. `fold_skill(skill_dir, into=, tree_root=, relative=)`,
  `fold_aios(aios_dir, …)` and `fold_app(…)` bind the other kinds. Each upserts by name, refuses a row that names a skill
  or an AIOS the volume does not hold, stores paths relative to the volume when asked, and rewrites only its volume. The
  command line gains `fold-skill`, `fold-aios` and `fold-app`.
- **The gate.** `_check_tome` checks each kind's round trip, every path resolving, each AIOS's `CLAUDE.md`, its
  formation and faces from their lists, and that a framework's named skills and AIOS are rows of the same volume.
- **Flat projection** links every row of every kind.
- **The callers.** The bind script's rows that are plain skills become skill rows, its two chapters frameworks; ChainCompiler's
  `skill2framework.fold_into_tome` passes the chapter; each changes in its own project as its own version.

**What changes:** `model.py`, `tome.py`, `materialize.py`, `cohere.py`, `validate.py`, `forest.py`, `cli.py`,
`tests/test_tome.py` and a new test file for the AIOS fold, their group pages. **Proof:** each fold, re-fold and refusal;
each table regenerated by a re-cohere; an AIOS bound from a `gba.json` and from a skills listing; a volume of every kind
projected flat; `publish_tome.py`'s tests and CartON's projector's run against the release; the bind script's tome,
re-bound, passing the gate.

## 0.6.0 — the checks made true

**At its end:** every check SkillTree makes tells the truth, and every default is portable.

- **Every gate exits on a fault.** `cli exchange_validate` exits 1 on an error, as `validate` does.
- **Portable rows by default.** Every fold stores its paths relative to the volume's skill folder unless
  `relative=False`; the command line's `--relative` becomes `--absolute`.
- **What it needs, declared.** `pyproject.toml` gains the optional dependency `yaml` (PyYAML), and `load_exchange`
  refuses a YAML manifest without it in one line naming the extra.
- **`extra_node` reported.** `cohere` reports a node folder on disk, with its own `.claude/skills/`, that the manifest
  does not hold.
- **No strays from `emit`.** Giving an uncoordinated tree its coordinates moves each node's skill folder to its new
  identity, journaled, instead of writing a second one beside it.
- **One rule of addressing.** `model.parse_identity` reads `<coord>-<name>` back into its coordinate and name;
  `cohere._parse_ident`, `search._COORD_NAME` and `search._logical` use it.
- **A remedy that fits.** `write_notifications` and the `notify`/`watch` commands take a remedy (`--remedy`, a line the
  notice prints under its findings); the default is `skilltree emit <root>`; an installation whose skills folder is a
  read-only release passes the line that re-makes it in a new release. The plugin's skill says both.
- **One registry.** `marketplace.py` folds into `registry.py`: `publish` becomes the registry's upsert with its notify
  hook, its entries registry entries, and the module and its tests are removed.
- **The parent by name.** `validate_federation` checks that a child's `parent` is its parent's name, with no exception
  for a repository reference.
- **The map writes only where it may.** `write_map` refuses a folder that is a platform's loaded skills folder (named
  `skills` inside a `.claude`) and says where to write instead.
- **Every surface tested.** The command line (through click's runner), `register_child`, `demo` and `exchange validate`
  get tests.
- **The stylesheet** keeps only the rules its pages use, and has one for every class they use.

**What changes:** `model.py`, `cohere.py`, `tome.py`, `search.py`, `federation.py`, `registry.py`, `mapper.py`, `cli.py`,
`marketplace.py` and `tests/test_marketplace.py` removed, `pyproject.toml`, `skills/skilltree/SKILL.md`, `site/style.css`,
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
their tests and pages. **Proof:** an agent moved through a tree is shown, at each step, the branches above and around it;
a placement removed by hand is reported and restored. Whether the map also reflects treeshell's zones is the board's
OPEN question, answered by the owner before this version is built.
