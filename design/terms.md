# The terms — SkillTree's term registry

REFERENCE DETAIL — READ when its topic is the active task; NOT deprecated, NOT skippable

Each term SkillTree owns, defined once, by its defining sentence, written as SkillTree's own definition; every other page
refers to a term by its name and a link here, and never restates it. A field's word for a term is a mapping beside it,
with its grade, and never takes the term's place. What is not settled about a term is a row of the board's OPEN.

| term | its definition | the field's word, and its grade |
|---|---|---|
| node | Every node is a `TreeNode` with a name (its folder's name), a kind (`ac` an attention chain, `cor` a chain of reasoning, `sc` a skill chain, `skill` a plain skill), an optional source skill whose body it carries, an optional description, a coordinate, its children, and, for a node that holds rows, its rows. | a vertex of a rooted tree: G1 — it keeps the parent–child structure and adds the skill it shows |
| kind | Each node names its kind, which says what its skill holds: `skill` a plain skill, `sc` a skill chain (a sequence of skills composed into one), `cor` a chain of reasoning, `ac` an attention chain. | a type tag on a vertex: G4 — it keeps what a node's skill is made of, and decides nothing about where it sits |
| coordinate · address | Coordinates are assigned in one pass, `assign_coords`: the root is `0`, child *i* of a node at `c` is `c.i`. | a Dewey decimal path, or a tree address: G1 |
| identity | With coordinates on, a node's skill identity — its skill folder's name and its frontmatter `name` — is `<coord>-<name>`, so the flat list of skills a platform shows is sorted into tree order and every node is reachable by its address. | a qualified name: G4 — it keeps the address and the name together, so sorting by it sorts by the tree |
| breadcrumb | Breadcrumbs: each node's `SKILL.md` ends with what lies below it and the instruction to Read into it. | an edge stored at its tail, as a link: G5 — it is the edge the platform omits, emulated by text a model follows |
| bare forest | Every set of skills is rooted: a folder of skills with no single root is a tree owed its root, never a valid shape. | a forest, a graph of trees with no common root: G1 — the word is the field's; "bare" adds that it is owed a root |
| the notice | `write_notifications` runs `cohere` and writes its verdict into one rule file, `00-system-notifications.md`, in the rules folder it is given: each finding with its severity (a bare forest, a missing node and a coordinate drift are errors; the rest warnings), then how to fix them; or a line saying the tree is nominal. | a health check's report: G6 — it models the tree's state at the moment of the check, and repairs nothing |
| positional map | Wherever an agent stands in a tree it is shown, without asking, the map of where it is: the node's address and kind, the path from the root down to it, every top-level branch with its own marked, the siblings at each level of that path, and what lies below, each line naming its skill and a path relative to the node's folder. | a "you are here" map, or a breadcrumb trail in a site's navigation: G4 — it keeps the path and the neighbours, and is regenerated as the agent moves |
| mask · masked | You see what Claude normally does unless it's been masked by SkillTree. The skilltree.json is layer that masks over that layer there. | an overlay, or a view, over a store: G4 — it keeps which items are shown and in what shape, and not where they are kept; "that layer there" is the folder's skills as Claude Code loads them; "the skilltree.json" is SkillTree's manifest, which a mask writes as a file of its own, `skilltree-mask.json` (`the-mask.md`) |
