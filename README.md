<p align="center"><img src="https://raw.githubusercontent.com/sancovp/skilltree/HEAD/assets/header.svg" alt="SkillTree" width="100%"></p>

# SkillTree

![Licence](https://img.shields.io/github/license/sancovp/skilltree) ![Version](https://img.shields.io/pypi/v/agent-skilltree) ![Stars](https://img.shields.io/github/stars/sancovp/skilltree?style=social) ![Last commit](https://img.shields.io/github/last-commit/sancovp/skilltree)

SkillTree turns a flat folder of agent skills into a tree that a model walks one layer at a time. Every skill gets an
address (`0`, `0.1`, `0.1.1`), every branch tells the model what lies below it and how to go down into it, and a set
of checks keeps the tree true as skills are added, moved or removed. The tree is laid over the skills where they are —
a mask, one file beside them, with no skill moved, copied or changed — and its plugin shows Claude Code only the tree's
top layer and opens each branch as the model enters it; for an agent with no plugin, the same tree is written out as
folders. It is a Python library and a command line, `skilltree`, for Python 3.11 or later, published on PyPI as
`agent-skilltree`, and it ships as a Claude Code plugin whose skill teaches Claude to install and use it, installed by
the two `claude plugin` commands under First use. It also reads any Claude Code plugin — what the plugin
holds and what Claude Code's own validator says of it — with `skilltree plugin` and `read_plugin`, for the programs
built on it.

## The problem it solves

Claude Code loads a skills folder one layer deep: every skill in `~/.claude/skills` or a project's `.claude/skills` is
offered to the model at once, and a `.claude` folder nested inside another is not loaded at a session's start. With ten skills that costs
nothing. With a hundred, every skill's description sits in the model's context on every turn, and choosing the right one
gets worse as the pile grows, because the model has to work out, each time, how the skills relate — which is general
and which is specific, which belongs under which — from a list that no longer says.

Those relations are already there in the skills themselves; the flat folder throws them away. The platform ships the
nodes and forbids the edge: no skill can cause a deeper skill to be loaded. SkillTree puts the edges back — in a mask
beside the skills, which its plugin shows to Claude Code, or on the disk as folders, for an agent with no plugin — and
it does so without moving a skill out of the folder it was written in, where it belongs to that folder's program. A
model then reads the top layer, chooses a branch, and enters it, so what it holds at any moment grows with how deep it
has gone, not with how many skills exist.

## Install

```
python3 -m venv ~/skilltree-env
source ~/skilltree-env/bin/activate
pip install agent-skilltree
```

## First use

Paste each block below whole, one after another, and they lead from an empty home to a tree, to folders and to a Claude
Code plugin, on an example of three small skills that they make in `~/my-project`. A name in `<angle brackets>` stands for
one of your own, and a block marked as text is there to read, not to paste.

SkillTree needs Python 3.11 or later: `python3 --version` says which you have. The Install lines make an environment of
its own for it, `~/skilltree-env`, step into it and install the `skilltree` command and the library there, which works
wherever Python does: many a Mac has no `pip` command outside such an environment, and many a Python refuses an install
outside one. Step into it again, `source ~/skilltree-env/bin/activate`, in each shell you type `skilltree` in; Claude Code
needs no such step, since the plugin looks for the command there by itself. An older Python answers the install with "No matching distribution found": take a
newer one from python.org, or name it in the first line (`python3.12 -m venv ~/skilltree-env`). Where you have `pipx`,
`pipx install agent-skilltree` gives you the command in every shell, and the command alone: the Python lines below need
the library, so run them in the environment. From a clone of the repository, `pip install -e .` in its folder, with the
environment stepped into, installs the same.

`skilltree --version` says which version you have. The mask comes in 1.3.0, reading a Claude Code plugin in 1.4.0, packing
one in 1.5.0; an older SkillTree is brought up with `pip install -U agent-skilltree`, or `pipx upgrade agent-skilltree`
for a `pipx` install.

In Claude Code, install the plugin as well, from a shell where Claude Code's `claude` command is
installed: the plugin is listed in `sancrev-marketplace`, the catalog of its author's plugins (the Marketplace link under
Links):

```bash
claude plugin marketplace add sancovp/sancrev-marketplace
claude plugin install skilltree@sancrev-marketplace
```

The install ends with `2 userConfig options not yet set`, which is no fault: both may stay so, and what they are for comes
below.

The plugin brings three things. The first is the skill that teaches Claude SkillTree: the first time Claude needs the
`skilltree` command and does not find it, the skill has it install SkillTree with the `python3` of the shell Claude Code
was started from; where that Python refuses, or its folder is not on the PATH, with `pipx`, or into `~/skilltree-env`, the
environment the Install lines make. After those lines it is there already, and the skill installs nothing.
The second is the mod, a module of hooks Claude Code runs inside itself, which shows Claude Code's list of skills
through the tree and opens a branch when Claude enters it. The third is the position hook, which shows Claude where it
stands each time it reads into a tree. The mod and
the hook run the `skilltree` command on the PATH Claude Code was started with, or, where there is none, the one in
`~/skilltree-env`, where the Install lines put it. Where neither is there they change nothing, and one line beneath the
list of skills says so. The plugin has two settings, either of which may stay empty. `masks` names masks
the plugin does not find by itself: it finds every mask in or above the folder a session works in (below), so a mask
needs naming here only when it is kept outside that walk — a mask in one folder pointing at skills in another — each a
`skilltree-mask.json` or the folder holding one, several separated by commas. `remedy` is the line the plugin puts under
a folder's skills no tree covers, `{folder}` in it standing for that folder (`skilltree view --remedy` takes the same).
`claude plugin configure skilltree@sancrev-marketplace` shows both, and saves them from a JSON object of one-line
strings on its standard input, `<your folder>` below standing for the folder that holds your mask:

```text
echo '{"masks": "<your folder>/skilltree-mask.json"}' | claude plugin configure skilltree@sancrev-marketplace --values-stdin
```

Once installed, `claude plugin list` shows `skilltree@sancrev-marketplace` enabled, and a new session's skills hold
`skilltree:skilltree`.

Then point it at a project: the folder that holds a `.claude/skills` folder, or a `.claude` folder itself. A skill is a
folder in it holding a `SKILL.md` whose frontmatter carries a `name` and a `description` — `skilltree validate`, which
checks a tree, refuses a node whose skill lacks either. This makes the example, a project with three skills, `build`,
`deploy` and `rollback` (a `~/my-project` of your own would be written into: move it away first):

```bash
mkdir -p ~/my-project/.claude/skills/build ~/my-project/.claude/skills/deploy ~/my-project/.claude/skills/rollback
cat > ~/my-project/.claude/skills/build/SKILL.md <<'EOF'
---
name: build
description: build the project and run its tests
---

The steps the skill teaches.
EOF
cat > ~/my-project/.claude/skills/deploy/SKILL.md <<'EOF'
---
name: deploy
description: ship the current branch to production, and roll it back if a check fails
---

The steps the skill teaches.
EOF
cat > ~/my-project/.claude/skills/rollback/SKILL.md <<'EOF'
---
name: rollback
description: put the last good release back
---

The steps the skill teaches.
EOF
```

Every set of skills is rooted: a folder of skills with no single root is a tree owed its root, never a valid shape —
SkillTree calls such a folder a bare forest, and `cohere` reports one until a tree is laid over it. For skills of your
own, put your project's folder in place of `~/my-project` and the name its root is to take after `--name`. Point `cohere`,
`mask` and `emit` at the folder the skills belong to, never at the skills folder inside it: `~/my-project`, not
`~/my-project/.claude/skills`, and for your own user-level skills `~/.claude`.

```bash
skilltree cohere ~/my-project
skilltree mask ~/my-project --name my-project --dry-run
skilltree mask ~/my-project --name my-project
skilltree validate ~/my-project
skilltree tree ~/my-project
skilltree view ~/my-project
skilltree enter 0.2-deploy --tree ~/my-project
skilltree search ~/my-project "deploy rollback" --scope 0.2
```

`tree` answers:

```text
0-my-project (sc)
  0.1-build (skill)
  0.2-deploy (skill)
  0.3-rollback (skill)
```

What each does, line by line:

1. `cohere` says what shape the folder is in: a flat pile, a bare forest whose skills have no address yet
   (uncoordinated). It exits 1, as it does whenever it finds something.
2. `mask --dry-run` prints the tree it would lay, and writes nothing.
3. `mask` lays the tree over the skills where they are: one file, nothing moved.
4. `validate` checks that every skill the mask points at loads.
5. `tree` shows the tree, every skill by its address. With skills of your own, read each address from here.
6. `view` shows what Claude Code's list will show: the root and its children, each by its identity.
7. `enter` shows what a model gets when it enters `0.2-deploy`: its skill, its children, where it stands.
8. `search --scope 0.2` ranks only inside the branch at `0.2`.

`mask` writes one file, `skilltree-mask.json`, beside `.claude` (inside it, when the folder masked is a `.claude` folder
itself), and moves, copies and writes into no skill: each node of the tree points at its skill where it is. One root is
made over all the project's skills, every branch numbered in name order — the skills of folders below the project are
branches too, and a skill in a folder below keeps beneath it the skills of the folders inside that folder
(`tools/.claude/skills/lint` with `tools/fmt/.claude/skills/fmt` gives `lint`, and `fmt` under it): the root takes the
project folder's name or `--name`'s and is a skill chain (`sc`), and each skill a plain skill (`skill`), kinds named at
the end of this section. Where the project's skills already make one tree — a folder of one skill, or a project with no
skill of its own and one folder below whose skill heads the rest — no root is made: the tree is rooted at that skill,
and `--name` names nothing. A node is called by its
identity, its address and its name joined, `<address>-<name>`: `0.2-deploy`. A node's name is its skill's folder name
— `deploy` for `.claude/skills/deploy/` — and `enter`, `place --into` and the library find a node by it; the
frontmatter `name` is what Claude Code lists the skill by, and `view` names the skills a mask stands in place of that
way. In these examples the two are the same; where they differ, address a node by its folder's name. `mask` refuses a folder that is already
masked, so an arranged mask is never overwritten, and a folder a tree in folders already covers (a `skilltree.json` in
it or above it, the folder form's manifest, described below). That starting tree has the tree's form but not
yet its meaning: every skill not in a folder below is a child of the root, so Claude Code's list shows the root and
each of them, one line apiece, and grows shorter only as skills are put under branches. Which skill belongs under which
is arranged by you, or by Claude reading the skills, moving nodes in the mask through the library. This puts `rollback`
under `deploy`: it writes the lines that do it into a file, `~/arrange.py`, and runs them (for your own project, put its
folder and two of its skills' names in their place):

```bash
cat > ~/arrange.py <<'EOF'
from pathlib import Path
from skilltree import SkillTree

path = Path.home() / "my-project" / "skilltree-mask.json"
tree = SkillTree.load(path)
rollback = next(c for c in tree.root.children if c.name == "rollback")
deploy = next(c for c in tree.root.children if c.name == "deploy")
tree.root.children.remove(rollback)
deploy.children.append(rollback)
tree.save(path)
EOF
python ~/arrange.py
skilltree tree ~/my-project
```

Now `rollback` sits under `deploy`:

```text
0-my-project (sc)
  0.1-build (skill)
  0.2-deploy (skill)
    0.2.1-rollback (skill)
```

`skilltree place <skill folder> --into <node> --tree <folder>` puts a skill from anywhere under a node, as a pointer;
`--into` takes the node's identity, address or name. This makes a skill outside the project and places it under `deploy`:

```bash
mkdir -p ~/more-skills/announce
cat > ~/more-skills/announce/SKILL.md <<'EOF'
---
name: announce
description: tell the team what was shipped
---

The steps the skill teaches.
EOF
skilltree place ~/more-skills/announce --into 0.2 --tree ~/my-project
skilltree tree ~/my-project
skilltree cohere ~/my-project
```

`tree` shows it beside `rollback`, and `cohere` says that the tree is coherent:

```text
0-my-project (sc)
  0.1-build (skill)
  0.2-deploy (skill)
    0.2.1-rollback (skill)
    0.2.2-announce (skill)
```

`place` moves no node: a skill the tree already points at, placed under another node, is pointed at by two nodes. A skill
placed again under the node it already sits under becomes that child's next version, the earlier kept: `announce` placed
once more would be `0.2.2-announce-v2`. Moving a node is the library's, as above, and so is taking out the node of a skill
that is gone for good, `deploy.children.remove(rollback)`. `cohere` exits 1 while it finds a drift —
a flat pile with no root, a skill renamed, moved or gone, a skill no node points at, which it names with the `place`
line that puts it under a node, a skill whose description has changed since while the tree still shows the old one, two
skills of one folder with one name — and 0 once the tree is coherent. Your user-level skills are masked the same way: `skilltree mask ~/.claude` writes the file inside
`~/.claude`, and the plugin reads that mask from every session.

Then start a new Claude Code session in the project, with the plugin installed, from any shell. Leave it with `/exit`, and you are back where you were:

```bash
(cd ~/my-project && claude)
```

The list of skills is sent when a session starts or is compacted, so a session already running keeps the list it was sent.
Its list shows the tree's root
and its children, each by its identity — here `0-my-project`, `0.1-build` and `0.2-deploy` — in place of the flat pile, and
every skill outside the tree as before, with one line under the skills of each folder no tree covers — your own
`~/.claude` among them until you mask it — saying they are not under a tree and giving `skilltree mask <folder>`; a node
deeper down, `0.2.1-rollback`, is reached by entering its branch.
`skilltree view ~/my-project` prints what a new session there is shown, given `--mask` for each mask the plugin's
`masks` setting names, and `--also` for each folder below whose skills Claude Code has added since the session started
(below); `enter` takes the same two. The plugin finds the masks by walking up, the way Claude Code finds a `CLAUDE.md`: from the folder
Claude Code is started in, and from each folder below whose skills Claude Code adds when Claude reads a file there, a
`skilltree-mask.json` in that folder or any folder above it, or inside the `.claude` of one — your own `~/.claude`
among them — and those its `masks` setting names. When Claude calls the Skill tool with a node's identity (`0.2-deploy`), the plugin answers with
that node's skill, read where it lives, its children by identity, and where in the tree it stands, so Claude goes down
one layer at a time; the page names all that lies below, too. The list is what Claude Code sends the model, so to see it, ask Claude which skills it has, or to
use the skill `0.2-deploy`. A list still showing the flat pile means the mod is not running: the plugin is not
enabled, or is older than 1.3.0 and carries no mod — `claude plugin list` shows which, and `claude plugin update
skilltree@sancrev-marketplace` brings it up, applied when Claude Code starts again; or the `skilltree` command is neither on
the PATH Claude Code was started with nor in `~/skilltree-env`, which a line beneath the list says; or this
Claude Code does not run a plugin's hooks module (`claude update` brings one that does), and to a Claude Code that cannot run it the tree is given as folders, by `export`
below. Without the plugin, Claude Code shows the skills exactly as it did before the mask.

Another program that shows an agent its skills — not Claude Code, or a tool of your own — gets the same list from
`skilltree listing <folder>`: give it, on standard input, the JSON list of skills the program would show, each with a
`name` and, where known, the `path` of its `SKILL.md`, and show what it prints back, each mask's top layer in place of the
skills it covers. Where that program keeps skills in a folder of its own, `skilltree mask <folder> --skills <that skills
folder>` puts them under the same tree, and `skilltree enter <node> --tree <folder> --tool <name>` gives a node's page worded
for the tool its agent enters a node with, or `--shell` for an agent that runs commands.

To give the tree to a Claude Code without the plugin, `skilltree export` writes it out as folders, into a target folder that is new or empty (it refuses one that holds anything): each node a folder of its own holding its skill, copied, the target of every row it holds copied with it
(a row points at something beside the skills that is not a skill, a Claude Code plugin among them, below), and a
branch's skill ending with breadcrumbs — one
line per child naming the child's `SKILL.md` — that the Read tool follows, which Claude Code answers by loading that
folder's skills. The paths in them are whole, so a tree moved or copied afterwards is brought right in its new place by
`skilltree relink <tree> --localize`; `skilltree relink <tree>` writes them relative, for a tree you ship as folders; do that before it goes to GitHub or to anybody, since whole paths name your
computer's folders, and `export` says so in its last line. The tree's manifest, the file recording its shape, is `skilltree.json`, and `skilltree validate` checks it:

```bash
skilltree export ~/my-project ~/my-tree
skilltree validate ~/my-tree
```

Start that Claude Code in `~/my-tree`:

```bash
(cd ~/my-tree && claude)
```

It is offered the root's skill alone, and goes down by reading the files the breadcrumbs name. `skilltree emit <folder> --root-forest` makes the same form in place from a flat folder, moving
every skill into a folder of its own and recording each move, so `skilltree unemit` puts everything back byte for byte, also
after you have renamed or moved the folder.

To hand your skills to someone else, `skilltree pack` makes a Claude Code plugin of them, in a folder that is new or
empty: a masked folder or a tree in folders becomes a plugin whose one listed skill is the tree's root, the rest of the
tree beneath it, and a folder of skills with no tree over it a plugin that lists each of them. It asks Claude Code's own
validator before it writes anything, so what Claude Code refuses is not made; where there is no `claude` command it says
the plugin was not checked. Everything in a skill's folder goes along: `pack` names the files whose names begin with a
dot, and refuses a link that leads out of the folder, since the plugin would hold what it leads to. `--parts <folder>` puts that folder's files into the plugin beside the skills — a
`README.md`, an `agents/` folder — and `--manifest <file>` takes a JSON file of further `plugin.json` keys. Run it again
after your skills change: it replaces what it wrote and keeps what you added.

`claude plugin validate` is Claude Code's own check of a plugin. It ends in "Validation passed"; the lines it marks with a
cross before that, for a README, a licence and an icon, are what Anthropic's public plugin directory asks of a plugin
handed in there, and do not count against yours — `--parts` and `--manifest` put them in when you want them.

```bash
skilltree pack ~/my-project ~/my-plugin --version 1.0.0 --description "how we ship" --author "you"
claude plugin validate ~/my-plugin
```

The plugin is made and checked. This starts a session of Claude Code with it, whose list of skills shows
`my-plugin:0-my-project`; leave the session with `/exit`:

```bash
claude --plugin-dir ~/my-plugin
```

Codex and Gemini walk either form through `skilltree adapt codex <folder>` and `skilltree adapt gemini <folder>
<target>`, which write the layer of the node they stand at into the `.agents/skills/` folder each reads: for Codex in the
node's own folder, for Gemini in the target, the folder Gemini reads its skills from.

A tree's nodes are skills. Every other kind of thing a folder holds is told to SkillTree by a detector, a plug-in a
package registers under the Python entry-point group `skilltree.detectors`. SkillTree ships one detector itself, for a
Claude Code plugin — any plugin, another maker's or your own, not only SkillTree's: a folder holding
`.claude-plugin/plugin.json` — and `skilltree detectors` lists every detector installed. `skilltree plugin <folder>`
asks Claude Code's own validator, `claude plugin validate`, what the plugin holds, and prints its name and version, a
line counting its parts, one line per kind of part naming them, and every error and warning the validator gives. This
puts a plugin into the project, in `kit` beside its `.claude`, with one skill and one hook, and reads it (a manifest with
no `author` draws a warning from the validator):

```bash
mkdir -p ~/my-project/kit/.claude-plugin ~/my-project/kit/skills/lint ~/my-project/kit/hooks
cat > ~/my-project/kit/.claude-plugin/plugin.json <<'EOF'
{"name": "kit", "version": "2.0.0", "description": "the kit plugin", "author": {"name": "you"}}
EOF
cat > ~/my-project/kit/skills/lint/SKILL.md <<'EOF'
---
name: lint
description: find what is untidy in the code
---

The steps the skill teaches.
EOF
cat > ~/my-project/kit/hooks/hooks.json <<'EOF'
{"hooks": {"PreToolUse": [{"matcher": "Bash", "hooks": [{"type": "command", "command": "true"}]}]}}
EOF
skilltree plugin ~/my-project/kit
```

It answers:

```text
kit 2.0.0 — 1 skill · 1 hook
  hooks: PreToolUse
  skills: kit:lint
```

It needs Claude Code's `claude` command on the PATH: without it, it prints the plugin's name and version, `its parts
unread` and one warning naming Claude Code as what to install, and exits 0, since what it could not read is unknown, not
wrong. It exits 1 when the validator refuses the plugin — a `plugin.json` whose `version` is a number is refused, and
its parts are then left unread — or when the folder holds no plugin; `--json` prints the same as data. From Python,
`from skilltree import read_plugin`; `read_plugin(folder)` returns a dict: `ok`, true when no finding is an error;
`row`, `None` when the folder holds no plugin, else the plugin's `name`, `what_for` (its description), `skill_path` (its folder, absolute), `version` and, when the
validator read them, `parts` (its parts by kind) and `holds` (the line counting them); and `findings`, a list of
`Problem` records, each with its `kind`, `level`, `detail`, `file`, `why`, `fix` and `detector` as attributes.
Installing a plugin stays Claude Code's (`claude plugin install`). A row is a pointer: a name, what it is for, where its
skill lives, and whatever else its detector adds. A plugin whose folder sits directly in the folder masked — beside its
`.claude`, as `kit` does here, or inside it when the folder masked is a `.claude` folder itself — is also a row of the
tree's root, and one deeper down is not, nor one that keeps skills of its own in its `.claude/skills`: those skills are
branches of the tree, as any folder's below are, and that plugin has no row. Nor is the folder masked a row of its own
tree, plugin or not: it is the tree's root. A plugin's own skills folder, `skills/`, is no `.claude/skills`, so `mask`
pointed at a plugin that keeps its skills only there says it holds no skill to mask. A row holds the
plugin's version and the line counting its parts, in a table headed "Claude Code plugins" on the root's page,
which `skilltree enter 0 --tree ~/my-project` shows. `mask` gives the root a row for each plugin beside the skills when
it lays the tree, so a plugin is put there before the project is masked, and `emit --root-forest` does the same when it
makes a tree in folders; `validate` runs the validator on each such row, so a plugin Claude Code refuses makes
`validate` refuse the tree until the plugin is fixed.

A tree can be made from Python alone, with no skills to begin from. This writes one into `~/first-tree/out` and shows it;
the last line of the program holds when every branch can be walked:

```bash
mkdir -p ~/first-tree
cat > ~/first-tree/first_tree.py <<'EOF'
from pathlib import Path
from skilltree import SkillTree, TreeNode, materialize, validate

out = Path.home() / "first-tree" / "out"
tree = SkillTree(TreeNode("root", "sc", children=[TreeNode("debug", "cor"), TreeNode("explain", "cor")]))
materialize(tree, out, coords=True)
assert validate(out) == []
EOF
python ~/first-tree/first_tree.py
skilltree tree ~/first-tree/out
```

```text
0-root (sc)
  0.1-debug (cor)
  0.2-explain (cor)
```

`materialize` writes into a folder that is new or empty, or over the tree it wrote there before; a folder that holds anything of yours it refuses, and leaves as it was. Each node names its kind, which says what its skill holds: `skill` a plain skill, `sc` a skill chain (a sequence of
skills composed into one), `cor` a chain of reasoning, `ac` an attention chain. Here the root is a skill chain over two
chains of reasoning.

To take a tree off a project, `unmask` removes the mask's file, and its arrangement with it; the skills are exactly as they
were:

```bash
skilltree unmask ~/my-project
```

## Its interface

<details>
<summary><b>Show its interface</b></summary>

The command line, `skilltree <command>`:

| command | what it does |
|---|---|
| `mask <folder> [--name N] [--skills S] [--dry-run]` | lay a tree over a folder's skills where they are: one file, `skilltree-mask.json`, every node pointing at its skill, nothing moved; `--skills` takes in a skills folder kept elsewhere, and `--dry-run` prints the tree and writes nothing |
| `unmask <folder>` | take the mask off; nothing else was written |
| `view <folder> [--json] [--mask M] [--also D] [--remedy R]` | what Claude Code's list of skills shows a session standing at that folder: each mask's top layer, the skills it stands in place of, and each folder of skills no tree covers with the line that says how to bring it under one |
| `listing <folder> [--mask M] [--also D] [--remedy R]` | any program's list of skills, read as JSON on standard input, as it should be shown: each mask's top layer in place of the skills it covers, every other skill as given, and a note under each folder no tree covers |
| `enter <node> --tree <folder> [--mask M] [--also D] [--tool T] [--shell]` | what a model gets when it enters a node of a mask: its skill, read where it lives, its children, where it stands, and how it enters the next — by the Skill tool, by tool `T`, or by running this command |
| `export <folder> <target>` | write a mask out as a tree of folders in an empty folder, every skill and every row's target copied, checked by `validate` — the form an agent with no plugin walks |
| `discover <root>` · `tree <root>` | read the tree that is actually on disk and print it, every skill by its address and kind: `discover` reads the folders alone, and `tree` takes from the manifest or the mask beside the tree, when there is one, each node's kind and which folders are nodes |
| `cohere <root>` | report where a tree has drifted from its recorded shape — in a mask, a skill moved, renamed or gone, a skill no node points at, or a plugin beside it that no row points at; exits 1 on any drift |
| `emit <root> [--root-forest] [--name N] [--localize]` | a tree in folders: rewrite addresses and breadcrumbs in place; `--root-forest` turns a flat folder into a tree of folders, moving each skill whole and recording every move |
| `unemit <root>` | a tree in folders: undo the last journaled step — a tree-making `emit` or a `place` — exactly, wherever its folder stands now; what you wrote or put there since the step is kept in `.skilltree-kept` in that folder, and named; run again, the step before |
| `place <skill> --into <node> --tree <root> [--name N] [--kind K] [--description D] [--localize]` | put a skill under a node: a new name becomes a new child, a name the node has becomes that child's next version, the earlier kept and the newest the one entered; in a mask a pointer, in folders a copy |
| `relink <root> [--localize]` | a tree in folders: rewrite only the breadcrumbs: their paths, relative (what you ship) or absolute for this machine, and one that says `cat`, which loads nothing, as the Read it stands for |
| `build <manifest> <root> [--localize] [--keep-mine-beside]` | write a tree of folders from its manifest, or from that of a tree that stands elsewhere, then check it: into a new or empty folder, or over a tree of SkillTree's own; a folder that holds anything else, or a tree with a page changed by hand, is refused, and left as it was; with `--keep-mine-beside` each changed page is copied into `<root>/.skilltree-kept` first, and named; a row you added with `fold` that the manifest lacks is named, and the manifest that holds it kept there |
| `validate <root>` | check that every node loads and every breadcrumb, or in a mask every pointer, leads somewhere |
| `map <folder> [--write]` | render any folder as one addressed index file; `--write` puts it into the folder's `CLAUDE.md` between two marks, and a file with words of yours between them is copied into `<folder>/.skilltree-kept` first, and named |
| `search <folder> <query> [--scope C] [--ext E] [--limit N] [--all-versions]` | ranked search over any folder, optionally inside one branch; a skill kept in several versions answers with its newest unless every version is asked for; each hit's `version` is the skill's `version` field when it is a whole number, and 1 otherwise |
| `fold <target> --into <node> --tree <root> [--kind K] [--what-for TEXT] [--name NAME] [--absolute]` | add a pointer row to a node's table; `--kind` names a kind a detector speaks for |
| `adapt codex\|gemini <root> [<target>] [--node N]` | write the layer of a node — its skill and each child's, with their summaries — into the `.agents/skills/` folder Codex or Gemini reads, each skill saying how to descend under that agent; Gemini needs `<target>`, the folder it reads its skills from, and Codex's defaults to the node's own folder |
| `detectors` | list the detectors installed: the Claude Code plugin detector SkillTree ships, and each kind a package has taught it |
| `plugin <folder> [--json]` | read the Claude Code plugin in a folder — any plugin, not only SkillTree's — through Claude Code's own validator: its name, version and parts by kind, and every error and warning the validator gives; exits 1 on an error, or when the folder holds no plugin |
| `pack <folder>... <target> [--name N] [--version V] [--description D] [--author A] [--manifest F] [--parts P]` | make a Claude Code plugin in `<target>` of the tree or the skills in each folder: a tree is listed as its root and walked down from it, skills with no tree over them are listed each; read by Claude Code's validator before it is written, and refused, exit 1, on an error; `--name` defaults to the target folder's name |
| `project <root> <target> [--policy progressive\|flat] [--link absolute\|relative] [--node N]` | a tree in folders: surface it into a skills folder as links, the place recorded so a link removed is reported and restored; a file, a folder or a link of yours under a link's name is refused, never replaced |
| `unproject <root> <target>` | retire a place a tree was projected into: its links removed and its record dropped |
| `position [<root>] [--node N] [--all] [--hook]` | write and show a node's positional map — where it is, the path down to it, every top-level branch and the siblings at each level; `--hook` is the hook the plugin installs, run after every Read |
| `notify [<root>] [--every F] [--rules-dir D] [--remedy TEXT]` · `watch [<root>] [--every F] [--interval S] [--once] [--remedy TEXT]` | write the tree's health into one notice file, `00-system-notifications.md` in `~/.claude/rules` or `--rules-dir`, once or on a timer; `--every` names every folder under it whose skills no tree covers |
| `demo` | build a small tree, walk it, check it, break it, and show the check catching the break |

The library, `import skilltree`, the names a program builds on, by part (`skilltree.__all__` lists every name the package gives, these and the smaller ones that serve them): `Skill` (one skill folder, read and written whole), `SkillTree`, `TreeNode`, `parse_identity`, `parse_version`, `version_identity`,
`logical_name` and `newest` (the model), `placed` (where each node stands), `materialize`, `crumbs`, `validate` and `walkable` (write, read back and
check), `discover`, `cohere`, `emit`, `place`, `unemit` and `watch` (coherence), `project`, `link_tree` and `build_forest` (surfacing), `Detector`, `Problem`, `detectors`, `refresh_detectors`, `register`, `add_row` and `fold` (detectors and rows), `PluginDetector`, `read_plugin` and `make_plugin` (the Claude Code plugin, read and made), `build_map`, `build_index`, `index_texts` and `search` (navigation), and `adapters`,
`adapter` and `ADAPTERS` (other coding agents), `position`, `write_maps`, `register_section`, `refresh_sections`, `placements`,
`missing_placements`, `restore_placements` and `unproject` (the positional map and the places a tree is projected into),
`written` (what SkillTree wrote in a tree and what somebody changed since: a `Written` for the manifest and for each page, its `how` one of `AS_WRITTEN`, `CHANGED` and `UNKNOWN`),
and `mask`, `unmask`, `covered`, `view`, `listing`, `enter`, `export` and `masks_over` (the mask).

</details>

## How it works

A tree has two forms, and both are one model: a manifest of nodes, each with its address, its kind, its description,
its children and the skill it shows.

**The mask** is that manifest laid over the skills where they are, a file of its own, `skilltree-mask.json`, whose
nodes point at the skills. Claude Code sends the model its list of skills as one block of text, and calls a skill by
name through its Skill tool; the plugin carries a mod — a module of hooks Claude Code runs inside itself — which
rewrites that block so the skills the mask covers are replaced by the tree's top layer, and answers a Skill call for a
node's identity with that node's page. Every text it shows comes from the command line (`skilltree view`, `skilltree
enter`), so the library is the one renderer. Nothing is locked: a masked skill still loads when called by its own name.

**The tree in folders** is the form for an agent that only reads files. SkillTree uses the only three levers the
platform leaves open. **Placement**: each node is a plain folder carrying its own one-skill `.claude/`, so the path is
the coordinate. **The inert nested `.claude`**: only the top layer loads, so
deeper nodes stay out of context until entered. **Breadcrumbs**: each node's `SKILL.md` ends with what lies below it
and the instruction to Read into it. A coordinate stands in for a node's identity and a breadcrumb for an edge —
emulations of what a graph would hold natively.

So a tree is plain folders. The root's skill lives at `<root>/.claude/skills/0-<root>/SKILL.md`; each child is a
folder beside that `.claude`, holding its own one-skill `.claude/skills/`, and only the root's skill is offered at
first. The root's `SKILL.md` ends with two generated parts: an index summary, which names everything reachable below
it so that a search for a deep skill still finds the branch that leads to it, and the breadcrumbs, one line per child
of the form ``- 0.1-debug (cor): Read `debug/.claude/skills/0.1-debug/SKILL.md` ``, its path whole in a tree written for
the place it stands in.

Descending is reading. When the model uses Claude Code's Read tool on a child's `SKILL.md`, Claude Code loads that
folder's layer — its `CLAUDE.md`, its rules and its skills — and nothing below it; a folder outside the project loads
nothing when read. A shell `cat` of the same file loads nothing either, so every breadcrumb says Read, never `cat`.

The shape is recorded in a manifest, `skilltree.json`, beside the tree (in a mask, `skilltree-mask.json`), its paths
relative. Breadcrumbs are whole where a tree is written to be walked where it stands, by `export`, `build` and
`emit --root-forest`, since an agent that has to put a path together puts it together wrongly now and then; `relink`
writes them relative, and then a tree names no machine and still works when copied. Because the platform does nothing to keep such a structure intact, SkillTree keeps it itself:
`validate` refuses a tree a model could not walk, `cohere` names every way the disk has drifted from the manifest,
`emit` repairs it in place, and a watch writes the verdict into one notice file that every session reads, so a broken
tree announces itself.

Wherever the model stands in a tree it is also shown, without asking, where it is: the node's address, the path down to
it, every top-level branch and the siblings at each level. In a mask that map is part of the page a node is entered
with; in folders each node's folder holds it as a generated map skill, which loads with the node, and the plugin's hook
hands it to the model the moment it Reads into a node. So a model deep in a tree never loses the shape of the whole.

## What it needs

Python 3.11 or later and the `click` package, which pip installs with it. Search uses SQLite's FTS5, which ships with
Python. A mask is shown to the model by the plugin's mod, so it needs a Claude Code that runs a plugin's hooks
module; without it, `skilltree view` and `enter` still print what the mod would show. Reading a Claude Code plugin needs
Claude Code's `claude` command on the PATH, at a version whose `claude plugin validate --json` reports a plugin's parts, which `claude update` brings; without it the plugin detector says it could not read the plugin, and everything else works. Walking a tree by its breadcrumbs needs a coding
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
| **1.3.0** | the tree in place: a tree laid over a folder's skills where they are, nothing moved, and the plugin's mod showing Claude Code its top layer and opening each node as the model enters it; every folder of skills no tree covers announced; the folder form kept as what a mask is exported to. | reached |
| **1.4.0** | the Claude Code plugin detector: SkillTree recognizes a plugin in a folder and reads its parts through Claude Code's own validator, for every program built on it; and every fault the reviews of 1.3.0 found, fixed. | reached |
| **1.4.1** | nothing you wrote is lost and every hint works: `map --write` refuses to replace a `CLAUDE.md` it did not write, and `cohere`, `mask` and `emit --root-forest`, pointed at a skills folder, name the folder to point at. | reached |
| **1.5.0** | the base plugin maker: a tree, or a folder of skills, packed into a Claude Code plugin with one command, listed as its root alone and checked by Claude Code's own validator before it is given out. | reached |
| **1.6.0** | one list for every agent, and nothing you wrote lost anywhere: any program's list of skills shown through the tree, a mask shown before it is written, two skills whose names differ by `-v2` kept apart, notes under a node's page kept, and every step that is refused refused before anything changes. | reached |
| **1.6.1** | only SkillTree's own lines are rewritten: `relink` leaves every sentence of yours as it stands, and a page saved with Windows line endings does not grow. | reached |
| **1.6.2** | a command pointed at `.`, the folder you stand in, calls the folder by its own name, and `relink` leaves a sentence written beside its instruction alone. | reached |
| **1.7.0** | a first use you can paste, and a program's own trees: every command of this page runs as it stands in a Mac's Terminal, from the install to the checked plugin; and a program built on SkillTree writes a tree over the one that stands there with nobody's file lost, asks where each node stands, keeps keys of its own in the manifest and reads a page's breadcrumbs back. | reached |
| **1.7.1** | no slip of a folder's name loses your work: `build` writes only into a new or empty folder or over a tree of its own, `unemit` keeps what you did since the step it undoes, and `project`, `adapt` and `emit` take away only what SkillTree wrote. | reached |
| **1.7.2** | a way on that keeps everything: where a tree was changed since SkillTree wrote it, `build --keep-mine-beside` copies each changed file aside, names it and goes on, and a program asks what SkillTree wrote in a tree, and what somebody changed since, with one call, `written`. | reached |
| **1.7.3** | nothing lost where nothing told: words you wrote between the marks of a map, and a row you added with `fold` that the manifest you build from does not hold, are kept in `.skilltree-kept` and named, and a version of yours that is no plain number comes back with `unemit`; `cohere` names a breadcrumb that leads astray, and a tree built from another's manifest keeps its rows leading where they led. So are, each copied aside whole and named: a page whose version someone wrote over SkillTree's number, by `emit`, `place` and `fold`; a page with a line of yours among those SkillTree writes, a row in its table or a breadcrumb in other words; and a map you wrote in, by `build`. | reached |
| **1.7.4** | what is promised of a tree that lives on: the plugin finds the command in `~/skilltree-env`, so no terminal has to step into it; a tree written out as folders names whole paths, so no agent loses its way putting one together; a page of a mask names one way in, and all that lies below; `unemit` puts a folder back that was renamed or moved since; and `cohere` names two skills of one name and a description that changed, and says how the place of a skill that is gone is taken out. | reached |
| **1.7.5** | nothing of your computer goes out unsaid: `build`, `export` and `emit --root-forest`, whose pages hold whole paths, end with the `relink` to run before the tree goes to GitHub or to anybody; and `pack` says in a sentence which version of a skill a tree names and does not hold. | reached |

## Links

[PyPI](https://pypi.org/project/agent-skilltree/) · [Marketplace](https://github.com/sancovp/sancrev-marketplace) · [Paper — Flat versus Tree](https://github.com/sancovp/skilltree/blob/master/papers/flat-vs-tree.md) · [Paper — Coordinate-Addressed Skill Trees](https://github.com/sancovp/skilltree/blob/master/papers/skilltree-paper.md)

## Changelog

Every publish is recorded in [CHANGELOG.md](https://github.com/sancovp/skilltree/blob/HEAD/CHANGELOG.md).

## Licence

MIT License — see [LICENSE](https://github.com/sancovp/skilltree/blob/HEAD/LICENSE).
