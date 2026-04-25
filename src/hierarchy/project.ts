import path from 'node:path'

import {
  assertValidCompletionReport,
  assertValidPacketParent,
  CreateAssignmentOptions,
  CreateDecisionOptions,
  CompletionReport,
  CreatePacketOptions,
  CreateProjectOptions,
  CreateReportOptions,
  HierarchyRoleAssignment,
  PacketAssignment,
  PacketDecisionRecord,
  ProjectManifest,
  WorkPacket,
  WorkPacketStatus,
  mapHierarchyRoleToExecutionRole,
  normalizeStrings,
  normalizeLegacyPacketStatus,
} from './types'

function nowIso(): string {
  return new Date().toISOString()
}

function createId(prefix: string): string {
  return `${prefix}-${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 8)}`
}

function buildRoleAssignment(
  id: string,
  kind: HierarchyRoleAssignment['kind'],
  domain: string,
  owner: string,
  defaultRefs: string[] = [],
): HierarchyRoleAssignment {
  return {
    id,
    kind,
    domain,
    executionRole: mapHierarchyRoleToExecutionRole(kind),
    owner,
    defaultRefs: normalizeStrings(defaultRefs),
  }
}

export function createProjectManifest(options: CreateProjectOptions): ProjectManifest {
  const timestamp = nowIso()
  const repoRoot = path.resolve(options.repoRoot)
  const managerDefaults: Array<[string, string]> = [
    ['backend', options.managerOwners.backend ?? 'backend-manager'],
    ['ui', options.managerOwners.ui ?? 'ui-manager'],
    ['data', options.managerOwners.data ?? 'data-manager'],
    ['docs', options.managerOwners.docs ?? 'docs-manager'],
  ]

  return {
    projectId: options.projectId.trim(),
    repoRoot,
    projectType: options.projectType.trim(),
    phase: options.phase.trim(),
    milestone: options.milestone.trim(),
    rootDex: buildRoleAssignment(
      'root',
      'root',
      'project',
      options.rootDexOwner.trim(),
      ['.project_os/root/project_manifest.yaml', '.project_os/root/roadmap.md'],
    ),
    managers: managerDefaults.map(([domain, owner]) =>
      buildRoleAssignment(`manager-${domain}`, 'manager', domain, owner, [
        `.project_os/managers/${domain}.md`,
      ]),
    ),
    selectedSymbols: options.selectedSymbols,
    memorySources: [],
    createdAt: timestamp,
    updatedAt: timestamp,
  }
}

export function resolveRoleAssignment(
  manifest: ProjectManifest,
  ownerRole: string,
): HierarchyRoleAssignment {
  if (manifest.rootDex.id === ownerRole) {
    return manifest.rootDex
  }

  const manager = manifest.managers.find((entry) => entry.id === ownerRole)
  if (manager) {
    return manager
  }

  if (ownerRole.startsWith('specialist-builder:')) {
    return buildRoleAssignment(ownerRole, 'specialist_builder', 'implementation', ownerRole)
  }

  if (ownerRole.startsWith('builder:')) {
    return buildRoleAssignment(ownerRole, 'builder', 'implementation', ownerRole)
  }

  throw new Error(`Unknown owner role: ${ownerRole}`)
}

export function createWorkPacket(
  manifest: ProjectManifest,
  options: CreatePacketOptions,
  parent?: Pick<WorkPacket, 'id' | 'kind' | 'projectId'>,
): WorkPacket {
  const role = resolveRoleAssignment(manifest, options.ownerRole)
  assertValidPacketParent(options.kind, parent, manifest.projectId)
  const timestamp = nowIso()

  return {
    id: createId('packet'),
    projectId: manifest.projectId,
    kind: options.kind,
    parentPacketId: parent?.id ?? options.parentPacketId,
    seedTemplateId: options.seedTemplateId?.trim() || undefined,
    seedSuggestionId: options.seedSuggestionId?.trim() || undefined,
    seedSignature: options.seedSignature?.trim() || undefined,
    seedDependencySuggestionIds: normalizeStrings(options.seedDependencySuggestionIds),
    materializedSeedDependencyPacketIds: normalizeStrings(options.materializedSeedDependencyPacketIds),
    ownerRole: role.id,
    ownerRoleKind: role.kind,
    domain: options.domain.trim(),
    objective: options.objective.trim(),
    writeScope: normalizeStrings(options.writeScope),
    grantedRefs: normalizeStrings([...role.defaultRefs, ...(options.grantedRefs ?? [])]),
    doneProof: normalizeStrings(options.doneProof),
    nonGoals: normalizeStrings(options.nonGoals),
    status: 'ready',
    createdAt: timestamp,
    updatedAt: timestamp,
  }
}

export function createPacketAssignment(options: CreateAssignmentOptions): PacketAssignment {
  const timestamp = nowIso()
  return {
    id: createId('assignment'),
    packetId: options.packet.id,
    projectId: options.packet.projectId,
    sessionId: options.sessionId,
    assigneeRole: options.packet.ownerRole,
    attempt: options.attempt,
    status: 'active',
    createdAt: timestamp,
    updatedAt: timestamp,
  }
}

export function createCompletionReport(options: CreateReportOptions): CompletionReport {
  assertValidCompletionReport(options)
  return {
    id: createId('report'),
    packetId: options.packetId.trim(),
    assignmentId: options.assignmentId.trim(),
    attempt: options.attempt,
    outcome: options.outcome,
    filesChanged: normalizeStrings(options.filesChanged),
    proofRefs: normalizeStrings(options.proofRefs),
    risks: normalizeStrings(options.risks),
    escalation: options.escalation?.trim() || undefined,
    summary: options.summary.trim(),
    createdAt: nowIso(),
  }
}

export function createPacketDecision(options: CreateDecisionOptions): PacketDecisionRecord {
  return {
    id: createId('decision'),
    packetId: options.packetId.trim(),
    reportId: options.reportId.trim(),
    assignmentId: options.assignmentId.trim(),
    decision: options.decision,
    decidedByRole: options.decidedByRole.trim(),
    summary: options.summary.trim(),
    createdAt: nowIso(),
  }
}

export function assertCanStartPacket(
  packet: WorkPacket,
  assignments: PacketAssignment[],
): void {
  const status = normalizeLegacyPacketStatus(packet.status)
  if (!['ready', 'rejected', 'blocked'].includes(status)) {
    throw new Error(`packet ${packet.id} cannot be started from status ${status}`)
  }
  if (assignments.some((assignment) => assignment.status === 'active')) {
    throw new Error(`packet ${packet.id} already has an active assignment`)
  }
}

export function nextAssignmentAttempt(assignments: PacketAssignment[]): number {
  return Math.max(0, ...assignments.map((assignment) => assignment.attempt)) + 1
}

export function resolvePacketDecisionRole(
  manifest: ProjectManifest,
  packet: Pick<WorkPacket, 'kind' | 'parentPacketId'>,
  parent?: Pick<WorkPacket, 'ownerRole'>,
): string {
  if (packet.kind === 'builder_packet') {
    if (!parent) {
      throw new Error('builder_packet decisions require the parent manager packet')
    }
    return parent.ownerRole
  }
  return manifest.rootDex.id
}

export function resolvePacketStatusFromDecision(
  outcome: CompletionReport['outcome'],
  decision: PacketDecisionRecord['decision'],
): WorkPacketStatus {
  if (decision === 'reject') {
    return 'rejected'
  }
  return outcome === 'completed' ? 'accepted' : 'blocked'
}
