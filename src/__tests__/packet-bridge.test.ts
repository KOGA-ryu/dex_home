import assert from 'node:assert/strict'
import os from 'node:os'
import path from 'node:path'
import test from 'node:test'

import { mapPacketKindToSessionMode } from '../hierarchy/types'
import { DefaultModelRouter } from '../session/model-router'
import { ExecutionController } from '../session/execution-controller'
import { ExplorationController } from '../session/exploration-controller'
import { BudgetLedger } from '../session/budget-ledger'
import { DefaultScopeGuard } from '../session/scope-guard'
import {
  AgentKernel,
  AgentKernelResult,
  AgentRole,
  ApprovalRequest,
  EventSink,
  ReasoningLevel,
  SessionEvent,
  SessionStore,
  UsageBreakdown,
} from '../session/types'

class RecordingKernel implements AgentKernel {
  prompts: Array<{ role: AgentRole; prompt: string }> = []

  async run(
    role: AgentRole,
    prompt: string,
    _options: { tools: string[]; model: string; reasoning: ReasoningLevel },
  ): Promise<AgentKernelResult> {
    this.prompts.push({ role, prompt })
    return {
      output: `${role} completed`,
      usage: {
        inputTokens: 64,
        outputTokens: 32,
        cachedTokens: 0,
        reasoningTokens: 0,
        estimatedCostUsd: 0,
      } satisfies UsageBreakdown,
    }
  }
}

class NullStore implements SessionStore {
  async saveSnapshot(): Promise<string> {
    return 'snapshot-1'
  }

  async loadSnapshot(): Promise<unknown> {
    return {}
  }
}

class AllowAllApprovals {
  async request(_request: ApprovalRequest): Promise<boolean> {
    return true
  }
}

class RecordingEvents implements EventSink {
  events: SessionEvent[] = []

  emit(event: SessionEvent): void {
    this.events.push(event)
  }
}

test('packet kind maps cleanly into session mode', () => {
  assert.equal(mapPacketKindToSessionMode('directive_packet'), 'explore')
  assert.equal(mapPacketKindToSessionMode('manager_packet'), 'explore')
  assert.equal(mapPacketKindToSessionMode('builder_packet'), 'execute')
})

test('execution and exploration prompts include compact hierarchy packet context', async () => {
  const kernel = new RecordingKernel()
  const events = new RecordingEvents()
  const executionLedger = new BudgetLedger()
  executionLedger.init('session-1', 8000, 16000)
  const explorationLedger = new BudgetLedger()
  explorationLedger.init('session-2', 12000, 24000)
  const root = path.join(os.tmpdir(), 'dex-home-packet-bridge')
  const selectedFile = path.join(root, 'src', 'example.ts')
  const selectedDoc = path.join(root, 'docs', 'brief.md')

  const execution = new ExecutionController(
    kernel,
    new DefaultModelRouter(),
    new DefaultScopeGuard(),
    new NullStore(),
    new AllowAllApprovals(),
    executionLedger,
    events,
  )

  await execution.runBuilder({
    sessionId: 'session-1',
    mode: 'execute',
    status: 'idle',
    objective: 'Implement the bounded packet',
    scope: {
      sessionId: 'session-1',
      mode: 'execute',
      worktreePath: root,
      allowedRoots: [root],
      selectedFiles: [selectedFile],
      selectedDocs: [],
      allowedToolsByRole: {
        builder: ['read_file'],
        reviewer: ['read_file'],
        stager: ['read_file'],
        organizer: ['read_file'],
      },
      softTokenBudget: 8000,
      hardTokenBudget: 16000,
      scopeFrozen: true,
    },
    packs: [],
    packetContext: {
      projectId: 'project_demo',
      packetId: 'packet-123',
      assignmentId: 'assignment-123',
      attempt: 1,
      hierarchyRole: 'builder:worker-1',
      objective: 'Implement the bounded packet',
      grantedRefs: ['src/example.ts', '.project_os/managers/backend.md'],
      doneProof: ['npm test'],
      nonGoals: ['No UI work'],
    },
  })

  const exploration = new ExplorationController(
    kernel,
    new DefaultModelRouter(),
    explorationLedger,
    events,
  )

  await exploration.runResearchPass({
    sessionId: 'session-2',
    objective: 'Investigate the manager packet',
    scope: {
      sessionId: 'session-2',
      mode: 'explore',
      worktreePath: root,
      allowedRoots: [root],
      selectedFiles: [selectedFile],
      selectedDocs: [selectedDoc],
      allowedToolsByRole: {
        builder: ['read_file'],
        reviewer: ['read_file'],
        stager: ['read_file'],
        organizer: ['read_file'],
      },
      softTokenBudget: 12000,
      hardTokenBudget: 24000,
      scopeFrozen: false,
    },
    packetContext: {
      projectId: 'project_demo',
      packetId: 'packet-456',
      assignmentId: 'assignment-456',
      attempt: 2,
      hierarchyRole: 'manager-backend',
      objective: 'Investigate the manager packet',
      grantedRefs: ['.project_os/managers/backend.md'],
      doneProof: ['status report'],
      nonGoals: ['No implementation'],
    },
    notes: ['Keep the packet bounded'],
    evidenceRefs: [selectedDoc],
    rejectedPaths: [],
    fileRefs: [selectedFile],
    unresolvedRisks: [],
  })

  const builderPrompt = kernel.prompts.find((entry) => entry.role === 'builder')?.prompt ?? ''
  const organizerPrompt = kernel.prompts.find((entry) => entry.role === 'organizer')?.prompt ?? ''

  assert.match(builderPrompt, /# Hierarchy Context/)
  assert.match(builderPrompt, /- Project: project_demo/)
  assert.match(builderPrompt, /- Packet: packet-123/)
  assert.match(builderPrompt, /- Assignment: assignment-123/)
  assert.match(builderPrompt, /- Attempt: 1/)
  assert.match(builderPrompt, /- Role: builder:worker-1/)
  assert.match(builderPrompt, /- Done proof: npm test/)
  assert.match(organizerPrompt, /- Packet: packet-456/)
  assert.match(organizerPrompt, /- Attempt: 2/)
  assert.match(organizerPrompt, /- Non-goals: No implementation/)
})
