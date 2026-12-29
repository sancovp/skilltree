# The public face — the plugin skill, the papers, the site, the build files

REFERENCE DETAIL — READ when its topic is the active task; NOT deprecated, NOT skippable

Details `DESIGN.md` §1 and §9. The versions that change these files are in `the-versions.md`: 0.4.0 (the plugin skill's
`relink` row and `emit`'s `--localize`, the build files at 0.4.0), 0.4.1 (both build files at 0.4.1, the release of the
README's install line naming this package), 0.4.2 (the site's data and its version prose from the design), 0.5.0 (the
plugin skill's `fold` row, a pointer row of any kind, and its `detectors` row), 0.6.0 (a stylesheet holding only the
rules its pages use, the plugin skill's remedy for a release-kept skills folder), 0.7.0 (the plugin skill's `place`
row), 0.8.0 (the plugin skill naming the adapters), 1.0.0 (the plugin's position hook, `hooks/hooks.json`), 1.1.0 (the
plugin skill's library line: a skill read, made and written through `Skill`), 1.1.1 (the plugin skill's nested tree
built from code), 1.1.2 (the plugin skill's `tree` row, each node's kind as the manifest records it, and `emit`'s
`--name`; the plugin published with no root `CLAUDE.md`), 1.2.0 (the plugin skill's `emit` row: a folder of one skill
rooted at that skill, with no root made), 1.3.0 (the plugin's mod `hooks/register.ts` and its settings in
`.claude-plugin/plugin.json`; the plugin skill teaching the mask first, every command in its table and its description,
and its setup line naming Python 3.11 and a Python that refuses a system-wide install), 1.4.0 (`pyproject.toml`'s entry
point registering the Claude Code plugin detector; the plugin skill's `plugin` row, its `detectors` row naming the
detector SkillTree ships, and its description naming `plugin` and when a plugin must be read), 1.5.0 (the plugin skill's
`pack` row, `make_plugin` in its library table, and its description naming `pack` and when a plugin is to be made), 1.6.0 (the plugin skill's `listing` row, `mask`'s and `enter`'s new options, and the home page's
code showing a mask).

## The design of this group

**What is published, and from where.** The folder is mirrored into `sancovp/skilltree` by the publisher, all of it but its root
`CLAUDE.md` (a plugin's root carries none), which
writes the README from `DESIGN.md` through its `package` template and uploads the package built from that mirror to
PyPI; nothing in the published repository or on PyPI is edited by hand.

**The plugin.** `.claude-plugin/plugin.json` names the plugin `skilltree`, its version (always the package's), its
description, its author, and its settings (`userConfig`): `masks`, the masks the mod shows beyond those it finds by
walking up from the session, and `remedy`, the line it puts under a folder's skills no tree covers, `{folder}` in it standing for that folder. Its one skill,
`skills/skilltree/SKILL.md`, is program text: its frontmatter says what it is, every command, and when it fires; its
body says what SkillTree solves and its two forms, the mask first; how to install the package with no step for the
person (`skilltree --version`, else `pip install agent-skilltree`, and `pipx` or a virtual environment where a Python
refuses a system-wide install, Python 3.11 or later); the first run on a mask — make it, see what Claude Code is shown,
arrange it with the library or `place`, walk it by Skill calls, keep it true with `cohere` and the notice; every
command in one table; the library (code reads, makes and writes a skill
through `Skill`, never by hand: a table of which call reads a skill from its folder or its text, makes one, reads each
field — a list or mapping by its lines — changes one, writes it, and names what keeps it from loading; and how a nested
tree is built from code — `SkillTree` and `TreeNode` described, `materialize(tree, folder, coords=True)` writing it with
its addresses, breadcrumbs and `skilltree.json`, `validate` checking it, each kind of node named, and why coordinate-named
folders written by hand make no tree), the law of
descent (in a mask a Skill call by a node's address; in folders the Read tool, never `cat`), and where the deeper
material is. `hooks/hooks.json` (the folder's `hooks/CLAUDE.md` says what it holds) registers two things: the position
hook, which after every Read runs `skilltree position --hook` and shows the agent the positional map of the node just
entered (`DESIGN.md` §13); and the mod, `hooks/register.ts`, which shows Claude Code's list of skills through the masks
over the session and answers a Skill call for a node (`DESIGN.md` §14; its lines are in `the-mask.md`). Both look for the
`skilltree` command on the PATH and then in `~/skilltree-env`; where it is in neither they change nothing and never fail, and the mod
puts one line beneath the session's first list that says so.

**The papers**, kept as program text by the owner's ruling and fixed as written: `papers/flat-vs-tree.md` argues that a
skill library's relations are already there and a flat folder throws them away, that the cost of the flat loading
model grows with the number of tools while a tree's grows with depth, that progressive disclosure which cannot apply to
the library itself is not closed, and that the tree is the runnable projection of a graph; its appendix shows the code
and the three runtime facts. `papers/skilltree-paper.md` is the construction: coordinates as identity, breadcrumbs as
edges, summaries and scoped search as retrieval, the coherence loop, and the runtime facts. Figure 1 of the first paper
is drawn by `papers/figures/figure1_crossover.py`, a model whose constants are anchored to the two measured points the
paper cites; it writes `figure1_crossover.svg` and `.png` beside itself.

**The site** is static, served as files: `site/index.html` (what SkillTree is, the flat-versus-tree picture, the front
half, the runtime facts with their picture, self-management, the roadmap and changelog from `data.json`, and the call
to install), `site/blog.html` with `site/blog.js` (the Dev Log, rendered from `site/blog.json`), `site/app.js` (renders
the home page's roadmap and changelog) and `site/style.css`. `scripts/update_site.py` writes `site/data.json` from the
design's ITS VERSIONS, the board and the release entries of `CHANGELOG.md`, so the site and the README show one roadmap.

**The header image**, `assets/header.svg`, is the home page's first picture — the flat pile, every box lit at once,
beside the tree whose one lit layer moves down as it is Read — and heads the README.

**The build files.** `pyproject.toml`: built by setuptools 77 or later, the first to read a licence given as an SPDX
expression; the distribution `agent-skilltree`, its version, its description, its readme, its licence as the expression
`MIT` with its file `LICENSE` named under `license-files`, Python 3.11 or later, its author, its keywords, its one dependency `click`, its homepage, the
`skilltree` console script (`skilltree.cli:main`), the entry point `claude-code-plugin` under `skilltree.detectors`
(`skilltree.claude_plugin:PluginDetector`), which registers the detector SkillTree ships the way any package registers
one, and the package found under `src/`. `MANIFEST.in`: what the source distribution would otherwise leave out — the
two files the README links to, `CHANGELOG.md` and `assets/header.svg`, so every relative link of the package's long
description resolves inside it, and the recorded reports under `tests/fixtures/`, which `tests/test_claude_plugin.py`
reads, so that test runs from the source distribution (the licence goes in by itself). The folder carries no GitHub
workflow: the suite runs in the release flow on our own machine. `.gitignore`: Python's build and cache output, virtual environments, a tree's runtime files (the search index, the emit
journal, a manifest), a local preview configuration, and the operating system's folder files. `LICENSE`: MIT.

## `scripts/update_site.py` — 218 lines

Run by hand after a version moves (the release dev flow's step 5). It reads the design, the board, the build file and the
changelog, and writes `site/data.json`, which `site/app.js` reads. The publisher's README program reads a board by the
same rules, in code of its own, since neither program is built on the other. A version nobody put on a board of flows reads as released once the build file
states it: such a board alone cannot tell it from one that was released and left. With `--going-out` it writes the data a version goes out
with: the build file's version and every one before it read as released, though the board holds them until they are seen to be out.

| lines | what it is | what it does | called by | calls |
|---|---|---|---|---|
| 1-17 | the shebang and docstring | the three sources and the one output, and when to run it | — | — |
| 18-39 | imports and constants | the paths of the design, the boards' folder, the build file, the changelog and the output; the project's name and tagline; the patterns of a version item, a release entry and an earlier release | the functions below | — |
| 40-55 | `section` | the body of one `##` section of the design, code blocks not read for headings | `design_versions` | — |
| 56-66 | `design_versions` | each version ITS VERSIONS lists, a wrapped item joined | `main` | `section` |
| 67-94 | `standing` | every version standing on a board of flows, which says of one of its tables that it is the base dev: the ids in the cells of each flow's one row, a phase's name and what a mark's act names left out; nothing for any other board | `released` | — |
| 95-100 | `not_beyond` | whether a version is the one the build file states or one before it | `released`, `main` | — |
| 101-131 | `released` | whether each version of the design is released: on a board of flows one that stands there is not, one that stands nowhere is when the build file has reached it, since a released thing leaves the board, and is not begun when it has not; on a board with a THE VERSIONS table by its row; refused in words where no board tells, more than one of a form does, a version stands twice, a table lacks a row, or a board of each form disagree | `main` | `standing`, `not_beyond`, `table` |
| 132-152 | `table` | each version of THE VERSIONS, read from its row's id (`V` and the version), and whether its RELEASED cell holds what shows it, an empty cell being a step not done | `released` | — |
| 153-167 | `phases` | the roadmap the site renders: released done, the first unreleased next, the rest planned; each title without its closing full stop | `main` | — |
| 168-193 | `changelog` | each release the changelog records, newest first, an earlier release's first note joined across its wrapped lines | `main` | — |
| 194-218 | `main` | refuses what the boards cannot tell, saying why, reads the build file's version as released with `--going-out`, then writes the data and reports the counts | the person or agent releasing | the ones above |

## `scripts/walk_readme.py` — 198 lines

Run by hand before a version leaves (the release dev flow's THE PROOF): the README's own test. It types nothing the page
does not give, so a page that lacks something a newcomer needs fails here. It needs Claude Code, PyPI and GitHub, so the
suite does not run it; `tests/test_readme.py` holds what can be held without them.

| lines | what it is | what it does | called by | calls |
|---|---|---|---|---|
| 1-14 | the shebang and docstring | what a walk is, what it passes on, what it leaves out | — | — |
| 15-42 | imports and constants | a fenced block; a block that opens a session of Claude Code, any `claude` command but `claude plugin`; the one command the page says ends otherwise than well; the words of Claude Code's check; the shell's trap and hook, by which each command of a block, its answer and its end are told apart | the functions below | — |
| 43-49 | `blocks` | the page's blocks in order, each to paste or to read | `walk`, the tests | — |
| 50-79 | `plain` | what a terminal shows of the bytes a command wrote: each sign put where the cursor stands and the cursor moved as they say, since a program that draws its answer writes no spaces | `Shell` | — |
| 80-119 | `Shell` | an interactive zsh in the home given, each block handed to it as a terminal hands a paste, whole, then entered: each command as zsh took it, its answer, its exit code; a block that leaves something open, or gives no answer, stops the walk | `walk` | zsh |
| 120-156 | `walk` | pastes every block and says what was answered; gives a line for each command that ended otherwise than the page says, each answer the page shows that no command of the block above gave, and a page whose plugin was never checked | `main` | `blocks`, `Shell` |
| 157-198 | `main` | makes the home with `python3` and `claude` in it, lets pip take a wheel when one is given, walks, writes the log with the home's path left out, takes the home away; exit 1 when anything went otherwise | the person or agent releasing | `walk` |

## `site/app.js` — 63 lines

Loaded by `site/index.html`; reads `site/data.json`.

| lines | what it is | what it does | called by | calls |
|---|---|---|---|---|
| 1-4 | header and `STATUS_LABEL` | what the script renders, from where; each status's label | — | — |
| 5-11 | `el` | makes an element with a class and content | the renderers | — |
| 12-28 | `renderRoadmap` | one card per version: its status, its version, its title, its text | `main` | `el` |
| 29-43 | `renderChangelog` | one entry per release: version, date, changes | `main` | `el` |
| 44-48 | `setText` | sets an element's text by id | `main` | — |
| 49-63 | `main` | fetches the data, fills the page; says how to make the data when it is missing | the page | the renderers |

## `site/blog.js` — 67 lines

Loaded by `site/blog.html`; reads `site/blog.json`.

| lines | what it is | what it does | called by | calls |
|---|---|---|---|---|
| 1-10 | header and `el` | the Dev Log's renderer; makes an element | — | — |
| 11-30 | `POSTS` and `renderIndex` | the posts; the list of post cards | `route` | `el` |
| 31-51 | `renderPost` | one post with its neighbours' links | `route` | `el` |
| 52-56 | `route` | the post the address names, or the list | `main`, a change of address | the renderers |
| 57-67 | `main` | fetches the posts and routes | the page | `route` |

## `site/blog.html` — 27 lines

The Dev Log's page.

| lines | what it is | what it does | called by | calls |
|---|---|---|---|---|
| 1-9 | the head | title and stylesheet | a browser | `style.css` |
| 10-15 | the header | the way back to the home page, the title and tagline | — | — |
| 16-20 | the main part | the list and the post, filled by the script | — | — |
| 21-27 | the footer and the script | where the posts come from | — | `blog.js` |

## `site/index.html` — 297 lines

The home page.

| lines | what it is | what it does | called by | calls |
|---|---|---|---|---|
| 1-11 | the head | title, description, stylesheet | a browser | `style.css` |
| 12-23 | the top bar | the brand and links to each part, the Dev Log and the repository | — | — |
| 24-38 | the hero | what SkillTree is in two lines, the calls to act, the proof line | — | — |
| 39-153 | the problem | the flat pile beside the walked tree, animated, with the three levers | — | — |
| 154-177 | the front half | a mask laid over the skills where they are, seen and taken off again, with the commands, and the folder form named for an agent with no plugin | — | — |
| 178-240 | the runtime facts | the three observations and the Read-versus-`cat` picture | — | — |
| 241-260 | self-management | the watch and its notice | — | — |
| 261-272 | the roadmap | the cards, filled from the data | — | `app.js` |
| 273-279 | the changelog | the entries, filled from the data | — | `app.js` |
| 280-288 | the last call | install, and the Dev Log | — | — |
| 289-297 | the footer and the script | the project, the licence, the links | — | `app.js` |

## `site/style.css` — 151 lines

Read by both pages.

| lines | what it is | what it does | called by | calls |
|---|---|---|---|---|
| 1-18 | the palette and the base | colours for dark and light schemes, the body and the main column | both pages | — |
| 19-36 | the top bar | the brand, the links, the repository button | `index.html` | — |
| 37-51 | the hero | the eyebrow, the headline, the subline, the buttons, the proof line | `index.html` | — |
| 52-64 | bands, checklist and CTA | the kicker, the band heading and lede, `.checklist` and `.cta-band` | `index.html` | — |
| 65-75 | feature rows | text beside a code block | `index.html` | — |
| 76-81 | timestamp and header | `.updated`, header, title and tagline | both pages | — |
| 82-87 | narrow screens | the layout below 720 pixels | both pages | — |
| 88-109 | the roadmap and the changelog | the version cards, their status bar and pill, the changelog's entries | `app.js` | — |
| 110-112 | the footer and inline code | the footer; code | both pages | — |
| 113-151 | the Dev Log | the list's cards, a post, its navigation | `blog.html`, `blog.js` | — |

## `papers/figures/figure1_crossover.py` — 132 lines

Run by hand to draw Figure 1 of `papers/flat-vs-tree.md`; needs numpy and matplotlib, which the package does not.

| lines | what it is | what it does | called by | calls |
|---|---|---|---|---|
| 1-29 | the docstring | the model, its constants, and what in it is robust | — | — |
| 30-33 | imports | numpy and matplotlib | — | — |
| 34-48 | the model | the constants; flat cost linear in the number of tools, tree cost a root plus a menu per level | the plot | — |
| 49-58 | the crossover and the data | the first count where flat costs as much as the tree; the points | the plot | the model |
| 59-70 | the style | fonts and colours | the plot | — |
| 71-98 | the plot | the two curves, the crossover, the two measured points and the gap between them | — | matplotlib |
| 99-118 | the axes | log scales, limits, labels, title, tick format, grid, legend | — | — |
| 119-132 | the caption and the files | the caption; the SVG and PNG beside the script; the numbers printed | a person | — |
