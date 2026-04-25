import assert from 'node:assert/strict'
import fs from 'node:fs/promises'
import os from 'node:os'
import path from 'node:path'
import test from 'node:test'

import {
  assertCanStartPacket,
  createCompletionReport,
  createPacketAssignment,
  createPacketDecision,
  createProjectManifest,
  createWorkPacket,
  nextAssignmentAttempt,
  resolvePacketDecisionRole,
  resolvePacketStatusFromDecision,
} from '../hierarchy/project'
import { extractMemoryRecord } from '../hierarchy/extractor'
import { deriveTemplateRecords } from '../hierarchy/templates'
import { HierarchyStore } from '../hierarchy/store'
import { assertValidPacketParent, mapHierarchyRoleToExecutionRole } from '../hierarchy/types'

async function makeTempRoots(): Promise<{ repoRoot: string; dexHomeRoot: string }> {
  const repoRoot = await fs.mkdtemp(path.join(os.tmpdir(), 'dex-hierarchy-repo-'))
  const dexHomeRoot = await fs.mkdtemp(path.join(os.tmpdir(), 'dex-hierarchy-home-'))
  await fs.mkdir(path.join(repoRoot, 'src'), { recursive: true })
  await fs.writeFile(path.join(repoRoot, 'src', 'main.ts'), 'export const ready = true\n', 'utf8')
  return { repoRoot, dexHomeRoot }
}

test('project scaffold creates local .project_os files and a global project catalog entry', async () => {
  const { repoRoot, dexHomeRoot } = await makeTempRoots()
  const store = new HierarchyStore(repoRoot, dexHomeRoot)
  const manifest = createProjectManifest({
    projectId: 'project_test',
    repoRoot,
    projectType: 'software_project',
    phase: 'phase-0',
    milestone: 'milestone-1',
    rootDexOwner: 'root-dex',
    managerOwners: { backend: 'meitner', ui: 'plato' },
    selectedSymbols: { ui: '#4b', code: '@2c' },
  })

  await store.saveProject(manifest)
  await store.writeScaffoldFiles(manifest)

  const loaded = await store.loadProjectByRepoRoot()
  const catalog = await store.loadGlobalCatalog()

  assert.equal(loaded.projectId, 'project_test')
  assert.equal(catalog.some((entry) => entry.projectId === 'project_test'), true)
  await fs.access(path.join(repoRoot, '.project_os', 'root', 'project_manifest.yaml'))
  await fs.access(path.join(repoRoot, '.project_os', 'managers', 'backend.md'))
  await fs.access(path.join(repoRoot, '.project_os', 'symbols', 'ui_symbols.yaml'))
  await fs.access(path.join(repoRoot, '.project_os', 'templates', 'selected_templates.md'))
})

test('selecting vox memory mirrors linked template records into the local project os', async () => {
  const { repoRoot, dexHomeRoot } = await makeTempRoots()
  const store = new HierarchyStore(repoRoot, dexHomeRoot)
  const manifest = createProjectManifest({
    projectId: 'project_test',
    repoRoot,
    projectType: 'software_project',
    phase: 'phase-0',
    milestone: 'milestone-1',
    rootDexOwner: 'root-dex',
    managerOwners: { backend: 'meitner' },
    selectedSymbols: { code: '@2c' },
  })

  await store.saveProject(manifest)
  await store.writeScaffoldFiles(manifest)

  const memory = await extractMemoryRecord('/Users/kogaryu/dev/vox')
  const templates = deriveTemplateRecords(memory)
  await store.saveMemory(memory)
  await Promise.all(templates.map((template) => store.saveTemplate(template)))
  await store.selectMemoryForProject(manifest.projectId, memory.projectId)

  const mirroredTemplate = JSON.parse(
    await fs.readFile(
      path.join(repoRoot, '.project_os', 'templates', 'desktop_reader_session.json'),
      'utf8',
    ),
  ) as { templateId: string }
  const selectedTemplates = await fs.readFile(
    path.join(repoRoot, '.project_os', 'templates', 'selected_templates.md'),
    'utf8',
  )
  const seedStatus = await fs.readFile(
    path.join(repoRoot, '.project_os', 'root', 'seed_status.md'),
    'utf8',
  )
  const projectBrief = await fs.readFile(
    path.join(repoRoot, '.project_os', 'docs', 'project-brief.md'),
    'utf8',
  )
  const operatingModel = await fs.readFile(
    path.join(repoRoot, '.project_os', 'docs', 'operating-model.md'),
    'utf8',
  )
  const backendManager = await fs.readFile(
    path.join(repoRoot, '.project_os', 'managers', 'backend.md'),
    'utf8',
  )
  const uiManager = await fs.readFile(
    path.join(repoRoot, '.project_os', 'managers', 'ui.md'),
    'utf8',
  )
  const dataManager = await fs.readFile(
    path.join(repoRoot, '.project_os', 'managers', 'data.md'),
    'utf8',
  )
  const templateMarkdown = await fs.readFile(
    path.join(repoRoot, '.project_os', 'templates', 'desktop_reader_session.md'),
    'utf8',
  )

  assert.equal(mirroredTemplate.templateId, 'desktop_reader_session')
  assert.equal(selectedTemplates.includes('Desktop Reader Session'), true)
  assert.equal(selectedTemplates.includes('source_memory: vox'), true)
  assert.equal(seedStatus.includes('directive.desktop_reader_session.architecture'), true)
  assert.equal(seedStatus.includes('state: ready'), true)
  assert.equal(seedStatus.includes('builder.ui.desktop_reader_window'), true)
  assert.equal(seedStatus.includes('state: blocked'), true)
  assert.equal(projectBrief.includes('desktop_reader_session'), true)
  assert.equal(operatingModel.includes('Template-Seeding Notes'), true)
  assert.equal(backendManager.includes('Template Guidance'), true)
  assert.equal(backendManager.includes('write_scope: none'), true)
  assert.equal(backendManager.includes('context: parser/pure_module, session/state_machine, progress/local_persistence'), true)
  assert.equal(uiManager.includes('Template Guidance'), true)
  assert.equal(uiManager.includes('runtime_parent_dependency: manager.ui.desktop_reader_session'), true)
  assert.equal(uiManager.includes('graph_only_prereqs: manager.backend.desktop_reader_session'), true)
  assert.equal(dataManager.includes('## Template Guidance\n- none'), true)
  assert.equal(templateMarkdown.includes('write_scope: .project_os/root/project-brief.md, .project_os/managers/backend.md, .project_os/managers/ui.md'), true)
  assert.equal(templateMarkdown.includes('context: parser/pure_module, session/state_machine, progress/local_persistence'), true)
  assert.equal(templateMarkdown.includes('runtime_parent_dependency: manager.ui.desktop_reader_session'), true)
  assert.equal(templateMarkdown.includes('graph_only_prereqs: manager.backend.desktop_reader_session'), true)
})

test('packet lineage only allows directive -> manager -> builder chaining', () => {
  const manifest = createProjectManifest({
    projectId: 'project_test',
    repoRoot: '/tmp/project_test',
    projectType: 'software_project',
    phase: 'phase-0',
    milestone: 'milestone-1',
    rootDexOwner: 'root-dex',
    managerOwners: { backend: 'meitner' },
    selectedSymbols: {},
  })

  const directive = createWorkPacket(manifest, {
    projectId: manifest.projectId,
    kind: 'directive_packet',
    ownerRole: 'root',
    domain: 'project',
    objective: 'Define the next packet family.',
  })
  const manager = createWorkPacket(
    manifest,
    {
      projectId: manifest.projectId,
      kind: 'manager_packet',
      ownerRole: 'manager-backend',
      domain: 'backend',
      objective: 'Translate the directive into backend work.',
    },
    directive,
  )
  const builder = createWorkPacket(
    manifest,
    {
      projectId: manifest.projectId,
      kind: 'builder_packet',
      ownerRole: 'builder:worker-1',
      domain: 'backend',
      objective: 'Implement the concrete backend task.',
    },
    manager,
  )

  assert.equal(directive.kind, 'directive_packet')
  assert.equal(directive.status, 'ready')
  assert.equal(manager.parentPacketId, directive.id)
  assert.equal(builder.parentPacketId, manager.id)
  assert.equal(mapHierarchyRoleToExecutionRole('root'), 'organizer')
  assert.equal(mapHierarchyRoleToExecutionRole('specialist_builder'), 'builder')

  assert.throws(() =>
    assertValidPacketParent('builder_packet', directive, manifest.projectId),
  )
})

test('assignments enforce one active attempt and decisions resolve the final packet state', () => {
  const manifest = createProjectManifest({
    projectId: 'project_test',
    repoRoot: '/tmp/project_test',
    projectType: 'software_project',
    phase: 'phase-0',
    milestone: 'milestone-1',
    rootDexOwner: 'root-dex',
    managerOwners: { backend: 'meitner' },
    selectedSymbols: {},
  })

  const directive = createWorkPacket(manifest, {
    projectId: manifest.projectId,
    kind: 'directive_packet',
    ownerRole: 'root',
    domain: 'project',
    objective: 'Define the work.',
  })
  const manager = createWorkPacket(
    manifest,
    {
      projectId: manifest.projectId,
      kind: 'manager_packet',
      ownerRole: 'manager-backend',
      domain: 'backend',
      objective: 'Translate the directive.',
    },
    directive,
  )
  const builder = createWorkPacket(
    manifest,
    {
      projectId: manifest.projectId,
      kind: 'builder_packet',
      ownerRole: 'builder:worker-1',
      domain: 'backend',
      objective: 'Implement the backend task.',
    },
    manager,
  )

  const first = createPacketAssignment({ packet: builder, sessionId: 'session-1', attempt: 1 })
  assert.equal(first.status, 'active')
  assert.equal(nextAssignmentAttempt([first]), 2)
  assert.throws(() => assertCanStartPacket({ ...builder, status: 'active' }, [first]))
  assert.equal(resolvePacketDecisionRole(manifest, builder, manager), 'manager-backend')
  assert.equal(resolvePacketDecisionRole(manifest, manager, directive), 'root')

  const report = createCompletionReport({
    packetId: builder.id,
    assignmentId: first.id,
    attempt: 1,
    outcome: 'completed',
    summary: 'Builder packet completed cleanly.',
  })
  const acceptedDecision = createPacketDecision({
    packetId: builder.id,
    reportId: report.id,
    assignmentId: first.id,
    decision: 'accept',
    decidedByRole: 'manager-backend',
    summary: 'Accept the builder output.',
  })
  assert.equal(resolvePacketStatusFromDecision(report.outcome, acceptedDecision.decision), 'accepted')

  const rejectedDecision = createPacketDecision({
    packetId: builder.id,
    reportId: report.id,
    assignmentId: first.id,
    decision: 'reject',
    decidedByRole: 'manager-backend',
    summary: 'Reject the builder output.',
  })
  assert.equal(resolvePacketStatusFromDecision(report.outcome, rejectedDecision.decision), 'rejected')
  assert.equal(
    resolvePacketStatusFromDecision('blocked', acceptedDecision.decision),
    'blocked',
  )
})

test('completion report validation requires packet id, assignment id, attempt, and summary', () => {
  const report = createCompletionReport({
    packetId: 'packet-123',
    assignmentId: 'assignment-123',
    attempt: 1,
    outcome: 'completed',
    filesChanged: ['src/main.ts'],
    proofRefs: ['tests:unit'],
    risks: ['follow up on docs'],
    summary: 'Builder packet completed cleanly.',
  })

  assert.equal(report.packetId, 'packet-123')
  assert.equal(report.assignmentId, 'assignment-123')
  assert.equal(report.attempt, 1)
  assert.deepEqual(report.filesChanged, ['src/main.ts'])
  assert.deepEqual(report.proofRefs, ['tests:unit'])
  assert.throws(() =>
    createCompletionReport({
      packetId: '',
      assignmentId: '',
      attempt: 0,
      outcome: 'completed',
      summary: '',
    }),
  )
})
