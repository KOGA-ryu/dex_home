import { parseArgs } from 'node:util'

import { DexCliApp } from './app'

function usage(): string {
  return [
    'dex session new --mode <explore|execute> --objective "<text>" [--repo-root <path>] [--worktree <path>] [--json]',
    'dex project init <project-id> [--project-type <type>] [--phase <phase>] [--milestone <milestone>] [--root-dex <owner>] [--manager <domain:owner> ...] [--ui <symbol>] [--code <symbol>] [--repo-root <path>] [--json]',
    'dex project status [--project-id <id>] [--repo-root <path>] [--json]',
    'dex memory extract <source-repo-root> [--select-to-project <id>] [--repo-root <path>] [--json]',
    'dex packet create <directive_packet|manager_packet|builder_packet> --owner-role <id> --domain <name> --objective "<text>" [--project-id <id>] [--parent <packet-id>] [--write-scope <path> ...] [--grant <ref> ...] [--done-proof <proof> ...] [--non-goal <text> ...] [--repo-root <path>] [--json]',
    'dex packet create --from-seed <template-id>:<suggestion-id> [--project-id <id>] [--repo-root <path>] [--json]',
    'dex packet start <packet-id> [--repo-root <path>] [--json]',
    'dex packet report <packet-id> --outcome <completed|blocked|escalated|needs_followup> --summary "<text>" [--from-session] [--session-id <id>] [--file <path> ...] [--proof <ref> ...] [--risk <text> ...] [--escalation <text>] [--repo-root <path>] [--json]',
    'dex packet decide <packet-id> --report <report-id> --decider-role <role-id> --decision <accept|reject> --summary "<text>" [--repo-root <path>] [--json]',
    'dex symbol expand <token> [--repo-root <path>] [--json]',
    'dex state show [--repo-root <path>] [--json]',
    'dex session list [--repo-root <path>] [--json]',
    'dex session show [--session-id <id>] [--repo-root <path>] [--json]',
    'dex session use <session-id> [--repo-root <path>] [--json]',
    'dex session fresh [--repo-root <path>] [--json]',
    'dex session compact [--session-id <id>] [--repo-root <path>] [--json]',
    'dex session promote <pack-id> [--objective "<text>"] [--repo-root <path>] [--json]',
    'dex scope show [--session-id <id>] [--repo-root <path>] [--json]',
    'dex scope add <paths...> [--repo-root <path>] [--json]',
    'dex scope rm <paths...> [--repo-root <path>] [--json]',
    'dex scope freeze [--repo-root <path>] [--json]',
    'dex pack create <name> [--repo-root <path>] [--json]',
    'dex pack list [--session-id <id>] [--repo-root <path>] [--json]',
    'dex agent run <builder|reviewer|stager> [--repo-root <path>] [--json]',
    'dex snapshot list [--session-id <id>] [--repo-root <path>] [--json]',
    'dex checkpoint save <name> [--repo-root <path>] [--json]',
    'dex snapshot save <name> [--repo-root <path>] [--json]',
    'dex rollback <snapshot-id-or-name> [--repo-root <path>] [--json]',
    'dex ingest add <file> --mode <retrieve|raw> [--repo-root <path>] [--json]',
    'dex approval approve <request-id> --mode <once|session> [--repo-root <path>] [--json]',
    'dex approval decline <request-id> [--repo-root <path>] [--json]',
    'dex approval list [--session-id <id>] [--status <pending|approved|declined>] [--repo-root <path>] [--json]',
    'dex events tail [--session-id <id>] [--limit <n>] [--repo-root <path>] [--json]',
    'dex budget show [--session-id <id>] [--repo-root <path>] [--json]',
  ].join('\n')
}

function formatHuman(value: unknown): string {
  if (typeof value === 'string') {
    return value
  }
  return JSON.stringify(value, null, 2)
}

function parseTopLevel(argv: string[]) {
  const positionals: string[] = []
  let json = false
  let repoRoot: string | undefined

  for (let index = 0; index < argv.length; index += 1) {
    const token = argv[index]
    if (token === '--json') {
      json = true
      continue
    }
    if (token === '--repo-root') {
      repoRoot = argv[index + 1]
      index += 1
      continue
    }
    positionals.push(token)
  }

  return {
    json,
    repoRoot,
    positionals,
  }
}

export async function run(argv = process.argv.slice(2)): Promise<number> {
  const top = parseTopLevel(argv)
  const [group, action, ...rest] = top.positionals
  if (!group) {
    console.log(usage())
    return 0
  }

  const app = new DexCliApp(top.repoRoot ?? process.cwd())
  await app.init()

  try {
    let result: unknown

    if (group === 'state' && action === 'show') {
      result = await app.getDexState()
    } else if (group === 'project' && action === 'init') {
      const parsed = parseArgs({
        args: rest,
        allowPositionals: true,
        options: {
          'project-type': { type: 'string' },
          phase: { type: 'string' },
          milestone: { type: 'string' },
          'root-dex': { type: 'string' },
          manager: { type: 'string', multiple: true },
          ui: { type: 'string' },
          code: { type: 'string' },
        },
      })
      const projectId = parsed.positionals[0]
      if (!projectId) {
        throw new Error('project init requires a project id')
      }
      const managerOwners: Record<string, string> = {}
      for (const entry of parsed.values.manager ?? []) {
        const [domain, owner] = entry.split(':', 2)
        if (!domain || !owner) {
          throw new Error('project init --manager must be <domain:owner>')
        }
        managerOwners[domain] = owner
      }
      result = await app.initProject({
        projectId,
        projectType: parsed.values['project-type'] ?? 'software_project',
        phase: parsed.values.phase ?? 'phase-0',
        milestone: parsed.values.milestone ?? 'milestone-1',
        rootDexOwner: parsed.values['root-dex'] ?? 'root-dex',
        managerOwners,
        uiSymbol: parsed.values.ui,
        codeSymbol: parsed.values.code,
      })
    } else if (group === 'project' && action === 'status') {
      const parsed = parseArgs({
        args: rest,
        allowPositionals: true,
        options: { 'project-id': { type: 'string' } },
      })
      result = await app.projectStatus(parsed.values['project-id'])
    } else if (group === 'memory' && action === 'extract') {
      const parsed = parseArgs({
        args: rest,
        allowPositionals: true,
        options: { 'select-to-project': { type: 'string' } },
      })
      const sourceRepoRoot = parsed.positionals[0]
      if (!sourceRepoRoot) {
        throw new Error('memory extract requires a source repo root')
      }
      result = await app.extractMemory(sourceRepoRoot, parsed.values['select-to-project'])
    } else if (group === 'packet' && action === 'create') {
      const parsed = parseArgs({
        args: rest,
        allowPositionals: true,
        options: {
          'project-id': { type: 'string' },
          'from-seed': { type: 'string' },
          parent: { type: 'string' },
          'owner-role': { type: 'string' },
          domain: { type: 'string' },
          objective: { type: 'string' },
          'write-scope': { type: 'string', multiple: true },
          grant: { type: 'string', multiple: true },
          'done-proof': { type: 'string', multiple: true },
          'non-goal': { type: 'string', multiple: true },
        },
      })
      if (parsed.values['from-seed']) {
        result = await app.createHierarchyPacketFromSeed({
          projectId: parsed.values['project-id'],
          seedRef: parsed.values['from-seed'],
        })
      } else {
        const kind = parsed.positionals[0]
        if (
          kind !== 'directive_packet' &&
          kind !== 'manager_packet' &&
          kind !== 'builder_packet'
        ) {
          throw new Error('packet create requires a packet kind: directive_packet, manager_packet, or builder_packet')
        }
        if (!parsed.values['owner-role'] || !parsed.values.domain || !parsed.values.objective) {
          throw new Error('packet create requires --owner-role, --domain, and --objective')
        }
        result = await app.createHierarchyPacket({
          projectId: parsed.values['project-id'],
          kind,
          parentPacketId: parsed.values.parent,
          ownerRole: parsed.values['owner-role'],
          domain: parsed.values.domain,
          objective: parsed.values.objective,
          writeScope: parsed.values['write-scope'] ?? [],
          grantedRefs: parsed.values.grant ?? [],
          doneProof: parsed.values['done-proof'] ?? [],
          nonGoals: parsed.values['non-goal'] ?? [],
        })
      }
    } else if (group === 'packet' && action === 'report') {
      const parsed = parseArgs({
        args: rest,
        allowPositionals: true,
        options: {
          'from-session': { type: 'boolean' },
          'session-id': { type: 'string' },
          outcome: { type: 'string' },
          summary: { type: 'string' },
          file: { type: 'string', multiple: true },
          proof: { type: 'string', multiple: true },
          risk: { type: 'string', multiple: true },
          escalation: { type: 'string' },
        },
      })
      const packetId = parsed.positionals[0]
      if (!packetId || !parsed.values.summary) {
        throw new Error('packet report requires <packet-id> and --summary')
      }
      const outcome = parsed.values.outcome
      if (
        outcome !== 'completed' &&
        outcome !== 'blocked' &&
        outcome !== 'escalated' &&
        outcome !== 'needs_followup'
      ) {
        throw new Error('packet report --outcome must be completed, blocked, escalated, or needs_followup')
      }
      result = await app.reportHierarchyPacket({
        packetId,
        outcome,
        fromSession: parsed.values['from-session'],
        sessionId: parsed.values['session-id'],
        filesChanged: parsed.values.file ?? [],
        proofRefs: parsed.values.proof ?? [],
        risks: parsed.values.risk ?? [],
        escalation: parsed.values.escalation,
        summary: parsed.values.summary,
      })
    } else if (group === 'packet' && action === 'start') {
      const packetId = rest[0]
      if (!packetId) {
        throw new Error('packet start requires <packet-id>')
      }
      result = await app.startHierarchyPacket(packetId)
    } else if (group === 'packet' && action === 'decide') {
      const parsed = parseArgs({
        args: rest,
        allowPositionals: true,
        options: {
          report: { type: 'string' },
          'decider-role': { type: 'string' },
          decision: { type: 'string' },
          summary: { type: 'string' },
        },
      })
      const packetId = parsed.positionals[0]
      if (
        !packetId ||
        !parsed.values.report ||
        !parsed.values['decider-role'] ||
        !parsed.values.decision ||
        !parsed.values.summary
      ) {
        throw new Error(
          'packet decide requires <packet-id>, --report, --decider-role, --decision, and --summary',
        )
      }
      if (parsed.values.decision !== 'accept' && parsed.values.decision !== 'reject') {
        throw new Error('packet decide --decision must be accept or reject')
      }
      result = await app.decideHierarchyPacket({
        packetId,
        reportId: parsed.values.report,
        deciderRole: parsed.values['decider-role'],
        decision: parsed.values.decision,
        summary: parsed.values.summary,
      })
    } else if (group === 'symbol' && action === 'expand') {
      const token = rest[0]
      if (!token) {
        throw new Error('symbol expand requires a token')
      }
      result = await app.expandHierarchySymbol(token)
    } else if (group === 'session' && action === 'new') {
      const parsed = parseArgs({
        args: rest,
        allowPositionals: true,
        options: {
          mode: { type: 'string' },
          objective: { type: 'string' },
          worktree: { type: 'string' },
        },
      })
      if (!parsed.values.mode || !parsed.values.objective) {
        throw new Error('session new requires --mode and --objective')
      }
      result = await app.createSession(
        parsed.values.mode as 'explore' | 'execute',
        parsed.values.objective,
        parsed.values.worktree,
      )
    } else if (group === 'session' && action === 'list') {
      result = await app.listSessions()
    } else if (group === 'session' && action === 'show') {
      const parsed = parseArgs({
        args: rest,
        allowPositionals: true,
        options: { 'session-id': { type: 'string' } },
      })
      result = await app.showSession(parsed.values['session-id'])
    } else if (group === 'session' && action === 'use') {
      if (!rest[0]) {
        throw new Error('session use requires a session id')
      }
      result = await app.useSession(rest[0])
    } else if (group === 'session' && action === 'fresh') {
      result = await app.freshSession()
    } else if (group === 'session' && action === 'compact') {
      const parsed = parseArgs({
        args: rest,
        allowPositionals: true,
        options: { 'session-id': { type: 'string' } },
      })
      result = await app.compactSession(parsed.values['session-id'])
    } else if (group === 'session' && action === 'promote') {
      const parsed = parseArgs({
        args: rest,
        allowPositionals: true,
        options: { objective: { type: 'string' } },
      })
      const packId = parsed.positionals[0]
      if (!packId) {
        throw new Error('session promote requires a pack id')
      }
      result = await app.promotePack(packId, parsed.values.objective)
    } else if (group === 'scope' && action === 'show') {
      const parsed = parseArgs({
        args: rest,
        allowPositionals: true,
        options: { 'session-id': { type: 'string' } },
      })
      result = await app.showScope(parsed.values['session-id'])
    } else if (group === 'scope' && action === 'add') {
      if (!rest.length) {
        throw new Error('scope add requires one or more paths')
      }
      result = await app.addScope(rest)
    } else if (group === 'scope' && action === 'rm') {
      if (!rest.length) {
        throw new Error('scope rm requires one or more paths')
      }
      result = await app.removeScope(rest)
    } else if (group === 'scope' && action === 'freeze') {
      result = await app.freezeScope()
    } else if (group === 'pack' && action === 'create') {
      if (!rest[0]) {
        throw new Error('pack create requires a name')
      }
      result = await app.createPack(rest[0])
    } else if (group === 'pack' && action === 'list') {
      const parsed = parseArgs({
        args: rest,
        allowPositionals: true,
        options: { 'session-id': { type: 'string' } },
      })
      result = await app.listPacks(parsed.values['session-id'])
    } else if (group === 'agent' && action === 'run') {
      const role = rest[0]
      if (role !== 'builder' && role !== 'reviewer' && role !== 'stager') {
        throw new Error('agent run requires builder, reviewer, or stager')
      }
      result = await app.runAgent(role)
    } else if (group === 'snapshot' && action === 'list') {
      const parsed = parseArgs({
        args: rest,
        allowPositionals: true,
        options: { 'session-id': { type: 'string' } },
      })
      result = await app.listSnapshots(parsed.values['session-id'])
    } else if (group === 'checkpoint' && action === 'save') {
      if (!rest[0]) {
        throw new Error('checkpoint save requires a name')
      }
      result = await app.saveCheckpoint(rest[0])
    } else if (group === 'snapshot' && action === 'save') {
      if (!rest[0]) {
        throw new Error('snapshot save requires a name')
      }
      result = await app.saveSnapshot(rest[0])
    } else if (group === 'rollback') {
      if (!action) {
        throw new Error('rollback requires a snapshot id or name')
      }
      result = await app.rollback(action)
    } else if (group === 'ingest' && action === 'add') {
      const parsed = parseArgs({
        args: rest,
        allowPositionals: true,
        options: { mode: { type: 'string' } },
      })
      const file = parsed.positionals[0]
      const mode = parsed.values.mode
      if (!file || (mode !== 'retrieve' && mode !== 'raw')) {
        throw new Error('ingest add requires a file path and --mode retrieve|raw')
      }
      result = await app.ingestDocument(file, mode)
    } else if (group === 'approval' && action === 'approve') {
      const parsed = parseArgs({
        args: rest,
        allowPositionals: true,
        options: { mode: { type: 'string' } },
      })
      const requestId = parsed.positionals[0]
      const mode = parsed.values.mode
      if (!requestId || (mode !== 'once' && mode !== 'session')) {
        throw new Error('approval approve requires <request-id> --mode once|session')
      }
      result = await app.approveRequest(requestId, mode)
    } else if (group === 'approval' && action === 'decline') {
      const requestId = rest[0]
      if (!requestId) {
        throw new Error('approval decline requires a request id')
      }
      result = await app.declineRequest(requestId)
    } else if (group === 'approval' && action === 'list') {
      const parsed = parseArgs({
        args: rest,
        allowPositionals: true,
        options: {
          'session-id': { type: 'string' },
          status: { type: 'string' },
        },
      })
      const status = parsed.values.status
      if (
        status !== undefined &&
        status !== 'pending' &&
        status !== 'approved' &&
        status !== 'declined'
      ) {
        throw new Error('approval list --status must be pending, approved, or declined')
      }
      result = await app.listApprovals(parsed.values['session-id'], status)
    } else if (group === 'events' && action === 'tail') {
      const parsed = parseArgs({
        args: rest,
        allowPositionals: true,
        options: {
          'session-id': { type: 'string' },
          limit: { type: 'string' },
        },
      })
      const limit = parsed.values.limit ? Number(parsed.values.limit) : undefined
      result = await app.readEvents(parsed.values['session-id'], limit)
    } else if (group === 'budget' && action === 'show') {
      const parsed = parseArgs({
        args: rest,
        allowPositionals: true,
        options: { 'session-id': { type: 'string' } },
      })
      result = await app.showBudget(parsed.values['session-id'])
    } else {
      throw new Error(`Unknown command.\n\n${usage()}`)
    }

    console.log(top.json ? JSON.stringify(result, null, 2) : formatHuman(result))
    return 0
  } catch (error) {
    const message = error instanceof Error ? error.message : String(error)
    if (top.json) {
      console.error(JSON.stringify({ error: message }, null, 2))
    } else {
      console.error(message)
    }
    return 1
  }
}

if (require.main === module) {
  void run().then((code) => {
    process.exitCode = code
  })
}
