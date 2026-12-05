# 22-seq — RELEASE SKILLTREE: one version of the design, built, checked, handed off and published

<docsys kind="dev-flow" role="instance"/>

TRIGGER:[a version of SkillTree's design is to be built or released · a change to `base/skilltree` that alters what
its next piece of work is made with · a row of the board's THE VERSIONS or THE GAPS moving] · a PROCEDURE flow: every stage runs every time · it opens with two
questions: does the base primitive pass its live proof (the suite, and the design's FIRST USE block run on a real
folder, every command answering as the block says)? is it configurable yet (no person named as the user, no machine,
every place it writes an argument)?

## THE STATES IT DEFINES — the board's tables name them

| table | its states, in order | what each means |
|---|---|---|
| THE VERSIONS | DESIGNED · BUILT · SEEN WORKING · RELEASED | its stage is written whole in `design/the-versions.md` · every part of the stage is in the code and every check below passes on it · it is seen working on every model of agent that runs it (`scalable-publishing/.claude/rules/22-seq-write-a-readme-from-its-design.md`): a fresh agent on each, given only the plugin's skill and the version installed, runs the design's FIRST USE on a scratch folder of flat skills and the stage's own proof of use, every answer as the design says, the run recorded · it is on PyPI and in `sancovp/skilltree` at that version |
| THE GAPS | FOUND · FIXED · PROVEN | a difference between the design and the code, named with the run or the line that shows it · the code changed to the design · a run, recorded in the same change, shows the design's behaviour |
| OPEN | RAISED · PUT · RULED · CLEARED | asked in a line · in front of the owner · answered · written where it belongs |

## RETRIEVE (in this order)

| what | where |
|---|---|
| the repository's open pull requests | `gh pr list --state open` |
| the design, whole | `DESIGN.md` — the README's sections (`WHAT IT IS` through `ITS VERSIONS`; its versions list, one `- **<version>** — <text>` item each, ends them) and §1-§11 · then the stage of `design/the-versions.md` being built (a `## <version>` heading each) · then the group page of every file the stage touches (`design/the-tree.md`, `coherence.md`, `surfacing-and-rows.md`, `navigation.md`, `the-cli.md`, `the-tests.md`, `the-public-face.md`) |
| the board, whole | `.claude/rules/skilltree_dev_states.md` — THE VERSIONS, THE GAPS, OPEN |
| the notes | the holding file beside the folder, `../skilltree_scratchpad.md`, when it holds any |
| the files a release raises or reads | `pyproject.toml` (`version`) · `.claude-plugin/plugin.json` (`version`) · `src/skilltree/__init__.py` (the version, read from the installed distribution or, uninstalled, from `pyproject.toml`) · `tests/test_skilltree.py` (`test_version_is_the_build_files`, that both build files agree) · `CHANGELOG.md` · `scripts/update_site.py` (reads the design's versions list, the board's THE VERSIONS `RELEASED` column and the changelog's `## <date> — <version>: <title>` headings and `### v<version> — <date>` headings) · `site/data.json` (written by it) · `site/app.js` · `site/index.html` (its roadmap section carries hand-written prose that the data file does not replace) · `README.md` |
| the publisher's entry | `scalable-publishing/publish-manifest.json`, the unit named `skilltree` (its `auto_publish`, its `readme` block) · `scalable-publishing/bin/generate_unit_readme.py` and the README template the entry names |
| the documents above the folder that name it | `the-operadic-train-of-thought.md` (the link table row and §34's links) · `fable_state_tables.md` (the §34, §40, §42 rows) · `.claude/rules/states.md` (the `base/skilltree` row) · `.claude/rules/29b-state-index.md` · `PROJECT-REGISTRY.md` · the root `CHANGELOG.md` |

## COHERENCE SET (what else changes because a version changed)

- the page row of every code line that moved: the line ranges, what the row says it holds, its callers and callees —
  a file added, renamed or removed gets its row, or loses it, in the same change
- the design's sections that state the changed behaviour, the README's sections among them, and `ITS VERSIONS`
- the board: THE VERSIONS row, every THE GAPS row the stage closes, OPEN
- both build files, the installed distribution and `skilltree.__version__`: one number
- `CHANGELOG.md`: the release entry; `site/data.json`; the hand-written prose of `site/index.html`'s roadmap section;
  `site/style.css` when a page's markup changes (a rule no page uses is removed, a class a page uses has its rule)
- the plugin's skill `skills/skilltree/SKILL.md`: its command table and its setup line
- the publisher's entry and the README it generates; the manifest's `auto_publish` is the switch that makes a merge a
  release
- the version's stage in `design/the-versions.md`: every name it removes, renames or gives another signature, every
  command it changes and every change to a tree's format on disk, stated there — what a program built on SkillTree reads
- the documents above the folder: their rows and links when a version adds or removes a project-level part
- the root `CHANGELOG.md`

## THE CHANGE (in order)

1. A worktree of the canonical home off `origin/main`, its branch named for the version; the environment's installed
   distribution is the worktree's own (`pip install -e .` there).
2. The code changed to the stage's design; every file added, renamed or removed given its row in its group page in the
   same change; every moved line range rewritten; the stage's rows of THE GAPS moved to FIXED, each with the run that
   shows the behaviour.
3. The publisher's entry for the unit made true before the version is raised: the README template, the design as its
   source, the header image and the links in the `readme` block; or `auto_publish` set false until they are.
4. The version raised in both build files, `pyproject.toml` and `.claude-plugin/plugin.json`, to the same number; the
   package reinstalled (`pip install -e .`) so the installed distribution reads it; the `CHANGELOG.md` entry headed
   `## <date> — <version>: <what it holds>`, its first bullet one line, which the site reads.
5. `python3 scripts/update_site.py`; the hand-written prose of `site/index.html` read against the design's versions
   list.
6. The checks of THE PROOF, each run bare and read.
7. The board's THE VERSIONS row moved to BUILT once every check passes; then the version seen working — a fresh agent
   on each model that runs it, given only the plugin's skill and the version installed, using it as the stage says —
   and the row moved to SEEN WORKING with that run recorded.
8. The README's reading (THE PROOF): a fresh reader's verdict on the committed README, every gap it names fixed in the
   design's README sections, the reading run again until it names nothing. Then a ready pull request, through the
   canonical home's merge queue. When the publisher has run and PyPI and the public
   repository both hold the version: RELEASED marked in the board, then `python3 scripts/update_site.py` and
   `generate_unit_readme.py --source <canonical home> --unit base/skilltree --dir base/skilltree --no-changelog` run
   again (the data file's status and the README's roadmap are both read from RELEASED), all three committed together
   — any change to the board's THE VERSIONS regenerates both the same way.

## THE PROOF (each run bare; a store is measured before the change and after it)

| store | before | after | passes when |
|---|---|---|---|
| the suite | `python -m pytest -q` from the folder, on the base | the same on the change | every test passes, none skipped |
| the design's FIRST USE block | its commands run on a scratch folder of flat skills, then its Python snippet | the same | every command exits and prints as the block says: `cohere` finds a bare forest, `emit --root-forest` roots it, `tree` shows the addresses, `search … --scope` returns the branch's hits, `unemit` restores the folder byte for byte and `cohere` finds the forest again |
| the live round trip | a flat folder of three skills, one with extra files and one a symlink | `skilltree emit --root-forest`, `skilltree cohere` (no finding), `skilltree unemit`, compared byte for byte | the snapshots equal |
| the page rows | `check_design_covers_code.py` and `check_design_is_whole.py` (the AIOS's `design-md` skill) on `base/skilltree` | the same | every code file named, every line accounted for; then a fresh reader, given only the design, answers where three named behaviours are written and what they do, and each answer is run against the code |
| the design's read order and reach | `design_toc.py base/skilltree --check` (the `design-toc` skill) · `check_reachable.py` (the `top-level-design` skill) from `DESIGN.md` | the same | CURRENT · nothing unreached |
| the board | `check_state_files.py` (the `state-file` skill) on the board | the same | it names the board and passes; every version in the design's versions list has a THE VERSIONS row |
| the README's text | the sections `WHAT IT IS` … `ITS VERSIONS` of the design | the same | no `§`, no video, no relative link that fails to resolve inside `base/skilltree` (`awk` over the section range, then `ls` of each link) |
| the README's reading | the committed README, before the ready pull request | a fresh reader with none of the session's conversation, given the generated `README.md` and the design whole | it says what the design says and lacks nothing a newcomer needs to install SkillTree and walk a first tree; each thing it names fixed in the design's README sections and the README written again, the reading run again until it names nothing, its verdict kept with the version's proofs |
| the generated README | `generate_unit_readme.py --help` names `--check` | `generate_unit_readme.py --check --source <canonical home> --unit base/skilltree` | `README CHECKED`; where `--help` does not name `--check`, the generator has not landed and the version is not raised; and the committed `README.md` equals the generator's output written into a copy of the folder (`--check` renders without comparing, so only the diff shows a stale README) |
| the package | `python -m build --outdir <scratch>` on the base's folder | the same on the change | the wheel's and the sdist's `Version` equals both build files; the long description's relative links resolve inside the sdist; no file of the folder the package names is missing |
| the public repository | the publisher's export of `base/skilltree` | the same, listed | the secret scan over the change's added lines finds nothing; no machine path; every file the README, the plugin and the site link to is in the export |
| the recorded proofs | `grep -rnE "$(id -un)\|$HOME" workspace/proofs/` before the version's records are committed | the same, after they are written | nothing: every folder a recorded run names is written `<tmp>`, `<home>` or `<repo>`, a login standing in a temporary folder's name (`pytest-of-<user>`) included, and each `.jsonl` record still parses |
| `site/data.json` | the committed file | `update_site.py` run on a copy of the folder, output diffed against the committed file; then read | the diff is empty; each version's `status` matches the board's `RELEASED` column; each changelog entry's text ends where its sentence ends; every hand-written line of `site/index.html` about versions equals the design's list |
| the stylesheet | the classes each page uses and each rule defines | the same | every class a page uses has its rule where it needs one; no rule serves no page, the dynamic cards' classes excepted |
| the names | `skilltree.__all__`, the command list and each signature on the base | the same on the change | every name, command and signature that differs is stated in the version's stage |
| the gaps | each THE GAPS row's named run, on the base | each row's run on the change | FIXED rows run clean; PROVEN is marked only with the run's output recorded |

NOT:[release a version in parts · open the pull request before the README's reading names nothing · raise a version while the publisher's entry and the README it needs are not in place
and `auto_publish` is on · mark RELEASED before PyPI and the public repository hold the version · raise one build file
and not the other · write a version's state into the design · mark a gap PROVEN with a residue of what it names still in
the code · edit the published repository or upload to PyPI by hand · name, check or wait on any program built on
SkillTree, or any other program of its author's · leave a hand-written page stating a roadmap the design replaced]
