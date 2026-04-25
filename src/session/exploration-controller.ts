import { ContextPackFactory } from './context-pack'
import { AgentKernel, EventSink, HierarchyPacketContext, ScopeManifest } from './types'
import { BudgetLedger } from './budget-ledger'
import { DefaultModelRouter } from './model-router'

export interface ExplorationState {
  sessionId: string
  objective: string
  scope: ScopeManifest
  packetContext?: HierarchyPacketContext
  notes: string[]
  evidenceRefs: string[]
  rejectedPaths: string[]
  fileRefs: string[]
  unresolvedRisks: string[]
}

export class ExplorationController {
  private readonly packs = new ContextPackFactory()

  constructor(
    private readonly kernel: AgentKernel,
    private readonly router: DefaultModelRouter,
    private readonly ledger: BudgetLedger,
    private readonly events: EventSink,
  ) {}

  async runResearchPass(state: ExplorationState): Promise<string> {
    const route = this.router.route('organizer', 'explore')
    const tools = state.scope.allowedToolsByRole.organizer

    this.events.emit({
      type: 'agent.started',
      sessionId: state.sessionId,
      agentRole: 'organizer',
      timestamp: new Date().toISOString(),
    })

    const result = await this.kernel.run('organizer', this.buildPrompt(state), {
      tools,
      model: route.model,
      reasoning: route.reasoning,
    })

    this.ledger.record(state.sessionId, 'organizer', result.usage)

    this.events.emit({
      type: 'agent.completed',
      sessionId: state.sessionId,
      agentRole: 'organizer',
      data: { usage: result.usage },
      timestamp: new Date().toISOString(),
    })

    return result.output
  }

  createPack(state: ExplorationState, name: string) {
    const pack = this.packs.create({
      name,
      objective: state.objective,
      assumptions: state.notes,
      rejectedPaths: state.rejectedPaths,
      evidenceRefs: state.evidenceRefs,
      fileRefs: state.fileRefs,
      unresolvedRisks: state.unresolvedRisks,
    })

    this.events.emit({
      type: 'context.pack.created',
      sessionId: state.sessionId,
      data: pack,
      timestamp: new Date().toISOString(),
    })

    return pack
  }

  private buildPrompt(state: ExplorationState): string {
    return [
      ...this.renderHierarchyHeader(state.packetContext),
      ...(state.packetContext ? ['', ''] : []),
      '# Objective',
      state.objective,
      '',
      '# Docs in scope',
      ...state.scope.selectedDocs.map((doc) => `- ${doc}`),
      '',
      '# Selected files',
      ...state.scope.selectedFiles.map((file) => `- ${file}`),
      '',
      '# Notes so far',
      ...(state.notes.length ? state.notes.map((note) => `- ${note}`) : ['- none']),
    ].join('\n')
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
