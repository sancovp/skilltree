<p align="center"><img src="assets/header.svg" alt="SkillTree" width="100%"></p>

# SkillTree

![Licence](https://img.shields.io/github/license/sancovp/skilltree) ![Version](https://img.shields.io/pypi/v/agent-skilltree) ![Stars](https://img.shields.io/github/stars/sancovp/skilltree?style=social) ![Last commit](https://img.shields.io/github/last-commit/sancovp/skilltree)

SkillTree turns a flat folder of agent skills into a tree that a model walks one layer at a time. Every skill gets an
address (`0`, `0.1`, `0.1.1`), every branch tells the model what lies below it and how to go down into it, and a set
of checks keeps the tree true as skills are added, moved or removed. It is a Python library and a command line,
`skilltree`, for Python 3.11 or later, published on PyPI as `agent-skilltree`, and it ships as a Claude Code plugin whose one skill teaches
Claude to install and use it.

## The problem it solves

Claude Code loads a skills folder one layer deep: every skill in `~/.claude/skills` or a project's `.claude/skills` is
offered to the model at once, and a `.claude` folder nested inside another is never loaded. With ten skills that costs
nothing. With a hundred, every skill's description is in front of the model on every turn, and choosing the right one
gets worse as the pile grows, because the model has to work out, each time, how the skills relate — which is general
and which is specific, which belongs under which — from a list that no longer says.

Those relations are already there in the skills themselves; the flat folder throws them away. The platform ships the
nodes and forbids the edge: no skill can cause a deeper skill to be loaded. SkillTree puts the edges back on the disk.
A model then reads the top layer, chooses a branch, and reads into it, so what it holds at any moment grows with how
deep it has gone, not with how many skills exist.

## Install

```
pip install agent-skilltree
```

## First use

The Install line installs the command alone; where a Python refuses a system-wide install (one its maker manages),
install it in a virtual environment or with `pipx install agent-skilltree`. In Claude Code, install
the plugin instead, from a shell where Claude Code's `claude` command is installed: it is listed in `sancrev-marketplace`, the catalog of its author's plugins (the Marketplace link under
Links):

```bash
claude plugin marketplace add sancovp/sancrev-marketplace
claude plugin install skilltree@sancrev-marketplace
```

The plugin brings the skill that teaches Claude SkillTree — the first time Claude needs the `skilltree` command and does
not find it, the skill has it run `pip install agent-skilltree` in the Python on its PATH — and the position hook, which
shows Claude where it stands each time it reads into a tree. Once installed, `claude plugin list` shows
`skilltree@sancrev-marketplace` enabled, and a new session's skills hold `skilltree:skilltree`.
`skilltree --version` answers once the command is installed.

Then point it at a project: the folder that holds a `.claude/skills` folder, or a `.claude` folder itself. A skill is a
folder in it holding a `SKILL.md` whose frontmatter carries a `name` and a `description` — a skill missing either does
not load; when `emit` roots a skill with no description it writes one, a summary of what the skill opens to, and
`skilltree validate`, which checks a tree, refuses a node whose skill lacks either — as
`.claude/skills/deploy/SKILL.md` does:

```markdown
---
name: deploy
description: ship the current branch to production, and roll it back if a check fails
---

The steps the skill teaches.
```

Run these in order — see what shape it is in, turn it into a tree, then show it, search it and undo it (`~/my-project` stands for your own project folder, and `--name` for the name its
root takes):

```bash
skilltree cohere ~/my-project            # is it a tree, or a flat pile with no root?
skilltree emit ~/my-project --root-forest --name my-project   # make it a tree, in place
skilltree tree ~/my-project              # show the tree, every skill by its address
skilltree search ~/my-project "deploy rollback"   # rank every skill and the root, the best ten (--limit for more); each hit shows its address
skilltree search ~/my-project "deploy rollback" --scope 0.2   # rank only inside the branch at 0.2, an address the tree command printed
skilltree unemit ~/my-project            # put everything back exactly as it was, a flat pile cohere reports again
```

`emit --root-forest` moves each skill folder whole into a folder of its own beside `.claude` (inside it, when the folder
pointed at is a `.claude` folder), which holds that node's `.claude/skills`, gives the root of a folder of two or more skills the project's name or `--name`'s (a folder of one skill
is already a tree of one, rooted at that skill), writes the tree's manifest, `skilltree.json`, writes beside each node's skill its positional map
(`<address>-<name>-where-you-are`), and records every move in `.emit-journal.json`, which `unemit` replays backwards — so commit the project first, or
copy it, and `unemit` is the undo. The root it synthesizes is a skill chain (`sc`), and
each skill it roots stays a plain skill (`skill`). On the tree it builds every skill is one branch of the root, numbered in name order, so a
scope keeps one skill; on a nested tree a scope keeps a branch and everything beneath it. `cohere` exits 1 while it finds
a drift, a flat pile with no root among them, and 0 once the tree is coherent. Your user-level skills are walked the same
way: `skilltree cohere ~/.claude`, and `emit --root-forest` there moves them out of `~/.claude/skills` into the tree,
`unemit` moving them back.

Then open Claude Code in the project: of the whole tree it offers only the root's two skills, `0-my-project` and its
positional map `0-my-project-where-you-are`, which says where in the tree Claude stands. A new session's list of skills
shows those two beside Claude Code's own, and no deeper node. When Claude uses
its Read tool on the breadcrumb a branch's skill ends with, Claude Code loads that branch's own skills folder — its skill,
which ends with its children's breadcrumbs — and the position hook shows Claude where in the tree it stands.

From a clone of the repository, `pip install -e .` installs the same command as the Install line.

From Python, run from an empty folder:

```python
from skilltree import SkillTree, TreeNode, materialize, validate

tree = SkillTree(TreeNode("root", "sc", children=[TreeNode("debug", "cor"), TreeNode("explain", "cor")]))
materialize(tree, "out/", coords=True)    # write it to disk, each node named by its address (0, 0.1, 0.2)
assert validate("out/") == []             # every branch can be walked
```

The snippet runs in a Python where `agent-skilltree` is installed — a `pipx` install gives you the command alone, so
install it with `pip` into the Python you run. It prints nothing when the tree is valid, and leaves the tree in `out/` in the folder it runs from, apart from any
project, where `skilltree tree out/` shows it.

Each node names its kind, which says what its skill holds: `skill` a plain skill, `sc` a skill chain (a sequence of
skills composed into one), `cor` a chain of reasoning, `ac` an attention chain. Here the root is a skill chain over two
chains of reasoning.

## Its interface

<details>
<summary><b>Show its interface</b></summary>

The command line, `skilltree <command>`:

| command | what it does |
|---|---|
| `discover <root>` · `tree <root>` | read the tree that is actually on disk and print it, every skill by its address and kind: `discover` reads the folders alone, and `tree` takes each node's kind from the manifest beside the tree when there is one |
| `cohere <root>` | report where the tree on disk has drifted from its recorded shape; exits 1 on any drift |
| `emit <root> [--root-forest] [--name N] [--localize]` | rewrite addresses and breadcrumbs in place; `--root-forest` turns a flat folder into a tree, moving each skill whole and recording every move |
| `unemit <root>` | undo the last journaled step — a tree-making `emit` or a `place` — exactly; run again, the step before |
| `place <skill> --into <node> --tree <root> [--name N] [--kind K] [--description D]` | put a skill folder under a node: a new name becomes a new child, a name the node has becomes that child's next version, the earlier kept on disk and the breadcrumb led to the newest |
| `relink <root> [--localize]` | rewrite only the breadcrumb paths: relative (what you ship) or absolute for this machine |
| `build <manifest> <root> [--localize]` | write a tree from its manifest, then check it |
| `validate <root>` | check that every node loads and every breadcrumb leads somewhere |
| `map <folder> [--write]` | render any folder as one addressed index file |
| `search <folder> <query> [--scope C] [--ext E] [--limit N] [--all-versions]` | ranked search over any folder, optionally inside one branch; a skill kept in several versions answers with its newest unless every version is asked for; each hit's `version` is the skill's `version` field when it is a whole number, and 1 otherwise |
| `fold <target> --into <node> --tree <root> [--kind K] [--what-for TEXT] [--name NAME] [--absolute]` | add a pointer row to a node's table; `--kind` names a kind a detector speaks for |
| `adapt codex\|gemini <root> [<target>] [--node N]` | write the layer of a node — its skill and each child's, with their summaries — into the `.agents/skills/` folder Codex or Gemini reads, each skill saying how to descend under that agent |
| `detectors` | list the detectors installed: each kind SkillTree has been taught beyond a skill |
| `project <root> <target> [--policy progressive\|flat] [--link absolute\|relative] [--node N]` | surface a tree into a skills folder as links, the place recorded so a link removed is reported and restored |
| `unproject <root> <target>` | retire a place a tree was projected into: its links removed and its record dropped |
| `position [<root>] [--node N] [--all] [--hook]` | write and show a node's positional map — where it is, the path down to it, every top-level branch and the siblings at each level; `--hook` is the hook the plugin installs, run after every Read |
| `notify <root> [--rules-dir D] [--remedy TEXT]` · `watch <root> [--interval S] [--once] [--remedy TEXT]` | write the tree's health into one notice file, once or on a timer |
| `demo` | build a small tree, walk it, check it, break it, and show the check catching the break |

The library, `import skilltree`: `Skill` (one skill folder, read and written whole), `SkillTree`, `TreeNode`, `parse_identity`, `parse_version`, `version_identity`,
`logical_name` and `newest` (the model), `materialize` and `validate` (write and
check), `discover`, `cohere`, `emit`, `place`, `unemit` and `watch` (coherence), `project`, `link_tree` and `build_forest` (surfacing), `Detector`, `Problem`, `detectors`, `refresh_detectors`, `register`, `add_row` and `fold` (detectors and rows), `build_map`, `build_index` and `search` (navigation), and `adapters`,
`adapter` and `ADAPTERS` (other coding agents), and `position`, `write_maps`, `register_section`, `placements`,
`missing_placements`, `restore_placements` and `unproject` (the positional map and the places a tree is projected into).

</details>

## How it works

SkillTree uses the only three levers the platform leaves open. **Placement**: each node is a plain folder carrying its
own one-skill `.claude/`, so the path is the coordinate. **The inert nested `.claude`**: only the top layer loads, so
deeper nodes stay out of context until entered. **Breadcrumbs**: each node's `SKILL.md` ends with what lies below it
and the instruction to Read into it. A coordinate stands in for a node's identity and a breadcrumb for an edge —
emulations of what a graph would hold natively.

So a tree is plain folders. The root's skill lives at `<root>/.claude/skills/0-<root>/SKILL.md`; each child is a
folder beside that `.claude`, holding its own one-skill `.claude/skills/`, and only the root's skill is offered at
first. The root's `SKILL.md` ends with two generated parts: an index summary, which names everything reachable below
it so that a search for a deep skill still finds the branch that leads to it, and the breadcrumbs, one line per child
of the form ``- 0.1-debug (cor): Read `debug/.claude/skills/0.1-debug/SKILL.md` ``.

Descending is reading. When the model uses Claude Code's Read tool on a child's `SKILL.md`, Claude Code loads that
folder's layer — its `CLAUDE.md`, its rules and its skills — and nothing below it; a folder outside the project loads
nothing when read. A shell `cat` of the same file loads nothing either, so every breadcrumb says Read, never `cat`.

The shape is recorded in a manifest, `skilltree.json`, beside the tree. Breadcrumbs and the manifest's paths are
relative, so a tree names no machine and still works when copied; installing a tree writes them absolute for the place
it is installed. Because the platform does nothing to keep such a structure intact, SkillTree keeps it itself:
`validate` refuses a tree a model could not walk, `cohere` names every way the disk has drifted from the manifest,
`emit` repairs it in place, and a watch writes the verdict into one notice file that every session reads, so a broken
tree announces itself.

Wherever the model stands in a tree it is also shown, without asking, where it is: each node's folder holds a generated
map skill — the node's address, the path down to it, every top-level branch and the siblings at each level — which
loads with the node, and the plugin's hook hands it to the model the moment it Reads into a node. So a model deep in a
tree never loses the shape of the whole.

## What it needs

Python 3.11 or later and the `click` package, which pip installs with it. Search uses SQLite's FTS5, which ships with
Python. Walking a tree by its breadcrumbs needs a coding
agent whose file reader loads a folder's skills when it reads a file there, as Claude Code's does; Codex and Gemini,
which load skills from an `.agents/skills/` folder instead, walk the same tree through `skilltree adapt`.

## Roadmap

| version | what it holds | where it stands |
|---|---|---|
| **0.1.0** | the tree and its gate: materialize, validate, discover, cohere, emit, unemit, the watch and its notice, the command line. | reached |
| **0.2.0** | one product: map and search folded in as commands, and the tree view. | reached |
| **0.3.0** | rows on a node: a node holding pointer rows to skill folders, the operation that adds one, project, and the check that every row resolves. | reached |
| **0.4.0** | trees that ship portable: relative breadcrumbs and manifest paths, localized only at install. | reached |
| **0.4.1** | the install line names this package. | reached |
| **0.4.2** | the design and its face: every file of SkillTree explained in its design, the README written from that design, one roadmap, frontmatter every parser reads, search that finds a tree's skills and answers any query, and no hosted workflow. | reached |
| **0.5.0** | detectors: a package plugs in what SkillTree should detect in a folder beyond a skill, and what a node holds for it; SkillTree itself knows only skills and names nothing built on it, and the exchange, the reports queue and the marketplace modules are gone. | reached |
| **0.6.0** | the checks made true: every gate exiting non-zero on a fault, one rule of addressing, and a notice whose remedy fits the installation. | reached |
| **0.7.0** | versioned skills: a skill placed again keeps its history, and descent and search go to its newest version. | reached |
| **0.8.0** | adapters for other coding agents: the same tree walked under Codex and under Gemini, each by its own emulation of descent. | reached |
| **1.0.0** | the positional map: wherever the agent stands, it is shown the branches above it and around it, and skills placed by the graph that owns them are restored when missing. | reached |
| **1.1.0** | the skill as a type: one model of a skill folder, read and written whole, every field kept, so a program that handles skills builds on it instead of parsing `SKILL.md` its own way. | reached |
| **1.1.1** | a README to start from: how to install the plugin and its position hook, which folder a command is pointed at, what each kind of node means, and what the Marketplace link is, the README read whole by a fresh reader before its release. | reached |
| **1.1.2** | what a re-read of 1.1.1 found: `tree` showing each node's kind as the tree's manifest records it, FIRST USE's search lines meaning what they say, what a search hit's `version` gives, and the plugin published with no root `CLAUDE.md`. | reached |
| **1.2.0** | detectors read once: the installed detectors found once per process and held, with one name that finds them again, so a program measuring many folders pays for the entry points once; a manifest with no `skilltree` key refused in words; emit's message true for a folder of one skill. | reached |

## Links

[PyPI](https://pypi.org/project/agent-skilltree/) · [Marketplace](https://github.com/sancovp/sancrev-marketplace) · [Paper — Flat versus Tree](https://github.com/sancovp/skilltree/blob/master/papers/flat-vs-tree.md) · [Paper — Coordinate-Addressed Skill Trees](https://github.com/sancovp/skilltree/blob/master/papers/skilltree-paper.md)

## Changelog

Every publish is recorded in [CHANGELOG.md](./CHANGELOG.md).

## Licence

MIT License — see [LICENSE](./LICENSE).
