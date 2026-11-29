# src/skilltree/adapters/

The adapters: the same tree walked under coding agents that load skills differently (`../../../DESIGN.md` §4, the
0.8.0 version). `__init__.py` writes a node's layer into `.agents/skills/`; `codex.py` and `gemini.py` are each
agent's write and descend. Every line of them is in `../../../design/adapters.md`.
