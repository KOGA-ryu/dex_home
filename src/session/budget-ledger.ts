import { BudgetLedgerState, UsageBreakdown } from './types'

function emptyUsage(): UsageBreakdown {
  return {
    inputTokens: 0,
    outputTokens: 0,
    cachedTokens: 0,
    reasoningTokens: 0,
    estimatedCostUsd: 0,
  }
}

function addUsage(left: UsageBreakdown, right: UsageBreakdown): UsageBreakdown {
  return {
    inputTokens: left.inputTokens + right.inputTokens,
    outputTokens: left.outputTokens + right.outputTokens,
    cachedTokens: left.cachedTokens + right.cachedTokens,
    reasoningTokens: left.reasoningTokens + right.reasoningTokens,
    estimatedCostUsd: left.estimatedCostUsd + right.estimatedCostUsd,
  }
}

export class BudgetLedger {
  private readonly stateBySession = new Map<string, BudgetLedgerState>()

  init(sessionId: string, softLimit: number, hardLimit: number): void {
    this.stateBySession.set(sessionId, {
      sessionId,
      softLimit,
      hardLimit,
      total: emptyUsage(),
      byAgent: {},
      byTool: {},
      compactionCount: 0,
    })
  }

  hydrate(state: BudgetLedgerState): void {
    this.stateBySession.set(state.sessionId, structuredClone(state))
  }

  record(sessionId: string, agent: string, usage: UsageBreakdown, toolName?: string): void {
    const current = this.requireState(sessionId)
    const agentUsage = current.byAgent[agent] ?? emptyUsage()

    current.total = addUsage(current.total, usage)
    current.byAgent[agent] = addUsage(agentUsage, usage)

    if (toolName) {
      const toolUsage = current.byTool[toolName] ?? emptyUsage()
      current.byTool[toolName] = addUsage(toolUsage, usage)
    }
  }

  markCompaction(sessionId: string): void {
    this.requireState(sessionId).compactionCount += 1
  }

  isSoftLimitReached(sessionId: string): boolean {
    const current = this.requireState(sessionId)
    return current.total.inputTokens + current.total.outputTokens >= current.softLimit
  }

  isHardLimitReached(sessionId: string): boolean {
    const current = this.requireState(sessionId)
    return current.total.inputTokens + current.total.outputTokens >= current.hardLimit
  }

  read(sessionId: string): BudgetLedgerState {
    return structuredClone(this.requireState(sessionId))
  }

  private requireState(sessionId: string): BudgetLedgerState {
    const state = this.stateBySession.get(sessionId)
    if (!state) {
      throw new Error(`Missing budget ledger state for session ${sessionId}`)
    }
    return state
  }
}
