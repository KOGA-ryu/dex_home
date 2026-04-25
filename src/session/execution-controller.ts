import { BudgetLedger } from './budget-ledger'
import {
  AgentKernel,
  AgentRole,
  ApprovalRequest,
  ContextPack,
  EventSink,
  HierarchyPacketContext,
  ModelRouter,
  ScopeGuard,
  ScopeManifest,
  SessionMode,
  SessionStatus,
  SessionStore,
} from './types'
import { ApprovalGate } from './approval-gate'

export interface ExecutionState {
  sessionId: string
  mode: SessionMode
  status: SessionStatus
  objective: string
  scope: ScopeManifest
  packs: ContextPack[]
  packetContext?: HierarchyPacketContext
}

export class ExecutionController {
  constructor(
    private readonly kernel: AgentKernel,
    private readonly router: ModelRouter,
    private readonly guard: ScopeGuard,
    private readonly store: SessionStore,
    private readonly approvals: ApprovalGate,
    private readonly ledger: BudgetLedger,
    private readonly events: EventSink,
  ) {}

  async runBuilder(state: ExecutionState): Promise<string> {
    this.assertExecuteScope(state.scope)
    return this.runRole('builder', state, this.buildBuilderPrompt(state))
  }

  async runReviewer(state: ExecutionState, builderOutput: string): Promise<string> {
    this.assertExecuteScope(state.scope)
    return this.runRole('reviewer', state, this.buildReviewerPrompt(state, builderOutput))
  }

  async runStager(state: ExecutionState): Promise<string> {
    this.assertExecuteScope(state.scope)
    return this.runRole('stager', state, this.buildStagerPrompt(state))
  }

  async requestApproval(request: ApprovalRequest, sessionId: string): Promise<boolean> {
    this.events.emit({
      type: 'approval.requested',
      sessionId,
      agentRole: request.role,
      data: request,
      timestamp: new Date().toISOString(),
    })

    const approved = await this.approvals.request(request)

    this.events.emit({
      type: 'approval.resolved',
      sessionId,
      agentRole: request.role,
      data: { requestId: request.id, approved },
      timestamp: new Date().toISOString(),
    })

    return approved
  }

  async checkpoint(sessionId: string, state: unknown): Promise<string> {
    const snapshotId = await this.store.saveSnapshot(sessionId, state)
    this.events.emit({
      type: 'snapshot.created',
      sessionId,
      data: { snapshotId },
      timestamp: new Date().toISOString(),
    })
    return snapshotId
  }

  assertWrite(filePath: string, scope: ScopeManifest): void {
    this.guard.assertFileWrite(filePath, scope)
  }

  assertCommand(command: string, scope: ScopeManifest): void {
    this.guard.assertCommand(command, scope)
  }

  canContinue(sessionId: string): boolean {
    return !this.ledger.isHardLimitReached(sessionId)
  }

  private assertExecuteScope(scope: ScopeManifest): void {
    if (scope.mode !== 'execute') {
      throw new Error('Execution controller requires execute mode scope')
    }
    if (!scope.allowedRoots.length) {
      throw new Error('Execution controller requires at least one allowed root')
    }
  }

  private async runRole(role: AgentRole, state: ExecutionState, prompt: string): Promise<string> {
    const route = this.router.route(role, state.mode)
    const tools = state.scope.allowedToolsByRole[role]

    try {
      this.events.emit({
        type: 'agent.started',
        sessionId: state.sessionId,
        agentRole: role,
        timestamp: new Date().toISOString(),
      })

      const result = await this.kernel.run(role, prompt, {
        tools,
        model: route.model,
        reasoning: route.reasoning,
      })

      this.ledger.record(state.sessionId, role, result.usage)

      this.events.emit({
        type: 'agent.completed',
        sessionId: state.sessionId,
        agentRole: role,
        data: { usage: result.usage },
        timestamp: new Date().toISOString(),
      })

      return result.output
    } catch (error) {
      this.events.emit({
        type: 'agent.failed',
        sessionId: state.sessionId,
        agentRole: role,
        data: { error: error instanceof Error ? error.message : String(error) },
        timestamp: new Date().toISOString(),
      })
      throw error
    }
  }

  private buildBuilderPrompt(state: ExecutionState): string {
    return [
      ...this.renderHierarchyHeader(state.packetContext),
      ...(state.packetContext ? ['', ''] : []),
      '# Objective',
      state.objective,
      '',
      '# Scope',
      ...state.scope.selectedFiles.map((file) => `- ${file}`),
      '',
      '# Context Packs',
      ...(state.packs.length ? this.renderPacks(state.packs) : ['- none']),
      '',
      '# Rules',
      '- Stay inside scope.',
      '- Only the builder writes by default.',
      '- Leave changes reviewable and stageable.',
    ].join('\n')
  }

  private buildReviewerPrompt(state: ExecutionState, builderOutput: string): string {
    return [
      ...this.renderHierarchyHeader(state.packetContext),
      ...(state.packetContext ? ['', ''] : []),
      '# Objective',
      state.objective,
      '',
      '# Builder Output',
      builderOutput,
      '',
      '# Selected Files',
      ...state.scope.selectedFiles.map((file) => `- ${file}`),
      '',
      '# Review Rules',
      '- Reviewer is read-only.',
      '- Focus on correctness, regressions, and missing tests.',
    ].join('\n')
  }

  private buildStagerPrompt(state: ExecutionState): string {
    return [
      ...this.renderHierarchyHeader(state.packetContext),
      ...(state.packetContext ? ['', ''] : []),
      '# Objective',
      state.objective,
      '',
      '# Touched Files',
      ...state.scope.selectedFiles.map((file) => `- ${file}`),
      '',
      '# Rules',
      '- Stager is packaging-only.',
      '- Do not modify files outside the touched set.',
      '- Prepare a reviewable draft stage summary only.',
    ].join('\n')
  }

  private renderPacks(packs: ContextPack[]): string[] {
    return packs.flatMap((pack) => [
      `## ${pack.name}`,
      `- Objective: ${pack.objective}`,
      `- Assumptions: ${pack.assumptions.join('; ') || 'none'}`,
      `- Rejected paths: ${pack.rejectedPaths.join('; ') || 'none'}`,
      `- Evidence refs: ${pack.evidenceRefs.join('; ') || 'none'}`,
      `- Risks: ${pack.unresolvedRisks.join('; ') || 'none'}`,
      '',
    ])
  }

  private renderHierarchyHeader(packetContext?: HierarchyPacketContext): string[] {
    if (!packetContext) {
      return []
    }

    return [
      '# Hierarchy Context',
      `- Project: ${packetContext.projectId}`,
      `- Packet: ${packetContext.packetId}`,
      `- Assignment: ${packetContext.assignmentId ?? 'none'}`,
      `- Attempt: ${packetContext.attempt ?? 'none'}`,
      `- Role: ${packetContext.hierarchyRole}`,
      `- Packet objective: ${packetContext.objective}`,
      `- Granted refs: ${packetContext.grantedRefs.join('; ') || 'none'}`,
      `- Done proof: ${packetContext.doneProof.join('; ') || 'none'}`,
      `- Non-goals: ${packetContext.nonGoals.join('; ') || 'none'}`,
    ]
  }
}
