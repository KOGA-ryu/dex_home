export type SessionMode = 'explore' | 'execute'
export type SessionStatus =
  | 'idle'
  | 'running'
  | 'review_pending'
  | 'stage_pending'
  | 'blocked_on_approval'
  | 'compaction_required'
  | 'done'
  | 'failed'

export type AgentRole = 'builder' | 'reviewer' | 'stager' | 'organizer'
export type ReasoningLevel = 'none' | 'low' | 'medium' | 'high'
export type ApprovalKind = 'write' | 'shell' | 'network' | 'stage' | 'commit'

export interface ScopeManifest {
  sessionId: string
  mode: SessionMode
  worktreePath: string
  allowedRoots: string[]
  selectedFiles: string[]
  selectedDocs: string[]
  allowedToolsByRole: Record<AgentRole, string[]>
  softTokenBudget: number
  hardTokenBudget: number
  scopeFrozen: boolean
}

export interface ContextPack {
  id: string
  name: string
  objective: string
  assumptions: string[]
  rejectedPaths: string[]
  evidenceRefs: string[]
  fileRefs: string[]
  unresolvedRisks: string[]
  projectId?: string
  packetId?: string
  assignmentId?: string
  hierarchyRole?: string
  grantedRefs?: string[]
  createdAt: string
}

export interface HierarchyPacketContext {
  projectId: string
  packetId: string
  assignmentId?: string
  attempt?: number
  hierarchyRole: string
  objective: string
  grantedRefs: string[]
  doneProof: string[]
  nonGoals: string[]
}

export interface UsageBreakdown {
  inputTokens: number
  outputTokens: number
  cachedTokens: number
  reasoningTokens: number
  estimatedCostUsd: number
}

export interface BudgetLedgerState {
  sessionId: string
  softLimit: number
  hardLimit: number
  total: UsageBreakdown
  byAgent: Record<string, UsageBreakdown>
  byTool: Record<string, UsageBreakdown>
  compactionCount: number
}

export interface ApprovalRequest {
  id: string
  sessionId: string
  kind: ApprovalKind
  summary: string
  command?: string
  files?: string[]
  role: AgentRole
  createdAt: string
}

export interface ApprovalResolution {
  requestId: string
  approved: boolean
  mode: 'once' | 'session'
  resolvedAt: string
}

export type ApprovalStatus = 'pending' | 'approved' | 'declined'

export interface ApprovalRecord {
  request: ApprovalRequest
  signature: string
  resolutionStatus: ApprovalStatus
  resolutionMode?: 'once' | 'session'
  resolvedAt?: string
  consumedAt?: string
}

export interface SessionEvent {
  type:
    | 'session.started'
    | 'session.compacted'
    | 'scope.updated'
    | 'context.pack.created'
    | 'agent.started'
    | 'agent.completed'
    | 'agent.failed'
    | 'tool.requested'
    | 'tool.completed'
    | 'approval.requested'
    | 'approval.resolved'
    | 'review.failed'
    | 'review.passed'
    | 'stage.ready'
    | 'budget.updated'
    | 'snapshot.created'
    | 'rollback.applied'
    | 'packet.started'
    | 'packet.reported'
    | 'assignment.started'
    | 'report.submitted'
    | 'report.accepted'
    | 'report.rejected'
  sessionId: string
  agentRole?: AgentRole
  data?: unknown
  timestamp: string
}

export interface ModelRoute {
  model: string
  reasoning: ReasoningLevel
}

export interface ModelRouter {
  route(role: AgentRole, mode: SessionMode, riskScore?: number): ModelRoute
}

export interface ScopeGuard {
  assertFileRead(path: string, scope: ScopeManifest): void
  assertFileWrite(path: string, scope: ScopeManifest): void
  assertCommand(command: string, scope: ScopeManifest): void
}

export interface SessionStore {
  saveSnapshot(sessionId: string, payload: unknown): Promise<string>
  loadSnapshot(snapshotId: string): Promise<unknown>
}

export interface AgentKernelResult {
  output: string
  usage: UsageBreakdown
}

export interface AgentKernel {
  run(
    role: AgentRole,
    prompt: string,
    options: { tools: string[]; model: string; reasoning: ReasoningLevel },
  ): Promise<AgentKernelResult>
}

export interface EventSink {
  emit(event: SessionEvent): void
}

export interface IngestedDocument {
  id: string
  path: string
  mode: 'retrieve' | 'raw'
  retrievalHandle?: string
  addedAt: string
}

export interface SessionRecord {
  id: string
  mode: SessionMode
  status: SessionStatus
  objective: string
  repoRoot: string
  worktreePath: string
  scope: ScopeManifest
  packIds: string[]
  snapshotIds: string[]
  checkpointIds: string[]
  ingestions: IngestedDocument[]
  outputsByRole: Partial<Record<AgentRole, string>>
  activeAgent?: AgentRole
  compactedSummary?: string
  projectId?: string
  packetId?: string
  assignmentId?: string
  hierarchyRole?: string
  grantedRefs?: string[]
  budget: BudgetLedgerState
  createdAt: string
  updatedAt: string
}

export interface PackRecord extends ContextPack {
  sourceSessionId: string
}

export interface SnapshotRecord {
  id: string
  sessionId: string
  name: string
  kind: 'snapshot' | 'checkpoint'
  payload: SessionRecord
  createdAt: string
}

export interface DexState {
  activeSessionId?: string
  activeRepoRoot?: string
}
