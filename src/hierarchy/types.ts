import type { AgentRole, SessionMode, SessionStatus } from '../session/types'

export type HierarchyRoleKind = 'root' | 'manager' | 'specialist_builder' | 'builder'
export type WorkPacketKind = 'directive_packet' | 'manager_packet' | 'builder_packet'
export type WorkPacketStatus =
  | 'ready'
  | 'active'
  | 'reported'
  | 'accepted'
  | 'rejected'
  | 'blocked'
  | 'superseded'
export type PacketAssignmentStatus =
  | 'active'
  | 'reported'
  | 'accepted'
  | 'rejected'
  | 'cancelled'
  | 'superseded'
export type CompletionOutcome = 'completed' | 'blocked' | 'escalated' | 'needs_followup'
export type PacketDecision = 'accept' | 'reject'
export type SymbolFamily = 'ui' | 'code'
export type PacketSeedStatus = 'current' | 'stale' | 'orphaned' | 'untracked'
export type SeedMaterializationState = 'materialized' | 'ready' | 'blocked'

export interface HierarchyRoleAssignment {
  id: string
  kind: HierarchyRoleKind
  domain: string
  executionRole: AgentRole
  owner: string
  defaultRefs: string[]
}

export interface ProjectManifest {
  projectId: string
  repoRoot: string
  projectType: string
  phase: string
  milestone: string
  rootDex: HierarchyRoleAssignment
  managers: HierarchyRoleAssignment[]
  selectedSymbols: Partial<Record<SymbolFamily, string>>
  memorySources: string[]
  createdAt: string
  updatedAt: string
}

export interface WorkPacket {
  id: string
  projectId: string
  kind: WorkPacketKind
  parentPacketId?: string
  seedTemplateId?: string
  seedSuggestionId?: string
  seedSignature?: string
  seedDependencySuggestionIds: string[]
  materializedSeedDependencyPacketIds: string[]
  ownerRole: string
  ownerRoleKind: HierarchyRoleKind
  domain: string
  objective: string
  writeScope: string[]
  grantedRefs: string[]
  doneProof: string[]
  nonGoals: string[]
  status: WorkPacketStatus
  reportId?: string
  createdAt: string
  updatedAt: string
}

export interface PacketAssignment {
  id: string
  packetId: string
  projectId: string
  sessionId: string
  assigneeRole: string
  attempt: number
  status: PacketAssignmentStatus
  reportId?: string
  createdAt: string
  updatedAt: string
}

export interface CompletionReport {
  id: string
  packetId: string
  assignmentId: string
  attempt: number
  outcome: CompletionOutcome
  filesChanged: string[]
  proofRefs: string[]
  risks: string[]
  escalation?: string
  summary: string
  createdAt: string
}

export interface PacketDecisionRecord {
  id: string
  packetId: string
  reportId: string
  assignmentId: string
  decision: PacketDecision
  decidedByRole: string
  summary: string
  createdAt: string
}

export interface MemoryArchitecture {
  pattern: string
  summary: string
  moduleRoles: string[]
}

export interface TemplateRecord {
  templateId: string
  name: string
  projectType: string
  architecturePattern: string
  summary: string
  moduleRoles: string[]
  flowBundle: string[]
  testingShape: string[]
  uiTraits: string[]
  exampleRefs: string[]
  proofRefs: string[]
  sourceMemoryProjects: string[]
  createdAt: string
  updatedAt: string
}

export interface SeededPacketSuggestion {
  suggestionId: string
  dependsOn: string[]
  kind: WorkPacketKind
  recommendedOwnerRoleKind: HierarchyRoleKind
  recommendedOwnerRole: string
  domain: string
  objective: string
  suggestedWriteScopeRefs: string[]
  suggestedContextRefs: string[]
  doneProofRefs: string[]
  nonGoals: string[]
}

export interface SeededTemplatePlan {
  templateId: string
  summary: string
  affectedManagerDomains: string[]
  starterPacketSuggestions: SeededPacketSuggestion[]
  exampleRefs: string[]
  proofRefs: string[]
  rootGuidance: string[]
  operatingModelNotes: string[]
  managerGuidance: Partial<Record<string, string[]>>
}

export interface MemoryRecord {
  projectId: string
  sourceRepoRoot: string
  projectType: string
  architecture: MemoryArchitecture
  flows: string[]
  tests: string[]
  uiTraits: string[]
  failureModes: string[]
  contractRefs: string[]
  exampleRefs: string[]
  linkedTemplateIds: string[]
  createdAt: string
}

export interface SymbolDefinition {
  token: string
  family: SymbolFamily
  label: string
  description: string
  traits: Record<string, string | string[]>
  templateBindings: string[]
  promptRefs: string[]
  exampleRefs: string[]
}

export interface SymbolRegistry {
  version: number
  entries: Record<string, SymbolDefinition>
}

export interface GlobalProjectCatalogEntry {
  projectId: string
  name: string
  repoRoot: string
  manifestPath: string
  createdAt: string
  updatedAt: string
}

export interface ProjectStatus {
  manifest: ProjectManifest
  packets: WorkPacket[]
  seedDrift: PacketSeedDrift[]
  seedDependencyBacklog: PacketSeedDependencyBacklogEntry[]
  seedDependencyReview: PacketSeedDependencyReview[]
  seedMaterialization: SeedMaterializationEntry[]
  assignments: PacketAssignment[]
  reports: CompletionReport[]
  memoryRecords: MemoryRecord[]
  templates: TemplateRecord[]
  templateSeeds: SeededTemplatePlan[]
  decisionBacklog: DecisionBacklogEntry[]
  activeSessions: ProjectStatusSessionSummary[]
}

export interface ProjectStatusSessionSummary {
  id: string
  projectId: string
  packetId: string
  assignmentId?: string
  hierarchyRole?: string
  sessionMode: SessionMode
  sessionStatus: SessionStatus
  updatedAt: string
}

export interface DecisionBacklogEntry {
  packetId: string
  reportId: string
  assignmentId: string
  expectedDeciderRole: string
  updatedAt: string
}

export interface PacketSeedDrift {
  packetId: string
  templateId: string
  suggestionId: string
  status: PacketSeedStatus
  storedSignature?: string
  currentSignature?: string
}

export interface PacketSeedDependencyBacklogEntry {
  templateId: string
  suggestionId: string
  missingDependencies: string[]
}

export interface PacketSeedDependencyReview {
  packetId: string
  templateId: string
  suggestionId: string
  runtimeParentSuggestionId?: string
  runtimeParentPacketId?: string
  graphOnlyDependencySuggestionIds: string[]
  graphOnlyDependencyPacketIds: string[]
}

export interface SeedMaterializationEntry {
  templateId: string
  suggestionId: string
  state: SeedMaterializationState
  packetId?: string
  runtimeParentDependency?: string
  graphOnlyPrereqs: string[]
  missingDependencies: string[]
}

export interface CreateProjectOptions {
  projectId: string
  repoRoot: string
  projectType: string
  phase: string
  milestone: string
  rootDexOwner: string
  managerOwners: Partial<Record<string, string>>
  selectedSymbols: Partial<Record<SymbolFamily, string>>
}

export interface CreatePacketOptions {
  projectId: string
  kind: WorkPacketKind
  parentPacketId?: string
  seedTemplateId?: string
  seedSuggestionId?: string
  seedSignature?: string
  seedDependencySuggestionIds?: string[]
  materializedSeedDependencyPacketIds?: string[]
  ownerRole: string
  domain: string
  objective: string
  writeScope?: string[]
  grantedRefs?: string[]
  doneProof?: string[]
  nonGoals?: string[]
}

export interface CreateReportOptions {
  packetId: string
  assignmentId: string
  attempt: number
  outcome: CompletionOutcome
  filesChanged?: string[]
  proofRefs?: string[]
  risks?: string[]
  escalation?: string
  summary: string
}

export interface CreateAssignmentOptions {
  packet: WorkPacket
  sessionId: string
  attempt: number
}

export interface CreateDecisionOptions {
  packetId: string
  reportId: string
  assignmentId: string
  decision: PacketDecision
  decidedByRole: string
  summary: string
}

export interface SymbolExpansionResult {
  expanded: string
  invalidTokens: string[]
}

export function mapHierarchyRoleToExecutionRole(kind: HierarchyRoleKind): AgentRole {
  switch (kind) {
    case 'root':
    case 'manager':
      return 'organizer'
    case 'specialist_builder':
    case 'builder':
      return 'builder'
    default:
      return 'reviewer'
  }
}

export function mapPacketKindToSessionMode(kind: WorkPacketKind): SessionMode {
  return kind === 'builder_packet' ? 'execute' : 'explore'
}

export function normalizeLegacyPacketStatus(status: string): WorkPacketStatus {
  return status === 'open' ? 'ready' : (status as WorkPacketStatus)
}

export function normalizeStrings(values?: string[]): string[] {
  if (!values?.length) {
    return []
  }

  const seen = new Set<string>()
  const normalized: string[] = []

  for (const value of values) {
    const trimmed = value.trim()
    if (!trimmed || seen.has(trimmed)) {
      continue
    }
    seen.add(trimmed)
    normalized.push(trimmed)
  }

  return normalized
}

export function assertValidPacketParent(
  kind: WorkPacketKind,
  parent?: Pick<WorkPacket, 'kind' | 'projectId'>,
  projectId?: string,
): void {
  if (kind === 'directive_packet') {
    if (parent) {
      throw new Error('directive_packet cannot declare a parent packet')
    }
    return
  }

  if (!parent) {
    throw new Error(`${kind} requires a parent packet`)
  }

  if (projectId && parent.projectId !== projectId) {
    throw new Error('parent packet must belong to the same project')
  }

  if (kind === 'manager_packet' && parent.kind !== 'directive_packet') {
    throw new Error('manager_packet must descend from a directive_packet')
  }

  if (kind === 'builder_packet' && parent.kind !== 'manager_packet') {
    throw new Error('builder_packet must descend from a manager_packet')
  }
}

export function assertValidCompletionReport(report: CreateReportOptions): void {
  if (!report.packetId.trim()) {
    throw new Error('completion report requires a packet id')
  }
  if (!report.assignmentId.trim()) {
    throw new Error('completion report requires an assignment id')
  }
  if (report.attempt < 1) {
    throw new Error('completion report requires an attempt number')
  }
  if (!report.summary.trim()) {
    throw new Error('completion report requires a non-empty summary')
  }
}
