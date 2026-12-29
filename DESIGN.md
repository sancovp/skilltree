# SkillTree — DESIGN

## READ ORDER

This level is SkillTree: one design, no child design beneath it. SkillTree is a program: it arranges skill
folders as a tree an agent walks, and it lists and sells nothing. It stands on Claude Code's own loading of a skills
folder and on no other program of its author's, and it names nothing that is built on it (§10). The sections in capitals, from WHAT IT IS to ITS VERSIONS, are the text the publisher writes SkillTree's README
from; the numbered sections after them are the design itself, one section per feature, each linking the page in
`design/` that covers its files line by line.

- for what SkillTree is, in brief → WHAT IT IS through ITS VERSIONS (the README's text)
- for what SkillTree ends as and how it installs → §1
- for the tree itself — coordinates, breadcrumbs, the manifest, the gate → §2 · `design/the-tree.md`
- for keeping a tree coherent — discover, cohere, emit, unemit, relink, the notice → §3 · `design/coherence.md`
- for surfacing a tree into a skills folder, what a detector adds to a node, and the Claude Code plugin detector SkillTree
  ships → §4 · `design/surfacing-and-rows.md`
- for map and search → §5 · `design/navigation.md`
- for what SkillTree does not hold — exchanges, the reports queue, a marketplace → §6
- for the command line → §7 · `design/the-cli.md`
- for what each test proves → §8 · `design/the-tests.md`
- for the plugin skill, the papers, the site and the build files → §9 · `design/the-public-face.md`
- for the law of SkillTree's layer — what it stands on, and that it names nothing built on it → §10
- for every version, each a design of its own → §11 · `design/the-versions.md`
- for walking a tree under Codex or Gemini, which load skills otherwise than Claude Code → §12 · `design/adapters.md`
- for the positional map — where the agent is, shown wherever it stands — and the position hook → §13 · `design/position.md`
- for the mask — a tree laid over a folder's skills where they are, shown to Claude Code by the plugin's mod, and a
  folder no tree covers announced → §14 · `design/the-mask.md`
- for what a term of SkillTree means → `design/terms.md`, its term registry
- for releasing a version → the dev flow `.claude/rules/22-seq-release-skilltree.md`
- for where a recurring question's answer is, and every heading's line → `.claude/rules/design_toc.md`, regenerated with every edit of this design
- for where anything stands → the board, `.claude/rules/skilltree_dev_states.md`; for the history →
  `CHANGELOG.md`
- for what an id on the board names → the id registry, `design/ids.md`
- PROGRAM TEXT: `skills/` · `papers/`
- OUTPUTS OF USE: `workspace/` — the recorded runs that prove each version, one folder per version; never published
- ARCHIVE AND PROGRAM FOLDERS: `workspace/` — run evidence

## WHAT IT IS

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

## THE PROBLEM IT SOLVES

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

## FIRST USE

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

## ITS INTERFACE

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

## HOW IT WORKS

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

## WHAT IT NEEDS

Python 3.11 or later and the `click` package, which pip installs with it. Search uses SQLite's FTS5, which ships with
Python. A mask is shown to the model by the plugin's mod, so it needs a Claude Code that runs a plugin's hooks
module; without it, `skilltree view` and `enter` still print what the mod would show. Reading a Claude Code plugin needs
Claude Code's `claude` command on the PATH, at a version whose `claude plugin validate --json` reports a plugin's parts, which `claude update` brings; without it the plugin detector says it could not read the plugin, and everything else works. Walking a tree by its breadcrumbs needs a coding
agent whose file reader loads a folder's skills when it reads a file there, as Claude Code's does; Codex and Gemini,
which load skills from an `.agents/skills/` folder instead, walk the same tree through `skilltree adapt`.

## ITS VERSIONS

- **0.1.0** — the tree and its gate: materialize, validate, discover, cohere, emit, unemit, the watch and its notice, the command line.
- **0.2.0** — one product: map and search folded in as commands, and the tree view.
- **0.3.0** — rows on a node: a node holding pointer rows to skill folders, the operation that adds one, project, and the check that every row resolves.
- **0.4.0** — trees that ship portable: relative breadcrumbs and manifest paths, localized only at install.
- **0.4.1** — the install line names this package.
- **0.4.2** — the design and its face: every file of SkillTree explained in its design, the README written from that design, one roadmap, frontmatter every parser reads, search that finds a tree's skills and answers any query, and no hosted workflow.
- **0.5.0** — detectors: a package plugs in what SkillTree should detect in a folder beyond a skill, and what a node holds for it; SkillTree itself knows only skills and names nothing built on it, and the exchange, the reports queue and the marketplace modules are gone.
- **0.6.0** — the checks made true: every gate exiting non-zero on a fault, one rule of addressing, and a notice whose remedy fits the installation.
- **0.7.0** — versioned skills: a skill placed again keeps its history, and descent and search go to its newest version.
- **0.8.0** — adapters for other coding agents: the same tree walked under Codex and under Gemini, each by its own emulation of descent.
- **1.0.0** — the positional map: wherever the agent stands, it is shown the branches above it and around it, and skills placed by the graph that owns them are restored when missing.
- **1.1.0** — the skill as a type: one model of a skill folder, read and written whole, every field kept, so a program that handles skills builds on it instead of parsing `SKILL.md` its own way.
- **1.1.1** — a README to start from: how to install the plugin and its position hook, which folder a command is pointed at, what each kind of node means, and what the Marketplace link is, the README read whole by a fresh reader before its release.
- **1.1.2** — what a re-read of 1.1.1 found: `tree` showing each node's kind as the tree's manifest records it, FIRST USE's search lines meaning what they say, what a search hit's `version` gives, and the plugin published with no root `CLAUDE.md`.
- **1.2.0** — detectors read once: the installed detectors found once per process and held, with one name that finds them again, so a program measuring many folders pays for the entry points once; a manifest with no `skilltree` key refused in words; emit's message true for a folder of one skill.
- **1.3.0** — the tree in place: a tree laid over a folder's skills where they are, nothing moved, and the plugin's mod showing Claude Code its top layer and opening each node as the model enters it; every folder of skills no tree covers announced; the folder form kept as what a mask is exported to.
- **1.4.0** — the Claude Code plugin detector: SkillTree recognizes a plugin in a folder and reads its parts through Claude Code's own validator, for every program built on it; and every fault the reviews of 1.3.0 found, fixed.
- **1.4.1** — nothing you wrote is lost and every hint works: `map --write` refuses to replace a `CLAUDE.md` it did not write, and `cohere`, `mask` and `emit --root-forest`, pointed at a skills folder, name the folder to point at.
- **1.5.0** — the base plugin maker: a tree, or a folder of skills, packed into a Claude Code plugin with one command, listed as its root alone and checked by Claude Code's own validator before it is given out.
- **1.6.0** — one list for every agent, and nothing you wrote lost anywhere: any program's list of skills shown through the tree, a mask shown before it is written, two skills whose names differ by `-v2` kept apart, notes under a node's page kept, and every step that is refused refused before anything changes.
- **1.6.1** — only SkillTree's own lines are rewritten: `relink` leaves every sentence of yours as it stands, and a page saved with Windows line endings does not grow.
- **1.6.2** — a command pointed at `.`, the folder you stand in, calls the folder by its own name, and `relink` leaves a sentence written beside its instruction alone.
- **1.7.0** — a first use you can paste, and a program's own trees: every command of this page runs as it stands in a Mac's Terminal, from the install to the checked plugin; and a program built on SkillTree writes a tree over the one that stands there with nobody's file lost, asks where each node stands, keeps keys of its own in the manifest and reads a page's breadcrumbs back.
- **1.7.1** — no slip of a folder's name loses your work: `build` writes only into a new or empty folder or over a tree of its own, `unemit` keeps what you did since the step it undoes, and `project`, `adapt` and `emit` take away only what SkillTree wrote.
- **1.7.2** — a way on that keeps everything: where a tree was changed since SkillTree wrote it, `build --keep-mine-beside` copies each changed file aside, names it and goes on, and a program asks what SkillTree wrote in a tree, and what somebody changed since, with one call, `written`.
- **1.7.3** — nothing lost where nothing told: words you wrote between the marks of a map, and a row you added with `fold` that the manifest you build from does not hold, are kept in `.skilltree-kept` and named, and a version of yours that is no plain number comes back with `unemit`; `cohere` names a breadcrumb that leads astray, and a tree built from another's manifest keeps its rows leading where they led. So are, each copied aside whole and named: a page whose version someone wrote over SkillTree's number, by `emit`, `place` and `fold`; a page with a line of yours among those SkillTree writes, a row in its table or a breadcrumb in other words; and a map you wrote in, by `build`.
- **1.7.4** — what is promised of a tree that lives on: the plugin finds the command in `~/skilltree-env`, so no terminal has to step into it; a tree written out as folders names whole paths, so no agent loses its way putting one together; a page of a mask names one way in, and all that lies below; `unemit` puts a folder back that was renamed or moved since; and `cohere` names two skills of one name and a description that changed, and says how the place of a skill that is gone is taken out.
- **1.7.5** — nothing of your computer goes out unsaid: `build`, `export` and `emit --root-forest`, whose pages hold whole paths, end with the `relink` to run before the tree goes to GitHub or to anybody; and `pack` says in a sentence which version of a skill a tree names and does not hold.

## §1 What SkillTree ends as, and how it installs

SkillTree ends as a PROGRAM: the library and command line `agent-skilltree` (import name `skilltree`), on PyPI. It has
two install shapes. **A package**, installed by pip, which any program that arranges skills imports. **Skills**: the folder is also a Claude Code plugin (`.claude-plugin/plugin.json`) carrying one skill,
`skills/skilltree/SKILL.md`, which teaches a Claude to install the package itself and to use it, the position hook
(§13), and the mod that shows a mask (§14); the plugin is listed in the author's install list by the publisher.

It is configurable: it names no person as its user and no machine. Every place it writes — the tree root, the folder
the notice is written into, a projection's target — is an argument; the default is Claude Code's own folder under the
user's home (`~/.claude/rules`), never a path of one machine. An
installation whose skills folder is itself a released, read-only thing (an AIOS kept as releases) is served by the same
commands pointed at the release being made, and the notice's remedy line says so for that installation (§3, 0.6.0).

Its home is `base/skilltree` in the canonical home; `sancovp/skilltree` and PyPI are its published output, written by
the publisher, never edited by hand. A version is released by the dev flow `.claude/rules/22-seq-release-skilltree.md`.

## §2 The tree — coordinates, breadcrumbs, the manifest, the gate

**The model.** A tree is `SkillTree(root)`; every [node](design/terms.md) is a `TreeNode` with a name (its folder's name), a kind (`ac`
an attention chain, `cor` a chain of reasoning, `sc` a skill chain, `skill` a plain skill), an optional source skill
whose body it carries, an optional description, a coordinate, its children, and, for a node that holds rows, its rows (§4).
**The skill.** A tree's nodes are skill folders, and SkillTree holds a skill folder as a type, `Skill`: the
folder, its `name`, its `description`, its `version` when it is versioned, every other frontmatter field kept as it
was written and in its order — the optional fields Claude Code reads and any a layer above adds — and its body.
`Skill.read(folder)` is the one reader and `Skill.text()` the one writer, the inverse of each other: a value written
as a quoted scalar reads back as its text, and a field SkillTree does not interpret is carried line for line, so a
skill read and written again is byte for byte what it was, with no YAML library beneath it. SkillTree's `version` is
an integer it writes only on a skill it versions (§3); on any other skill a `version` field the author wrote — a
release number or a number — stays as written. Every module that reads
or writes a `SKILL.md` — writing a node, coherence, the gate, the rows, search, map, the adapters and the positional
map — does it through `Skill`; the one other touch of a `SKILL.md` is the journal's copy of a file's exact text,
kept so `unemit` restores it byte for byte, a copy and never a reading (§3). A program built on SkillTree that handles skills takes its fields from it and adds
its own by building on it, never by a parser of its own. A skill loads when its `name` and `description` are present;
`Skill.problems()` says when they are not, and the gate asks it.
**[Coordinates](design/terms.md)** are assigned in one pass, `assign_coords`: the root is `0`, child *i* of a node at `c` is `c.i`. With
coordinates on, a node's skill [identity](design/terms.md) — its skill folder's name and its frontmatter `name` — is `<coord>-<name>`,
so the flat list of skills a platform shows is sorted into tree order and every node is reachable by its address;
its tree folder keeps the plain name. Every rule of addressing — assigning a coordinate, writing an identity, finding a
node, and reading an identity back into its coordinate and name — is the model's (`assign_coords`, `skill_name`,
`find_node`, and the identity parser 0.6.0 moves into it), and every other module uses them. The `<coord>-<name>`
identity and the breadcrumb line are a stable format: a tree written by any version is read by every later one.

**The layout.** The root's folder is the tree's folder. A node with children writes its skill at
`<node>/.claude/skills/<identity>/SKILL.md`, and each child is the folder `<node>/<child name>/`, beside the node's
`.claude`. A leaf carries its source skill's body, or a stub naming its kind. The name `skilltree.json` means this one
thing — a tree written in folders, rooted at the folder that holds it — and that meaning is a stable format a reader may
rely on. A mask (§14) has no layout of its own and is never written under that name: its manifest is a file of its own,
`skilltree-mask.json`, and its nodes point at skills where they live.

**What a branch's skill says.** Its frontmatter `name` and `description` — the description prefixed with the
coordinate, and, when none is given, the composed short summary (what it opens to). Then its own body. Then, generated
last and always regenerated: `## Index summary` (its coordinate, kind, children and every reachable descendant — a
template, no model call, so a query for any descendant matches the branch that leads to it), `## Descend — the next
layer (N)` with the instruction to use the Read tool and one breadcrumb per child, and, for a node that holds rows, its tables (§4).
A frontmatter value that any YAML reader would take for something else — one opening with `[` because it carries a coordinate, one holding
`: ` or ` #`, a number, a date, a word such as `yes` — is written as a quoted scalar, by every writer of a node, so every YAML parser reads every node.

**Portable and localized.** A portable breadcrumb's path is relative to the node's folder (the folder that holds its
`.claude`), and the descend instruction says so; a localized one is whole. The manifest stores each `skill_src` relative to itself, and loading
resolves it back. So a portable tree, committed or published, names no machine and validates wherever it is copied. A tree read
through a symlink — one that is installed or projected — needs absolute paths. So does one an agent walks where it stands: Claude
Code names another folder as the skill's base when the root is opened, and in three of six walks the agent put a relative
path together wrongly, once for good; with whole paths, four walks of four went without a slip (28 December, MiniMax-M4). So
`export`, `build` and `emit --root-forest` write whole paths, `pack` portable ones, every other step keeps the form the tree has, and `relink`
switches between the two without touching anything else. Whole paths name this computer's folders, so whoever writes a tree with them is told, last of all, the
`relink` to run before it goes to GitHub or to anybody, and which files go on naming them; a program that calls `export` finds the sentence in its report, `before_sharing`.

**A tree written over the one that stands there.** `materialize` empties no folder of a person's. It writes into a folder
that is new or empty, or over a tree SkillTree wrote and nothing else: that tree is replaced. Before anything is changed it
refuses, naming what stands there and what to do, a folder that holds a file, a link or a folder SkillTree did not write
(Finder's `.DS_Store` counts for nothing); a page or a manifest someone changed since it was
written; a page whose skill is gone, so that its words may stand nowhere else; and a link in the folder's place. No link is followed. The refusal is a `ValueError` (`Refused`), and at the command line one line, exit 1. No
call asks for a folder to be emptied: whoever wants that empties it themselves.

**What SkillTree wrote is recorded.** `.skilltree-wrote.json` in the tree's folder holds the sum of each page and of the
manifest as SkillTree wrote them, and each page's description. So what someone changed is known by itself, however its skill
changed since. `emit`, `place`, `fold` and `relink` bring the record up to what they write; a page whose words of someone's
they kept stays marked as changed, and the record keeps the description SkillTree had given it, so whose a description is is told
by what was written, never by how it sounds, through any number of steps. A description changed in a page is what the person means: the next of these steps that
writes the page takes it into the node, so it stands in the manifest, and says so; where the manifest's was changed too, that
one is written and the page copied into `.skilltree-kept`, and named. A tree that an older SkillTree wrote holds no record.
Nobody is stopped for it: the first step that writes there takes in what someone wrote as a description, and what else differs from what this version would write there is copied into `.skilltree-kept` before it is
written over, and named. Only what the record proves is SkillTree's counts as SkillTree's, never what looks like its work: an older SkillTree that works on
a tree with a record leaves the record behind, so what it wrote counts as changed too. The refusal says so, and names the way
on that keeps everything: each changed file copied into `.skilltree-kept` and named, and then the new tree written. In place, a changed page is written over with no copy: that form is for a program that keeps the skills itself and asks `written` first. A tree written in place gets no record, since the program that does so asks its own questions.
The record names each row a `fold` put on a node, since the manifest the tree is built from does not know of it: a build whose tree
lacks such a row copies the manifest standing there, which holds it, into `.skilltree-kept`, names the row, and goes on.

With `in_place=True` the tree is written among whatever stands there: a file SkillTree did not write is never replaced or
taken away. Either way every folder the tree still has stays the same folder, so a shell or a session standing in one keeps
its place. What SkillTree wrote is known
from the manifest standing there: its nodes' pages, their maps, its journals and the manifest itself. Everything is asked
first, and a tree that cannot be written is refused with nothing changed: where a person's file or a link stands in a
page's place, where a page would lie under a name in `keep` (paths under which nothing is written or taken away), and
where the pages standing there may be a skill's only copy, since `emit` moved the skills into the tree or a node is made
from one of them. Then each new page is written beside its place and moved there whole, the manifest after them, and what
is gone goes last, with the folders it leaves empty. While it is at work `.skilltree-writing.json` names every file of the
old tree and the new, so a run broken off at any step is finished by the next. The pages are written from their nodes'
skills, as `materialize` always writes them: a change made by hand in a page belongs in the skill, or is kept by `emit`;
written in place, such a page is written anew without a question, so a program that writes in place asks its own.

**Where each node stands, and what a page leads to.** `placed(tree, root)` gives every node with the node it is under, its
depth, its folder and its skill's folder, from the tree alone and with nothing read from the disk; the writer uses it
itself. `crumbs(skill_folder)` reads a page's breadcrumbs back: each one's name, kind and absolute path.

**A program's own keys.** A program built on SkillTree may keep keys of its own on a node of a manifest, or beside the
tree in it. SkillTree gives them no meaning, keeps them in `extra` and writes them back as they were given; a key that is
SkillTree's is SkillTree's to write. `to_manifest(relative_to=…)` and `from_manifest(data, base=…)` give and take the
manifest's paths relative to a folder, as `save` and `load` do with the manifest's own, for a program that keeps the tree
in a file of its own.

**The gate.** `walkable` says whether a model can walk a tree, and `validate` asks the same: two names for one question. Whether a skill stands where it belongs, neither sees. It refuses: a node with no `SKILL.md`, one without `name` and
`description` frontmatter (it would never load), a branch missing a breadcrumb for a child, a breadcrumb that leads to
no file, and two siblings with one name (their folders collide); it warns on an unknown kind and on a breadcrumb to
something that is not a declared child. With no manifest it refuses outright, and a `skilltree.json` that is JSON but
holds no `skilltree` key is no manifest: reading it refuses in words naming the file, so `tree`, `cohere`, `validate` and
every other command exit 1 with that one line and no traceback. An empty list of errors is the only pass.
A breadcrumb that says `cat` is refused, since a shell's `cat` loads nothing and the line is therefore no edge (the paper, §6). No version of SkillTree wrote
one; a hand did. The answer names the `relink` that makes it a Read, in the form the tree's paths have. A sentence with `cat` in it, a
line in a fenced block, and a `cat` line beside the child's own Read are a person's, and are let be.

The files, line by line, and the stages this part moves through: `design/the-tree.md`.

## §3 Coherence — discover, cohere, emit, unemit, relink, the notice

A structure the platform does not maintain decays back into the flat pile it replaced, so SkillTree carries its own
maintenance: **one law — no [bare forest](design/terms.md). Every set of skills is rooted: a folder of skills with no single root is a
tree owed its root, never a valid shape.** A folder's skills are rooted where they are by a mask laid over them (§14);
a tree that ships as folders is rooted by `emit`'s moves.

- **`discover`** reads the folders on disk alone, with no manifest, and rebuilds the tree that is there. A node owns a
  subtree only where there is real nesting or a lone skill; a pile of many skills with no nesting is a flat forest even
  when some of them carry leftover coordinates, and `discover` wraps a forest in a synthesized root, so its answer is
  always a tree. Handed the folders a manifest names (`nodes`), as `skilltree tree` hands them, it takes each for a node,
  whatever an installed detector would take a folder with no address for.
- **`cohere`** compares that reality with the manifest. With no manifest, a folder whose skills have no single root —
  two or more, or none — is a bare forest, and one holding a lone skill is a tree of one; either is said to be
  uncoordinated when its skills carry no coordinates. With one, it names each drift: a node missing, a node present
  under another coordinate, a branch whose breadcrumbs name children it does not have, lack ones it has, or lead to no file, a stray
  skill sitting in a node's own skills folder, a node on disk the manifest does not hold, a positional map no node
  holds (§13), and, for each place the tree was projected into, a link missing, a link left by an earlier shape, or a
  link another tree holds (§4). An empty list is coherence. A node's positional map is never read as a node or a
  stray.
- **`emit`** makes the disk match the manifest again, in place and without destroying anything: it reassigns
  coordinates and rewrites the sections SkillTree generates and each node's frontmatter, keeping every word someone wrote, above those sections or after them. Given a bare
  forest and asked to root it — the folder the skills belong to, a skills folder itself being refused by that name — it
  synthesizes a root and moves each skill folder whole — every file in it — into its
  node's folder; a skill that is a symlink is copied from what it points at and the link removed, so its new home is
  writable. It writes every node's positional map and removes every map no node holds, its own two files and the folder
  only when nothing else is in it; a map someone wrote in is kept beside it and named (§13), and makes each place the
  tree was projected into hold what the tree projects now (§4). Every move, copy and creation is written to `.emit-journal.json`, the maps it makes or rewrites
  among them.
- **`unemit`** first keeps what was done since the step: the journal says what the step made, and a file put into a folder it
  made or changed there, words written into a page it moved or rewrote, a manifest arranged since, and whatever stands now
  where a moved skill stood, each go into a new folder `.skilltree-kept/<n>` in the tree's folder, at the path it had, and
  are named. A page SkillTree wrote again since counts for nothing. Where the step made a folder and a link stands now, the
  undo is refused before anything changes. The journal's paths are read from where the tree stands now, so a folder renamed, moved
  or copied since is put back where it is, and the tree a copy was made of is not touched; where one leads out of the folder,
  the undo is refused, and the journal stays. Then it replays that journal backwards: each folder moved back, a skill someone wrote in since as they left it, its original `SKILL.md` restored, each link
  made again exactly as it was, the synthesized root and manifest removed, the emptied folders pruned. With
  nothing done since the step, the round trip is byte for byte and nothing is kept.
- **`relink`** rewrites only breadcrumbs: their paths, portable or localized (§2), and the verb of one that says `cat`.
- **`place`** puts a skill folder under a node, copying it whole. A name the node has no child of becomes a new child;
  a name it has becomes that child's next **version**: the skill placed so far is kept as `<identity>-v1`, the placed
  one is written as the next number with `version: N` in its frontmatter, the manifest records every version and the
  newest, and the parent's breadcrumb leads to the newest, so descent goes forward to the newest while every older
  version stays on disk, reachable by its identity. `discover` reads the versions of one skill as one node, `cohere`
  reports a breadcrumb to any version but the newest (`stale_version`), and `emit` moves every version when it gives
  coordinates. A folder's name ending in `-v<N>` is a version only when the skill says so in its `version` field or
  another version stands beside it, so `deploy` and an author's own `deploy-v2` are two skills. The tree keeps the form it
  is in — absolute paths where it is installed, no addresses where it was written with none — and a placement that cannot
  be made is refused before anything is changed. Every step that moves or creates folders keeps the journal of the step before it, so each `unemit`
  undoes one step, back to the first.
- **The [notice](design/terms.md).** `write_notifications` runs `cohere` and writes its verdict into one rule file, `00-system-
  notifications.md`, in the rules folder it is given: each finding with its severity (a bare forest, a missing node
  and a coordinate drift are errors; the rest warnings), then how to fix them; or a line saying the tree is nominal. It
  rewrites the file only when its content changes, and a file of that name that is no notice of its own it leaves, and says so. `watch` does this on a timer. Both only read the tree; repairing it
  is always an agent's act, because `emit` moves real skills. **The remedy the notice gives fits the installation:** by
  default `skilltree mask <root>`, which roots a folder's skills where they are (§14, 1.3.0), and which, for a skills folder
  itself, names the folder it belongs to, since a mask is laid over that; where the skills folder is
  a read-only release, the same commands run on the release being made, which reaches sessions when it is promoted; and
  an installation passes the line that starts its own procedure for bringing a folder's skills under a tree. With
  `--every <folder>`, the notice reads every folder under it whose `.claude/skills` holds a skill, and reports each one
  no tree covers.

The files, line by line: `design/coherence.md`.

## §4 Surfacing and rows — project, forests, the rows a node holds

**Projecting.** One operation, `project`, puts a tree in front of a platform by symlinks, never copies, so the tree
stays the only source and edits reach every place it is seen. A mask is never projected: the plugin shows it where it is
(§14). *Progressive*: the root and its first-layer branches are
linked into the target skills folder; everything deeper stays behind breadcrumbs. *Flat*: the rows a node holds and
the node itself are linked in as top-level skills, so every skill folder it points at is found by the platform
directly. A link is absolute, or relative so the pair can move together. Projecting is an install, so it first
localizes the tree's breadcrumbs. Re-running it replaces the same links; it never links a folder onto itself, and never
links a node into its own folder. `link_tree` is the progressive projection under its older name. `build_forest`
writes one forest root whose breadcrumbs lead to several trees' roots and links it to the top; `list_links` and
`unlink` show and remove links, never a real folder. **Every place is recorded:** each projection writes its place,
policy, link form and node, and each link with what it points at, into the tree's ledger of placements,
`.skilltree-placements.json` beside the manifest — this machine's places, never shipped, kept when the tree is
rebuilt — and each place is measured against what the tree projects now. A link removed by hand, left dangling, or
pointing elsewhere is a drift `cohere` reports and `emit` restores; a place given to a node the tree no longer holds is reported and retired; a ledger that
cannot be read is reported by name, and `emit` refuses until it is deleted; a link an earlier shape of the tree left there is
removed; what this tree did not put there — a file, a folder, another tree's link or a person's — is reported and never overwritten by
`emit`. `project` refuses, before anything is changed, a place where a file, a folder or a link of a person's stands under a
link's name; the link another tree was projected as gives way to it. `unproject` retires a place on
purpose, removing only this tree's links. **A tree with a place recorded is installed:** `emit` writes its breadcrumbs
and maps absolute whatever form it is asked, so its form never turns on whether a link happened to be missing; to ship
it portable again, `unproject` every place first. A forest root is no tree's projection, and no ledger records it.

**Detectors — how SkillTree learns a kind of thing it does not know.** A tree's nodes are skill folders, which is what
SkillTree's two papers describe. Every other kind of thing a folder holds is told to SkillTree by a **detector**, a
plug-in a package registers under the Python entry-point group `skilltree.detectors`. SkillTree ships one detector of
its own, for the unit the platform beneath it distributes skills in: a Claude Code plugin (below). Every other kind — an
agent's folder, a chapter, a volume — belongs to a layer built on SkillTree, and SkillTree never names one. A detector gives SkillTree
four things for its kind: how to recognize one in a folder; what a row for it holds; the heading of its table; and
the check a row must pass, each finding saying how serious it is, what is wrong, why, and what fixes it. SkillTree does the rest the same way for every kind: `discover` asks each registered
detector about each folder, handed to it absolute whatever path the tree was named by, a row's relative path read from
that folder, so a row naming the folder it was given points at it from anywhere; a node holds the rows a detector returns, kept in the manifest under the detector's
name, every writer of the node renders one table per detector, `validate` runs each detector's check, and a flat
projection links every row. In a mask (§14) nothing is written into a skill: a node's rows are kept in the mask and
shown as its tables when it is entered, and each check is handed the row, its path made absolute, and the folder the
node stands for — the folder holding its skill folder's `.claude`, which a node of a tree in folders is written as — so a
detector reads a node of a mask through the same two arguments as any other. Two things of one kind and one name keep a row each, the second taking its folder's
name after its own. A detector that fails stops nothing: `skilltree detectors` names it, and a check that fails is an error of its row. A thing put beside a
masked folder after the mask was made is named by `cohere` with the `fold` line that gives it its row, which is the row its detector gives. Several packages register detectors at once. Two may speak for one kind: the first says what the kind is, and a
later one adds its own requirements to that kind as further checks, so a layer deepens a kind without redefining it. The installed detectors are read from the entry points once per process and held, so a program that measures many folders — `discover` once per folder, `validate` once per row — pays for that read once; `refresh_detectors` drops what is held, so the next call reads the entry points again, after a package is installed or removed while the program runs. No detector changes what a tree is: a tree's nodes, coordinates, breadcrumbs and gate are what SkillTree's papers describe whatever detectors are installed, and a detector only adds rows to a node and checks on those rows — SkillTree's own adding a plugin's row to a node whose folder holds one.

**The Claude Code plugin — the detector SkillTree ships.** A Claude Code plugin is the platform's own unit of
distribution, and the programs built on SkillTree ship as plugins, so SkillTree recognizes a plugin itself and every
program above it reads plugins through this detector, never through a reader of its own. It registers under
`skilltree.detectors` from SkillTree's own package, so it is found the way every detector is. It recognizes a plugin in
a folder that holds `.claude-plugin/plugin.json`, as the kind `claude-code-plugin` — unless the folder keeps skills
of its own in `.claude/skills`, which are nodes of the tree: those skills stay nodes, as any folder's below do, and
the folder has no row, since no detector of SkillTree's takes a tree's skills out of it, and `read_plugin` reads it as a plugin all the same. It reads the plugin's parts through
Claude Code's own validator, `claude plugin validate <folder> --json`, and never finds a part itself: Claude Code
defines what a plugin is and holds, and the report's `provides` names the plugin's parts by kind — its skills, commands,
agents, hooks (each with its event, matcher and command), MCP and LSP servers, output styles, themes, monitors,
workflows, `bin` and modules — so the detector stays true as the platform adds kinds of part. The report names no
plugin and no version, so those two are read from `plugin.json`, the file the validator has just checked. A row for a
plugin holds its name, its version, its description as what it is for when that is text, its folder made absolute, its
parts by kind kept whole under `parts`, and `holds`, one line
counting the parts of each kind (`1 skill · 1 hook · 1 module`); its table shows the version and that line, since a
table cell shows a value as text. Its check is the validator's verdict: each error and warning the report gives for the manifest and
for each file it read a finding of that level, in the validator's words — its code where the validator gives one, the
field it names, its message, the file; the findings the report gives under `directory`, which judge a submission to
Claude Code's plugin directory rather than the plugin, are left out. A manifest the validator refuses leaves the report
with no `provides`: the row then holds no `parts` or `holds`, and the check's findings are the manifest's errors, which
say why. A report that names no parts and gives no error to say why — a Claude Code whose validator does not report a
plugin's parts — leaves the row the same, and the check gives one warning that the plugin's parts could not be read,
naming `claude update` as the fix. Every value of the report is read as data of any type, so no report makes a
traceback: a list or a mapping of another shape is passed over, and a part or a field that is not text is written as
its JSON. Where the `claude` command is absent, the row holds the plugin's name and version and no `parts` or `holds`,
and the check gives one warning that the plugin's parts could not be read, naming Claude Code as what to install — a
warning, since what it could not read is unknown, not wrong. Either way it never reports a plugin as having no parts. A program reads one plugin with `read_plugin(folder)`, which returns that row and the findings, or from the
command line with `skilltree plugin <folder>`. A program that needs more of a plugin deepens this kind with a detector
of its own, which adds its requirements as further checks.

**The base plugin maker.** SkillTree makes a Claude Code plugin as it reads one: a tree, or a folder of skills, is packed
into a folder Claude Code installs, its manifest at `.claude-plugin/plugin.json`, and the plugin detector above reads
what was made before it is handed over, so a plugin Claude Code's validator refuses is never given out. A folder of
skills is packed as its skills, each whole. A tree is packed as one skill, its root, holding the tree in folders beneath
it, so a session that has the plugin is shown the root alone and goes down by its breadcrumbs, whose paths Claude Code
completes with the place the plugin is installed in. It packs skills
and nothing SkillTree does not know (§10); a layer that needs a plugin wraps it — it calls `make_plugin` and hands it its
own parts, which the maker carries unread and the validator reads with the rest. Made again, a plugin replaces what the
maker wrote and keeps every file it did not; a file of the maker's changed by hand, or a folder it did not make, is
refused and left as it is. It lists and publishes nothing (§6).

**Rows on a node.** A row is a pointer: a name, what it is for, where its skill lives, and whatever else its detector
adds. One operation adds a row by hand, naming the detector's kind, upserting by the row's name and rewriting only
that node; a row's path is stored relative to the node's own skill folder by default. The row operation of 0.3.0 —
`fold`, writing a table headed "Frameworks" — is the row operation with no detector named: a plain pointer row that
SkillTree stores, shows and checks for a resolving path, and gives no meaning.

The files, line by line: `design/surfacing-and-rows.md`.

## §5 Navigation — map and search

**`map`** renders any folder — a skills folder or a folder of anything — as one `CLAUDE.md`: a folder map drawn as a
tree with every node's coordinate and description, an index table addressing every node (`<coord>-<name>`, what it
does, its path), and each branch's summary. It uses the tree's own coordinate code, so a map's addresses are the
addresses a materialized tree would give. It writes only into a folder it is pointed at, and is never pointed at a
folder of skills a platform loads, where a `CLAUDE.md` would seat an instruction file the folder's owner did not write;
and it never replaces a word it did not write: the map stands in the file between two lines, `<!-- skilltree map begins -->`
and `<!-- skilltree map ends -->`, only what is between them is written again, a file in which someone wrote there being copied into the folder's
`.skilltree-kept` first and named, and a `CLAUDE.md` that does not hold the two
once each and in order, with a map or nothing between them, is refused, named, and left as it is.

**`search`** is one engine for every folder: SQLite FTS5 ranked by BM25, over every `SKILL.md` of a tree — for a mask,
every skill it points at (§14) — or over every
text file of any folder, hidden files and folders skipped below the folder searched (never because the folder itself
sits inside a hidden one). The command line searches a folder's skills when it holds any `SKILL.md`, and its text
files otherwise, or the extensions `--ext` names. Each hit carries its coordinate when its name carries one, so `--scope 0.1` restricts the
ranking to `0.1` and everything beneath it — the coordinate is the address and the search scope at once. A query's
words are passed to FTS5 as quoted terms, so any query — one with quotes, an operator word, or no word at all — is
answered and never raises. Text that is in no folder is searched by the same engine: `index_texts` indexes the pieces a program hands it, and a facet given with
no query finds everything that carries it. A caller may pass a tagger and the
name of a frontmatter field: the tagger turns each skill's value of that field into tags, a facet the search can filter
by; SkillTree ships no tagger and names none, so a system that steers retrieval plugs its own in. A skill kept in
several versions (§3) answers with its newest by default, and every version when asked (`newest_only=False`,
`--all-versions`); two skills of one name in different branches stay apart, being keyed by their coordinates. Which
hit is a skill's newest is decided by the `-v<N>` of its identity. Each hit also carries a `version`: the skill's
`version` field when it holds a whole number — the number SkillTree writes on a version it places (§3) — and 1
otherwise, so a skill whose author wrote a release number such as `1.4.0` answers 1 and keeps that field as written. A
description written as a quoted YAML scalar is read back as its text, and one whose escapes only YAML reads as the
text inside its quotes — never an error. A dense,
meaning-based layer joins only when misses that BM25 cannot catch are recorded.

The files, line by line: `design/navigation.md`.

## §6 One tree — no exchange, no reports queue, no marketplace

SkillTree's unit is one tree, and a forest root over several (§4). Its papers describe the tree, its gate, map and
search, and the loop that keeps a tree coherent; the first names exchange and federation across trees as a later
layer, and neither names a queue of reports or a registry. So SkillTree holds none of these:

- **no exchange** — several trees in one repository under one master, with its manifest and lock file;
- **no reports queue** — the record of a skill that was needed and missing, or that should have been used;
- **no marketplace** — a registry of published things, its trust levels and contribution gate, a local publish list,
  and the walk from a registry to its child registries.

SkillTree's package holds no module, command or test for any of them.

## §7 The command line

`skilltree` is one click group over the whole library, each command a thin door to one operation (the table in ITS
INTERFACE). A command that checks something exits 1 when it finds a fault — `cohere`, `validate`, `build`, `notify` — so it can stand in a script or a scheduled check. Reading commands print; writing commands say
what they wrote. `--version` reads the installed distribution's version.

The file, line by line: `design/the-cli.md`.

## §8 The proofs — the tests

Every behaviour above is proven by running it on a real temporary filesystem and reading what changed: a tree is
written, broken, repaired and walked, and the filesystem is the oracle. The suite runs with `pytest` from the folder,
in the release flow before every hand-off — no hosted runner runs it, and the folder carries no GitHub workflow; the
facet test brings a tagger of its own. The emit-then-unemit round trip is
proven byte for byte, with extra files and a symlinked skill in the forest.

What each test proves, and of which file: `design/the-tests.md`.

## §9 The public face — the plugin skill, the papers, the site, the build files

- **The plugin's skill**, `skills/skilltree/SKILL.md`, is the program text an agent reads: what SkillTree is and its two
  forms, the mask first; how to install it with no step for the person, on Python 3.11 or later, and where a Python
  refuses a system-wide install; the first run on a mask — made, seen as Claude Code shows it, arranged, walked, kept
  true; every command, each in its table and in its description; the library (a skill read, made and written through
  `Skill`, a mask arranged through `SkillTree.load` and `save`, and a nested tree described and written whole); and the
  one law of descent (a Skill call by a node's address in a mask, the Read tool in folders, never `cat`).
- **The plugin's settings**, in `.claude-plugin/plugin.json`: the masks the mod shows beyond those found by walking up
  from the session, and the remedy line it puts under a folder's skills no tree covers (§14).
- **The papers**, `papers/flat-vs-tree.md` ("Flat versus Tree: Why Agent Skills Need a Graph" — why, and the substrate
  correction) and `papers/skilltree-paper.md` ("Coordinate-Addressed Skill Trees: Progressive Disclosure on a Flat
  Filesystem" — the construction: coordinates, breadcrumbs, retrieval and coherence), are published
  works of the author, kept in the repository as part of its program text. They are fixed works, not rewritten as the
  code moves; where they differ from this design, this design holds. The figure of the first paper is made by
  `papers/figures/figure1_crossover.py`, which writes its SVG and PNG beside itself.
- **The site**, `site/`, is a static page under the tagline "A navigable tree over flat skill dirs.": the home page
  (what SkillTree is, how it works, the runtime facts it rests on, its roadmap and changelog) and the Dev Log, a series
  of posts on how it was built. Every line it writes about versions comes from the design's. Its data file
  `site/data.json` is generated by `scripts/update_site.py` from this design's ITS VERSIONS, the board
  and `CHANGELOG.md`, so the site, the README and the design never disagree. `scripts/walk_readme.py` is the README's
  test: it pastes every block of the page into an empty home, in the page's order, and nothing else.
- **The build files**: `pyproject.toml` (the package, its one dependency, its command, the detector it registers, its
  licence given as the SPDX expression `MIT`), `.claude-plugin/plugin.json` (the plugin, at the same version),
  `MANIFEST.in` (the files the README links to and the recorded reports the suite reads, carried in the source
  distribution), `.gitignore`, `LICENSE` (MIT), and the README, which the publisher writes from this design. No GitHub workflow: what SkillTree runs, it runs on our own machine, through the release flow.
- **The header image**, `assets/header.svg`, the flat pile beside the walked tree, heads the README.

The files, line by line: `design/the-public-face.md`.

## §10 SkillTree's layer — what it stands on, and that it names nothing built on it

**A layer knows itself and what is beneath it, never what is above.**

- **Beneath it.** Claude Code's loading of a skills folder, which a Read of a file triggers for that file's folder
  (HOW IT WORKS); Claude Code's mod interface, through which the plugin's mod rewrites the list of skills Claude Code
  sends the model and answers a Skill call for a node (§14); Python, `click` and SQLite's FTS5 (WHAT IT NEEDS); and,
  where a tree is walked under another coding agent, that agent's own loading of an `.agents/skills/` folder, which the
  adapters write into (§12); and Claude Code's own plugin validator, `claude plugin validate --json`, through which
  the plugin detector reads a plugin (§4). Nothing else is beneath it: no other program of its author's.
- **Above it.** SkillTree holds no name, file, import or step of anything built on it. Whatever is built on it reaches
  it through three doors — the library, the command line, and a Read of a node — and keeps its own words for what it
  does with them: what a tree's nodes point at, what it lists or sells, which Reads it offers next. So SkillTree knows no kind of thing
  but a skill and the platform's own plugin (§4), holds no exchange, reports queue or marketplace (§6), steers no search by a vocabulary of its
  own (§5), and gates nothing: a node
  is entered by a Read, and a system that decides which Reads to offer next makes a gated flow a sequence of Reads
  over a SkillTree, in that system.
- **The measure of what belongs, and the doors upward.** SkillTree holds what its papers describe (`papers/`, §9),
  one detector of its own, for the platform's own plugin (§4), and two extension points: the entry-point group of detectors (§4), by which a layer built on SkillTree teaches it that layer's kinds, and
  the map section (§13), by which a layer adds its own section to every positional map. SkillTree runs whatever a
  layer above installs at either and names none of those, so each layer above adds its own without SkillTree, or any other layer,
  changing.
- **It is final.** `tests/test_final.py` holds the list of its commands with their options, and of its library's public names, and refuses one more:
  "SkillTree is final. What you want belongs to what uses it." It refuses too an import, a requirement or a step of a page that asks for
  another program of its author's, and sees that a kind from outside comes in by the detectors' door, is shown, checked, and goes again,
  with no line of SkillTree changed.
- **Its names are its contract.** What a version changes in the library's names, the command line or the format of a
  tree on disk is stated in that version's stage; a program built on SkillTree reads that stage and changes itself.
  No version of SkillTree waits on, checks or names a program built on it.
- **Where skills are kept.** Where an installation keeps every skill in one store and places it into projects, the
  places are SkillTree projections, recorded in the tree's ledger of placements, and SkillTree restores a projection
  that has gone missing (§4). Where an installation keeps every skill where it is written, a mask laid over the skills
  makes the tree, and nothing is placed (§14).

## §11 The versions

Each version is the highest version of this design reachable at its time, written as a design of its own: what
SkillTree is at its end, what changes in which files, and what proves it. The released versions are the record of how
the design was reached; the next ones are the way on. Every version, each complete: `design/the-versions.md`.

## §12 Other coding agents — the adapters

Claude Code loads a folder's skills when its Read tool reads a file there, and that is the edge a breadcrumb uses.
Other coding agents load skills their own way, and the filesystem is the weakest substrate that supports a tree, so
each needs its own emulation of the edge its platform omits; that each fails differently — Codex hides too much, Gemini
hides nothing — is the reason for one adapter per agent, not an exception. The tree is never linked into another
agent's folder. The portable foundation is the `SKILL.md` format and the `.agents/skills/` folder both agents read,
and the index summaries every branch carries, so routing by metadata works under every agent.

- **The layer.** An adapter writes the layer of the node the agent stands at — that node's own skill and each child's
  (in a mask, each read where it lives, §14), flattened, each keeping its body, its index summary and its tables — and
  the node's positional map (§13), its paths
  absolute, into `<target>/.agents/skills/`. In each skill
  it writes, the Read-tool descend block is replaced by one line per child saying how to descend under that agent.
  Before writing, it removes exactly the skills it wrote last, which a marker file in that folder names, and never
  another skill, nor a file put beside a page it wrote; a skill or a link under a name of the layer that it did not write, and a page of the
  last layer changed since by hand, refuse the layer before anything is removed. Pages an older version wrote say nothing of who changed
  them, so each that differs is kept beside its place, once, and named. The tree's own files — its manifest and every node's `.claude` — are only read; a layer written into a
  node's folder sits beside its `.claude`, where nothing of the tree reads it, so the tree stays coherent and valid.
- **Codex**, which reads its skills once, from the folder it starts in: its adapter writes the layer into the node's
  own folder in the tree (or a target named), and a child's line says to run `skilltree adapt codex` for the child and
  start Codex again in the child's folder.
- **Gemini**, which loads every skill under the folder it reads at once: its adapter writes only the current layer
  into one folder and replaces it with the child's layer as the agent descends, so the rest of the tree stays out —
  the gate on the eager load the platform does not ship. A child's line says to run `skilltree adapt gemini` for the
  child and reload skills.

The files, line by line: `design/adapters.md`.

## §13 The positional map — where the agent is, shown wherever it stands

A branch's skill says what lies below it; the [positional map](design/terms.md) says what lies above and around. Wherever an agent stands
in a tree it is shown, without asking, the map of where it is: the node's address and kind, the path from the root
down to it, every top-level branch with its own marked, the siblings at each level of that path, and what lies below,
each line naming its skill and its path, in the form the tree's paths have. So the map shifts as the agent moves.

- **Where it lives.** The map is a generated skill, `<coord>-<name>-where-you-are` (or `<coord>-where-you-are` where
  that would pass a platform's limit of 64 characters on a skill name), in the node's own skills folder beside the
  node's skill, so a Read into a node loads its map by the same injection that loads the node. A marker file in the
  map's folder, which also holds the sum of the page as SkillTree wrote it, so that a page someone wrote in is kept beside the
  new one as `changed-by-hand-<n>.md`, keeps `discover`, `cohere`, `emit` and `search` from ever reading it as a node. Past thirty top-level
  branches a map names the others without their descriptions, so a wide tree does not cost the agent its whole index
  on every step. In a mask (§14) the map is rendered when a node is entered and never written.
- **So a node's folder holds two skills after `emit`:** the node's own, and the map of where one is. It stays so. The papers speak of one, the node's; they
  were written before the map, and are not changed for it.
- **A tree has exactly its nodes' maps.** `emit` and `place` write every node's map, since a node added or moved changes
  what each shows, remove every map no node holds — one left by a node removed, moved or readdressed, or copied in —
  and journal both with their step (§3); `cohere` reports such a map as `stale_map`. A map's paths take the tree's
  form (§2): relative in one that ships, absolute in one written for its place or installed (§4), since an installed tree is
  read through links. In a mask each line names the one way in, the Skill call, and no file to Read.
- **The position hook**, which the plugin installs, runs after every Read: when the file read is a node's `SKILL.md` —
  in a mask, a skill the mask points at, where it lives —
  it hands the agent that node's map at once as added context, headed by the node's folder so every path resolves
  wherever the agent read it from, and rewrites the map on disk where the tree can be written — a tree it cannot
  write still shows its map. Anything else, or any fault, passes silently, so the hook never blocks. `skilltree
  position` writes and shows a map by hand. The adapters carry the node's map in the layer they write (§12), so an
  agent under Codex or Gemini is shown where it is too.
- **One plug-in point.** The map shows only the tree. A layer built on SkillTree — a navigation system with zones of
  its own — adds its own section to every map by plugging a section into the entry-point group
  `skilltree.map_sections` (or `register_section` in a running program): given the tree root, the node and its path, it
  returns a heading and a body; in a mask the tree root it is given is the mask's folder (§14). SkillTree ships no
  section and names none (§10), as it names no detector of a layer built on it (§4); a section that fails is left out
  of the map and recorded. The installed sections are read from the entry points once per process and held, as the
  detectors are, so a tree whose every map is written reads them once; `refresh_sections` drops what is held, so the
  next map reads them again.

The file, line by line: `design/position.md`.

## §14 The mask — the tree shown where the skills are

A tree need not be built out of folders to be walked. A [mask](design/terms.md) is a file of its own,
`skilltree-mask.json`, laid over a folder's skills where they are — the manifest's shape with `"form": "mask"` beside its
`skilltree` key, under a name no reader of a tree in folders opens (§2): its nodes point at the skills, and nothing is
moved, copied, linked or written into any skill, so each skill stays in the folder whose program it belongs to.
`skilltree mask <folder>` writes the starting mask, and its author or an agent arranges what goes under what.

What the folders do for Claude Code in the folder form, the plugin's mod does for a mask, at the moment Claude Code
shows the model something: in the list of skills Claude Code sends, every skill a mask covers is taken out and the
mask's top layer stands in its place; a Skill call for a node's identity is answered with that node's skill, read where
it lives, its children and its positional map (§13); every skill no mask covers is shown as Claude Code shows it, and
without the plugin nothing is hidden. Any other program that shows an agent its skills gets the same from `listing`: it hands over the list it would show and is
given the list to show (`design/the-mask.md`, Any other program). The mod renders nothing of its own — every text it shows comes from the command line — so SkillTree's Python is
the one renderer.

A folder of skills no tree covers is a bare forest (§3), and it announces itself twice: in the notice, which with
`--every` reports every such folder under a folder with the installation's remedy line, and in the list, where the mod
adds that line under the folder's skills. The folder form (§2) stays as the form a tree is shipped in to a reader with
no mod — Codex, Gemini, or a Claude Code without the plugin — written from a mask by `export`, which copies every
skill and every row's target into the tree it writes, its paths whole (§2). It comes in 1.3.0.

A program built on SkillTree reaches a mask through the doors it already uses and is handed what it is handed for a
tree in folders: a detector's check gets a row and the folder its node stands for (§4), a map section the mask's folder
as the tree's root (§13), so nothing built on SkillTree changes for masks to exist.

The whole of it — the mask on disk, making and arranging one, what the mod shows and answers, where the masks come
from, the announcement, every command on a mask, what a detector and a map section are handed, and the files of the
final state: `design/the-mask.md`.
