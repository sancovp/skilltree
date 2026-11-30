# hooks/

The plugin's hooks: `hooks.json` registers the position hook, `skilltree position --hook` after every Read, which
rewrites the positional map of the node just entered and shows it to the agent (`../DESIGN.md` §13). It does nothing
where the `skilltree` command is not installed. Covered by `../design/the-public-face.md`.
