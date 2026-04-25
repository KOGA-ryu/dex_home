import assert from 'node:assert/strict'
import path from 'node:path'
import test from 'node:test'

import { extractMemoryRecord } from '../hierarchy/extractor'
import { computeSeedPacketSignature, deriveSeededTemplatePlan, deriveTemplateRecords } from '../hierarchy/templates'
import { expandSymbol, expandSymbolsInText } from '../hierarchy/symbols'

test('symbol registry expands explicit UI and code symbols', () => {
  const uiSymbol = expandSymbol('#4b')
  const codeSymbol = expandSymbol('@2c')

  assert.equal(uiSymbol.label, 'Forest Dark Moody')
  assert.equal(uiSymbol.family, 'ui')
  assert.equal(codeSymbol.label, 'Desktop Orchestrator')
  assert.equal(codeSymbol.family, 'code')
})

test('symbol text expansion reports invalid tokens without inventing replacements', () => {
  const result = expandSymbolsInText('Use #4b with @2c, but reject #missing.')

  assert.equal(
    result.expanded.includes('[UI #4b Forest Dark Moody @ /Users/kogaryu/dev/skynet/qt/qml/AppWindow.qml]'),
    true,
  )
  assert.equal(
    result.expanded.includes('[CODE @2c Desktop Orchestrator @ /Users/kogaryu/dev/vox/app/main_window.py]'),
    true,
  )
  assert.deepEqual(result.invalidTokens, ['#missing'])
})

test('vox extraction is deterministic and keeps a bounded structured memory record', async () => {
  const repoRoot = '/Users/kogaryu/dev/vox'

  const first = await extractMemoryRecord(repoRoot)
  const second = await extractMemoryRecord(repoRoot)

  assert.deepEqual({ ...second, createdAt: 'stable' }, { ...first, createdAt: 'stable' })
  assert.equal(first.projectId, 'vox')
  assert.equal(first.sourceRepoRoot, path.resolve(repoRoot))
  assert.equal(first.projectType, 'desktop_app')
  assert.equal(first.architecture.pattern, 'desktop_reader_session')
  assert.deepEqual(
    first.architecture.moduleRoles,
    [
      'main_window:ui_orchestration',
      'parser:pure_text_parser',
      'playback_session:sentence_state_machine',
      'reading_progress:local_persistence',
      'speech_engine:platform_adapter',
      'study_library:corpus_loader',
    ],
  )
  assert.deepEqual(first.linkedTemplateIds, ['desktop_reader_session'])
  assert.equal(first.flows.includes('startup_restore'), true)
  assert.equal(first.flows.includes('study_selection_load'), true)
  assert.equal(first.flows.includes('sentence_playback'), true)
  assert.equal(first.tests.some((entry) => entry.endsWith('test_main_window.py')), true)
  assert.equal(first.uiTraits.includes('pyside_desktop'), true)
  assert.equal(first.failureModes.includes('platform_specific_runtime'), true)
  assert.equal(first.failureModes.includes('restore_without_autoplay'), true)
  assert.equal(first.exampleRefs.some((entry) => entry.endsWith('app/main_window.py')), true)
  assert.equal(first.exampleRefs.some((entry) => entry.endsWith('app/playback_session.py')), true)

  assert.equal(first.architecture.summary.length < 180, true)
  assert.equal(first.architecture.summary.includes('class MainWindow'), false)
})

test('vox memory derives a bounded named template record', async () => {
  const record = await extractMemoryRecord('/Users/kogaryu/dev/vox')
  const templates = deriveTemplateRecords(record)

  assert.equal(templates.length, 1)
  assert.equal(templates[0].templateId, 'desktop_reader_session')
  assert.equal(templates[0].name, 'Desktop Reader Session')
  assert.equal(templates[0].architecturePattern, record.architecture.pattern)
  assert.equal(templates[0].flowBundle.includes('sentence_playback'), true)
  assert.equal(templates[0].testingShape.includes('window_integration'), true)
  assert.equal(templates[0].proofRefs.some((entry) => entry.endsWith('test_main_window.py')), true)
  assert.equal(templates[0].sourceMemoryProjects.includes('vox'), true)
  assert.equal(templates[0].summary.includes('Single-window PySide reader'), true)
})

test('desktop_reader_session derives stable starter packet suggestions and manager guidance', async () => {
  const record = await extractMemoryRecord('/Users/kogaryu/dev/vox')
  const template = deriveTemplateRecords(record)[0]
  const seed = deriveSeededTemplatePlan(template)
  const directive = seed.starterPacketSuggestions.find(
    (entry) => entry.suggestionId === 'directive.desktop_reader_session.architecture',
  )
  const backendManager = seed.starterPacketSuggestions.find(
    (entry) => entry.suggestionId === 'manager.backend.desktop_reader_session',
  )

  assert.equal(seed.templateId, 'desktop_reader_session')
  assert.deepEqual(seed.affectedManagerDomains, ['backend', 'ui'])
  assert.equal(seed.starterPacketSuggestions.length, 5)
  assert.equal(seed.starterPacketSuggestions[0].kind, 'directive_packet')
  assert.equal(seed.starterPacketSuggestions.some((entry) => entry.kind === 'builder_packet'), true)
  assert.deepEqual(directive?.suggestedWriteScopeRefs, [
    path.join('.project_os', 'root', 'project-brief.md'),
    path.join('.project_os', 'managers', 'backend.md'),
    path.join('.project_os', 'managers', 'ui.md'),
  ])
  assert.deepEqual(directive?.suggestedContextRefs, [])
  assert.deepEqual(backendManager?.suggestedWriteScopeRefs, [])
  assert.equal(backendManager?.suggestedContextRefs.includes('parser/pure_module'), true)
  assert.deepEqual(
    seed.starterPacketSuggestions.find((entry) => entry.suggestionId === 'builder.ui.desktop_reader_window')
      ?.dependsOn,
    ['manager.ui.desktop_reader_session', 'manager.backend.desktop_reader_session'],
  )
  assert.equal(
    seed.starterPacketSuggestions.every(
      (entry) =>
        !entry.suggestedWriteScopeRefs.some((ref) => ref.includes('pure_module') || ref.includes('state_machine')),
    ),
    true,
  )
  assert.equal(seed.managerGuidance.backend?.length, 2)
  assert.equal(seed.managerGuidance.ui?.length, 2)
  assert.equal(seed.proofRefs.some((entry) => entry.endsWith('test_playback_session.py')), true)
  assert.equal('status' in seed.starterPacketSuggestions[0], false)
})

test('seed packet signatures are deterministic for the same template suggestion', async () => {
  const record = await extractMemoryRecord('/Users/kogaryu/dev/vox')
  const template = deriveTemplateRecords(record)[0]
  const seed = deriveSeededTemplatePlan(template)
  const suggestion = seed.starterPacketSuggestions.find(
    (entry) => entry.suggestionId === 'builder.backend.session_persistence',
  )

  assert.equal(!!suggestion, true)
  assert.equal(computeSeedPacketSignature(seed, suggestion!), computeSeedPacketSignature(seed, suggestion!))
  assert.equal(computeSeedPacketSignature(seed, suggestion!).startsWith('seed_'), true)
})
