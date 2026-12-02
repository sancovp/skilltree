# skilltree

SkillTree (PyPI `agent-skilltree`, import `skilltree`): turns a flat folder of agent skills into a coordinate-addressed
tree an agent walks one layer at a time, and keeps it coherent. It is a program: it lists and sells nothing, and it
names nothing that is built on it (`DESIGN.md` §10). This folder is its source home; `sancovp/skilltree` and PyPI are
its published output, written by the publisher.

Its canon: `DESIGN.md` (read it first; its READ ORDER names the page for each kind of work), its board
`.claude/rules/skilltree_dev_states.md`, its history `CHANGELOG.md`, its notes beside this folder in
`../skilltree_scratchpad.md` when it has any (this folder publishes, so no note is kept inside it).

The starting skillchain of work with SkillTree is `skilltree` — the plugin's own skill, `skills/skilltree/SKILL.md`.
Development starts from the `how-to-develop-a-project` skill, then the dev flow `.claude/rules/22-seq-release-skilltree.md`.

| what is here | what it is |
|---|---|
| `DESIGN.md` · `design/` | the design: the README's text, one section per feature, every file line by line, every version |
| `src/` · `src/skilltree/` | the source root, and in it the package: the library and the command line |
| `tests/` | the suite, run with `pytest` from this folder |
| `skills/skilltree/` | the plugin's skill |
| `papers/` | the two papers and the first one's figure, kept as program text |
| `site/` · `scripts/` | the static site and the script that builds its data from the design |
| `assets/` | the README's header image |
| `pyproject.toml` · `MANIFEST.in` · `.claude-plugin/` · `LICENSE` · `README.md` | the build files (`MANIFEST.in` carries the files the README links to into the source distribution), the plugin, the licence, the README the publisher writes |
