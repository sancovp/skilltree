---
name: skilltree
description: "WHAT: lay a walkable coordinate-addressed tree over a folder of skills where they are (a mask), so the model is shown one layer at a time instead of the whole pile, and ship it as folders for agents without the plugin - the skilltree CLI (mask, unmask, view, listing, enter, export, discover, tree, cohere, emit, unemit, place, relink, build, validate, map, search, fold, adapt, detectors, plugin, pack, project, unproject, position, notify, watch, demo). WHEN: when the user mentions skilltree, skill tree, too many skills, skills all load at once, organize/structure my skills, progressive disclosure for skills, mask my skills, a flat skills folder to tree-ify, a SkillTree notice naming a folder no tree covers, a skills folder has grown past the point where tool selection degrades, what a Claude Code plugin holds must be read, or skills are to be shipped as a Claude Code plugin (any of)."
---

# skilltree — walk the tree, never load the pile

Claude Code lists every skill of every skills folder it loads, one line each, whatever relations hold between them, so
at scale every skill's description is in front of the model every turn and choosing among them degrades. SkillTree
gives the skills a tree: every skill an address (`0`, `0.1`, `0.1.1`), every branch saying what lies below it, and the
model shown one layer and walking down.

There are two forms of a tree, and the mask comes first:

- **A mask** — one file, `skilltree-mask.json`, laid over a folder's skills where they are: its nodes point at the
  skills, and nothing is moved, copied or written into any skill. This plugin's mod shows it: Claude Code's list of
  skills has every masked skill taken out and the mask's top layer put in its place, and a Skill call for a node's
  identity answers with that node's skill, its children and where it stands in the tree. Without the plugin, nothing
  is hidden. Use a mask for the user's own skills, where they are written.
- **A tree in folders** — every node a folder of its own carrying its skill, linked by breadcrumbs the Read tool
  follows; the manifest is `skilltree.json`. It is the form a tree is shipped in to a reader with no mod (Codex,
  Gemini, a Claude Code without this plugin), written from a mask by `skilltree export`.

## Setup (you do this yourself — the user never touches pip)

SkillTree needs Python 3.11 or later. Check for the command, and install it when it is missing:

```bash
skilltree --version 2>/dev/null || ~/skilltree-env/bin/skilltree --version 2>/dev/null || python3 -m pip install agent-skilltree
```

Read what it answers. When only the second one answers, call the command by that path, `~/skilltree-env/bin/skilltree`, here and
below. "No matching distribution found" means that `python3` is older than 3.11: run the same with a newer
one (`python3.12 -m pip …`), and ask the user to install one when there is none. "externally-managed-environment" means
that this Python refuses a system-wide install: use `pipx install agent-skilltree` where there is `pipx`, else a virtual
environment, which works everywhere — `python3 -m venv ~/skilltree-env`, then `~/skilltree-env/bin/pip install
agent-skilltree`. The plugin looks there by itself, so nobody has to step into it.
`skilltree` answering "command not found" after an install that worked means its folder is not on PATH: use the virtual
environment. The mod and the position hook
run the `skilltree` command on the session's PATH, or else the one in `~/skilltree-env`; where neither is there, a line beneath the list of skills says so.

## The first run — mask a folder, arrange it, walk it

```bash
skilltree mask ~/my-project --name my-project   # the starting mask: skilltree-mask.json, nothing else written
skilltree view ~/my-project                     # what Claude Code is shown: the top layer, and any folder no tree covers
skilltree tree ~/my-project                     # every node by its address
skilltree enter 0.2-deploy --tree ~/my-project  # the page a Skill call for that node gets
skilltree cohere ~/my-project                   # drift: a skill moved or renamed, a skill no node points at
skilltree unmask ~/my-project                   # remove the mask; the folder is as it was
```

`<folder>` is the folder that holds a `.claude/skills` (a project), or `~/.claude` (the user's own skills). `mask`
makes one root over all its skills, a skill chain named by the folder or `--name`, every branch numbered in name
order: the skills of folders below it are branches too, and a skill in a folder below keeps beneath it the skills of
the folders inside that folder. Where the skills already make one tree — a folder of one skill, or one folder below
whose skill heads the rest — no root is made: the mask is rooted at that skill, and `--name` names nothing. A folder already masked, or one a tree in folders
covers (a `skilltree.json` in it or above it), is refused. The plugin finds a mask beside a folder's `.claude` or
inside it.

**The arrangement is the real work.** A starting mask has the tree's form; its meaning — which skill is general and
which specific, which belongs under which — is yours to arrange, by reading the skills. Arranging moves nodes in the
mask, never a skill on disk:

```python
from skilltree import SkillTree, TreeNode

tree = SkillTree.load("my-project/skilltree-mask.json")       # every pointer read back absolute
root = tree.root
deploy = next(c for c in root.children if c.name == "deploy")
rollback = next(c for c in root.children if c.name == "rollback")
root.children.remove(rollback)
deploy.children.append(rollback)                               # rollback now lives under deploy
ops = TreeNode("ops", "sc", description="running the service")  # a grouping: a branch with no skill of its own
root.children.remove(deploy)
ops.children.append(deploy)
root.children.append(ops)
tree.save("my-project/skilltree-mask.json")                    # paths stored relative to the mask again
```

`skilltree place <skill folder> --into <node> --tree <folder>` adds a skill from elsewhere under a node as a pointer —
a new child, or the next version of a child of that name — and copies nothing. Coordinates are given when the mask is
read, so `tree` and `view` show the new addresses at once.

**Walking it.** With the plugin, the list of skills shows the root and its children, each by its identity
(`0.2-deploy`), kind and description. Call the Skill tool with a node's identity to enter it: the answer is its skill's
body, read where it lives, its rows, its children by identity, the names of all that lies deeper, and its positional map. Never Read a
node's `SKILL.md` to enter it. Choose the branch from the
descriptions and go down one node at a time.

**Keeping it true.** A skill renamed or moved by hand is `missing_node` in `cohere` and refused by `validate`; a skill
added beside the masked ones is `unmasked_skill`, and `place` puts it under a node. Two skills of one folder with one name are
`same_name`: Claude Code lists one of them beside the tree, so give each a `name` of its own. A skill whose description changed since is
`stale_description`: the mask holds its own copy, so give the node the new words, as below. A renamed or moved skill is both at once:
give its node the new name and folder in the mask, as above, and it keeps its place and its children:

```python
from pathlib import Path
from skilltree import SkillTree

tree = SkillTree.load("my-project/skilltree-mask.json")
node = next(n for n in tree.nodes() if n.name == "rollback")
node.name = "undo-a-release"
node.skill_src = str(Path("my-project/.claude/skills/undo-a-release").resolve())   # its folder, absolute
# node.description = "…"       # the mask holds its own copy: when the skill's description changed too
tree.save("my-project/skilltree-mask.json")
```

A skill gone for good: take its node out, and what stood below it goes one place up.

```python
above = next(n for n in tree.nodes() if node in n.children)
above.children.remove(node)
above.children += node.children
tree.save("my-project/skilltree-mask.json")
```

`notify --every <folder>` writes one
notice naming every folder under it whose skills no tree covers; the mod adds the same line under such a folder's
skills in the list. The remedy the line gives is `skilltree mask <folder>`, or the line the user's settings name.

## The commands

| Command | What it does |
|---|---|
| `skilltree mask <folder> [--name N] [--skills S] [--dry-run]` | write the starting mask over a folder's skills where they are; `--skills` takes in a skills folder kept elsewhere; `--dry-run` prints the tree and writes nothing; a masked folder is refused |
| `skilltree unmask <folder>` | remove the mask; nothing else was written |
| `skilltree view <folder> [--json] [--mask M] [--also D] [--remedy R]` | the list's text for a session standing at that folder: every covering mask's top layer, the names they cover, each folder no tree covers with its remedy line (`--json` is what the mod reads) |
| `skilltree listing <folder> [--mask M] [--also D] [--remedy R]` | any program's list of skills, a JSON list on standard input of objects with a `name` and, where known, a `path`, printed as the entries to show instead: each mask's top layer in place of the skills it covers, every other skill as given, a `note` under each folder no tree covers |
| `skilltree enter <node> --tree <folder> [--mask M] [--also D] [--tool T] [--shell]` | the page for entering a node: its skill's body, its rows, its children, its map, worded for the tool `T` its reader enters a node with (the Skill tool unless named), or for one with a shell |
| `skilltree export <folder> <target>` | the mask written as a tree of folders in an empty `<target>`, every skill and every row's target copied, checked by `validate`; its paths are whole, so once it is moved run `skilltree relink <target> --localize` there, and before it goes to GitHub or to anybody as folders, `skilltree relink <target>`: whole paths name the computer's folders |
| `skilltree discover <root>` · `skilltree tree <root>` | read the tree on disk and print every node by its address and kind; `discover` reads the folders alone, `tree` takes each kind from the manifest or the mask |
| `skilltree cohere <root>` | report drift; exits 1 on any. On a mask: `missing_node`, `unmasked_skill`, `unlisted_row` (a plugin beside it no row points at, with the `fold` line that adds it), `same_name`, `stale_description`, `not_a_mask`. On a tree in folders: a bare forest, stale breadcrumbs, a stray skill, a stale map or placement |
| `skilltree emit <root> [--root-forest] [--name N] [--localize]` | a tree in folders only: re-cohere in place; `--root-forest` moves a flat folder's skills into a tree of folders, every move journaled |
| `skilltree unemit <root>` | a tree in folders only: undo the last journaled step (an emit or a place), byte for byte, wherever the folder stands now; what was written or put there since is kept in `<root>/.skilltree-kept/<n>`, and named |
| `skilltree place <skill> --into <node> --tree <root> [--name N] [--kind K] [--description D] [--localize]` | put a skill under a node: a new name a new child, a name the node has its next version; in a mask a pointer, in folders a copy |
| `skilltree relink <root> [--localize]` | a tree in folders only: rewrite the breadcrumbs: their paths, portable or absolute for this machine, and one that says `cat` as a Read |
| `skilltree build <manifest> <root> [--localize] [--keep-mine-beside]` | write a tree in folders from its `skilltree.json`, then check it; `<root>` is new or empty, or holds a tree of SkillTree's and nothing else. Any other is refused with nothing changed: give the tree a new folder. A page or manifest changed since is refused too: take the words over as the refusal says, or add `--keep-mine-beside`, which copies each changed file into `<root>/.skilltree-kept`, names it and goes on; tell the person which files those are. A row a `fold` added that `<manifest>` lacks is named, the manifest that holds it kept there: `fold` it again |
| `skilltree validate <root>` | the gate: every node loads, every breadcrumb is a Read and leads somewhere, every pointer too, every row passes its detectors |
| `skilltree map <folder> [--write]` | render any folder as one addressed index, printed; `--write` puts it in the folder's `CLAUDE.md` between two marks, keeps what you write around them, copies a file with words of yours between them into `<folder>/.skilltree-kept` first and names it, and refuses a file without them: put the two lines it names where the map belongs, or print it into another file |
| `skilltree search <folder> <query> [--scope C] [--ext E] [--limit N] [--all-versions]` | ranked search; on a mask or a tree, over its skills, each hit by its coordinate; `--scope` keeps one branch |
| `skilltree fold <target> --into <node> --tree <root> [--kind K] [--what-for T] [--name N] [--absolute]` | add a pointer row to a node's table; in a mask the row is kept in the mask and shown when the node is entered |
| `skilltree adapt codex\|gemini <root> [<target>] [--node N]` | write a node's layer into the `.agents/skills/` folder Codex or Gemini reads, each skill saying how to descend under that agent; Gemini needs `<target>`, the folder it reads its skills from, and Codex's defaults to the node's own folder |
| `skilltree detectors` | list the detectors installed: each kind SkillTree knows beyond a skill — `claude-code-plugin`, the detector SkillTree ships, once its package is installed, then any a package has added; with none registered it says so and how to install the package; exits 1 when one fails to load |
| `skilltree plugin <folder> [--json]` | read the Claude Code plugin in a folder through Claude Code's own validator (`claude plugin validate --json`): its name and version from its `plugin.json`, its parts by kind, and every error and warning the validator gives; exits 1 on an error or when the folder holds no plugin. With no `claude` command the parts are unread, one warning says to install Claude Code. Its library form is `read_plugin(folder)`; `discover` gives a plugin beside a node its row under "Claude Code plugins", and `validate` runs the same check on it |
| `skilltree pack <folder>... <target> [--name N] [--version V] [--description D] [--author A] [--manifest F] [--parts P]` | make a Claude Code plugin in `<target>`, a folder new, empty or made by it before: a tree (a mask or one in folders) is listed as its root alone and walked down by Reads, a folder of skills with no tree over it lists each; `--parts` a folder whose files go in beside the skills (`README.md`, `agents/`), `--manifest` a JSON file of `plugin.json`'s keys. Claude Code's validator reads it first, and what it refuses is not written; made again, it replaces what it wrote and keeps the rest, and refuses to write over a file you changed |
| `skilltree project <root> <target> [--policy progressive\|flat] [--link absolute\|relative] [--node N]` | a tree in folders only: surface it into a skills folder as links, the place recorded; refused when a file, a folder or a link of a person's stands under a link's name |
| `skilltree unproject <root> <target>` | retire a place a tree was projected into |
| `skilltree position [<root>] [--node N] [--all] [--hook]` | show a node's positional map; in folders it is also written beside the node; `--hook` is the plugin's hook |
| `skilltree notify [<root>] [--every F] [--rules-dir D] [--remedy TEXT]` | write the health of a tree, or of every folder under `--every`, into one notice file; exits 1 on an error |
| `skilltree watch [<root>] [--every F] [--interval S] [--once] [--rules-dir D] [--remedy TEXT]` | the same on a timer |
| `skilltree demo` | build a small tree, walk it, check it, break it, and show the check catching the break |

`emit`, `unemit`, `relink`, `project`, `unproject` and `build` refuse a mask in one line, since a mask is shown by the
plugin where it is; ship a mask as folders with `export`.

## The library

When code must read, make or write a skill, use `from skilltree import Skill` — never parse a `SKILL.md` by hand.

| to | call |
|---|---|
| read a skill | `Skill.read("path/to/deploy")` — the skill's folder, the one holding `SKILL.md`, not the file; `Skill.parse(text)` reads a `SKILL.md`'s text |
| make one | `Skill.new(name, description, content="", version=None)` |
| read its fields | `.name` · `.description` · `.content` (the body), each trimmed of the spaces and line breaks at its ends · `.version` (SkillTree's integer version; None when it has none, and for an author's release number such as `2.0.0`, which is kept as written) · `.keys()` every frontmatter field in order · `.get(field)` a field's value as YAML reads it — a block or quoted description comes back as its text, its line breaks kept — and None for a list or a mapping, whose lines `.raw(field)` gives as written |
| change it | set `.name`, `.description`, `.version` or `.content`, or `.set(field, value)` (None removes the field): only that field's lines change |
| write it | `.write(folder)` writes the folder's `SKILL.md`, making the folder when it is missing, every other field kept byte for byte; `.text()` returns the same text |
| know whether it loads | `.problems()` — a list of what keeps the skill from loading in Claude Code (`no \`name\` in its frontmatter`, `no \`description\` in its frontmatter`), empty when it loads; `skilltree validate` refuses a tree holding such a node |
| a mask | `mask(folder, name=None, skills=(), write=True)` · `unmask(folder)` · `view(folder)` · `listing(skills, folder)` · `enter(node, tree=folder, tool="Skill")` · `export(folder, target)` · `masks_over(folder)` · `covered(folder)`; a mask's tree is `SkillTree.load(<folder>/skilltree-mask.json)`, arranged and `.save`d to the same file |
| a plugin | `make_plugin(source, out, name=…, version=…, description=…, author=…, fields={…}, parts={"README.md": "…"})` — the maker `pack` runs; `parts` maps a path in the plugin to its text, its bytes or a `Path`; it returns `ok`, `skills`, `files`, `kept`, `findings`, `checked`, or `ok` false and an `error` with nothing written · `read_plugin(folder)` reads one |
| where each node of a tree stands | `placed(tree, root)` — a list, the root first, of `node`, `parent`, `depth`, `folder`, `skill_folder`, from the tree alone |
| read a page's breadcrumbs back | `crumbs("path/to/a/skill/folder")` — a list of `name`, `kind`, `path`, each path absolute |
| write a tree over the one that stands in a folder | `materialize(tree, root, coords=True, in_place=True, keep=("notes",))` — every remaining folder stays the same folder, a file SkillTree did not write stays, nothing is written or removed under a name in `keep`; refused with a `ValueError` and nothing changed when something stands in a page's place; a page changed by hand is written anew without a question. Without `in_place` the folder has to be new or empty, or to hold a tree SkillTree wrote and nothing else: any other is refused with a `ValueError` that names what stands there |
| know what somebody changed in a tree SkillTree wrote | `written(root)` — a list, the manifest first and then each node's page, of `path`, `how` (`AS_WRITTEN`, `CHANGED` by hand or by an older SkillTree, `UNKNOWN` where the tree keeps no record), `node`, `given` (the description SkillTree wrote) and `description` (the one there now); ask it before you write over a tree with `in_place=True` |
| keep keys of your own in a manifest | `node.extra` and `tree.extra`, dicts, kept through `load`, `save`, `to_manifest(relative_to=folder)` and `from_manifest(data, base=folder)` |

To write a tree in folders from code, describe it and write it whole:

```python
from skilltree import SkillTree, TreeNode, materialize, validate

tree = SkillTree(TreeNode("root", "sc", children=[TreeNode("debug", "cor"), TreeNode("explain", "cor")]))
materialize(tree, "out/", coords=True)    # every node an addressed folder, its breadcrumbs, and skilltree.json
assert validate("out/") == []             # every branch can be walked
```

A node's kind says what its skill holds: `skill` a plain skill, `sc` a skill chain, `cor` a chain of reasoning, `ac` an
attention chain. With coordinates, a node's identity is `<coordinate>-<name>` (`0-root`, `0.1-debug`): the name it is
listed under and called by. To name a node to `place`, `fold` or `--node`, give its coordinate (`0.1`) or its name.

## The one law of descent

In a mask, enter a node by calling the Skill tool with its identity. In a tree in folders, a branch's skill ends with
breadcrumbs telling you to **use the Read tool** on a child's `SKILL.md`, which loads the child's layer; a shell `cat`
of the same file loads nothing. Never descend with `cat`.

## Going deeper

The design and the papers are in the plugin's folder: `DESIGN.md` (`§14` and `design/the-mask.md` for the mask),
`papers/skilltree-paper.md` and `papers/flat-vs-tree.md`. Read them when the user asks how it works.
