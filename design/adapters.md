# The adapters — walking a tree under other coding agents

REFERENCE DETAIL — READ when its topic is the active task; NOT deprecated, NOT skippable

Details `DESIGN.md` §12 and the `adapt` row of ITS INTERFACE. The version that brings this group is in
`the-versions.md`: 0.8.0, and 1.1.0 for each skill of a layer read and written through the skill type.

## The design of this group

One package, `skilltree.adapters`, and one module per agent inside it. The package holds what every agent shares:
loading a tree and the node the agent stands at (`load`), building that node's layer with each child's descend line
written by the agent's own function (`layer`), and putting a layer into an `.agents/skills/` folder while removing
only what the last layer put there (`write_layer`). A layer carries the node's positional map too (`position.md`),
so an agent under Codex or Gemini is shown where it is as one under Claude Code is. Each agent's module adds two things: `write`, which says where the
layer goes for that agent, and `descend`, which writes the child's layer the way that agent moves down. The tree is
read through the manifest, `skilltree.json`, and its nodes' own `SKILL.md` files, and none of them is written; Codex's
layer goes into a node's folder beside its `.claude`, which `discover`, `cohere` and `validate` never read. An agent with
no module is refused by `adapter`, naming the ones there are.

## `src/skilltree/adapters/__init__.py` — 155 lines

The shared half of every adapter; imported by `codex.py`, `gemini.py`, `cli.py`'s `adapt` and the package's
`__init__.py`.

| lines | what it is | what it does | called by | calls |
|---|---|---|---|---|
| 1-8 | the module's docstring | why adapters exist: other agents load skills their own way; what an adapter writes; that the tree is never linked in | — | — |
| 9-18 | imports | `hashlib`, `json`, `re`, `Path`, the model's names (the mask's file name `MASK_FILE` and `compose_summary` among them) and the skill type | — | the model, `skill.Skill` |
| 19-25 | `SKILLS_DIR`, `MARKER` and `_DESCEND` | the portable folder every adapter writes, `.agents/skills`; the marker file naming what the last layer wrote; the pattern that finds a node's generated Read-descend block, up to the next heading or the end | `layer`, `write_layer`, the tests | — |
| 26-32 | `_node_dir` | a node's folder in the tree from its path of names, the root's folder being the tree's | `layer`, `codex.write`, `codex._line` | — |
| 33-50 | `load` | the tree from its manifest, else from the folder's mask, addressed as the tree was written, so a tree with no coordinates is reached by its names, and the node a name or coordinate selects (the root when none) with its path of names; refuses a folder with neither and a node the tree lacks | `layer`, `codex.write`, `codex._line`, `gemini.write` | `SkillTree.load_written`, `mask.load_mask`, `find_node` |
| 51-91 | `layer` | the node's skill then each child's, each read whole through the skill type — from its node's skills folder, or in a mask from its pointer where it lives, a grouping node standing as a skill made from its name, kind and description, and a mask node's rows appended as its tables; the Read-descend block removed and, for a node with children, one descend line per child written by the agent's function; the skill written again with its identity, its description, its version and every other field it carries kept; then the node's positional map, its paths absolute since the agent reads it from another folder; refuses a node whose `SKILL.md` is missing | `codex.write`, `gemini.write` | `load`, `_node_dir`, `node_skills_dir`, `skill_name`, `Skill.read`, `Skill.text`, `position._path_to`, `position.map_identity`, `position.map_text` |
| 92-95 | `_digest` | a page's checksum | `write_layer` | `hashlib` |
| 96-145 | `write_layer` | makes `<target>/.agents/skills`; refuses, before anything is removed or written, a marker that cannot be read and a skill or a link standing under a name of this layer that no layer before it wrote, and a page of the last layer whose sum is not the marker's; removes the page of every skill the marker names, and its folder when nothing else is in it (never a link, never another skill), a page an older SkillTree's marker gives no sum for kept beside its place as `SKILL-before-<n>.md` unless it is this layer's very page; writes each skill of the layer through the skill type and records their names and sums in the marker; returns the folder, the names and what it kept | `codex.write`, `gemini.write` | `json`, `_digest`, `Skill.parse`, `Skill.write` |
| 146-154 | `adapter` | the adapter module for an agent by its name; refuses a name with none, listing the adapters | `cli.py`'s `adapt`, callers of the library | `codex`, `gemini` |
| 155-155 | `ADAPTERS` | the names of the agents there are adapters for | callers of the library | — |

## `src/skilltree/adapters/codex.py` — 47 lines

Codex reads its skills once, from the folder it is started in, one level under `.agents/skills`.

| lines | what it is | what it does | called by | calls |
|---|---|---|---|---|
| 1-5 | the module's docstring | how Codex loads, and so where its layer goes and how it descends | — | — |
| 6-13 | imports and `NAME` | the shared half and the model; the agent's name | — | `adapters`, the model |
| 14-24 | `_folder` | the folder Codex is started in to stand at a node: the node's own folder in a tree in folders, the folder the node stands for in a mask | `_line`, `write` | `_node_dir`, `mask.stands_for` |
| 25-33 | `_line` | the descend line for a child: run `skilltree adapt codex` for the child's coordinate, then start Codex again in the child's folder | `layer`, through `write` | `load`, `find_node`, `_folder`, `skill_name` |
| 34-43 | `write` | the node's layer written into a target, the node's own folder (`_folder`) when none is named; returns what was written, the node, and `start_in`, the folder Codex is started in | `descend`, `cli.py`'s `adapt`, callers | `load`, `_node_dir`, `layer`, `write_layer` |
| 44-47 | `descend` | stands at a child: its layer written into its own folder | callers, the tests | `write` |

## `src/skilltree/adapters/gemini.py` — 34 lines

Gemini loads every skill under the folder it reads, at any depth, all at once.

| lines | what it is | what it does | called by | calls |
|---|---|---|---|---|
| 1-6 | the module's docstring | how Gemini loads, and so why only the current layer is in its folder and moves as it descends | — | — |
| 7-15 | imports and `NAME` | the shared half and the model; the agent's name | — | `adapters`, the model |
| 16-22 | `_line` | the descend line for a child: run `skilltree adapt gemini` for the child's coordinate into the same folder, then reload skills | `layer`, through `write` | `skill_name` |
| 23-30 | `write` | the node's layer written into the folder Gemini reads, replacing the layer there before | `descend`, `cli.py`'s `adapt`, callers | `load`, `layer`, `write_layer` |
| 31-34 | `descend` | stands at a child: its layer replaces the current one in the same folder | callers, the tests | `write` |
