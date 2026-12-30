import type { Register } from 'claude-code'

// Notes what this session is doing in a small file that the desktop app (app/main.py) reads, and hands back what the
// person answers in Clawd's window. Everything stays on this computer. No model is asked, so it costs no tokens.

const READS = new Set(['Read', 'Glob', 'Grep', 'LSP', 'ToolSearch', 'ListMcpResourcesTool', 'ReadMcpResourceTool'])
const WRITES = new Set(['Edit', 'Write', 'NotebookEdit'])
const WEB = new Set(['WebFetch', 'WebSearch'])
const BEAT = 15_000 // the app takes a session as closed when it has heard nothing for 45 seconds

type Json = Record<string, unknown>
const text = (v: unknown, max = 160) => String(v ?? '').split(/\s+/).join(' ').trim().slice(0, max)

let note: Json = {} // what the app is told about this session
let paths: { run: string; app: string; python: string; hidden: string } | undefined
let isAsking = false

// Where things are; undefined until setup has been run, or in a session nobody is watching.
const find = async ($: any) => {
  if (paths) return paths
  const home = (await $.env.get('HOME')) ?? (await $.env.get('USERPROFILE'))
  if (!home) return undefined
  const own = `${home}/.clawd-buddy`
  if (!(await $.fs.exists(`${own}/config.json`))) return undefined
  const { python } = JSON.parse(String(await $.fs.read(`${own}/config.json`)))
  const runtime = await $.env.get('XDG_RUNTIME_DIR')
  paths = {
    run: runtime ? `${runtime}/clawd-buddy` : `${own}/run`,
    app: `${$.plugin.root}/app/main.py`,
    python,
    hidden: `${own}/hidden`,
  }
  return paths
}

const save = async ($: any) => {
  const p = await find($)
  if (!p || !note.id) return
  note.beat = await $.clock.now()
  await $.fs.write(`${p.run}/${note.id}.json`, JSON.stringify(note))
}

const remove = async ($: any, path: string) => {
  if (await $.fs.exists(path)) await $.fs.remove(path).catch(() => {})
}

const mark = async ($: any, state: string, detail: unknown = '') => {
  // Something else finishing meanwhile does not change that a question is open.
  if (isAsking && state !== 'question') return
  note = { ...note, state, detail: text(detail, 120), since: await $.clock.now() }
  await save($)
}

const questionIsOver = async ($: any) => {
  isAsking = false
  const p = await find($)
  if (p && note.id) await remove($, `${p.run}/${note.id}.ask`)
}

const launch = async ($: any) => {
  const p = await find($)
  if (!p || (await $.fs.exists(p.hidden))) return
  const alive = `${p.run}/app.alive`
  if (await $.fs.exists(alive)) {
    const isFresh = (await $.clock.now()) - (await $.fs.stat(alive)).mtimeMs < 6000
    if (isFresh && String(await $.fs.read(alive)).trim() === p.app) return
    if (isFresh) await $.fs.write(`${p.run}/quit`, '') // another version is up: it makes room
  }
  await $.process.run([p.python, p.app, '--launch'], { timeoutMs: 20_000 })
}

const look = async ($: any) => {
  const usage = await $.session.usage()
  note = { ...note, model: await $.session.model(), context: usage.context.percent }
  await save($)
  await launch($)
}

const cloud = async ($: any) => {
  const p = await find($)
  if (!p || !note.id || (await $.fs.exists(p.hidden))) return
  const r = await $.tool.call({ tool: 'ListAgents' })
  if (r.deny !== undefined || r.isError) return
  const rows = (r.result?.sections ?? []).flatMap((s: any) => s.rows ?? []).filter((x: any) => x.type === 'cloud')
  await $.fs.write(`${p.run}/${note.id}.cloud`, JSON.stringify({ rows }))
}

export const register: Register = on => {
  on('session.start', async ($, e, next) => {
    const started = await next(e)
    if (!(e as any).isInteractive) return started
    const info = await $.session.info()
    if (info.isWorkspaceRemote) return started
    note = { id: await $.session.id(), state: 'idle', detail: '', since: await $.clock.now(), cwd: await $.session.cwd(), transcript: info.transcriptPath }
    await $.command.register({ name: 'clawd', description: 'Show or hide the Clawd on your desktop', argumentHint: '[on|off]', immediate: true })
    if (await find($)) await look($)
    else $.ui.toast('Clawd needs a one-time setup: run /clawd-buddy:setup')
    $.clock.every(BEAT, () => look($).catch(() => {}))
    $.clock.every(20_000, () => cloud($).catch(() => {}))
    $.clock.after(4000, () => cloud($).catch(() => {}))
    return started
  })

  on('command.run', { command: 'clawd' }, async ($, e, next) => {
    const p = await find($)
    if (!p) return { text: 'Clawd is not set up yet. Run /clawd-buddy:setup' }
    const word = String((e as any).args ?? '').trim()
    const isHidden = await $.fs.exists(p.hidden)
    if (word === 'off' || (word === '' && !isHidden)) {
      await $.fs.write(p.hidden, '')
      return { text: 'Clawd is hidden. /clawd on brings him back.' }
    }
    await remove($, p.hidden)
    await look($)
    return { text: 'Clawd is on your desktop.' }
  })

  on('classic.SessionStart', async ($, e, next) => {
    const id = (e as any).session_id
    if (note.id && id && id !== note.id) {
      // /clear and /resume carry on under another id
      const p = await find($)
      if (p) for (const end of ['json', 'cloud', 'ask', 'answer', 'place']) await remove($, `${p.run}/${note.id}.${end}`)
      note = { ...note, id, transcript: (e as any).transcript_path, prompt: '' }
    }
    if ((e as any).source !== 'compact') await mark($, 'idle')
    return next(e)
  })

  on('classic.UserPromptSubmit', async ($, e, next) => {
    await questionIsOver($)
    note.prompt = text((e as any).prompt)
    await mark($, 'thinking')
    return next(e)
  })

  // The tool really starts here, after any permission was given.
  on('tool.run', async ($, e, next) => {
    const { tool, agentId, ...input } = e as any
    if (!agentId && tool !== 'ListAgents' && tool !== 'AskUserQuestion') {
      if (READS.has(tool)) await mark($, 'reading', tool)
      else if (WRITES.has(tool)) await mark($, 'writing', String(input.file_path ?? '').split(/[\\/]/).pop())
      else if (WEB.has(tool)) await mark($, 'web', tool)
      else await mark($, 'working', input.description ?? tool)
    }
    return next(e)
  })

  on('tool.call', async ($, e, next) => {
    const { tool, agentId } = e as any
    const done = await next(e)
    if (tool === 'AskUserQuestion') await questionIsOver($)
    if (!agentId && tool !== 'ListAgents') {
      const hasFailed = (done as any).deny === undefined && (done as any).isError === true
      await mark($, hasFailed ? 'oops' : 'thinking', hasFailed ? `${tool} failed` : '')
    }
    return done
  })

  on('classic.PermissionRequest', async ($, e, next) => {
    const { tool_name: tool, tool_input: input } = e as any
    if (tool === 'ExitPlanMode') await mark($, 'question', 'It wants you to check a plan')
    if (tool !== 'AskUserQuestion') {
      if (tool !== 'ExitPlanMode') await mark($, 'permission', `May I use ${tool}?`)
      return next(e)
    }
    const other = await next(e)
    const p = await find($)
    if ((other as any)?.decision || !p || (await $.fs.exists(p.hidden))) {
      await mark($, 'question')
      return other
    }
    // The terminal shows the question too; whichever is answered first counts.
    const token = `${await $.clock.now()}`
    await remove($, `${p.run}/${note.id}.answer`)
    await $.fs.write(`${p.run}/${note.id}.ask`, JSON.stringify({ token, questions: input.questions }))
    await mark($, 'question', 'It has a question for you')
    isAsking = true
    while (isAsking) {
      const got = await $.process.run([p.python, p.app, '--wait', String(note.id), token], { timeoutMs: 590_000 })
      if (got.exitCode === 0) {
        const answers = JSON.parse(got.stdout)
        return { ...(other as any), decision: { behavior: 'allow', updatedInput: { ...input, answers } } }
      }
      if (got.exitCode !== 4) break // 4: nobody has answered yet
    }
    return other
  })

  on('classic.Stop', async ($, e, next) => {
    await questionIsOver($)
    await mark($, 'done')
    return next(e)
  })
  on('classic.StopFailure', async ($, e, next) => {
    await questionIsOver($)
    await mark($, 'error', (e as any).error)
    return next(e)
  })
  on('classic.Interrupt', async ($, e, next) => {
    await questionIsOver($)
    await mark($, 'idle')
    return next(e)
  })
  on('classic.PreCompact', async ($, e, next) => {
    await mark($, 'compacting')
    return next(e)
  })
  on('classic.PostCompact', async ($, e, next) => {
    await mark($, (e as any).trigger === 'manual' ? 'idle' : 'thinking')
    return next(e)
  })
  on('classic.SessionEnd', async ($, e, next) => {
    const p = await find($)
    if (p && note.id) for (const end of ['json', 'cloud', 'ask', 'answer', 'place']) await remove($, `${p.run}/${note.id}.${end}`)
    note = {}
    return next(e)
  })
}
