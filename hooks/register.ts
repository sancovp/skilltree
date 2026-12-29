import type { Register } from 'claude-code'

// SkillTree's mod (DESIGN.md §14, design/the-mask.md, What Claude Code is shown): Claude Code's list of skills shown
// through the masks over the session — every skill a mask covers taken out and each mask's top layer in its place, the
// line that says a folder's skills are under no tree added beneath them — and a Skill call for a node's identity
// answered with the node's page. Every text comes from SkillTree's command line (`skilltree view`, `skilltree enter`);
// the mod renders nothing of its own but the one line that says the command was found nowhere. Where anything fails, Claude
// Code's own list and its own Skill call stand.

export type View = {
  text: string
  covered: string[]
  masks: string[]
  layers: { mask: string; lines: string[]; error?: string }[]
  unmasked: { folder: string; skills: string[]; line: string }[]
}

const LISTED = /^- (\S+?): /

// the name a line of Claude Code's list of skills lists, or null for a line that lists none: everything before the first
// colon and space, so a prefixed name (`skilltree:skilltree`, `lib/deep:helper`) is read whole
export function listedName(line: string): string | null {
  const m = line.match(LISTED)
  return m ? (m[1] ?? null) : null
}

// a node's identity: `<coord>-<name>`, or `<coord>-<name>-v<N>` for one of its versions
export function isNodeIdentity(name: string): boolean {
  return /^\d+(\.\d+)*-\S/.test(name)
}

// where the entry that starts at line `i` ends: the next line that lists a skill, or, for the last one listed, the first
// empty line, since what follows a gap there is no skill's description
export function entryEnd(lines: string[], i: number): number {
  let gap = -1
  for (let k = i + 1; k < lines.length; k++) {
    if (listedName(lines[k]!) !== null) return k
    if (gap === -1 && lines[k] === '') gap = k
  }
  return gap === -1 ? lines.length : gap
}

// the list rewritten: every covered line out, the masks' top layer where the first of them stood (or at the end of the
// session's first list, when none of them is listed), and each unmasked folder's line beneath its last listed skill
export function rewriteListing(text: string, view: View, first: boolean): string {
  const covered = new Set(view.covered)
  const layer = view.layers.flatMap(l => l.lines)
  const lines = text.split('\n')
  const out: string[] = []
  let at = -1
  for (let i = 0; i < lines.length; i++) {
    const name = listedName(lines[i]!)
    if (name !== null && covered.has(name)) {
      if (at === -1) at = out.length
      i = entryEnd(lines, i) - 1 // a description that runs over several lines goes whole
      continue
    }
    out.push(lines[i]!)
  }
  if (layer.length) {
    if (at !== -1) out.splice(at, 0, ...layer)
    else if (first) {
      while (out.length && out[out.length - 1] === '') out.pop()
      out.push(...layer)
    }
  }
  for (const u of view.unmasked) {
    const names = new Set(u.skills)
    let last = -1
    out.forEach((line, i) => {
      const name = listedName(line)
      if (name !== null && names.has(name)) last = i
    })
    if (last !== -1) out.splice(entryEnd(out, last), 0, u.line)
  }
  return out.join('\n')
}

// every folder from a file's folder up to the session's, nearest first: the folders whose skills Claude Code adds when
// a file in them is touched
export function foldersBetween(file: string, root: string): string[] {
  const top = root.replace(/\/+$/, '')
  if (!file.startsWith(top + '/')) return []
  const out: string[] = []
  let d = file.slice(0, file.lastIndexOf('/'))
  while (d.length > top.length) {
    out.push(d)
    d = d.slice(0, d.lastIndexOf('/'))
  }
  return out
}

// the masks the plugin's settings name, one a line or separated by commas
export function settingsMasks(value: unknown): string[] {
  return String(value ?? '')
    .split(/[\n,]/)
    .map(s => s.trim())
    .filter(Boolean)
}

const also = new Set<string>()
let firstListing = true

// after a file tool runs: each folder from the file's up to the session's that holds skills is one whose skills Claude
// Code now lists, so the list is checked against it too
async function entered($: any, e: any, next: any): Promise<any> {
  const ran: any = await next(e)
  try {
    const p = String(e.file_path ?? e.notebook_path ?? '')
    if (p.startsWith('/')) {
      const root = String(await $.session.cwd())
      for (const d of foldersBetween(p, root)) {
        if (!also.has(d) && (await $.fs.exists(d + '/.claude/skills'))) also.add(d)
      }
    }
  } catch {
    // the folders entered only widen what the list is checked against; the tool's own result stands
  }
  return ran
}

// SkillTree's command, run by its name; where that gives no answer, looked for on the PATH and then in the environment the
// Install lines make, so that no terminal has to step into it. 127 is the shell's word for a command found nowhere.
async function skilltree($: any, argv: string[]): Promise<{ exitCode: number; stdout: string }> {
  try {
    const r = await $.process.run(['skilltree', ...argv], { timeoutMs: 15_000 })
    if (r.exitCode === 0) return r
  } catch {
    // the name is on no PATH this Claude Code was started with
  }
  const look = 'PATH="$PATH:$HOME/skilltree-env/bin"; command -v skilltree >/dev/null 2>&1 || exit 127; exec skilltree "$@"'
  return $.process.run(['/bin/sh', '-c', look, 'skilltree', ...argv], { timeoutMs: 15_000 })
}

export const NOT_FOUND =
  '  ⚠ SkillTree: its command was found neither on the PATH nor in ~/skilltree-env, so no tree is shown — the skill skilltree:skilltree installs it'

function args(options: Record<string, unknown>): string[] {
  const out: string[] = []
  for (const m of settingsMasks(options['masks'])) out.push('--mask', m)
  for (const a of also) out.push('--also', a)
  return out
}

export const register: Register = (on, options) => {
  const opts = (options ?? {}) as Record<string, unknown>
  const remedy = String(opts['remedy'] ?? '').trim()

  on('session.start', async ($, e, next) => {
    also.clear()
    firstListing = true
    return next(e)
  })

  on('session.compact', async ($, e, next) => {
    const got = await next(e)
    firstListing = true // the list is sent whole again after a compaction
    return got
  }).catch(($, e, next) => next(e))

  // THE LIST — each line a mask covers out, its top layer in, an unmasked folder's line beneath its skills
  on('prompt.attachment', async ($, e, next) => {
    const got = await next(e)
    if (String(e.type) !== 'skill_listing' || typeof got.text !== 'string') return got
    const cwd = String(await $.session.cwd())
    const r = await skilltree($, ['view', cwd, '--json', ...args(opts), ...(remedy ? ['--remedy', remedy] : [])])
    if (r.exitCode === 127 && firstListing) {
      firstListing = false
      return { text: got.text.replace(/\n*$/, '') + '\n' + NOT_FOUND }
    }
    if (r.exitCode !== 0) return got
    const view = JSON.parse(String(r.stdout)) as View
    const text = rewriteListing(got.text, view, firstListing)
    firstListing = false
    return text === got.text ? got : { text }
  }).catch(($, e, next) => next(e))

  // ENTERING A NODE — a Skill call for a node's identity, which no skill folder holds, answered with its page
  on('tool.call', { tool: 'Skill' }, async ($, e, next) => {
    const name = String((e as any).skill ?? '').replace(/^\//, '')
    if (!isNodeIdentity(name)) return next(e)
    const cwd = String(await $.session.cwd())
    const r = await skilltree($, ['enter', name, '--tree', cwd, ...args(opts)])
    if (r.exitCode !== 0 || !String(r.stdout).trim()) return next(e)
    return { result: { success: true, commandName: name }, context: [String(r.stdout)] } as any
  }).catch(($, e, next) => next(e))

  // THE FOLDERS ENTERED — a file touched below the session's folder adds that folder's skills, and every one between
  on('tool.call', { tool: 'Read' }, entered)
  on('tool.call', { tool: 'Write' }, entered)
  on('tool.call', { tool: 'Edit' }, entered)
  on('tool.call', { tool: 'NotebookEdit' }, entered)
}
