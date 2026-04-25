import assert from 'node:assert/strict'
import fs from 'node:fs/promises'
import os from 'node:os'
import path from 'node:path'
import test from 'node:test'

import { run } from '../cli/main'

async function makeTempRepo(): Promise<{ repoRoot: string; dexHomeRoot: string }> {
  const repoRoot = await fs.mkdtemp(path.join(os.tmpdir(), 'dex-home-hierarchy-cli-'))
  const dexHomeRoot = await fs.mkdtemp(path.join(os.tmpdir(), 'dex-home-global-'))
  await fs.mkdir(path.join(repoRoot, 'src'), { recursive: true })
  await fs.writeFile(path.join(repoRoot, 'src', 'main.ts'), 'export const ready = true\n', 'utf8')
  return { repoRoot, dexHomeRoot }
}

async function withCliCapture<T>(
  dexHomeRoot: string,
  fn: (logs: string[], errors: string[]) => Promise<T>,
): Promise<T> {
  const previousHome = process.env.DEX_HOME_ROOT
  const previousModelMode = process.env.DEX_LOCAL_MODEL_MODE
  process.env.DEX_HOME_ROOT = dexHomeRoot
  process.env.DEX_LOCAL_MODEL_MODE = 'stub'
  const logs: string[] = []
  const errors: string[] = []
  const originalLog = console.log
  const originalError = console.error
  console.log = (...args: unknown[]) => {
    logs.push(args.join(' '))
  }
  console.error = (...args: unknown[]) => {
    errors.push(args.join(' '))
  }

  try {
    return await fn(logs, errors)
  } finally {
    console.log = originalLog
    console.error = originalError
    if (previousHome === undefined) {
      delete process.env.DEX_HOME_ROOT
    } else {
      process.env.DEX_HOME_ROOT = previousHome
    }
    if (previousModelMode === undefined) {
      delete process.env.DEX_LOCAL_MODEL_MODE
    } else {
      process.env.DEX_LOCAL_MODEL_MODE = previousModelMode
    }
  }
}

test('CLI project, memory, packet, and report commands drive the hierarchy flow', async () => {
  const { repoRoot, dexHomeRoot } = await makeTempRepo()

  await withCliCapture(dexHomeRoot, async (logs, errors) => {
    let code = await run([
      'project',
      'init',
      'demo_project',
      '--project-type',
      'desktop_app',
      '--phase',
      'phase-1',
      '--milestone',
      'milestone-2',
      '--root-dex',
      'ace',
      '--manager',
      'backend:meitner',
      '--manager',
      'ui:plato',
      '--ui',
      '#4b',
      '--code',
      '@2c',
      '--repo-root',
      repoRoot,
      '--json',
    ])
    assert.equal(code, 0)
    const manifest = JSON.parse(logs.join('\n')) as { projectId: string }
    assert.equal(manifest.projectId, 'demo_project')
    logs.length = 0

    code = await run([
      'memory',
      'extract',
      '/Users/kogaryu/dev/vox',
      '--select-to-project',
      'demo_project',
      '--repo-root',
      repoRoot,
      '--json',
    ])
    assert.equal(code, 0)
    const memory = JSON.parse(logs.join('\n')) as { projectId: string; linkedTemplateIds: string[] }
    assert.equal(memory.projectId, 'vox')
    assert.deepEqual(memory.linkedTemplateIds, ['desktop_reader_session'])
    logs.length = 0

    code = await run(['project', 'status', '--repo-root', repoRoot, '--json'])
    assert.equal(code, 0)
    const seededStatus = JSON.parse(logs.join('\n')) as {
      packets: Array<{ id: string }>
      seedDrift: Array<unknown>
      seedDependencyBacklog: Array<{ suggestionId: string; missingDependencies: string[] }>
      seedDependencyReview: Array<unknown>
      seedMaterialization: Array<{
        suggestionId: string
        state: string
        missingDependencies: string[]
      }>
      templateSeeds: Array<{ templateId: string; starterPacketSuggestions: Array<{ kind: string }> }>
    }
    assert.equal(seededStatus.packets.length, 0)
    assert.deepEqual(seededStatus.seedDrift, [])
    assert.deepEqual(seededStatus.seedDependencyReview, [])
    assert.equal(
      seededStatus.seedDependencyBacklog.some(
        (entry) =>
          entry.suggestionId === 'builder.ui.desktop_reader_window' &&
          entry.missingDependencies.includes('manager.ui.desktop_reader_session') &&
          entry.missingDependencies.includes('manager.backend.desktop_reader_session'),
      ),
      true,
    )
    assert.equal(
      seededStatus.seedMaterialization.some(
        (entry) =>
          entry.suggestionId === 'directive.desktop_reader_session.architecture' &&
          entry.state === 'ready',
      ),
      true,
    )
    assert.equal(
      seededStatus.seedMaterialization.some(
        (entry) =>
          entry.suggestionId === 'manager.backend.desktop_reader_session' &&
          entry.state === 'blocked' &&
          entry.missingDependencies.includes('directive.desktop_reader_session.architecture'),
      ),
      true,
    )
    assert.equal(seededStatus.templateSeeds.some((entry) => entry.templateId === 'desktop_reader_session'), true)
    assert.equal(
      seededStatus.templateSeeds[0].starterPacketSuggestions.some((entry) => entry.kind === 'builder_packet'),
      true,
    )
    logs.length = 0

    code = await run([
      'packet',
      'create',
      'directive_packet',
      '--owner-role',
      'root',
      '--domain',
      'project',
      '--objective',
      'Define the first backend slice',
      '--repo-root',
      repoRoot,
      '--json',
    ])
    assert.equal(code, 0)
    const directive = JSON.parse(logs.join('\n')) as { id: string }
    logs.length = 0

    code = await run([
      'packet',
      'create',
      'manager_packet',
      '--parent',
      directive.id,
      '--owner-role',
      'manager-backend',
      '--domain',
      'backend',
      '--objective',
      'Translate into backend work',
      '--repo-root',
      repoRoot,
      '--json',
    ])
    assert.equal(code, 0)
    const manager = JSON.parse(logs.join('\n')) as { id: string }
    logs.length = 0

    code = await run([
      'packet',
      'create',
      'builder_packet',
      '--parent',
      manager.id,
      '--owner-role',
      'builder:worker-1',
      '--domain',
      'backend',
      '--objective',
      'Implement the first obvious bit',
      '--write-scope',
      'src/main.ts',
      '--done-proof',
      'node --test',
      '--repo-root',
      repoRoot,
      '--json',
    ])
    assert.equal(code, 0)
    const builder = JSON.parse(logs.join('\n')) as { id: string }
    logs.length = 0

    code = await run([
      'packet',
      'start',
      builder.id,
      '--repo-root',
      repoRoot,
      '--json',
    ])
    assert.equal(code, 0)
    const started = JSON.parse(logs.join('\n')) as {
      packet: { id: string }
      assignment: { id: string; attempt: number }
      session: {
        id: string
        mode: string
        packetId: string
        assignmentId: string
        hierarchyRole: string
        scope: { scopeFrozen: boolean }
      }
    }
    assert.equal(started.packet.id, builder.id)
    assert.equal(started.assignment.attempt, 1)
    assert.equal(started.session.mode, 'execute')
    assert.equal(started.session.packetId, builder.id)
    assert.equal(started.session.assignmentId, started.assignment.id)
    assert.equal(started.session.hierarchyRole, 'builder:worker-1')
    assert.equal(started.session.scope.scopeFrozen, true)
    logs.length = 0

    code = await run(['agent', 'run', 'builder', '--repo-root', repoRoot, '--json'])
    assert.equal(code, 0)
    const builderRun = JSON.parse(logs.join('\n')) as {
      session: { status: string }
      output: string
    }
    assert.equal(builderRun.session.status, 'review_pending')
    assert.equal(builderRun.output.includes('Builder stub run completed.'), true)
    logs.length = 0

    code = await run([
      'packet',
      'report',
      builder.id,
      '--outcome',
      'completed',
      '--summary',
      'Completed the bounded task.',
      '--from-session',
      '--proof',
      'node --test',
      '--risk',
      'follow docs pass',
      '--repo-root',
      repoRoot,
      '--json',
    ])
    assert.equal(code, 0)
    const reportResult = JSON.parse(logs.join('\n')) as {
      packet: { status: string }
      assignment: { status: string }
      report: { id: string; packetId: string; assignmentId: string; attempt: number; proofRefs: string[]; filesChanged: string[] }
    }
    assert.equal(reportResult.packet.status, 'reported')
    assert.equal(reportResult.assignment.status, 'reported')
    assert.equal(reportResult.report.packetId, builder.id)
    assert.equal(reportResult.report.assignmentId, started.assignment.id)
    assert.equal(reportResult.report.attempt, 1)
    assert.equal(reportResult.report.proofRefs.some((entry: string) => entry.startsWith('session:')), true)
    assert.equal(
      reportResult.report.filesChanged.includes(path.join(repoRoot, 'src', 'main.ts')),
      true,
    )
    logs.length = 0

    code = await run([
      'packet',
      'decide',
      builder.id,
      '--report',
      reportResult.report.id,
      '--decider-role',
      'manager-backend',
      '--decision',
      'accept',
      '--summary',
      'Accepted by backend manager.',
      '--repo-root',
      repoRoot,
      '--json',
    ])
    assert.equal(code, 0)
    const decisionResult = JSON.parse(logs.join('\n')) as {
      packet: { status: string }
      assignment: { status: string }
      decision: { decision: string }
      expectedDeciderRole: string
    }
    assert.equal(decisionResult.packet.status, 'accepted')
    assert.equal(decisionResult.assignment.status, 'accepted')
    assert.equal(decisionResult.decision.decision, 'accept')
    assert.equal(decisionResult.expectedDeciderRole, 'manager-backend')
    logs.length = 0

    code = await run(['project', 'status', '--repo-root', repoRoot, '--json'])
    assert.equal(code, 0)
    const status = JSON.parse(logs.join('\n')) as {
      manifest: { memorySources: string[] }
      packets: Array<{ id: string }>
      assignments: Array<{ packetId: string; attempt: number }>
      reports: Array<{ packetId: string }>
      templates: Array<{ templateId: string }>
      templateSeeds: Array<{ templateId: string }>
      decisionBacklog: Array<{ packetId: string }>
      activeSessions: Array<{ packetId: string; sessionMode: string }>
    }
    assert.equal(status.manifest.memorySources.includes('vox'), true)
    assert.equal(status.packets.length, 3)
    assert.equal(status.assignments.some((entry) => entry.packetId === builder.id && entry.attempt === 1), true)
    assert.equal(status.reports.length, 1)
    assert.equal(status.reports[0].packetId, builder.id)
    assert.equal(status.templates.some((entry) => entry.templateId === 'desktop_reader_session'), true)
    assert.equal(status.templateSeeds.some((entry) => entry.templateId === 'desktop_reader_session'), true)
    assert.equal(status.decisionBacklog.length, 0)
    assert.equal(status.activeSessions.some((entry) => entry.packetId === builder.id), false)
    assert.deepEqual(errors, [])
  })
})

test('CLI packet create --from-seed materializes seeded packets explicitly', async () => {
  const { repoRoot, dexHomeRoot } = await makeTempRepo()

  await withCliCapture(dexHomeRoot, async (logs, errors) => {
    let code = await run([
      'project',
      'init',
      'seed_project',
      '--project-type',
      'desktop_app',
      '--phase',
      'phase-1',
      '--milestone',
      'milestone-1',
      '--root-dex',
      'ace',
      '--manager',
      'backend:meitner',
      '--manager',
      'ui:plato',
      '--repo-root',
      repoRoot,
      '--json',
    ])
    assert.equal(code, 0)
    logs.length = 0

    code = await run([
      'memory',
      'extract',
      '/Users/kogaryu/dev/vox',
      '--select-to-project',
      'seed_project',
      '--repo-root',
      repoRoot,
      '--json',
    ])
    assert.equal(code, 0)
    logs.length = 0

    code = await run([
      'packet',
      'create',
      '--from-seed',
      'desktop_reader_session:directive.desktop_reader_session.architecture',
      '--repo-root',
      repoRoot,
      '--json',
    ])
    assert.equal(code, 0)
    const directive = JSON.parse(logs.join('\n')) as {
      id: string
      kind: string
      seedTemplateId: string
      seedSuggestionId: string
      seedSignature: string
    }
    assert.equal(directive.kind, 'directive_packet')
    assert.equal(directive.seedTemplateId, 'desktop_reader_session')
    assert.equal(directive.seedSignature.startsWith('seed_'), true)
    logs.length = 0

    code = await run([
      'packet',
      'create',
      '--from-seed',
      'desktop_reader_session:manager.backend.desktop_reader_session',
      '--repo-root',
      repoRoot,
      '--json',
    ])
    assert.equal(code, 0)
    const manager = JSON.parse(logs.join('\n')) as {
      parentPacketId: string
      seedSuggestionId: string
      writeScope: string[]
      grantedRefs: string[]
    }
    assert.equal(manager.parentPacketId, directive.id)
    assert.equal(manager.seedSuggestionId, 'manager.backend.desktop_reader_session')
    assert.deepEqual(manager.writeScope, [])
    assert.equal(manager.grantedRefs.includes('parser/pure_module'), true)
    logs.length = 0

    code = await run([
      'packet',
      'create',
      '--from-seed',
      'desktop_reader_session:manager.ui.desktop_reader_session',
      '--repo-root',
      repoRoot,
      '--json',
    ])
    assert.equal(code, 0)
    const uiManager = JSON.parse(logs.join('\n')) as {
      id: string
      parentPacketId: string
    }
    assert.equal(uiManager.parentPacketId, directive.id)
    logs.length = 0

    code = await run([
      'packet',
      'create',
      '--from-seed',
      'desktop_reader_session:builder.ui.desktop_reader_window',
      '--repo-root',
      repoRoot,
      '--json',
    ])
    assert.equal(code, 0)
    const uiBuilder = JSON.parse(logs.join('\n')) as {
      id: string
      parentPacketId: string
      seedDependencySuggestionIds: string[]
      materializedSeedDependencyPacketIds: string[]
    }
    assert.equal(uiBuilder.parentPacketId, uiManager.id)
    assert.deepEqual(uiBuilder.seedDependencySuggestionIds, [
      'manager.ui.desktop_reader_session',
      'manager.backend.desktop_reader_session',
    ])
    assert.equal(uiBuilder.materializedSeedDependencyPacketIds.length, 2)
    logs.length = 0

    code = await run(['project', 'status', '--repo-root', repoRoot, '--json'])
    assert.equal(code, 0)
    const status = JSON.parse(logs.join('\n')) as {
      packets: Array<{ seedSuggestionId?: string }>
      seedDrift: Array<{ packetId: string; status: string }>
      seedDependencyBacklog: Array<{ suggestionId: string }>
      seedDependencyReview: Array<{
        packetId: string
        runtimeParentSuggestionId?: string
        runtimeParentPacketId?: string
        graphOnlyDependencySuggestionIds: string[]
      }>
      seedMaterialization: Array<{
        suggestionId: string
        state: string
        packetId?: string
        missingDependencies: string[]
      }>
      templateSeeds: Array<{
        templateId: string
        starterPacketSuggestions: Array<{
          suggestionId: string
          suggestedWriteScopeRefs: string[]
          suggestedContextRefs: string[]
        }>
      }>
    }
    assert.equal(
      status.packets.some((entry) => entry.seedSuggestionId === 'directive.desktop_reader_session.architecture'),
      true,
    )
    assert.equal(
      status.packets.some((entry) => entry.seedSuggestionId === 'manager.backend.desktop_reader_session'),
      true,
    )
    assert.equal(status.templateSeeds.some((entry) => entry.templateId === 'desktop_reader_session'), true)
    assert.equal(
      status.templateSeeds[0].starterPacketSuggestions.some(
        (entry) =>
          entry.suggestionId === 'manager.backend.desktop_reader_session' &&
          entry.suggestedWriteScopeRefs.length === 0 &&
          entry.suggestedContextRefs.includes('parser/pure_module'),
      ),
      true,
    )
    assert.equal(status.seedDrift.some((entry) => entry.packetId === directive.id && entry.status === 'current'), true)
    assert.equal(
      status.seedDependencyBacklog.some((entry) => entry.suggestionId === 'builder.ui.desktop_reader_window'),
      false,
    )
    assert.equal(
      status.seedDependencyReview.some(
        (entry) =>
          entry.packetId === uiBuilder.id &&
          entry.runtimeParentSuggestionId === 'manager.ui.desktop_reader_session' &&
          entry.runtimeParentPacketId === uiManager.id &&
          entry.graphOnlyDependencySuggestionIds.includes('manager.backend.desktop_reader_session'),
      ),
      true,
    )
    assert.equal(
      status.seedMaterialization.some(
        (entry) =>
          entry.suggestionId === 'builder.ui.desktop_reader_window' &&
          entry.state === 'materialized' &&
          entry.packetId === uiBuilder.id,
      ),
      true,
    )
    assert.deepEqual(errors, [])
  })
})
