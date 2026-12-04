# tests/mod/

The mod's tests: `register.test.mjs` drives `../../hooks/register.ts` with a stand-in engine, on a recorded list of
skills and a recorded `skilltree view --json`; what it proves is `../../design/the-tests.md`. Run with
`node --test tests/mod/register.test.mjs` from the folder two above (Node 22.18 or later).
