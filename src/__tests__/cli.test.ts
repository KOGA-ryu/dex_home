import assert from 'node:assert/strict'
import fs from 'node:fs/promises'
import os from 'node:os'
import path from 'node:path'
import test from 'node:test'

import { run } from '../cli/main'

async function makeTempRepo(): Promise<string> {
  const root = await fs.mkdtemp(path.join(os.tmpdir(), 'dex-home-cli-test-'))
  await fs.mkdir(path.join(root, 'src'), { recursive: true })
  await fs.writeFile(path.join(root, 'src', 'example.ts'), 'export const value = 1\n', 'utf8')
  return root
}

test('CLI session new emits JSON payload', async () => {
  const previous = process.env.DEX_LOCAL_MODEL_MODE
  process.env.DEX_LOCAL_MODEL_MODE = 'stub'
  const repoRoot = await makeTempRepo()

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
    const code = await run([
      'session',
      'new',
      '--mode',
      'explore',
      '--objective',
      'cli smoke',
      '--repo-root',
      repoRoot,
      '--json',
    ])

    assert.equal(code, 0)
    assert.equal(errors.length, 0)
    const payload = JSON.parse(logs.join('\n')) as { mode: string; objective: string }
    assert.equal(payload.mode, 'explore')
    assert.equal(payload.objective, 'cli smoke')
  } finally {
    console.log = originalLog
    console.error = originalError
    if (previous === undefined) {
      delete process.env.DEX_LOCAL_MODEL_MODE
    } else {
      process.env.DEX_LOCAL_MODEL_MODE = previous
    }
  }
})

test('CLI state show and session list emit JSON payloads', async () => {
  const previous = process.env.DEX_LOCAL_MODEL_MODE
  process.env.DEX_LOCAL_MODEL_MODE = 'stub'
  const repoRoot = await makeTempRepo()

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
    await run([
      'session',
      'new',
      '--mode',
      'explore',
      '--objective',
      'list smoke',
      '--repo-root',
      repoRoot,
      '--json',
    ])

    logs.length = 0
    const stateCode = await run(['state', 'show', '--repo-root', repoRoot, '--json'])
    assert.equal(stateCode, 0)
    const statePayload = JSON.parse(logs.join('\n')) as { activeSessionId?: string }
    assert.equal(typeof statePayload.activeSessionId, 'string')

    logs.length = 0
    const listCode = await run(['session', 'list', '--repo-root', repoRoot, '--json'])
    assert.equal(listCode, 0)
    const sessions = JSON.parse(logs.join('\n')) as Array<{ objective: string }>
    assert.equal(sessions.some((entry) => entry.objective === 'list smoke'), true)
    assert.equal(errors.length, 0)
  } finally {
    console.log = originalLog
    console.error = originalError
    if (previous === undefined) {
      delete process.env.DEX_LOCAL_MODEL_MODE
    } else {
      process.env.DEX_LOCAL_MODEL_MODE = previous
    }
  }
})
