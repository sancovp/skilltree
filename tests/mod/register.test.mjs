// The mod's hooks driven by a stand-in engine: `node --test tests/mod/register.test.mjs` from base/skilltree (Node
// 22.18+ strips the module's types itself). On a recorded list of skills and a recorded `skilltree view --json` — the real command's
// output over a folder of three skills masked and one folder beside it that no tree covers — the list is rewritten, a
// Skill call for a node is answered with the page `skilltree enter` prints, and every other line, attachment and call is
// left as Claude Code made it (design/the-mask.md, What Claude Code is shown).
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { spawnSync } from 'node:child_process'
import { mkdtempSync, mkdirSync, writeFileSync, chmodSync, rmSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { NOT_FOUND, register, rewriteListing, foldersBetween, isNodeIdentity, listedName, settingsMasks } from '../../hooks/register.ts'

const VIEW = {
  text: [
    '- 0-proj: (sc) opens to 3 branch(es): alpha (skill), beta (skill), gamma (skill)',
    '- 0.1-alpha: (skill) the alpha skill',
    '- 0.2-beta: (skill) the beta skill',
    '- 0.3-gamma: (skill) the gamma skill',
  ].join('\n'),
  covered: ['alpha', 'beta', 'gamma'],
  masks: ['/work/proj/skilltree-mask.json'],
  layers: [
    {
      mask: '/work/proj/skilltree-mask.json',
      lines: [
        '- 0-proj: (sc) opens to 3 branch(es): alpha (skill), beta (skill), gamma (skill)',
        '- 0.1-alpha: (skill) the alpha skill',
        '- 0.2-beta: (skill) the beta skill',
        '- 0.3-gamma: (skill) the gamma skill',
      ],
    },
  ],
  unmasked: [
    {
      folder: '/work/other',
      skills: ['loose'],
      line: '  ⚠ SkillTree: the 1 skill(s) of /work/other are not under a tree — skilltree mask /work/other',
    },
  ],
}

const LISTING = [
  'The following skills are available for use with the Skill tool:',
  '',
  '- alpha: the alpha skill',
  '- beta: the beta skill',
  '- gamma: the gamma skill',
  '- loose: a loose skill',
  '- skilltree:skilltree: the plugin skill',
].join('\n')

const MASKED = [
  'The following skills are available for use with the Skill tool:',
  '',
  '- 0-proj: (sc) opens to 3 branch(es): alpha (skill), beta (skill), gamma (skill)',
  '- 0.1-alpha: (skill) the alpha skill',
  '- 0.2-beta: (skill) the beta skill',
  '- 0.3-gamma: (skill) the gamma skill',
  '- loose: a loose skill',
  '  ⚠ SkillTree: the 1 skill(s) of /work/other are not under a tree — skilltree mask /work/other',
  '- skilltree:skilltree: the plugin skill',
].join('\n')

const PAGE = '# 0.2-beta (skill)\n\nBODY-beta\n\n## Where you are in the tree\n\nYou are at **0.2-beta** (skill)\n'

// ─── a stand-in engine: the hooks the module registers, and the $ they call ───
function engine(options = {}) {
  const handlers = {}
  const caught = new Set()
  register((event, a, b) => {
    const key = b ? event + ':' + a.tool : event
    handlers[key] = b ?? a
    return { catch: () => void caught.add(key) }
  }, options)
  const runs = []
  const skillsFolders = new Set()
  const world = { answer: () => ({ exitCode: 0, stdout: JSON.stringify(VIEW), stderr: '' }) }
  const $ = {
    session: { cwd: async () => '/work/proj' },
    process: {
      run: async (argv, init) => {
        runs.push([...argv])
        return world.answer(argv, init)
      },
    },
    fs: { exists: async p => skillsFolders.has(p) },
  }
  return { handlers, caught, runs, skillsFolders, world, $ }
}

const asMade = e => ({ text: e.text })
const reachedClaudeCode = e => ({ reached: true, skill: e.skill })

test('the list is rewritten: every covered line out, the top layer in, the unmasked line under its folder', async () => {
  const k = engine()
  await k.handlers['session.start'](k.$, {}, e => e)
  const got = await k.handlers['prompt.attachment'](k.$, { type: 'skill_listing', text: LISTING }, asMade)
  assert.equal(got.text, MASKED)
  assert.equal(k.runs.length, 1)
  assert.deepEqual(k.runs[0].slice(0, 4), ['skilltree', 'view', '/work/proj', '--json'])
})

test('an attachment that is not the list is left as it is, and no command runs', async () => {
  const k = engine()
  const got = await k.handlers['prompt.attachment'](k.$, { type: 'todo_reminder', text: '- alpha: the alpha skill' }, asMade)
  assert.equal(got.text, '- alpha: the alpha skill')
  assert.equal(k.runs.length, 0)
})

// the command as this machine has it: no `skilltree` on the PATH, and the line run by the real shell, in a home of its own
function inAHome(held) {
  const home = mkdtempSync(join(tmpdir(), 'skilltree-mod-'))
  if (held) {
    mkdirSync(join(home, 'skilltree-env/bin'), { recursive: true })
    writeFileSync(join(home, 'skilltree-env/bin/skilltree'), "#!/bin/sh\n[ \"$1\" = view ] && cat <<'EOF'\n" + JSON.stringify(VIEW) + '\nEOF\n[ "$1" = enter ] && echo "the page of $2, from $4"\nexit 0\n')
    chmodSync(join(home, 'skilltree-env/bin/skilltree'), 0o755)
  }
  const run = argv => {
    if (argv[0] === 'skilltree') throw new Error('spawn skilltree ENOENT')
    const r = spawnSync(argv[0], argv.slice(1), { env: { HOME: home, PATH: '/usr/bin:/bin' }, encoding: 'utf8' })
    return { exitCode: r.status, stdout: r.stdout, stderr: r.stderr }
  }
  return { run, gone: () => rmSync(home, { recursive: true }) }
}

test('in a terminal that never stepped into the environment, the command is found where the Install lines put it', async () => {
  const k = engine()
  const home = inAHome(true)
  k.world.answer = home.run
  const got = await k.handlers['prompt.attachment'](k.$, { type: 'skill_listing', text: LISTING }, asMade)
  assert.equal(got.text, MASKED)
  const page = await k.handlers['tool.call:Skill'](k.$, { tool: 'Skill', skill: '0.2-beta' }, reachedClaudeCode)
  assert.deepEqual(page.context, ['the page of 0.2-beta, from /work/proj\n'])
  home.gone()
})

test('found nowhere, the list stands and one line says so, once', async () => {
  const k = engine()
  await k.handlers['session.start'](k.$, {}, e => e)
  const home = inAHome(false)
  k.world.answer = home.run
  const list = () => k.handlers['prompt.attachment'](k.$, { type: 'skill_listing', text: LISTING }, asMade)
  assert.equal((await list()).text, LISTING + '\n' + NOT_FOUND)
  assert.equal((await list()).text, LISTING)
  assert.deepEqual(await k.handlers['tool.call:Skill'](k.$, { tool: 'Skill', skill: '0.2-beta' }, reachedClaudeCode), { reached: true, skill: '0.2-beta' })
  home.gone()
})

test('where the command fails, the list stands as Claude Code made it', async () => {
  const k = engine()
  k.world.answer = () => ({ exitCode: 1, stdout: '', stderr: 'a mask that cannot be read' })
  const got = await k.handlers['prompt.attachment'](k.$, { type: 'skill_listing', text: LISTING }, asMade)
  assert.equal(got.text, LISTING)
})

test('every hook that runs the command answers with Claude Code its own if it throws', () => {
  const k = engine()
  assert.ok(k.caught.has('prompt.attachment'))
  assert.ok(k.caught.has('tool.call:Skill'))
})

test("the settings' masks and remedy line reach the command", async () => {
  const k = engine({ masks: '/shared/tree\n/team/skilltree-mask.json', remedy: 'Cut a release that masks {folder}.' })
  await k.handlers['prompt.attachment'](k.$, { type: 'skill_listing', text: LISTING }, asMade)
  const argv = k.runs[0]
  assert.deepEqual(argv.filter((a, i) => argv[i - 1] === '--mask'), ['/shared/tree', '/team/skilltree-mask.json'])
  assert.equal(argv[argv.indexOf('--remedy') + 1], 'Cut a release that masks {folder}.')
})

test('a folder entered below the session reaches the command, with every folder between that holds skills', async () => {
  const k = engine()
  await k.handlers['session.start'](k.$, {}, e => e)
  k.skillsFolders.add('/work/proj/lib/.claude/skills')
  const ran = await k.handlers['tool.call:Read'](k.$, { tool: 'Read', file_path: '/work/proj/lib/deep/notes.md' }, () => ({ read: true }))
  assert.deepEqual(ran, { read: true })                       // the tool's own result stands
  await k.handlers['prompt.attachment'](k.$, { type: 'skill_listing', text: LISTING }, asMade)
  const argv = k.runs[0]
  assert.deepEqual(argv.filter((a, i) => argv[i - 1] === '--also'), ['/work/proj/lib'])
})

test("a Skill call for a node's identity is answered with the node's page", async () => {
  const k = engine()
  k.world.answer = () => ({ exitCode: 0, stdout: PAGE, stderr: '' })
  const got = await k.handlers['tool.call:Skill'](k.$, { tool: 'Skill', skill: '0.2-beta' }, reachedClaudeCode)
  assert.deepEqual(got, { result: { success: true, commandName: '0.2-beta' }, context: [PAGE] })
  assert.deepEqual(k.runs[0].slice(0, 5), ['skilltree', 'enter', '0.2-beta', '--tree', '/work/proj'])
})

test('a Skill call for any other skill reaches Claude Code untouched, and no command runs', async () => {
  const k = engine()
  const got = await k.handlers['tool.call:Skill'](k.$, { tool: 'Skill', skill: 'deploy' }, reachedClaudeCode)
  assert.deepEqual(got, { reached: true, skill: 'deploy' })
  assert.equal(k.runs.length, 0)
})

test('a node no mask holds reaches Claude Code untouched', async () => {
  const k = engine()
  k.world.answer = () => ({ exitCode: 1, stdout: '', stderr: 'no mask over this folder holds 0.9-nothing' })
  const got = await k.handlers['tool.call:Skill'](k.$, { tool: 'Skill', skill: '0.9-nothing' }, reachedClaudeCode)
  assert.deepEqual(got, { reached: true, skill: '0.9-nothing' })
})

test('the pure parts: identities, folders between, the settings list, a list with nothing covered', () => {
  assert.equal(isNodeIdentity('0.2-beta'), true)
  assert.equal(isNodeIdentity('0.1.1-deploy-v2'), true)
  assert.equal(isNodeIdentity('deploy'), false)
  assert.equal(isNodeIdentity('skilltree:skilltree'), false)
  assert.deepEqual(foldersBetween('/work/proj/lib/deep/file.md', '/work/proj'), ['/work/proj/lib/deep', '/work/proj/lib'])
  assert.deepEqual(foldersBetween('/elsewhere/file.md', '/work/proj'), [])
  assert.deepEqual(settingsMasks(' /a , /b\n\n/c '), ['/a', '/b', '/c'])
  // a later list that carries none of the covered skills is not given the top layer again
  assert.equal(rewriteListing('- loose: a loose skill', VIEW, false),
    '- loose: a loose skill\n  ⚠ SkillTree: the 1 skill(s) of /work/other are not under a tree — skilltree mask /work/other')
  // the session's first list, when the mask's skills are listed nowhere (a mask pointing outside), gains it at its end
  assert.equal(rewriteListing('- other: x', { ...VIEW, unmasked: [] }, true), '- other: x\n' + VIEW.text)
})

test('a name listed with a prefix is read whole, and taken out when a mask covers it', () => {
  // as Claude Code lists them: a plugin's skill, a nested folder's skill whose name another shares, a nested folder's
  // skill under its plain name with the folder it comes from after its description
  assert.equal(listedName('- skilltree:skilltree: the plugin skill'), 'skilltree:skilltree')
  assert.equal(listedName('- lib/deep:helper: a helper (scoped to lib/deep/)'), 'lib/deep:helper')
  assert.equal(listedName('- helper: a helper (from lib/deep/.claude/skills — applies when working on files under lib/deep/)'), 'helper')
  assert.equal(listedName('The following skills are available:'), null)
  const view = { ...VIEW, covered: ['lib/deep:helper', 'myplugin:tool'], unmasked: [] }
  const listing = '- lib/deep:helper: a helper\n- myplugin:tool: a tool\n- other: x'
  assert.equal(rewriteListing(listing, view, false), VIEW.text + '\n- other: x')
})

test('a description that runs over several lines goes whole with its skill, and a line for a folder stands under one', () => {
  const text = [
    'Skills:',
    '- alpha: the alpha skill',
    'TRIGGER: when alpha',
    '',
    '  and more',
    '- loose: a loose skill',
    'over two lines',
    '- gamma: the gamma skill',
    'its second line',
    '',
    'What follows the list.',
  ].join('\n')
  const got = rewriteListing(text, VIEW, true).split('\n')
  assert.deepEqual(got, [
    'Skills:',
    ...VIEW.layers[0].lines,
    '- loose: a loose skill',
    'over two lines',
    VIEW.unmasked[0].line,
    '',
    'What follows the list.',
  ])
})
