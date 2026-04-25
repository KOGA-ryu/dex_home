import assert from 'node:assert/strict'
import fs from 'node:fs/promises'
import os from 'node:os'
import path from 'node:path'
import test from 'node:test'

import { DexCliApp } from '../cli/app'

async function makeTempRepo(): Promise<string> {
  const root = await fs.mkdtemp(path.join(os.tmpdir(), 'dex-home-test-'))
  await fs.mkdir(path.join(root, 'src'), { recursive: true })
  await fs.mkdir(path.join(root, 'docs'), { recursive: true })
  await fs.writeFile(path.join(root, 'src', 'example.ts'), 'export const value = 1\n', 'utf8')
  await fs.writeFile(path.join(root, 'docs', 'brief.md'), '# Brief\n\nFocus here.\n', 'utf8')
  return root
}

async function withStubKernel<T>(fn: () => Promise<T>): Promise<T> {
  const previous = process.env.DEX_LOCAL_MODEL_MODE
  process.env.DEX_LOCAL_MODEL_MODE = 'stub'
  try {
    return await fn()
  } finally {
    if (previous === undefined) {
      delete process.env.DEX_LOCAL_MODEL_MODE
    } else {
      process.env.DEX_LOCAL_MODEL_MODE = previous
    }
  }
}

test('createPack runs organizer pass and promotion seeds execute session context', async () => {
  await withStubKernel(async () => {
    const repoRoot = await makeTempRepo()
    const app = new DexCliApp(repoRoot)
    await app.init()

    await app.createSession('explore', 'Investigate parser behavior')
    await app.addScope(['src/example.ts'])
    await app.ingestDocument('docs/brief.md', 'retrieve')

    const pack = await app.createPack('parser-pack')
    const promoted = await app.promotePack(pack.id)

    const selectedFile = path.join(repoRoot, 'src', 'example.ts')
    const selectedDoc = path.join(repoRoot, 'docs', 'brief.md')

    assert.equal(pack.sourceSessionId.startsWith('session-'), true)
    assert.equal(pack.fileRefs.includes(selectedFile), true)
    assert.equal(pack.evidenceRefs.includes(selectedDoc), true)
    assert.equal(pack.assumptions.some((entry) => entry.includes('Objective remains')), true)
    assert.equal(pack.unresolvedRisks.includes('No selected files are in scope yet.'), false)

    assert.deepEqual(promoted.scope.selectedFiles, [selectedFile])
    assert.deepEqual(promoted.scope.selectedDocs, [selectedDoc])
    assert.equal(promoted.packIds[0], pack.id)
    assert.equal(promoted.compactedSummary?.includes(`promoted_from=${pack.id}`), true)
    assert.equal(promoted.outputsByRole.organizer?.includes('Pack: parser-pack'), true)

    const sourceSession = await app.showSession(pack.sourceSessionId)
    const packsForSource = await app.listPacks(sourceSession.id)
    const packsForPromoted = await app.listPacks(promoted.id)
    assert.equal(packsForSource.some((entry) => entry.id === pack.id), true)
    assert.equal(packsForPromoted.some((entry) => entry.id === pack.id), true)
  })
})

test('execute session lifecycle records approval flow, budget, and rollback', async () => {
  await withStubKernel(async () => {
    const repoRoot = await makeTempRepo()
    const app = new DexCliApp(repoRoot)
    await app.init()

    await app.createSession('execute', 'Ship a narrow repo task')
    await app.addScope(['src/example.ts'])
    await app.freezeScope()

    const builderRun = await app.runAgent('builder')
    assert.equal(builderRun.session.status, 'review_pending')
    assert.equal(builderRun.output.includes('Builder stub run completed.'), true)

    const reviewerRun = await app.runAgent('reviewer')
    assert.equal(reviewerRun.session.status, 'stage_pending')
    assert.equal(reviewerRun.output.includes('Reviewer stub run completed.'), true)

    const blockedStageRun = await app.runAgent('stager')
    assert.equal(blockedStageRun.output, 'Stager run blocked pending approval.')
    assert.equal(blockedStageRun.pendingApproval?.resolutionStatus, 'pending')

    const approval = await app.approveRequest(blockedStageRun.pendingApproval!.request.id, 'once')
    assert.equal(approval.resolutionStatus, 'approved')

    const stageRun = await app.runAgent('stager')
    assert.equal(stageRun.session.status, 'done')
    assert.equal(stageRun.output.includes('Stager stub run completed.'), true)

    const pendingApprovals = await app.listApprovals(stageRun.session.id, 'pending')
    const approvedApprovals = await app.listApprovals(stageRun.session.id, 'approved')
    assert.equal(pendingApprovals.length, 0)
    assert.equal(approvedApprovals.length > 0, true)

    const snapshot = await app.saveSnapshot('after-stage')
    await app.compactSession()
    const rolledBack = await app.rollback(snapshot.id)

    const snapshots = await app.listSnapshots(rolledBack.id)

    assert.deepEqual(rolledBack.scope.selectedFiles, [path.join(repoRoot, 'src', 'example.ts')])
    assert.equal(rolledBack.snapshotIds.includes(snapshot.id), true)
    assert.equal(rolledBack.budget.total.inputTokens > 0, true)
    assert.equal(rolledBack.compactedSummary, undefined)
    assert.equal(snapshots.some((entry) => entry.id === snapshot.id), true)

    const events = await app.readEvents(rolledBack.id)
    assert.equal(events.some((event) => event.type === 'approval.requested'), true)
    assert.equal(events.some((event) => event.type === 'approval.resolved'), true)
    assert.equal(events.some((event) => event.type === 'rollback.applied'), true)
  })
})

test('hierarchy packet start creates assignments, reports through them, and requires explicit decision', async () => {
  await withStubKernel(async () => {
    const repoRoot = await makeTempRepo()
    const app = new DexCliApp(repoRoot)
    await app.init()

    const manifest = await app.initProject({
      projectId: 'demo_project',
      projectType: 'software_project',
      phase: 'phase-1',
      milestone: 'milestone-1',
      rootDexOwner: 'ace',
      managerOwners: { backend: 'meitner' },
    })

    const directive = await app.createHierarchyPacket({
      projectId: manifest.projectId,
      kind: 'directive_packet',
      ownerRole: 'root',
      domain: 'project',
      objective: 'Set the backend direction',
    })
    const manager = await app.createHierarchyPacket({
      projectId: manifest.projectId,
      kind: 'manager_packet',
      parentPacketId: directive.id,
      ownerRole: 'manager-backend',
      domain: 'backend',
      objective: 'Translate direction into backend work',
      writeScope: ['src/example.ts'],
      grantedRefs: ['.project_os/managers/backend.md'],
      doneProof: ['npm test'],
      nonGoals: ['No UI changes'],
    })
    const builder = await app.createHierarchyPacket({
      projectId: manifest.projectId,
      kind: 'builder_packet',
      parentPacketId: manager.id,
      ownerRole: 'builder:worker-1',
      domain: 'backend',
      objective: 'Implement the backend slice',
      writeScope: ['src/example.ts'],
      grantedRefs: ['src/example.ts', 'docs/brief.md'],
      doneProof: ['npm test'],
      nonGoals: ['No layout work'],
    })

    const startedManager = await app.startHierarchyPacket(manager.id)
    assert.equal(startedManager.session.mode, 'explore')
    assert.equal(startedManager.packet.status, 'active')
    assert.equal(startedManager.assignment.attempt, 1)
    assert.equal(startedManager.session.assignmentId, startedManager.assignment.id)
    assert.equal(startedManager.session.scope.scopeFrozen, false)
    assert.deepEqual(startedManager.session.scope.selectedFiles, [path.join(repoRoot, 'src', 'example.ts')])

    const startedBuilder = await app.startHierarchyPacket(builder.id)
    assert.equal(startedBuilder.session.mode, 'execute')
    assert.equal(startedBuilder.packet.status, 'active')
    assert.equal(startedBuilder.assignment.attempt, 1)
    assert.equal(startedBuilder.session.scope.scopeFrozen, true)
    assert.deepEqual(startedBuilder.session.scope.selectedFiles, [path.join(repoRoot, 'src', 'example.ts')])
    assert.equal(startedBuilder.session.projectId, manifest.projectId)
    assert.equal(startedBuilder.session.packetId, builder.id)
    assert.equal(startedBuilder.session.assignmentId, startedBuilder.assignment.id)
    assert.equal(startedBuilder.session.hierarchyRole, builder.ownerRole)
    assert.deepEqual(startedBuilder.session.grantedRefs, builder.grantedRefs)

    const state = await app.getDexState()
    assert.equal(state.activeSessionId, startedBuilder.session.id)

    const builderRun = await app.runAgent('builder')
    assert.equal(builderRun.session.status, 'review_pending')

    const reportResult = await app.reportHierarchyPacket({
      packetId: builder.id,
      outcome: 'completed',
      summary: 'Completed through packet-started execute flow.',
      fromSession: true,
    })
    assert.equal(reportResult.packet.status, 'reported')
    assert.equal(reportResult.assignment.status, 'reported')
    assert.equal(reportResult.report.assignmentId, startedBuilder.assignment.id)
    assert.equal(reportResult.report.attempt, 1)
    assert.deepEqual(reportResult.report.filesChanged, [path.join(repoRoot, 'src', 'example.ts')])
    assert.equal(reportResult.report.proofRefs.includes(`session:${startedBuilder.session.id}`), true)
    const pendingLedger = await fs.readFile(
      path.join(repoRoot, '.project_os', 'root', 'packet_ledger.md'),
      'utf8',
    )
    assert.equal(pendingLedger.includes(`| ${builder.id} | builder_packet | builder:worker-1 | reported | 1 | pending |`), true)

    const status = await app.projectStatus(manifest.projectId)
    assert.equal(status.assignments.some((assignment) => assignment.id === startedBuilder.assignment.id), true)
    assert.equal(status.decisionBacklog.some((entry) => entry.packetId === builder.id), true)
    assert.equal(status.activeSessions.some((session) => session.packetId === manager.id), true)
    assert.equal(status.activeSessions.some((session) => session.packetId === builder.id), false)

    const decisionResult = await app.decideHierarchyPacket({
      packetId: builder.id,
      reportId: reportResult.report.id,
      deciderRole: 'manager-backend',
      decision: 'accept',
      summary: 'Accepted by backend manager.',
    })
    assert.equal(decisionResult.expectedDeciderRole, 'manager-backend')
    assert.equal(decisionResult.packet.status, 'accepted')
    assert.equal(decisionResult.assignment.status, 'accepted')
    const acceptedLedger = await fs.readFile(
      path.join(repoRoot, '.project_os', 'root', 'packet_ledger.md'),
      'utf8',
    )
    assert.equal(acceptedLedger.includes(`| ${builder.id} | builder_packet | builder:worker-1 | accepted | 1 | accept (manager-backend) |`), true)
    assert.equal(acceptedLedger.includes(`| ${manager.id} | manager_packet | manager-backend | active | 1 | none |`), true)

    const events = await app.readEvents(startedBuilder.session.id)
    assert.equal(events.some((event) => event.type === 'assignment.started'), true)
    assert.equal(events.some((event) => event.type === 'report.submitted'), true)
    assert.equal(events.some((event) => event.type === 'report.accepted'), true)
  })
})

test('project status surfaces selected vox memory and linked named templates', async () => {
  const repoRoot = await makeTempRepo()
  const app = new DexCliApp(repoRoot)
  await app.init()

  const manifest = await app.initProject({
    projectId: 'demo_project_memory_seed',
    projectType: 'software_project',
    phase: 'phase-1',
    milestone: 'milestone-1',
    rootDexOwner: 'ace',
    managerOwners: { backend: 'meitner' },
    codeSymbol: '@2c',
  })

  const memory = await app.extractMemory('/Users/kogaryu/dev/vox', manifest.projectId)
  const status = await app.projectStatus(manifest.projectId)

  assert.deepEqual(memory.linkedTemplateIds, ['desktop_reader_session'])
  assert.equal(status.memoryRecords.some((entry) => entry.projectId === 'vox'), true)
  assert.equal(status.templates.some((entry) => entry.templateId === 'desktop_reader_session'), true)
  assert.equal(status.templateSeeds.some((entry) => entry.templateId === 'desktop_reader_session'), true)
  assert.equal(
    status.templateSeeds[0].starterPacketSuggestions.some((entry) => entry.kind === 'builder_packet'),
    true,
  )
  assert.deepEqual(status.seedDrift, [])
  assert.equal(
    status.seedDependencyBacklog.some(
      (entry) =>
        entry.templateId === 'desktop_reader_session' &&
        entry.suggestionId === 'builder.ui.desktop_reader_window' &&
        entry.missingDependencies.includes('manager.ui.desktop_reader_session') &&
        entry.missingDependencies.includes('manager.backend.desktop_reader_session'),
    ),
    true,
  )
  assert.deepEqual(status.seedDependencyReview, [])
  assert.equal(
    status.seedMaterialization.some(
      (entry) =>
        entry.templateId === 'desktop_reader_session' &&
        entry.suggestionId === 'directive.desktop_reader_session.architecture' &&
        entry.state === 'ready',
    ),
    true,
  )
  assert.equal(
    status.seedMaterialization.some(
      (entry) =>
        entry.suggestionId === 'manager.backend.desktop_reader_session' &&
        entry.state === 'blocked' &&
        entry.missingDependencies.includes('directive.desktop_reader_session.architecture'),
    ),
    true,
  )
  assert.deepEqual(status.templateSeeds[0].starterPacketSuggestions[0].suggestedContextRefs, [])
  assert.equal(
    status.templateSeeds[0].starterPacketSuggestions.some(
      (entry) =>
        entry.suggestionId === 'manager.backend.desktop_reader_session' &&
        entry.suggestedContextRefs.includes('parser/pure_module'),
    ),
    true,
  )
  assert.equal(status.packets.length, 0)
})

test('template seed suggestions materialize into explicit packets with dependency checks', async () => {
  const repoRoot = await makeTempRepo()
  const app = new DexCliApp(repoRoot)
  await app.init()
  const projectId = `seed_materialization_${path.basename(repoRoot)}`

  const manifest = await app.initProject({
    projectId,
    projectType: 'software_project',
    phase: 'phase-1',
    milestone: 'milestone-1',
    rootDexOwner: 'ace',
    managerOwners: { backend: 'meitner', ui: 'plato' },
  })

  await app.extractMemory('/Users/kogaryu/dev/vox', manifest.projectId)

  await assert.rejects(() =>
    app.createHierarchyPacketFromSeed({
      projectId: manifest.projectId,
      seedRef: 'desktop_reader_session:manager.backend.desktop_reader_session',
    }),
  )

  const directive = await app.createHierarchyPacketFromSeed({
    projectId: manifest.projectId,
    seedRef: 'desktop_reader_session:directive.desktop_reader_session.architecture',
  })
  assert.equal(directive.kind, 'directive_packet')
  assert.equal(directive.seedTemplateId, 'desktop_reader_session')
  assert.equal(directive.seedSuggestionId, 'directive.desktop_reader_session.architecture')
  assert.equal(typeof directive.seedSignature, 'string')
  assert.deepEqual(directive.writeScope, [
    path.join('.project_os', 'root', 'project-brief.md'),
    path.join('.project_os', 'managers', 'backend.md'),
    path.join('.project_os', 'managers', 'ui.md'),
  ])

  await assert.rejects(() =>
    app.createHierarchyPacketFromSeed({
      projectId: manifest.projectId,
      seedRef: 'desktop_reader_session:directive.desktop_reader_session.architecture',
    }),
  )

  const manager = await app.createHierarchyPacketFromSeed({
    projectId: manifest.projectId,
    seedRef: 'desktop_reader_session:manager.backend.desktop_reader_session',
  })
  assert.equal(manager.kind, 'manager_packet')
  assert.equal(manager.parentPacketId, directive.id)
  assert.deepEqual(manager.writeScope, [])
  assert.equal(manager.grantedRefs.some((entry) => entry.includes('pure_module')), true)
  assert.equal(manager.grantedRefs.some((entry) => entry.endsWith('app/main_window.py')), true)

  const builder = await app.createHierarchyPacketFromSeed({
    projectId: manifest.projectId,
    seedRef: 'desktop_reader_session:builder.backend.session_persistence',
  })
  assert.equal(builder.kind, 'builder_packet')
  assert.equal(builder.parentPacketId, manager.id)
  assert.equal(builder.ownerRole, 'builder:session-state')
  assert.deepEqual(builder.writeScope, [])
  assert.equal(builder.grantedRefs.includes('session/state_machine'), true)
  assert.equal(builder.doneProof.some((entry) => entry.endsWith('test_playback_session.py')), true)

  const status = await app.projectStatus(manifest.projectId)
  assert.equal(
    status.seedDrift.some(
      (entry) =>
        entry.packetId === directive.id &&
        entry.suggestionId === 'directive.desktop_reader_session.architecture' &&
        entry.status === 'current',
    ),
    true,
  )
  assert.equal(
    status.seedMaterialization.some(
      (entry) =>
        entry.suggestionId === 'directive.desktop_reader_session.architecture' &&
        entry.state === 'materialized' &&
        entry.packetId === directive.id,
    ),
    true,
  )
  assert.equal(
    status.seedMaterialization.some(
      (entry) =>
        entry.suggestionId === 'manager.backend.desktop_reader_session' &&
        entry.state === 'materialized' &&
        entry.packetId === manager.id,
    ),
    true,
  )
  assert.equal(
    status.seedMaterialization.some(
      (entry) =>
        entry.suggestionId === 'manager.ui.desktop_reader_session' &&
        entry.state === 'ready',
    ),
    true,
  )
  assert.equal(
    status.seedMaterialization.some(
      (entry) =>
        entry.suggestionId === 'builder.ui.desktop_reader_window' &&
        entry.state === 'blocked' &&
        entry.missingDependencies.includes('manager.ui.desktop_reader_session') &&
        !entry.missingDependencies.includes('manager.backend.desktop_reader_session'),
      ),
      true,
    )
  const seedStatus = await fs.readFile(
    path.join(repoRoot, '.project_os', 'root', 'seed_status.md'),
    'utf8',
  )
  assert.equal(seedStatus.includes(`packet: ${directive.id}`), true)
  assert.equal(seedStatus.includes('manager.ui.desktop_reader_session'), true)
  assert.equal(seedStatus.includes('state: ready'), true)
  assert.equal(seedStatus.includes('builder.ui.desktop_reader_window'), true)
  assert.equal(seedStatus.includes('state: blocked'), true)
})

test('multi-dependency seed suggestions require all dependencies and record the full seed graph', async () => {
  const repoRoot = await makeTempRepo()
  const app = new DexCliApp(repoRoot)
  await app.init()

  const manifest = await app.initProject({
    projectId: `seed_multi_dep_${path.basename(repoRoot)}`,
    projectType: 'software_project',
    phase: 'phase-1',
    milestone: 'milestone-1',
    rootDexOwner: 'ace',
    managerOwners: { backend: 'meitner', ui: 'plato' },
  })

  await app.extractMemory('/Users/kogaryu/dev/vox', manifest.projectId)
  const directive = await app.createHierarchyPacketFromSeed({
    projectId: manifest.projectId,
    seedRef: 'desktop_reader_session:directive.desktop_reader_session.architecture',
  })
  const uiManager = await app.createHierarchyPacketFromSeed({
    projectId: manifest.projectId,
    seedRef: 'desktop_reader_session:manager.ui.desktop_reader_session',
  })

  await assert.rejects(() =>
    app.createHierarchyPacketFromSeed({
      projectId: manifest.projectId,
      seedRef: 'desktop_reader_session:builder.ui.desktop_reader_window',
    }),
  )

  const backendManager = await app.createHierarchyPacketFromSeed({
    projectId: manifest.projectId,
    seedRef: 'desktop_reader_session:manager.backend.desktop_reader_session',
  })
  const uiBuilder = await app.createHierarchyPacketFromSeed({
    projectId: manifest.projectId,
    seedRef: 'desktop_reader_session:builder.ui.desktop_reader_window',
  })

  assert.equal(uiManager.parentPacketId, directive.id)
  assert.equal(backendManager.parentPacketId, directive.id)
  assert.equal(uiBuilder.parentPacketId, uiManager.id)
  assert.deepEqual(uiBuilder.seedDependencySuggestionIds, [
    'manager.ui.desktop_reader_session',
    'manager.backend.desktop_reader_session',
  ])
  assert.deepEqual(uiBuilder.materializedSeedDependencyPacketIds, [uiManager.id, backendManager.id])

  const status = await app.projectStatus(manifest.projectId)
  assert.equal(
    status.seedDependencyBacklog.some(
      (entry) => entry.suggestionId === 'builder.ui.desktop_reader_window',
    ),
    false,
  )
  const review = status.seedDependencyReview.find((entry) => entry.packetId === uiBuilder.id)
  assert.equal(review?.runtimeParentSuggestionId, 'manager.ui.desktop_reader_session')
  assert.equal(review?.runtimeParentPacketId, uiManager.id)
  assert.deepEqual(review?.graphOnlyDependencySuggestionIds, ['manager.backend.desktop_reader_session'])
  assert.deepEqual(review?.graphOnlyDependencyPacketIds, [backendManager.id])

  const packetLedger = await fs.readFile(
    path.join(repoRoot, '.project_os', 'packets', `${uiBuilder.id}.md`),
    'utf8',
  )
  assert.equal(packetLedger.includes('runtime_seed_parent_suggestion: manager.ui.desktop_reader_session'), true)
  assert.equal(packetLedger.includes(`runtime_seed_parent_packet: ${uiManager.id}`), true)
  assert.equal(packetLedger.includes('graph_only_seed_dependencies: manager.backend.desktop_reader_session'), true)
  assert.equal(packetLedger.includes(`graph_only_materialized_seed_dependencies: ${backendManager.id}`), true)
  assert.equal(
    status.seedMaterialization.some(
      (entry) =>
        entry.suggestionId === 'builder.ui.desktop_reader_window' &&
        entry.state === 'materialized' &&
        entry.packetId === uiBuilder.id,
    ),
    true,
  )
})

test('project status reports stale seed packets when template seeds change', async () => {
  const repoRoot = await makeTempRepo()
  const app = new DexCliApp(repoRoot)
  await app.init()

  const manifest = await app.initProject({
    projectId: `seed_drift_${path.basename(repoRoot)}`,
    projectType: 'software_project',
    phase: 'phase-1',
    milestone: 'milestone-1',
    rootDexOwner: 'ace',
    managerOwners: { backend: 'meitner' },
  })

  await app.extractMemory('/Users/kogaryu/dev/vox', manifest.projectId)
  const directive = await app.createHierarchyPacketFromSeed({
    projectId: manifest.projectId,
    seedRef: 'desktop_reader_session:directive.desktop_reader_session.architecture',
  })

  const template = await app.hierarchyStore.loadTemplate('desktop_reader_session')
  template.proofRefs = [...template.proofRefs, 'tests/new_seed_proof.py']
  template.updatedAt = new Date().toISOString()
  await app.hierarchyStore.saveTemplate(template)

  const status = await app.projectStatus(manifest.projectId)
  const drift = status.seedDrift.find((entry) => entry.packetId === directive.id)
  const seedStatus = await fs.readFile(
    path.join(repoRoot, '.project_os', 'root', 'seed_status.md'),
    'utf8',
  )

  assert.equal(drift?.status, 'stale')
  assert.equal(drift?.storedSignature === drift?.currentSignature, false)
  assert.equal(seedStatus.includes(`- ${directive.id}`), true)
  assert.equal(seedStatus.includes('status: stale'), true)
})

test('rejected packets can restart with a later assignment attempt', async () => {
  await withStubKernel(async () => {
    const repoRoot = await makeTempRepo()
    const app = new DexCliApp(repoRoot)
    await app.init()

    const manifest = await app.initProject({
      projectId: 'demo_project',
      projectType: 'software_project',
      phase: 'phase-1',
      milestone: 'milestone-1',
      rootDexOwner: 'ace',
      managerOwners: { backend: 'meitner' },
    })

    const directive = await app.createHierarchyPacket({
      projectId: manifest.projectId,
      kind: 'directive_packet',
      ownerRole: 'root',
      domain: 'project',
      objective: 'Set the backend direction',
    })
    const manager = await app.createHierarchyPacket({
      projectId: manifest.projectId,
      kind: 'manager_packet',
      parentPacketId: directive.id,
      ownerRole: 'manager-backend',
      domain: 'backend',
      objective: 'Translate direction into backend work',
    })
    const builder = await app.createHierarchyPacket({
      projectId: manifest.projectId,
      kind: 'builder_packet',
      parentPacketId: manager.id,
      ownerRole: 'builder:worker-1',
      domain: 'backend',
      objective: 'Implement the backend slice',
      writeScope: ['src/example.ts'],
    })

    const firstStart = await app.startHierarchyPacket(builder.id)
    await app.runAgent('builder')
    const firstReport = await app.reportHierarchyPacket({
      packetId: builder.id,
      outcome: 'completed',
      summary: 'First attempt completed.',
      fromSession: true,
    })
    const rejected = await app.decideHierarchyPacket({
      packetId: builder.id,
      reportId: firstReport.report.id,
      deciderRole: 'manager-backend',
      decision: 'reject',
      summary: 'Reject and retry.',
    })
    assert.equal(rejected.packet.status, 'rejected')

    const secondStart = await app.startHierarchyPacket(builder.id)
    assert.equal(firstStart.assignment.attempt, 1)
    assert.equal(secondStart.assignment.attempt, 2)
    assert.equal(secondStart.packet.status, 'active')
  })
})
