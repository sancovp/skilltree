# hooks/

The plugin's hooks. `hooks.json` registers two things: the position hook, `skilltree position --hook` after every Read,
which shows the agent the positional map of the node it just entered (`../DESIGN.md` §13); and the mod, `register.ts`,
which shows Claude Code's list of skills through the masks over the session and answers a Skill call for a node
(`../DESIGN.md` §14), every text it shows taken from `skilltree view` and `skilltree enter`. Both do nothing where the
`skilltree` command is not installed. Covered by `../design/the-public-face.md` and `../design/the-mask.md`.
