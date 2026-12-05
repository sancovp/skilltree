# The mask — the tree shown where the skills are

REFERENCE DETAIL — READ when its topic is the active task; NOT deprecated, NOT skippable

Details `DESIGN.md` §14, and the stage `1.3.0` of `the-versions.md`, which brings it. What a [mask](terms.md) is, is
the term registry's. This page states the final state; whether any part of it is built is the board's THE VERSIONS.

## The design of this group

### What the mask is for

Claude Code loads a folder's skills flat: every skill of a `.claude/skills` it loads is listed to the model, one line
each, whatever tree they form. The folder form of a tree (§2) answers that by building the tree out of folders, so that
only the top layer sits where Claude Code lists skills; to do it, each skill is moved out of the folder it was written
in, or copied into a node folder. A skill's folder is part of the program it belongs to — what loads with it, which
folder's instructions govern it — so a tree made by moving takes the skill out of its program, and a tree made by
copying keeps two versions that drift.

A mask makes the same tree without either. It is a file of its own, `skilltree-mask.json`, laid over a folder's skills
where they are: its nodes point at the skills, and nothing is moved, copied, linked or written into any skill. What the
folders do in the folder form — showing only the top layer, and opening a node's layer when the agent enters it — the plugin does for
a mask, at the moment Claude Code shows the model something. Claude Code's own loading is left as it is: a skill no
mask covers is shown as Claude Code shows it, and without the plugin a masked folder shows its skills exactly as it
did before the mask existed.

The folder form stays, as the form a tree is shipped in to a reader that has no mod — Codex, Gemini, or a Claude Code
without the plugin — written from a mask by `export`.

### The mask on disk

One file, `skilltree-mask.json`, in the folder whose skills it masks — beside that folder's `.claude`, or inside it
where the folder masked is a `.claude` folder itself, as a user's own `~/.claude` is. It holds the
manifest of §2 with one key added beside `skilltree`, `"form": "mask"`, so the file says what it is wherever it is read.
Its name is its own because `skilltree.json` means a tree written in folders (§2): a reader that takes a folder holding
a `skilltree.json` for a tree of node folders never opens a mask, and SkillTree writes neither file under the other's
name. A folder holding a `skilltree.json` is a tree in the folder form, read and written exactly as before.

- **A node is a pointer.** Its `skill_src` is the path of the skill it shows, where that skill lives, stored relative to
  the mask; its name, kind, description, coordinate, children, rows and versions are the manifest's as everywhere (§2,
  §3, §4). A node whose `skill_src` is empty is a branch with no skill of its own, a grouping: it is shown from its name,
  its kind and its description, or the summary composed from its children when it has none.
- **A node's versions** (§3) are a pointer each: placed again under its name, a node keeps every version's path in
  `version_srcs`, one entry per number in `versions`, and `skill_src` is the newest's, the one shown and entered.
- **A node's identity** is `<coord>-<name>` (§2). It is the name the node is listed under and called by.
- **What a mask covers** is every skill a node points at. A mask may point at skills outside its own folder — a tree
  over several projects — and such a mask is named in the plugin's settings, so the plugin finds it (below).
- **Nothing else is written.** A mask has no node folder, no generated tail in any skill, no map file, no journal and no
  ledger of placements; removing the file leaves the folder exactly as it was before the mask was made.

### Making and arranging a mask

- **`skilltree mask <folder> [--name N]`** writes the starting mask, `<folder>/skilltree-mask.json`, over a folder's
  skills: `discover` reads the skills
  of its `.claude/skills` and of the folders below it that hold skills of their own, and every node points at its skill
  where it is. One root is made over the folder's skills — its own, and, where they sit beside folders of skills below
  it, each of those folders' branches too: the skills of such a folder are branches of the root, and a skill in a
  folder below keeps beneath it the skills of the folders inside that folder — every branch numbered in name order: the root takes
  the folder's name, or `--name`'s, and is a skill chain (`sc`), standing for the folder and holding the rows found
  beside its `.claude`; every node that points at a skill is a plain skill (`skill`), as `discover` reads it. Where the folder's skills already make one tree — a folder
  of one skill, or a folder with no skill of its own and one folder below whose skill heads the rest — no root is made:
  the mask is rooted at that skill, and `--name` names nothing. A folder already masked is refused, with the command that shows its mask: a mask
  in it, or inside its `.claude`, or, for a `.claude` folder, beside it, so a project and its `.claude` are masked once
  between them. A folder a tree in folders covers — a `skilltree.json` in it or above it — is refused too, with the
  command that shows that tree: that file is what every reader of the folder reads, so a mask there would be a second
  shape of the same skills.
- **The arrangement is the real work.** A starting mask has the tree's form; its meaning — which skill is general and
  which is specific, which goes under which — is arranged by the folder's author, or by an agent reading the skills,
  with `place`, which in a mask records a pointer under a node (a new child, or the next version of one it has; the node
  named by its identity, its address or its name; it adds a node and moves none, so a skill pointed at already gains a
  second node), and
  with the library (`SkillTree.load`, the model's nodes moved, `save`). Arranging moves nodes in the mask, never a
  skill on disk.
- **`skilltree unmask <folder>`** removes the mask; there is nothing else to remove.

### What Claude Code is shown — the plugin's mod

SkillTree's plugin carries a mod: a module of hooks that Claude Code runs inside itself, through which the plugin
changes what Claude Code shows the model and answers a call no skill folder holds. The mod renders nothing of its own:
every text it shows it takes from SkillTree's command line (`skilltree view`, `skilltree enter`), so the Python
package is the one renderer and the mod is a thin door between Claude Code and it.

- **The list.** Claude Code sends the model its list of skills as an attachment whose text is one `- <name>:
  <description>` line per skill, and sends it on events — the session's start, a compaction, skills appearing when a
  folder is entered — never on every turn. The mod rewrites that text: each line whose skill a mask covers is taken
  out, and each covering mask's top layer is put in their place, the root and its children, each by its identity, its
  kind and its description. A line is matched to its skill by the name Claude Code lists it under: the skill's `name` —
  under which it lists a skill of the session's folder, of a folder above it, and of a folder below it, that last with
  the folder it comes from named after its description — or that name with the prefix Claude Code adds: `<plugin>:` to
  a plugin's skill, and the folder's path from the session's, `<path>:`, to a skill of a folder below it whose name
  another listed skill shares. Every line no mask covers is left as it is.
- **Entering a node.** Calling the Skill tool with a node's identity is answered by the mod: the node's own skill — its
  body, read where it lives — then its rows, one table per kind (below), then its children, each by its identity, kind
  and description, then the node's positional map (§13). The answer joins the conversation where the call stands, so nothing earlier in the window is
  rewritten. A node with a skill of its own can also be entered by Reading its `SKILL.md` where it lives: the position
  hook (§13) finds the mask that points at the file and hands back the same children and map as added context.
- **The map.** In a mask the positional map is rendered when a node is entered and never written; its paths are the
  absolute paths of the skills where they live, since a mask is read only where it is.
- **Where the masks come from.** The masks over a session are found by walking up from the session's folder and from
  each folder whose skills Claude Code adds, the way Claude Code finds a `CLAUDE.md` — a `skilltree-mask.json` in that
  folder or an ancestor, or inside the `.claude` of one, so a mask made over a project's `.claude` is found as the
  user's own `~/.claude` is, from every session — and from the plugin's settings, which name the masks that point
  outside their own folder.
- **What the mod does not do.** It locks nothing: a masked skill still loads when it is called by its own name or read
  by its path. It hides nothing no mask covers. It decides no route through the tree: which node to enter is the
  agent's, as it is in the folder form.

### A folder of skills no mask covers — the announcement

The law of §3 holds for masks: every set of skills is rooted, and a folder whose skills no mask and no folder tree
covers is a bare forest. Two things say so, so that an unmasked folder makes itself known and the agent brings it
under a tree:

- **The notice.** `notify` and `watch` with `--every <folder>` read every folder under it whose `.claude/skills` holds a
  skill, and report each one no tree covers as `bare_forest`, naming the folder and how many skills it holds. The
  notice's remedy line is `skilltree mask <folder>`, or the line the installation passes with `--remedy`: the
  procedure that installation runs to bring a folder's skills under a tree. SkillTree names no such procedure (§10).
- **The mod, where the agent meets the skills.** When Claude Code adds a folder's skills to the list and no tree covers
  them, the mod adds one line under them: that the skills of that folder are not masked, and the same remedy line.

### Every command, on a mask

| command | on a mask |
|---|---|
| `tree`, `map`, `fold`, `detectors`, `notify`, `watch`, `demo` | as on any tree |
| `validate` | every node's pointer reaches a skill that loads (`Skill.problems()` names nothing); no two siblings share a name; every row resolves and passes its detectors' checks, handed as the next section says |
| `cohere` | its drift is a pointer whose skill moved, was renamed or is gone (`missing_node`), a skill in the masked folder no node points at (`unmasked_skill`, a warning, named with the `place` line that puts it under a node), and a mask that is not in the mask form's shape; any finding, a warning too, makes it exit 1 |
| `search` | ranks the skills the mask points at, each hit by its node's coordinate; `--scope` keeps a branch |
| `place` | records a pointer under a node — a new child, or the next version of one — and copies nothing |
| `position` | renders a node's map; writes nothing |
| `adapt` | writes a node's layer for Codex or Gemini, each skill read where it lives |
| `view <folder>` | the list's text for a session standing at that folder: every covering mask's top layer, and which listed names the masks cover (`--json` for the mod, which passes the masks its settings name as `--mask` and the folders entered as `--also`) |
| `enter <node> --tree <folder>` | the page for entering a node: its skill's body, its rows, its children, its map |
| `export <folder> <target>` | the mask written as a tree of folders (§2) in `<target>`: every skill copied, every row's target copied into its node's folder — where it sat relative to the folder its node stands for, or under its own name when it sat outside it — and the row pointed at the copy, every breadcrumb and map written, checked by `validate` — the form for a reader with no mod, whole wherever it is moved |
| `emit`, `unemit`, `relink`, `project`, `unproject`, `build` | refuse a mask in one line, saying a mask is shown by the plugin and shipped as folders by `export` |

### What a layer built on SkillTree is handed for a mask

A program built on SkillTree reaches a mask through the doors it already uses — a detector and a map section (§10) —
and is handed what it is handed for a tree in folders, so nothing it does changes:

- **A node stands for a folder.** `mask` reads the folder as `discover` reads it (§3): a node is a skill in a folder's
  `.claude/skills`, and the folder it stands for is the folder holding that `.claude` — the folder a node of a tree in
  folders is written as. A node whose skill sits in no `.claude/skills` folder stands for its skill folder; a grouping
  node, which has no skill, stands for the mask's folder, as a synthesized root stands for the folder `discover` read.
- **Rows.** A node's rows are found as `discover` finds them, each detector asked about the folders beside the
  `.claude` of the folder it stands for (§4), and the mask stores each row's path relative to itself, like every path it
  holds. Each detector's
  check is handed the row, its path made absolute, and the folder its node stands for: the two things a check is
  handed for a node of a tree in folders, a row's path being absolute or relative there too. A node's rows are shown
  when it is entered, one table per kind under its detector's heading and columns (§4), rendered and never written
  into the skill.
- **Map sections.** A section plugged into the positional map is handed the mask's folder as the tree's root, the node
  and its path from the root (§13), as it is handed a tree's folder, a node and a path for a tree in folders.

### What the mask stands on

Beneath it, as §10 states the layer: Claude Code's mod interface — the hook on an injected attachment, which rewrites
the list's text, and the hook on a tool call, which answers a Skill call — and the process call by which the mod runs
the command line; and the classic `PostToolUse` hook, which the position hook is. Above it, nothing is named: what
procedure an installation's remedy line starts, and what a tree's nodes are for, are the installation's.

### The files of the final state

| file | why it exists | what it connects to |
|---|---|---|
| `src/skilltree/mask.py` | the mask: make one over a folder (`mask`), remove it (`unmask`), the skills masks cover (`covered`), the list's text from where a session stands (`view`), the page for entering a node (`enter`: its skill, its rows' tables, its children, its map), the folders a mask is written as (`export`), and the masks over a folder (`masks_over`: walking up, and the plugin's settings) | `model.py` (the tree, coordinates, the manifest and its `form` key), `cohere.discover` (the starting tree), `skill.Skill` (each skill read where it lives), `position.render` (the map), `materialize` (`export`) |
| `src/skilltree/cli.py` | gains `mask`, `unmask`, `view`, `enter`, `export`, and `--every` on `notify` and `watch`; refuses a mask on the commands that write folders | `mask.py`, `cohere.py` |
| `src/skilltree/model.py` | the mask's file `skilltree-mask.json` beside the folder form's `skilltree.json`, the manifest's `form` key and a node's `version_srcs`, read and written, each path stored relative to the manifest as `skill_src` is | every reader of a manifest |
| `src/skilltree/cohere.py` | a mask's drift; `bare_forest` over every folder `--every` names; the remedy line `skilltree mask` | `mask.py` |
| `src/skilltree/validate.py` | a mask's pointers checked, and each row handed to its detectors' checks — its path made absolute, beside the folder its node stands for | `model.py`, `skill.py`, `detect.check_row` |
| `src/skilltree/search.py` | a mask's corpus: the skills it points at | `mask.py` |
| `src/skilltree/position.py` | `tree_of` finds the mask that points at a file read; `render` takes a node's file from its pointer in a mask, and hands each map section the mask's folder as the tree's root | `mask.py` |
| `src/skilltree/adapters/__init__.py` | a node's layer read from a mask's pointers | `mask.py` |
| `src/skilltree/adapters/codex.py` | the folder Codex is started in for a mask's node: the folder that node stands for | `mask.py` |
| `src/skilltree/rows.py` | `fold` on a mask: the row kept in the mask, its path stored relative to the mask, no skill written | `mask.py`, `model.py` |
| `hooks/register.ts`, `hooks/hooks.json` | the mod: the list rewritten, a Skill call for a node answered, the line under an unmasked folder's skills — each text taken from `skilltree view` and `skilltree enter` through a process call — beside the position hook, which `hooks/hooks.json` keeps | Claude Code's mod interface; the command line |
| `.claude-plugin/plugin.json` | the plugin's settings: the masks it reads beyond those it finds by walking up, and the remedy line | the mod |
| `tests/test_mask.py` | proves `mask`, `view`, `enter`, `export`, the drift, `--every` and the refusals on a real folder, the folder unchanged byte for byte | `mask.py`, `cli.py` |
| `tests/mod/register.test.mjs` | proves the mod on recorded attachments and calls: the list rewritten, a Skill call answered, the unmasked line, every other line untouched | `hooks/register.ts` |

## The code, line by line

## `src/skilltree/mask.py` — 443 lines

The mask's module (`DESIGN.md` §14). Imported by `__init__.py` (its seven public names), `cli.py` (`mask`, `unmask`,
`view`, `enter`, `export`), `cohere.py` (`_cohere_mask`, `unmasked_folders`, `place` in a mask, `_skill_folders_under`),
`validate.py` (`stands_for`), `search.py` (`_mask_corpus`), `position.py` (`tree_of`, `hook`), `rows.py` and the
adapters; it imports the model, the skill type, `cohere.discover`, `materialize`, `position` and `validate`, the last
four inside the functions that use them.

| lines | what it is | what it does | called by | calls |
|---|---|---|---|---|
| 1-8 | the module's docstring | what a mask is, that nothing in a skill is touched, that the mod takes every text from here through the command line, and that `export` writes the folder form | — | — |
| 9-21 | imports | `copy`, `os`, `re`, `shutil`, `Path`; the model's names, the two files' names among them; the skill type | every function below | the model, `skill.Skill` |
| 22-29 | `DEFAULT_REMEDY` and `remedy_line` | the default remedy line, `skilltree mask {folder}`; the line that brings a folder's skills under a tree: the installation's own, or the default, with `{folder}` filled in | `view` | — |
| 30-42 | `mask_path` and `is_masked` | a folder's mask file, or the file itself when named; whether a folder holds a mask and no `skilltree.json` | `load_mask`, `save_mask`, `masks_over`, callers | — |
| 43-53 | `load_mask` | reads a mask through `SkillTree.load` (every pointer absolute), refuses a file without `"form": "mask"` with a `ManifestError` naming it, and gives every node its coordinate | every reader of a mask | `SkillTree.load`, `assign_coords` |
| 54-60 | `save_mask` | writes a mask in the mask form, every node given its coordinate, every path stored relative to the mask's folder | `mask`, `place_pointer`, `rows.add_row` | `assign_coords`, `SkillTree.save` |
| 61-71 | `pointers` | every skill a mask points at: each node's pointer, or each version's for a versioned node, with the version | `mask`, `covered`, `view`, `cohere._cohere_mask`, `cohere.unmasked_folders`, `search._mask_corpus`, `position.tree_of` | — |
| 72-83 | `stands_for` | the folder a node stands for: the folder holding its skill folder's `.claude`, or its skill folder when it sits in no `.claude/skills`, or, for a grouping node, the mask's folder | `validate._walk_mask`, `codex._folder`, the tests | — |
| 84-102 | `node_path` | the nodes from the root down to the node an identity, a coordinate or a name selects, and the version an identity's `-v<N>` selects | `place_pointer`, `enter`, `position.hook` | `parse_version`, `skill_name` |
| 103-159 | `mask` | the starting mask: the folder made absolute, a folder already masked (a mask in it, inside its `.claude`, or beside it for a `.claude` folder), one a tree in folders covers (refused naming that tree's `skilltree.json` and `skilltree tree` on its folder) or one holding no skill refused; `discover`'s tree, and where `discover` rooted it at one of the folder's own skills over folders of skills below — that skill's folder compared where it sits, never where a link leads, so skills linked into the folder count — one root made over all of them, named by the folder or `--name`, holding the folder's rows; a grouping root shown from its name and children; each versioned node's `version_srcs` from the version folders beside its skill; every skill `discover` left beside a node's own made a branch of the root, in name order, so every skill is pointed at; a root made here sorting every branch by name; saved, reporting the file, the nodes, the root and the skills | `cli mask_cmd`, callers of the library, the tests | `_folder_tree_over`, `cohere.discover`, `cohere._skill_folders_under`, `pointers`, `Skill.read`, `parse_full`, `save_mask` |
| 160-168 | `unmask` | removes the mask's file, the one thing a mask writes; refuses a folder with none | `cli unmask_cmd`, the tests | — |
| 169-203 | `place_pointer` | `place` in a mask: a pointer to a skill folder recorded under a node, a new child named from the skill, or the next version of the child of that name with each version's pointer kept; nothing copied | `cohere.place` | `load_mask`, `node_path`, `Skill.read`, `logical_name`, `save_mask` |
| 204-228 | `masks_over` | the masks over a session: a mask file in the session's folder or an ancestor, or inside the `.claude` of one, the same in each folder Claude Code added and in the user's own `.claude` or above it, then each the plugin's settings name; each once, nearest first | `covered`, `view`, `enter`, `cohere.unmasked_folders`, `position.tree_of` | `mask_path` |
| 229-239 | `covered` | the skill folders the masks over a folder point at | callers of the library | `masks_over`, `load_mask`, `pointers` |
| 240-264 | `listed_names` | the names Claude Code may list a skill under: its frontmatter `name`, with the plugin's name before it for a plugin's skill, or, for a skill of a folder below the session's, the folder's path and its name before it | `view` | `Skill.read` |
| 265-271 | `_skills_in` | the skill folders a folder's skills folder holds, its maps left out | `view`, `cohere._skill_folders_under` | `node_skills_dir`, `position.is_map_dir` |
| 272-284 | `_folder_tree_over` and `_under_folder_tree` | the folder of the tree in folders that covers a folder — the nearest holding a `skilltree.json`, it or an ancestor — or None; and whether there is one | `mask`, `view` | — |
| 285-294 | `_description` and `list_line` | a node's description, or its composed summary; the line of Claude Code's list for a node, `- <identity>: (<kind>) <description>` | `view`, `enter` | `compose_summary`, `skill_name` |
| 295-337 | `view` | the list's text for a session standing at a folder: each covering mask's root and children as list lines, the names its skills are listed under, and, for each folder whose skills the list carries — the session's and those above it, each folder added, the user's own `.claude` — that no tree covers, the line naming it with the remedy | `cli view_cmd`, the tests | `masks_over`, `load_mask`, `list_line`, `pointers`, `listed_names`, `_skills_in`, `_under_folder_tree`, `remedy_line` |
| 338-374 | `enter` | the page for entering a node: its identity and kind, its skill's body read where it lives with its absolute path (or its description for a grouping), its rows' tables, its children with how to enter one, and its positional map rendered with absolute paths, naming the version entered as where the agent is; None when no mask holds the node | `cli enter_cmd`, the tests | `masks_over`, `load_mask`, `node_path`, `version_identity`, `Skill.read`, `rows_tables`, `position.render` |
| 375-443 | `export` | the mask written as a tree of folders into an empty target: a copy of the tree with no form and no version pointers; each row's target given a place in its node's folder there — its path from the folder its node stood for, or its own name, never a child's folder or the `.claude` — and the row's path made relative to the node's skill folder; materialized with coordinates — a mask holding a row with no `skill_path` refused, naming it, before anything is written — the rest of each skill's folder and its older versions copied beside it, each row's target copied to its place, every map written, then the gate run; reports the target, the nodes and the violations | `cli export_cmd`, the tests | `load_mask`, `materialize`, `cohere._rewrite_version_md`, `position.write_maps`, `validate` |

## `hooks/register.ts` — 161 lines

The plugin's mod (`DESIGN.md` §14, What Claude Code is shown): a hooks module Claude Code runs inside itself, named by
`hooks/hooks.json` under `modules` beside the position hook. It renders nothing of its own: it runs `skilltree view
--json` and `skilltree enter` through `$.process.run` and puts what they print where Claude Code shows the model
something. Driven by `tests/mod/register.test.mjs` with a stand-in engine.

| lines | what it is | what it does | called by | calls |
|---|---|---|---|---|
| 1-17 | the module's comment and `View` | what the mod does and that Claude Code's own list and call stand where anything fails; the shape `skilltree view --json` prints | — | — |
| 18-33 | `LISTED`, `listedName`, `isNodeIdentity` | the name a line of the list lists, everything before its first colon and space, so a name with Claude Code's prefix is read whole; whether a Skill call's name is a node's identity, `<coord>-<name>` or its `-v<N>` | `rewriteListing`, the Skill hook | — |
| 34-67 | `rewriteListing` | every line naming a covered skill taken out, the masks' top layer put where the first of them stood (or at the end of the session's first list when none of them is listed), and each unmasked folder's line put under its last listed skill | the list's hook, the tests | `listedName` |
| 68-87 | `foldersBetween` and `settingsMasks` | every folder from a file's up to the session's, nearest first; the masks the settings name, one a line or separated by commas | `entered`, `args`, the tests | — |
| 88-115 | `also`, `firstListing`, `entered`, `args` | the folders entered this session and whether the next list is the session's first; after a file tool runs, each folder between the file and the session that holds a skills folder recorded, the tool's own result returned whatever happens; the command's `--mask` and `--also` arguments | the file tools' hooks, the two hooks below | `foldersBetween`, `settingsMasks`, `$.session.cwd`, `$.fs.exists` |
| 116-161 | `register` | `session.start` and `session.compact` mark the next list as the session's first; `prompt.attachment` on `skill_listing` runs `skilltree view --json` with the settings' masks, the folders entered and the remedy, and answers the list rewritten; `tool.call` on `Skill` for a node's identity runs `skilltree enter` and answers with its page; the four file tools record the folders entered; each hook that runs the command answers with Claude Code's own result on any fault | Claude Code | `rewriteListing`, `isNodeIdentity`, `entered`, `args`, `$.process.run`, `$.session.cwd` |
