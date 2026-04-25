import crypto from 'node:crypto'

import { MemoryRecord, SeededPacketSuggestion, SeededTemplatePlan, TemplateRecord, normalizeStrings } from './types'

function inferTestingShape(record: MemoryRecord): string[] {
  const testingShape = new Set<string>()

  if (record.tests.some((entry) => entry.endsWith('test_main_window.py'))) {
    testingShape.add('window_integration')
  }
  if (record.tests.some((entry) => entry.endsWith('test_playback_session.py'))) {
    testingShape.add('session_state_machine')
  }
  if (record.tests.some((entry) => entry.endsWith('test_reading_progress.py'))) {
    testingShape.add('file_backed_progress')
  }
  if (record.tests.some((entry) => entry.includes('test_study_'))) {
    testingShape.add('study_selection_flows')
  }

  return [...testingShape].sort()
}

export function normalizeTemplateRecord(record: TemplateRecord): TemplateRecord {
  return {
    ...record,
    moduleRoles: normalizeStrings(record.moduleRoles),
    flowBundle: normalizeStrings(record.flowBundle),
    testingShape: normalizeStrings(record.testingShape),
    uiTraits: normalizeStrings(record.uiTraits),
    exampleRefs: normalizeStrings(record.exampleRefs),
    proofRefs: normalizeStrings(record.proofRefs),
    sourceMemoryProjects: normalizeStrings(record.sourceMemoryProjects),
  }
}

function inferProofRefs(record: MemoryRecord): string[] {
  return record.tests.filter((entry) =>
    [
      'test_main_window.py',
      'test_playback_session.py',
      'test_reading_progress.py',
      'test_study_library.py',
    ].some((suffix) => entry.endsWith(suffix)),
  )
}

export function deriveTemplateRecords(record: MemoryRecord): TemplateRecord[] {
  const matchesDesktopReaderSession =
    record.projectId === 'vox' ||
    (record.projectType === 'desktop_app' &&
      record.architecture.pattern === 'desktop_reader_session' &&
      record.flows.includes('sentence_playback'))

  if (!matchesDesktopReaderSession) {
    return []
  }

  return [
    normalizeTemplateRecord({
      templateId: 'desktop_reader_session',
      name: 'Desktop Reader Session',
      projectType: record.projectType,
      architecturePattern: record.architecture.pattern,
      summary:
        'Single-window PySide reader with pure parsing/session modules, local progress persistence, a platform speech adapter, and flow-first desktop tests.',
      moduleRoles: record.architecture.moduleRoles,
      flowBundle: record.flows,
      testingShape: inferTestingShape(record),
      uiTraits: record.uiTraits,
      exampleRefs: record.exampleRefs,
      proofRefs: inferProofRefs(record),
      sourceMemoryProjects: [record.projectId],
      createdAt: record.createdAt,
      updatedAt: record.createdAt,
    }),
  ]
}

export function summarizeTemplateRecord(record: TemplateRecord): string {
  return [
    `template=${record.templateId}`,
    `projectType=${record.projectType}`,
    `pattern=${record.architecturePattern}`,
    `flows=${record.flowBundle.length}`,
    `tests=${record.testingShape.length}`,
    `examples=${record.exampleRefs.length}`,
  ].join(' ')
}

export function deriveSeededTemplatePlan(template: TemplateRecord): SeededTemplatePlan {
  if (template.templateId !== 'desktop_reader_session') {
    return {
      templateId: template.templateId,
      summary: template.summary,
      affectedManagerDomains: [],
      starterPacketSuggestions: [],
      exampleRefs: template.exampleRefs,
      proofRefs: template.proofRefs,
      rootGuidance: [],
      operatingModelNotes: [],
      managerGuidance: {},
    }
  }

  return {
    templateId: template.templateId,
    summary:
      'Seed a single-window desktop reader plan with clear orchestration/UI boundaries, pure support modules, local persistence, and flow-first test proof.',
    affectedManagerDomains: ['backend', 'ui'],
    starterPacketSuggestions: [
      {
        suggestionId: 'directive.desktop_reader_session.architecture',
        dependsOn: [],
        kind: 'directive_packet',
        recommendedOwnerRoleKind: 'root',
        recommendedOwnerRole: 'root',
        domain: 'project',
        objective:
          'Lock the single-window desktop reader architecture and the split between orchestration, pure support modules, persistence, and platform adapters.',
        suggestedWriteScopeRefs: [
          '.project_os/root/project-brief.md',
          '.project_os/managers/backend.md',
          '.project_os/managers/ui.md',
        ],
        suggestedContextRefs: [],
        doneProofRefs: template.proofRefs,
        nonGoals: ['No automatic packet creation', 'No UI polish or packaging work'],
      },
      {
        suggestionId: 'manager.ui.desktop_reader_session',
        dependsOn: ['directive.desktop_reader_session.architecture'],
        kind: 'manager_packet',
        recommendedOwnerRoleKind: 'manager',
        recommendedOwnerRole: 'manager-ui',
        domain: 'ui',
        objective:
          'Translate the reader template into a bounded UI packet chain for the orchestration surface, transport controls, and active reading state presentation.',
        suggestedWriteScopeRefs: [],
        suggestedContextRefs: ['ui/orchestration_surface', 'ui/transport_controls', 'tests/window_integration'],
        doneProofRefs: template.proofRefs.filter((entry) => entry.endsWith('test_main_window.py')),
        nonGoals: ['No persistence or parser logic in UI packets'],
      },
      {
        suggestionId: 'builder.ui.desktop_reader_window',
        dependsOn: ['manager.ui.desktop_reader_session', 'manager.backend.desktop_reader_session'],
        kind: 'builder_packet',
        recommendedOwnerRoleKind: 'builder',
        recommendedOwnerRole: 'builder:ui-window',
        domain: 'ui',
        objective:
          'Build the single orchestration window and keep active sentence highlighting, selection loading, and transport behavior inside the UI shell only.',
        suggestedWriteScopeRefs: [],
        suggestedContextRefs: ['ui/orchestration_surface', 'ui/highlight_state', 'tests/window_integration'],
        doneProofRefs: template.proofRefs.filter((entry) => entry.endsWith('test_main_window.py')),
        nonGoals: ['No session-state machine changes', 'No persistence model changes'],
      },
      {
        suggestionId: 'manager.backend.desktop_reader_session',
        dependsOn: ['directive.desktop_reader_session.architecture'],
        kind: 'manager_packet',
        recommendedOwnerRoleKind: 'manager',
        recommendedOwnerRole: 'manager-backend',
        domain: 'backend',
        objective:
          'Translate the reader template into bounded backend packets for parsing, playback session state, and local progress persistence.',
        suggestedWriteScopeRefs: [],
        suggestedContextRefs: ['parser/pure_module', 'session/state_machine', 'progress/local_persistence'],
        doneProofRefs: template.proofRefs.filter(
          (entry) =>
            entry.endsWith('test_playback_session.py') || entry.endsWith('test_reading_progress.py'),
        ),
        nonGoals: ['No Qt widget work', 'No speech-engine UI coupling'],
      },
      {
        suggestionId: 'builder.backend.session_persistence',
        dependsOn: ['manager.backend.desktop_reader_session'],
        kind: 'builder_packet',
        recommendedOwnerRoleKind: 'builder',
        recommendedOwnerRole: 'builder:session-state',
        domain: 'backend',
        objective:
          'Implement or tighten the pure playback session and local progress persistence so resume/restore behavior stays outside the orchestration window.',
        suggestedWriteScopeRefs: [],
        suggestedContextRefs: ['session/state_machine', 'progress/local_persistence', 'tests/session_state_machine'],
        doneProofRefs: template.proofRefs.filter(
          (entry) =>
            entry.endsWith('test_playback_session.py') || entry.endsWith('test_reading_progress.py'),
        ),
        nonGoals: ['No layout or transport-control work', 'No platform speech adapter changes'],
      },
    ],
    exampleRefs: template.exampleRefs,
    proofRefs: template.proofRefs,
    rootGuidance: [
      'Use the template to enforce the split between one orchestration surface and pure support modules before any implementation packets are opened.',
      'Keep packet creation manual: the template only suggests the first bounded chain.',
    ],
    operatingModelNotes: [
      'Create packets from the suggested chain instead of starting with broad builder work.',
      'Keep UI orchestration, session state, persistence, and platform adapters in separate packets and proofs.',
    ],
    managerGuidance: {
      ui: [
        'Keep one orchestration surface responsible for transport controls, selection loading, and active reading state.',
        'Delegate parsing, session progression, and persistence to support modules rather than embedding that logic in widgets.',
      ],
      backend: [
        'Keep parsing, playback session state, and progress persistence pure and independently testable.',
        'Treat the platform speech adapter as a boundary, not as a place to hide session or UI state.',
      ],
    },
  }
}

export interface MaterializedSeedPacketShape {
  kind: SeededPacketSuggestion['kind']
  ownerRole: string
  domain: string
  objective: string
  writeScope: string[]
  grantedRefs: string[]
  doneProof: string[]
  nonGoals: string[]
}

export function materializeSeedPacketShape(
  plan: SeededTemplatePlan,
  suggestion: SeededPacketSuggestion,
): MaterializedSeedPacketShape {
  return {
    kind: suggestion.kind,
    ownerRole: suggestion.recommendedOwnerRole,
    domain: suggestion.domain,
    objective: suggestion.objective,
    writeScope: normalizeStrings(suggestion.suggestedWriteScopeRefs),
    grantedRefs: normalizeStrings([...plan.exampleRefs, ...suggestion.suggestedContextRefs]),
    doneProof: normalizeStrings(suggestion.doneProofRefs),
    nonGoals: normalizeStrings(suggestion.nonGoals),
  }
}

export function computeSeedPacketSignature(
  plan: SeededTemplatePlan,
  suggestion: SeededPacketSuggestion,
): string {
  const payload = {
    templateId: plan.templateId,
    suggestionId: suggestion.suggestionId,
    dependsOn: normalizeStrings(suggestion.dependsOn),
    ...materializeSeedPacketShape(plan, suggestion),
  }
  const digest = crypto.createHash('sha256').update(JSON.stringify(payload)).digest('hex').slice(0, 16)
  return `seed_${digest}`
}

export function findSeededPacketSuggestion(
  plans: SeededTemplatePlan[],
  templateId: string,
  suggestionId: string,
): { plan: SeededTemplatePlan; suggestion: SeededPacketSuggestion } {
  const plan = plans.find((entry) => entry.templateId === templateId)
  if (!plan) {
    throw new Error(`Unknown template seed: ${templateId}`)
  }
  const suggestion = plan.starterPacketSuggestions.find((entry) => entry.suggestionId === suggestionId)
  if (!suggestion) {
    throw new Error(`Unknown packet seed suggestion: ${templateId}:${suggestionId}`)
  }
  return { plan, suggestion }
}
