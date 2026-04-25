import fs from 'node:fs/promises'
import path from 'node:path'

import { normalizeMemoryRecord } from './memory'
import { deriveTemplateRecords } from './templates'
import { MemoryRecord } from './types'

async function exists(targetPath: string): Promise<boolean> {
  try {
    await fs.access(targetPath)
    return true
  } catch {
    return false
  }
}

async function readIfExists(filePath: string): Promise<string> {
  try {
    return await fs.readFile(filePath, 'utf8')
  } catch (error) {
    if ((error as { code?: string }).code === 'ENOENT') {
      return ''
    }
    throw error
  }
}

async function listFiles(dirPath: string, extension: string): Promise<string[]> {
  if (!(await exists(dirPath))) {
    return []
  }
  const names = await fs.readdir(dirPath)
  return names
    .filter((name) => name.endsWith(extension))
    .map((name) => path.join(dirPath, name))
    .sort()
}

function inferProjectType(repoRoot: string, readme: string): string {
  const lower = readme.toLowerCase()
  if (lower.includes('pyside6') || lower.includes('desktop app')) {
    return 'desktop_app'
  }
  if (repoRoot.toLowerCase().includes('qt')) {
    return 'desktop_app'
  }
  return 'software_project'
}

function inferArchitecturePattern(readme: string, progress: string): string {
  const combined = `${readme}\n${progress}`.toLowerCase()
  if (combined.includes('study-library') || combined.includes('study library')) {
    return 'desktop_reader_session'
  }
  if (combined.includes('pyside6') && combined.includes('orchestration')) {
    return 'desktop_pyside_orchestrator'
  }
  return 'repo_scaffold'
}

function inferFlows(readme: string, progress: string, tests: string[]): string[] {
  const lower = `${readme}\n${progress}`.toLowerCase()
  const flows = new Set<string>()

  if (lower.includes('startup restore')) {
    flows.add('startup_restore')
  }
  if (lower.includes('book picker') || lower.includes('chapter picker')) {
    flows.add('study_selection_load')
  }
  if (lower.includes('sentence-level progress') || lower.includes('saved progress')) {
    flows.add('progress_resume')
  }
  if (lower.includes('sentence-by-sentence playback')) {
    flows.add('sentence_playback')
  }
  if (lower.includes('automatic advance when a sentence finishes')) {
    flows.add('auto_advance')
  }
  if (tests.some((file) => file.endsWith('test_main_window.py'))) {
    flows.add('window_integration_smoke')
  }

  return [...flows].sort()
}

function inferUiTraits(readme: string, progress: string): string[] {
  const lower = `${readme}\n${progress}`.toLowerCase()
  const traits = new Set<string>()

  if (lower.includes('pyside6')) {
    traits.add('pyside_desktop')
  }
  if (lower.includes('book picker') || lower.includes('chapter picker')) {
    traits.add('selection_driven')
  }
  if (lower.includes('play') && lower.includes('pause') && lower.includes('stop')) {
    traits.add('transport_controls')
  }
  if (lower.includes('highlight')) {
    traits.add('active_highlight')
  }

  return [...traits].sort()
}

function inferFailureModes(progress: string, readme: string): string[] {
  const lower = `${readme}\n${progress}`.toLowerCase()
  const failures = new Set<string>()

  if (lower.includes('no text')) {
    failures.add('empty_text_guard')
  }
  if (lower.includes('invalid study selection')) {
    failures.add('invalid_selection_guard')
  }
  if (lower.includes('without autoplay')) {
    failures.add('restore_without_autoplay')
  }
  if (lower.includes('macos-specific')) {
    failures.add('platform_specific_runtime')
  }

  return [...failures].sort()
}

export async function extractMemoryRecord(sourceRepoRoot: string): Promise<MemoryRecord> {
  const repoRoot = path.resolve(sourceRepoRoot)
  const projectId = path.basename(repoRoot)
  const readmePath = path.join(repoRoot, 'README.md')
  const progressPath = path.join(repoRoot, 'docs', 'progress.md')
  const testsDir = path.join(repoRoot, 'tests')

  const [readme, progress, testFiles] = await Promise.all([
    readIfExists(readmePath),
    readIfExists(progressPath),
    listFiles(testsDir, '.py'),
  ])

  const candidateExampleRefs = [
    path.join(repoRoot, 'app', 'main_window.py'),
    path.join(repoRoot, 'app', 'playback_session.py'),
    path.join(repoRoot, 'app', 'study_library.py'),
    path.join(repoRoot, 'tests', 'test_main_window.py'),
    path.join(repoRoot, 'tests', 'test_playback_session.py'),
  ]

  const exampleRefs = (
    await Promise.all(
      candidateExampleRefs.map(async (filePath) => ((await exists(filePath)) ? filePath : undefined)),
    )
  ).filter((entry): entry is string => Boolean(entry))

  const contractRefs = [readmePath]
  if (progress) {
    contractRefs.push(progressPath)
  }

  const record: MemoryRecord = {
    projectId,
    sourceRepoRoot: repoRoot,
    projectType: inferProjectType(repoRoot, readme),
    architecture: {
      pattern: inferArchitecturePattern(readme, progress),
      summary:
        'Single-window desktop reader with pure support modules, file-backed progress, a platform speech adapter, and flow-first tests.',
      moduleRoles: [
        'main_window:ui_orchestration',
        'parser:pure_text_parser',
        'playback_session:sentence_state_machine',
        'reading_progress:local_persistence',
        'speech_engine:platform_adapter',
        'study_library:corpus_loader',
      ],
    },
    flows: inferFlows(readme, progress, testFiles),
    tests: testFiles,
    uiTraits: inferUiTraits(readme, progress),
    failureModes: inferFailureModes(progress, readme),
    contractRefs,
    exampleRefs,
    linkedTemplateIds: [],
    createdAt: new Date().toISOString(),
  }

  const templates = deriveTemplateRecords(normalizeMemoryRecord(record))
  return normalizeMemoryRecord({
    ...record,
    linkedTemplateIds: templates.map((entry) => entry.templateId),
  })
}
