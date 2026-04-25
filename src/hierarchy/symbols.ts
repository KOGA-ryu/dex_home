import path from 'node:path'

import { SymbolDefinition, SymbolExpansionResult, SymbolRegistry } from './types'

function buildRef(...parts: string[]): string {
  return path.join('/Users/kogaryu/dev', ...parts)
}

export const DEFAULT_SYMBOL_REGISTRY: SymbolRegistry = {
  version: 1,
  entries: {
    '#4b': {
      token: '#4b',
      family: 'ui',
      label: 'Forest Dark Moody',
      description:
        'Dense, moody operator shell styling with layered panels, moss-and-gold accents, and subdued motion.',
      traits: {
        family: 'forest',
        mood: 'dark',
        density: 'dense',
        contrast: 'medium_high',
        accent: 'moss_gold',
        layout: 'three_pane_operator_shell',
      },
      templateBindings: ['dense_operator_shell', 'forest_dark_moody'],
      promptRefs: [
        buildRef('build-protocol', 'skills', 'ui-build.md'),
        buildRef('codex-skills', 'methodology', 'plan-feature', 'SKILL.md'),
      ],
      exampleRefs: [
        buildRef('skynet', 'qt', 'qml', 'AppWindow.qml'),
        buildRef('skynet', 'docs', 'UI_SHELL_CONTRACT.md'),
      ],
    },
    '@2c': {
      token: '@2c',
      family: 'code',
      label: 'Desktop Orchestrator',
      description:
        'Desktop-app scaffold with a single orchestration surface, pure support modules, local persistence, and flow-first tests.',
      traits: {
        family: 'desktop_pyside_orchestrator',
        state_model: 'session_driven',
        persistence: 'file_backed_local',
        testing: ['flow_first', 'integration_edges'],
      },
      templateBindings: ['desktop_pyside_orchestrator', 'session_driven_scaffold'],
      promptRefs: [
        buildRef('build-protocol', 'skills', 'desktop-app-build.md'),
        buildRef('codex-skills', 'orchestration', 'build-feature-pipeline', 'SKILL.md'),
      ],
      exampleRefs: [
        buildRef('vox', 'app', 'main_window.py'),
        buildRef('vox', 'tests', 'test_main_window.py'),
      ],
    },
  },
}

const TOKEN_PATTERN = /\B([#@][a-z0-9](?:[a-z0-9._/-]*[a-z0-9])?)/gi

export function expandSymbol(
  token: string,
  registry: SymbolRegistry = DEFAULT_SYMBOL_REGISTRY,
): SymbolDefinition {
  const normalized = token.trim()
  const entry = registry.entries[normalized]
  if (!entry) {
    throw new Error(`Unknown symbol: ${normalized}`)
  }
  return entry
}

export function expandSymbolsInText(
  input: string,
  registry: SymbolRegistry = DEFAULT_SYMBOL_REGISTRY,
): SymbolExpansionResult {
  const invalidTokens = new Set<string>()
  const expanded = input.replace(TOKEN_PATTERN, (token) => {
    const entry = registry.entries[token]
    if (!entry) {
      invalidTokens.add(token)
      return `[INVALID ${token}]`
    }
    const anchor = entry.exampleRefs[0] ?? entry.promptRefs[0] ?? 'n/a'
    return `[${entry.family.toUpperCase()} ${entry.token} ${entry.label} @ ${anchor}]`
  })

  return {
    expanded,
    invalidTokens: [...invalidTokens].sort(),
  }
}
