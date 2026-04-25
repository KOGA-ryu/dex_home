import path from 'node:path'

import { FileBackedEventStream } from './event-stream'
import { DefaultAgentKernel } from './default-kernel'
import { extractMemoryRecord } from '../hierarchy/extractor'
import {
  derivePacketSeedDrift,
  deriveSeedDependencyBacklog,
  deriveSeedDependencyReview,
  deriveSeedMaterialization,
} from '../hierarchy/seed-status'
import {
  computeSeedPacketSignature,
  deriveSeededTemplatePlan,
  deriveTemplateRecords,
  findSeededPacketSuggestion,
  materializeSeedPacketShape,
} from '../hierarchy/templates'
import {
  assertCanStartPacket,
  createPacketAssignment,
  createPacketDecision,
  createCompletionReport,
  createProjectManifest,
  createWorkPacket,
  nextAssignmentAttempt,
  resolvePacketDecisionRole,
  resolvePacketStatusFromDecision,
} from '../hierarchy/project'
import { DEFAULT_SYMBOL_REGISTRY, expandSymbol } from '../hierarchy/symbols'
import { HierarchyStore } from '../hierarchy/store'
import {
  CompletionOutcome,
  PacketSeedDrift,
  PacketSeedDependencyBacklogEntry,
  PacketSeedDependencyReview,
  SeedMaterializationEntry,
  mapPacketKindToSessionMode,
  PacketAssignment,
  PacketDecision,
  SeededTemplatePlan,
  ProjectStatusSessionSummary,
  ProjectStatus,
  WorkPacket,
  WorkPacketKind,
} from '../hierarchy/types'
import { ROLE_POLICIES } from '../roles/policy'
import { PersistentApprovalGate } from '../session/approval-gate'
import { BudgetLedger } from '../session/budget-ledger'
import { ExplorationController } from '../session/exploration-controller'
import { DefaultModelRouter } from '../session/model-router'
import { FileSystemDexStore } from '../session/persistence'
import { DefaultScopeGuard } from '../session/scope-guard'
import {
  AgentRole,
  ApprovalKind,
  ApprovalRecord,
  ApprovalRequest,
  DexState,
  HierarchyPacketContext,
  IngestedDocument,
  PackRecord,
  ScopeManifest,
  SessionEvent,
  SessionMode,
  SessionRecord,
  SessionStatus,
  SnapshotRecord,
} from '../session/types'
import { ExecutionController } from '../session/execution-controller'

const DEFAULT_BUDGETS: Record<SessionMode, { soft: number; hard: number }> = {
  explore: { soft: 12000, hard: 24000 },
  execute: { soft: 8000, hard: 16000 },
}

function createId(prefix: string): string {
  return `${prefix}-${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 8)}`
}

function createScopeManifest(
  sessionId: string,
  mode: SessionMode,
  repoRoot: string,
  worktreePath: string,
  selectedFiles: string[] = [],
  selectedDocs: string[] = [],
): ScopeManifest {
  return {
    sessionId,
    mode,
    worktreePath,
    allowedRoots: [repoRoot],
    selectedFiles,
    selectedDocs,
    allowedToolsByRole: {
      builder: [...ROLE_POLICIES.builder.defaultTools],
      reviewer: [...ROLE_POLICIES.reviewer.defaultTools],
      stager: [...ROLE_POLICIES.stager.defaultTools],
      organizer: [...ROLE_POLICIES.organizer.defaultTools],
    },
    softTokenBudget: DEFAULT_BUDGETS[mode].soft,
    hardTokenBudget: DEFAULT_BUDGETS[mode].hard,
    scopeFrozen: false,
  }
}

function createBudgetState(sessionId: string, mode: SessionMode) {
  return {
    sessionId,
    softLimit: DEFAULT_BUDGETS[mode].soft,
    hardLimit: DEFAULT_BUDGETS[mode].hard,
    total: {
      inputTokens: 0,
      outputTokens: 0,
      cachedTokens: 0,
      reasoningTokens: 0,
      estimatedCostUsd: 0,
    },
    byAgent: {},
    byTool: {},
    compactionCount: 0,
  }
}

function nowIso(): string {
  return new Date().toISOString()
}

function clone<T>(value: T): T {
  return structuredClone(value)
}

export class DexCliApp {
  readonly repoRoot: string
  readonly store: FileSystemDexStore
  readonly hierarchyStore: HierarchyStore
  private readonly router = new DefaultModelRouter()
  private readonly guard = new DefaultScopeGuard()
  private readonly kernel = new DefaultAgentKernel()

  constructor(repoRoot: string) {
    this.repoRoot = path.resolve(repoRoot)
    this.store = new FileSystemDexStore(this.repoRoot)
    this.hierarchyStore = new HierarchyStore(this.repoRoot)
  }

  async init(): Promise<void> {
    await Promise.all([this.store.init(), this.hierarchyStore.init()])
  }

  async createSession(
    mode: SessionMode,
    objective: string,
    worktreePath?: string,
    hierarchy?: {
      projectId?: string
      packetId?: string
      assignmentId?: string
      hierarchyRole?: string
      grantedRefs?: string[]
    },
  ): Promise<SessionRecord> {
    const sessionId = createId('session')
    const timestamp = nowIso()
    const resolvedWorktree = path.resolve(worktreePath ?? this.repoRoot)
    const scope = createScopeManifest(sessionId, mode, this.repoRoot, resolvedWorktree)

    const record: SessionRecord = {
      id: sessionId,
      mode,
      status: 'idle',
      objective,
      repoRoot: this.repoRoot,
      worktreePath: resolvedWorktree,
      scope,
      packIds: [],
      snapshotIds: [],
      checkpointIds: [],
      ingestions: [],
      outputsByRole: {},
      projectId: hierarchy?.projectId,
      packetId: hierarchy?.packetId,
      assignmentId: hierarchy?.assignmentId,
      hierarchyRole: hierarchy?.hierarchyRole,
      grantedRefs: hierarchy?.grantedRefs,
      budget: createBudgetState(sessionId, mode),
      createdAt: timestamp,
      updatedAt: timestamp,
    }

    await this.store.saveSession(record)
    await this.setDexState({ activeSessionId: sessionId, activeRepoRoot: this.repoRoot })
    await this.store.appendEvent(sessionId, {
      type: 'session.started',
      sessionId,
      data: { mode, objective, repoRoot: this.repoRoot },
      timestamp,
    })
    return record
  }

  async showSession(sessionId?: string): Promise<SessionRecord> {
    return this.loadTargetSession(sessionId)
  }

  async listSessions(): Promise<SessionRecord[]> {
    return this.store.listSessions()
  }

  async useSession(sessionId: string): Promise<SessionRecord> {
    const session = await this.store.loadSession(sessionId)
    await this.setDexState({ activeSessionId: sessionId, activeRepoRoot: session.repoRoot })
    return session
  }

  async freshSession(): Promise<SessionRecord> {
    return this.createSession('explore', 'fresh session')
  }

  async compactSession(sessionId?: string): Promise<SessionRecord> {
    const session = await this.loadTargetSession(sessionId)
    const ledger = new BudgetLedger()
    ledger.hydrate(session.budget)
    ledger.markCompaction(session.id)
    session.compactedSummary = this.buildCompactedSummary(session)
    session.budget = ledger.read(session.id)
    session.updatedAt = nowIso()
    await this.store.saveSession(session)
    await this.store.appendEvent(session.id, {
      type: 'session.compacted',
      sessionId: session.id,
      data: { summary: session.compactedSummary },
      timestamp: session.updatedAt,
    })
    await this.store.appendEvent(session.id, {
      type: 'budget.updated',
      sessionId: session.id,
      data: session.budget,
      timestamp: session.updatedAt,
    })
    return session
  }

  async promotePack(packId: string, objective?: string): Promise<SessionRecord> {
    const pack = await this.store.loadPack(packId)
    const source = await this.store.loadSession(pack.sourceSessionId)
    const session = await this.createSession(
      'execute',
      objective ?? pack.objective,
      source.worktreePath,
      {
        projectId: pack.projectId,
        packetId: pack.packetId,
        hierarchyRole: pack.hierarchyRole,
        grantedRefs: pack.grantedRefs,
      },
    )
    session.scope.selectedFiles = [...new Set(pack.fileRefs)].sort()
    session.scope.selectedDocs = [...new Set(pack.evidenceRefs)].sort()
    session.packIds = [pack.id]
    session.compactedSummary = this.buildPromotedSummary(pack)
    session.outputsByRole.organizer = this.renderPackSummary(pack)
    session.updatedAt = nowIso()
    await this.store.saveSession(session)
    return session
  }

  async showScope(sessionId?: string): Promise<ScopeManifest> {
    const session = await this.loadTargetSession(sessionId)
    return session.scope
  }

  async addScope(pathsToAdd: string[]): Promise<SessionRecord> {
    const session = await this.requireActiveSession()
    this.assertScopeMutable(session)
    const nextFiles = new Set(session.scope.selectedFiles)

    for (const rawPath of pathsToAdd) {
      const resolved = this.resolveRepoPath(rawPath)
      this.guard.assertFileRead(resolved, session.scope)
      nextFiles.add(resolved)
    }

    session.scope.selectedFiles = [...nextFiles].sort()
    session.updatedAt = nowIso()
    await this.store.saveSession(session)
    await this.emitScopeUpdated(session)
    return session
  }

  async removeScope(pathsToRemove: string[]): Promise<SessionRecord> {
    const session = await this.requireActiveSession()
    this.assertScopeMutable(session)
    const removals = new Set(pathsToRemove.map((entry) => this.resolveRepoPath(entry)))
    session.scope.selectedFiles = session.scope.selectedFiles.filter((file) => !removals.has(file))
    session.updatedAt = nowIso()
    await this.store.saveSession(session)
    await this.emitScopeUpdated(session)
    return session
  }

  async freezeScope(): Promise<SessionRecord> {
    const session = await this.requireActiveSession()
    session.scope.scopeFrozen = true
    session.updatedAt = nowIso()
    await this.store.saveSession(session)
    await this.emitScopeUpdated(session)
    return session
  }

  async createPack(name: string): Promise<PackRecord> {
    const session = await this.requireActiveSession()
    if (session.mode !== 'explore') {
      throw new Error('Pack creation requires an explore session')
    }

    const ledger = new BudgetLedger()
    ledger.hydrate(session.budget)
    const events = new FileBackedEventStream(this.store, session.id)
    const controller = new ExplorationController(this.kernel, this.router, ledger, events)
    const organizerOutput = await controller.runResearchPass({
      sessionId: session.id,
      objective: session.objective,
      scope: session.scope,
      packetContext: await this.loadSessionPacketContext(session),
      notes: this.buildExplorationNotes(session),
      evidenceRefs: this.buildEvidenceRefs(session),
      rejectedPaths: this.buildRejectedPaths(session),
      fileRefs: session.scope.selectedFiles,
      unresolvedRisks: this.buildUnresolvedRisks(session),
    })

    const pack = controller.createPack(
      {
        sessionId: session.id,
        objective: session.objective,
        scope: session.scope,
        notes: this.buildPackAssumptions(session, organizerOutput),
        evidenceRefs: this.buildEvidenceRefs(session),
        rejectedPaths: this.buildRejectedPaths(session),
        fileRefs: session.scope.selectedFiles,
        unresolvedRisks: this.buildUnresolvedRisks(session, organizerOutput),
      },
      name,
    )

    const record: PackRecord = {
      ...pack,
      sourceSessionId: session.id,
      projectId: session.projectId,
      packetId: session.packetId,
      assignmentId: session.assignmentId,
      hierarchyRole: session.hierarchyRole,
      grantedRefs: session.grantedRefs,
    }
    session.outputsByRole.organizer = organizerOutput
    session.budget = ledger.read(session.id)
    session.packIds = [...new Set([...session.packIds, record.id])]
    session.updatedAt = nowIso()
    await this.store.savePack(record)
    await this.store.saveSession(session)
    await this.store.appendEvent(session.id, {
      type: 'budget.updated',
      sessionId: session.id,
      agentRole: 'organizer',
      data: session.budget,
      timestamp: session.updatedAt,
    })
    return record
  }

  async listPacks(sessionId?: string): Promise<PackRecord[]> {
    const packs = await this.store.listPacks()
    if (!sessionId) {
      return packs
    }

    const session = await this.store.loadSession(sessionId)
    const packIds = new Set(session.packIds)
    return packs.filter((pack) => packIds.has(pack.id))
  }

  async runAgent(role: 'builder' | 'reviewer' | 'stager'): Promise<{
    session: SessionRecord
    output: string
    pendingApproval?: ApprovalRecord
  }> {
    const session = await this.requireActiveSession()
    if (session.mode !== 'execute') {
      throw new Error('Agent runs require an execute session')
    }
    if (!session.scope.scopeFrozen) {
      throw new Error('Execute scope must be frozen before agent runs')
    }

    const ledger = new BudgetLedger()
    ledger.hydrate(session.budget)
    if (ledger.isHardLimitReached(session.id)) {
      session.status = 'blocked_on_approval'
      session.updatedAt = nowIso()
      await this.store.saveSession(session)
      throw new Error('Hard budget reached. Save a snapshot or start a fresh session.')
    }

    const events = new FileBackedEventStream(this.store, session.id)
    const approvals = new PersistentApprovalGate(this.store)
    const controller = new ExecutionController(
      this.kernel,
      this.router,
      this.guard,
      this.store,
      approvals,
      ledger,
      events,
    )

    session.status = 'running'
    session.activeAgent = role
    session.updatedAt = nowIso()
    await this.store.saveSession(session)

    if (role === 'stager') {
      const request: ApprovalRequest = {
        id: createId('approval'),
        sessionId: session.id,
        kind: 'stage',
        summary: 'Run stager packaging pass',
        files: [...session.scope.selectedFiles],
        role: 'stager',
        createdAt: nowIso(),
      }
      const approved = await controller.requestApproval(request, session.id)
      if (!approved) {
        session.status = 'blocked_on_approval'
        session.updatedAt = nowIso()
        await this.store.saveSession(session)
        return {
          session,
          output: 'Stager run blocked pending approval.',
          pendingApproval: await this.store.loadApproval(request.id),
        }
      }
    }

    let output: string
    const state = {
      sessionId: session.id,
      mode: session.mode,
      status: session.status,
      objective: session.objective,
      scope: session.scope,
      packs: await Promise.all(session.packIds.map((packId) => this.store.loadPack(packId))),
      packetContext: await this.loadSessionPacketContext(session),
    }

    if (role === 'builder') {
      output = await controller.runBuilder(state)
    } else if (role === 'reviewer') {
      const builderOutput = session.outputsByRole.builder
      if (!builderOutput) {
        throw new Error('Reviewer run requires existing builder output')
      }
      output = await controller.runReviewer(state, builderOutput)
    } else {
      output = await controller.runStager(state)
    }

    session.outputsByRole[role] = output
    session.budget = ledger.read(session.id)
    if (ledger.isSoftLimitReached(session.id)) {
      session.status = 'compaction_required'
    } else if (role === 'builder') {
      session.status = 'review_pending'
    } else if (role === 'reviewer') {
      session.status = 'stage_pending'
    } else {
      session.status = 'done'
    }
    session.updatedAt = nowIso()
    await this.store.saveSession(session)
    if (role === 'reviewer') {
      await this.store.appendEvent(session.id, {
        type: 'review.passed',
        sessionId: session.id,
        agentRole: 'reviewer',
        data: { output },
        timestamp: session.updatedAt,
      })
      await this.store.appendEvent(session.id, {
        type: 'stage.ready',
        sessionId: session.id,
        agentRole: 'stager',
        data: { selectedFiles: session.scope.selectedFiles },
        timestamp: session.updatedAt,
      })
    }
    await this.store.appendEvent(session.id, {
      type: 'budget.updated',
      sessionId: session.id,
      data: session.budget,
      timestamp: session.updatedAt,
    })
    return { session, output }
  }

  async saveCheckpoint(name: string): Promise<SnapshotRecord> {
    return this.saveSnapshotLike(name, 'checkpoint')
  }

  async saveSnapshot(name: string): Promise<SnapshotRecord> {
    return this.saveSnapshotLike(name, 'snapshot')
  }

  async rollback(snapshotIdOrName: string): Promise<SessionRecord> {
    const session = await this.requireActiveSession()
    const snapshots = await this.store.listSnapshots(session.id)
    const snapshot =
      snapshots.find((candidate) => candidate.id === snapshotIdOrName) ??
      snapshots.find((candidate) => candidate.name === snapshotIdOrName)

    if (!snapshot) {
      throw new Error(`Unknown snapshot or checkpoint: ${snapshotIdOrName}`)
    }

    const restored = clone(snapshot.payload)
    restored.updatedAt = nowIso()
    await this.store.saveSession(restored)
    await this.setDexState({ activeSessionId: restored.id, activeRepoRoot: restored.repoRoot })
    await this.store.appendEvent(restored.id, {
      type: 'rollback.applied',
      sessionId: restored.id,
      data: { snapshotId: snapshot.id, snapshotName: snapshot.name },
      timestamp: restored.updatedAt,
    })
    return restored
  }

  async ingestDocument(filePath: string, mode: 'retrieve' | 'raw'): Promise<SessionRecord> {
    const session = await this.requireActiveSession()
    const resolved = this.resolveRepoPath(filePath)
    const document: IngestedDocument = {
      id: createId('ingest'),
      path: resolved,
      mode,
      retrievalHandle: mode === 'retrieve' ? `retrieve:${resolved}` : undefined,
      addedAt: nowIso(),
    }

    session.ingestions.push(document)
    session.scope.selectedDocs = [...new Set([...session.scope.selectedDocs, resolved])]
    session.updatedAt = nowIso()
    await this.store.saveSession(session)
    await this.emitScopeUpdated(session)
    return session
  }

  async approveRequest(requestId: string, mode: 'once' | 'session'): Promise<ApprovalRecord> {
    const approvals = new PersistentApprovalGate(this.store)
    await approvals.approve(requestId, mode)
    const record = await this.store.loadApproval(requestId)
    await this.store.appendEvent(record.request.sessionId, {
      type: 'approval.resolved',
      sessionId: record.request.sessionId,
      agentRole: record.request.role,
      data: { requestId, approved: true, mode },
      timestamp: nowIso(),
    })
    return record
  }

  async declineRequest(requestId: string): Promise<ApprovalRecord> {
    const approvals = new PersistentApprovalGate(this.store)
    await approvals.decline(requestId)
    const record = await this.store.loadApproval(requestId)
    await this.store.appendEvent(record.request.sessionId, {
      type: 'approval.resolved',
      sessionId: record.request.sessionId,
      agentRole: record.request.role,
      data: { requestId, approved: false },
      timestamp: nowIso(),
    })
    return record
  }

  async listApprovals(
    sessionId?: string,
    status?: 'pending' | 'approved' | 'declined',
  ): Promise<ApprovalRecord[]> {
    const approvals = await this.store.listApprovals(sessionId)
    if (!status) {
      return approvals
    }
    return approvals.filter((approval) => approval.resolutionStatus === status)
  }

  async readEvents(sessionId?: string, limit?: number): Promise<SessionEvent[]> {
    const session = await this.loadTargetSession(sessionId)
    return this.store.readEvents(session.id, limit)
  }

  async showBudget(sessionId?: string) {
    const session = await this.loadTargetSession(sessionId)
    return session.budget
  }

  async getDexState(): Promise<DexState> {
    return this.store.loadDexState()
  }

  async listSnapshots(sessionId?: string): Promise<SnapshotRecord[]> {
    const resolvedSessionId = sessionId ?? (await this.requireActiveSession()).id
    return this.store.listSnapshots(resolvedSessionId)
  }

  async initProject(options: {
    projectId: string
    projectType: string
    phase: string
    milestone: string
    rootDexOwner: string
    managerOwners?: Partial<Record<string, string>>
    uiSymbol?: string
    codeSymbol?: string
  }) {
    if (options.uiSymbol) {
      expandSymbol(options.uiSymbol, DEFAULT_SYMBOL_REGISTRY)
    }
    if (options.codeSymbol) {
      expandSymbol(options.codeSymbol, DEFAULT_SYMBOL_REGISTRY)
    }

    const manifest = createProjectManifest({
      projectId: options.projectId,
      repoRoot: this.repoRoot,
      projectType: options.projectType,
      phase: options.phase,
      milestone: options.milestone,
      rootDexOwner: options.rootDexOwner,
      managerOwners: options.managerOwners ?? {},
      selectedSymbols: {
        ui: options.uiSymbol,
        code: options.codeSymbol,
      },
    })

    await this.hierarchyStore.saveProject(manifest)
    await this.hierarchyStore.writeScaffoldFiles(manifest, DEFAULT_SYMBOL_REGISTRY)
    return manifest
  }

  async projectStatus(projectId?: string): Promise<ProjectStatus> {
    const manifest = projectId
      ? await this.hierarchyStore.loadProject(projectId)
      : await this.hierarchyStore.loadProjectByRepoRoot()
    const [packets, assignments, reports, activeSessions] = await Promise.all([
      this.hierarchyStore.listProjectPackets(manifest.projectId),
      this.hierarchyStore.listProjectAssignments(manifest.projectId),
      this.hierarchyStore.listReportsForProject(manifest.projectId),
      this.listProjectActiveSessions(manifest.projectId),
    ])
    const { memoryRecords, templates, templateSeeds } = await this.loadTemplateSeedContext(manifest)
    const seedDrift = derivePacketSeedDrift(packets, templateSeeds)
    return {
      manifest,
      packets,
      seedDrift,
      seedDependencyBacklog: deriveSeedDependencyBacklog(packets, templateSeeds),
      seedDependencyReview: deriveSeedDependencyReview(packets),
      seedMaterialization: deriveSeedMaterialization(packets, templateSeeds),
      assignments,
      reports,
      memoryRecords,
      templates,
      templateSeeds,
      decisionBacklog: await this.buildDecisionBacklog(manifest, packets, assignments),
      activeSessions,
    }
  }

  async extractMemory(sourceRepoRoot: string, selectToProjectId?: string) {
    const record = await extractMemoryRecord(sourceRepoRoot)
    const templates = deriveTemplateRecords(record)
    await this.hierarchyStore.saveMemory(record)
    await Promise.all(templates.map((template) => this.hierarchyStore.saveTemplate(template)))
    if (selectToProjectId) {
      await this.hierarchyStore.selectMemoryForProject(selectToProjectId, record.projectId)
    }
    return record
  }

  async expandHierarchySymbol(token: string) {
    return expandSymbol(token, DEFAULT_SYMBOL_REGISTRY)
  }

  async createHierarchyPacket(options: {
    projectId?: string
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
  }) {
    const manifest = options.projectId
      ? await this.hierarchyStore.loadProject(options.projectId)
      : await this.hierarchyStore.loadProjectByRepoRoot()
    const parent = options.parentPacketId
      ? await this.hierarchyStore.loadPacket(options.parentPacketId)
      : undefined
    const packet = createWorkPacket(
      manifest,
      {
        projectId: manifest.projectId,
        kind: options.kind,
        parentPacketId: options.parentPacketId,
        seedTemplateId: options.seedTemplateId,
        seedSuggestionId: options.seedSuggestionId,
        seedSignature: options.seedSignature,
        seedDependencySuggestionIds: options.seedDependencySuggestionIds,
        materializedSeedDependencyPacketIds: options.materializedSeedDependencyPacketIds,
        ownerRole: options.ownerRole,
        domain: options.domain,
        objective: options.objective,
        writeScope: options.writeScope,
        grantedRefs: options.grantedRefs,
        doneProof: options.doneProof,
        nonGoals: options.nonGoals,
      },
      parent,
    )
    await this.hierarchyStore.savePacket(packet)
    return packet
  }

  async createHierarchyPacketFromSeed(options: {
    projectId?: string
    seedRef: string
  }) {
    const manifest = options.projectId
      ? await this.hierarchyStore.loadProject(options.projectId)
      : await this.hierarchyStore.loadProjectByRepoRoot()
    const [templateId, suggestionId] = options.seedRef.split(':', 2)
    if (!templateId || !suggestionId) {
      throw new Error('packet create --from-seed requires <template-id>:<suggestion-id>')
    }

    const { templateSeeds } = await this.loadTemplateSeedContext(manifest)
    const { plan, suggestion } = findSeededPacketSuggestion(templateSeeds, templateId, suggestionId)
    const packets = await this.hierarchyStore.listProjectPackets(manifest.projectId)
    const existing = packets.find(
      (packet) =>
        packet.seedTemplateId === templateId &&
        packet.seedSuggestionId === suggestionId &&
        packet.status !== 'superseded',
    )
    if (existing) {
      throw new Error(`packet seed ${templateId}:${suggestionId} already materialized as ${existing.id}`)
    }

    const materializedDependencies = suggestion.dependsOn.map((dependencySuggestionId) => {
      const packet = packets.find(
        (entry) =>
          entry.seedTemplateId === templateId &&
          entry.seedSuggestionId === dependencySuggestionId &&
          entry.status !== 'superseded',
      )
      return {
        suggestionId: dependencySuggestionId,
        packetId: packet?.id,
      }
    })

    const missingDependencies = materializedDependencies.filter((entry) => !entry.packetId)
    if (missingDependencies.length) {
      throw new Error(
        `packet seed ${templateId}:${suggestionId} depends on ${missingDependencies
          .map((entry) => `${templateId}:${entry.suggestionId}`)
          .join(', ')} which has not been materialized`,
      )
    }

    const parentPacketId = materializedDependencies[0]?.packetId

    return this.createHierarchyPacket({
      projectId: manifest.projectId,
      parentPacketId,
      seedTemplateId: templateId,
      seedSuggestionId: suggestionId,
      seedSignature: computeSeedPacketSignature(plan, suggestion),
      seedDependencySuggestionIds: suggestion.dependsOn,
      materializedSeedDependencyPacketIds: materializedDependencies
        .map((entry) => entry.packetId)
        .filter((entry): entry is string => !!entry),
      ...materializeSeedPacketShape(plan, suggestion),
    })
  }

  async startHierarchyPacket(
    packetId: string,
  ): Promise<{ packet: WorkPacket; assignment: PacketAssignment; session: SessionRecord }> {
    const packet = await this.hierarchyStore.loadPacket(packetId)
    const assignments = await this.hierarchyStore.listAssignmentsForPacket(packet.id)
    assertCanStartPacket(packet, assignments)
    const attempt = nextAssignmentAttempt(assignments)
    const session = await this.createSession(
      mapPacketKindToSessionMode(packet.kind),
      packet.objective,
      this.repoRoot,
      {
        projectId: packet.projectId,
        packetId: packet.id,
        hierarchyRole: packet.ownerRole,
        grantedRefs: packet.grantedRefs,
      },
    )
    const assignment = createPacketAssignment({
      packet,
      sessionId: session.id,
      attempt,
    })
    session.assignmentId = assignment.id

    session.scope.selectedFiles = [...new Set(packet.writeScope.map((entry) => this.resolveRepoPath(entry)))].sort()
    if (packet.kind === 'builder_packet') {
      session.scope.scopeFrozen = true
    }
    session.updatedAt = nowIso()
    const updatedPacket = {
      ...packet,
      status: 'active' as const,
      updatedAt: session.updatedAt,
    }
    await this.hierarchyStore.savePacket(updatedPacket)
    await this.hierarchyStore.saveAssignment(assignment)
    await this.store.saveSession(session)
    await this.store.appendEvent(session.id, {
      type: 'assignment.started',
      sessionId: session.id,
      data: {
        packetId: packet.id,
        assignmentId: assignment.id,
        attempt: assignment.attempt,
        projectId: packet.projectId,
        packetKind: packet.kind,
        hierarchyRole: packet.ownerRole,
      },
      timestamp: session.updatedAt,
    })

    return { packet: updatedPacket, assignment, session }
  }

  async reportHierarchyPacket(options: {
    packetId: string
    outcome: CompletionOutcome
    filesChanged?: string[]
    proofRefs?: string[]
    risks?: string[]
    escalation?: string
    summary: string
    fromSession?: boolean
    sessionId?: string
  }) {
    const packet = await this.hierarchyStore.loadPacket(options.packetId)
    let session: SessionRecord | undefined
    if (options.fromSession) {
      session = await this.loadTargetSession(options.sessionId)
      if (session.packetId !== packet.id) {
        throw new Error(`Session ${session.id} is not bound to packet ${packet.id}`)
      }
    }
    const assignment = session?.assignmentId
      ? await this.hierarchyStore.loadAssignment(session.assignmentId)
      : await this.loadActiveAssignment(packet.id)
    if (session && session.assignmentId !== assignment.id) {
      throw new Error(`Session ${session.id} is not bound to assignment ${assignment.id}`)
    }
    const report = createCompletionReport({
      packetId: packet.id,
      assignmentId: assignment.id,
      attempt: assignment.attempt,
      outcome: options.outcome,
      filesChanged: session
        ? [...new Set([...(options.filesChanged ?? []), ...session.scope.selectedFiles])]
        : options.filesChanged,
      proofRefs: session
        ? [...new Set([...(options.proofRefs ?? []), `session:${session.id}`])]
        : options.proofRefs,
      risks: options.risks,
      escalation: options.escalation,
      summary: options.summary,
    })
    const updatedAssignment: PacketAssignment = {
      ...assignment,
      status: 'reported' as const,
      reportId: report.id,
      updatedAt: nowIso(),
    }
    const updatedPacket = {
      ...packet,
      status: 'reported' as const,
      reportId: report.id,
      updatedAt: updatedAssignment.updatedAt,
    }
    await this.hierarchyStore.savePacket(updatedPacket)
    await this.hierarchyStore.saveAssignment(updatedAssignment)
    await this.hierarchyStore.saveReport(report)
    const assignmentSession = session ?? (await this.store.loadSession(assignment.sessionId))
    assignmentSession.status = 'done'
    assignmentSession.updatedAt = nowIso()
    await this.store.saveSession(assignmentSession)
    await this.store.appendEvent(assignmentSession.id, {
      type: 'report.submitted',
      sessionId: assignmentSession.id,
      data: {
        packetId: packet.id,
        assignmentId: assignment.id,
        reportId: report.id,
        outcome: report.outcome,
      },
      timestamp: assignmentSession.updatedAt,
    })
    return {
      packet: updatedPacket,
      assignment: updatedAssignment,
      report,
    }
  }

  async decideHierarchyPacket(options: {
    packetId: string
    reportId: string
    deciderRole: string
    decision: PacketDecision
    summary: string
  }) {
    const packet = await this.hierarchyStore.loadPacket(options.packetId)
    const report = await this.hierarchyStore.loadReport(options.reportId)
    if (report.packetId !== packet.id) {
      throw new Error(`Report ${report.id} does not belong to packet ${packet.id}`)
    }
    const assignment = await this.hierarchyStore.loadAssignment(report.assignmentId)
    if (assignment.status !== 'reported' || packet.status !== 'reported') {
      throw new Error(`packet ${packet.id} is not awaiting a decision`)
    }
    const manifest = await this.hierarchyStore.loadProject(packet.projectId)
    const parent = packet.parentPacketId
      ? await this.hierarchyStore.loadPacket(packet.parentPacketId)
      : undefined
    const expectedDeciderRole = resolvePacketDecisionRole(manifest, packet, parent)
    if (options.deciderRole !== expectedDeciderRole) {
      throw new Error(
        `packet ${packet.id} requires decision by ${expectedDeciderRole}, not ${options.deciderRole}`,
      )
    }
    const decision = createPacketDecision({
      packetId: packet.id,
      reportId: report.id,
      assignmentId: assignment.id,
      decision: options.decision,
      decidedByRole: options.deciderRole,
      summary: options.summary,
    })
    const updatedAssignment: PacketAssignment = {
      ...assignment,
      status: options.decision === 'accept' ? 'accepted' : 'rejected',
      updatedAt: nowIso(),
    }
    const updatedPacket = {
      ...packet,
      status: resolvePacketStatusFromDecision(report.outcome, options.decision),
      updatedAt: updatedAssignment.updatedAt,
    }
    await this.hierarchyStore.saveDecision(decision)
    await this.hierarchyStore.saveAssignment(updatedAssignment)
    await this.hierarchyStore.savePacket(updatedPacket)

    const session = await this.store.loadSession(assignment.sessionId)
    await this.store.appendEvent(session.id, {
      type: options.decision === 'accept' ? 'report.accepted' : 'report.rejected',
      sessionId: session.id,
      data: {
        packetId: packet.id,
        assignmentId: assignment.id,
        reportId: report.id,
        decisionId: decision.id,
        decidedByRole: options.deciderRole,
        packetStatus: updatedPacket.status,
      },
      timestamp: nowIso(),
    })

    return {
      packet: updatedPacket,
      assignment: updatedAssignment,
      report,
      decision,
      expectedDeciderRole,
    }
  }

  private async saveSnapshotLike(
    name: string,
    kind: 'snapshot' | 'checkpoint',
  ): Promise<SnapshotRecord> {
    const session = await this.requireActiveSession()
    const snapshotId = await this.store.saveNamedSnapshot(session.id, name, kind, session)
    if (kind === 'snapshot') {
      session.snapshotIds.push(snapshotId)
    } else {
      session.checkpointIds.push(snapshotId)
    }
    session.updatedAt = nowIso()
    await this.store.saveSession(session)
    await this.store.updateSnapshotPayload(snapshotId, session)
    await this.store.appendEvent(session.id, {
      type: 'snapshot.created',
      sessionId: session.id,
      data: { snapshotId, name, kind },
      timestamp: session.updatedAt,
    })
    return this.store.loadSnapshotRecord(snapshotId)
  }

  private async emitScopeUpdated(session: SessionRecord): Promise<void> {
    await this.store.appendEvent(session.id, {
      type: 'scope.updated',
      sessionId: session.id,
      data: session.scope,
      timestamp: session.updatedAt,
    })
  }

  private buildCompactedSummary(session: SessionRecord): string {
    return [
      `objective=${session.objective}`,
      `files=${session.scope.selectedFiles.length}`,
      `docs=${session.scope.selectedDocs.length}`,
      `packs=${session.packIds.length}`,
      `ingestions=${session.ingestions.length}`,
      `outputs=${Object.keys(session.outputsByRole).length}`,
    ].join(' ')
  }

  private buildPromotedSummary(pack: PackRecord): string {
    return [
      `promoted_from=${pack.id}`,
      `objective=${pack.objective}`,
      `files=${pack.fileRefs.length}`,
      `evidence=${pack.evidenceRefs.length}`,
      `risks=${pack.unresolvedRisks.length}`,
    ].join(' ')
  }

  private renderPackSummary(pack: PackRecord): string {
    return [
      `Pack: ${pack.name}`,
      `Objective: ${pack.objective}`,
      `Assumptions: ${pack.assumptions.join('; ') || 'none'}`,
      `Evidence: ${pack.evidenceRefs.join('; ') || 'none'}`,
      `Risks: ${pack.unresolvedRisks.join('; ') || 'none'}`,
    ].join('\n')
  }

  private buildExplorationNotes(session: SessionRecord): string[] {
    return [
      ...this.extractStructuredLines(session.outputsByRole.organizer),
      ...(session.compactedSummary ? [session.compactedSummary] : []),
      `Selected files: ${session.scope.selectedFiles.length}`,
      `Selected docs: ${session.scope.selectedDocs.length}`,
      `Ingestions: ${session.ingestions.length}`,
    ]
  }

  private buildPackAssumptions(session: SessionRecord, organizerOutput: string): string[] {
    const assumptions = [
      `Objective remains ${session.objective}.`,
      `Worktree is ${session.worktreePath}.`,
      ...this.extractStructuredLines(organizerOutput),
    ]

    if (session.scope.selectedFiles.length) {
      assumptions.push(`Primary files in scope: ${session.scope.selectedFiles.slice(0, 5).join(', ')}.`)
    }

    if (session.scope.selectedDocs.length) {
      assumptions.push(`Evidence docs available: ${session.scope.selectedDocs.slice(0, 3).join(', ')}.`)
    }

    return assumptions
  }

  private buildEvidenceRefs(session: SessionRecord): string[] {
    return [...new Set([...session.scope.selectedDocs, ...session.ingestions.map((entry) => entry.path)])]
  }

  private buildRejectedPaths(session: SessionRecord): string[] {
    const reviewerLines = this.extractStructuredLines(session.outputsByRole.reviewer)
    return reviewerLines.filter((line) =>
      line.toLowerCase().startsWith('reject:') || line.toLowerCase().startsWith('avoid:'),
    )
  }

  private buildUnresolvedRisks(session: SessionRecord, organizerOutput?: string): string[] {
    const risks: string[] = []
    if (!session.scope.selectedFiles.length) {
      risks.push('No selected files are in scope yet.')
    }
    if (!session.scope.selectedDocs.length && !session.ingestions.length) {
      risks.push('No evidence documents or ingestions are attached yet.')
    }
    if (session.status === 'compaction_required') {
      risks.push('Session is at or beyond the soft budget and needs compaction.')
    }
    for (const line of this.extractStructuredLines(organizerOutput)) {
      if (line.toLowerCase().startsWith('risk:')) {
        risks.push(line)
      }
    }
    return risks
  }

  private extractStructuredLines(value?: string): string[] {
    if (!value) {
      return []
    }

    const lines = value
      .split('\n')
      .map((line) => line.trim())
      .map((line) => line.replace(/^[*-]\s*/, ''))
      .filter(Boolean)
      .filter((line) => !/stub run completed/i.test(line))

    return [...new Set(lines.slice(0, 8))]
  }

  private async loadTemplateSeedContext(manifest: {
    memorySources: string[]
  }): Promise<{
    memoryRecords: Awaited<ReturnType<HierarchyStore['loadMemory']>>[]
    templates: Awaited<ReturnType<HierarchyStore['loadTemplate']>>[]
    templateSeeds: SeededTemplatePlan[]
  }> {
    const memoryRecords = await Promise.all(
      manifest.memorySources.map((memoryProjectId) => this.hierarchyStore.loadMemory(memoryProjectId)),
    )
    const templateIds = [...new Set(memoryRecords.flatMap((record) => record.linkedTemplateIds))].sort()
    const templates = await Promise.all(
      templateIds.map((templateId) => this.hierarchyStore.loadTemplate(templateId)),
    )
    return {
      memoryRecords,
      templates,
      templateSeeds: templates.map((template) => deriveSeededTemplatePlan(template)),
    }
  }

  private async listProjectActiveSessions(projectId: string): Promise<ProjectStatusSessionSummary[]> {
    const sessions = await this.store.listSessions()
    return sessions
      .filter(
        (session) =>
          session.projectId === projectId &&
          !!session.packetId &&
          session.status !== 'done' &&
          session.status !== 'failed',
      )
      .map((session) => ({
        id: session.id,
        projectId,
        packetId: session.packetId!,
        assignmentId: session.assignmentId,
        hierarchyRole: session.hierarchyRole,
        sessionMode: session.mode,
        sessionStatus: session.status,
        updatedAt: session.updatedAt,
      }))
  }

  private async buildDecisionBacklog(
    manifest: Awaited<ReturnType<HierarchyStore['loadProject']>>,
    packets: WorkPacket[],
    assignments: PacketAssignment[],
  ) {
    const packetById = new Map(packets.map((packet) => [packet.id, packet]))
    return assignments
      .filter((assignment) => assignment.status === 'reported' && !!assignment.reportId)
      .map((assignment) => {
        const packet = packetById.get(assignment.packetId)
        if (!packet || !assignment.reportId) {
          return undefined
        }
        const parent = packet.parentPacketId ? packetById.get(packet.parentPacketId) : undefined
        return {
          packetId: packet.id,
          reportId: assignment.reportId,
          assignmentId: assignment.id,
          expectedDeciderRole: resolvePacketDecisionRole(manifest, packet, parent),
          updatedAt: assignment.updatedAt,
        }
      })
      .filter((entry): entry is NonNullable<typeof entry> => !!entry)
      .sort((left, right) => right.updatedAt.localeCompare(left.updatedAt))
  }

  private async loadActiveAssignment(packetId: string): Promise<PacketAssignment> {
    const assignments = await this.hierarchyStore.listAssignmentsForPacket(packetId)
    const active = assignments.find((assignment) => assignment.status === 'active')
    if (!active) {
      throw new Error(`packet ${packetId} does not have an active assignment`)
    }
    return active
  }

  private async loadSessionPacketContext(
    session: SessionRecord,
  ): Promise<HierarchyPacketContext | undefined> {
    if (!session.packetId || !session.projectId) {
      return undefined
    }

    const packet = await this.hierarchyStore.loadPacket(session.packetId)
    return {
      projectId: session.projectId,
      packetId: packet.id,
      assignmentId: session.assignmentId,
      attempt: session.assignmentId
        ? (await this.hierarchyStore.loadAssignment(session.assignmentId)).attempt
        : undefined,
      hierarchyRole: packet.ownerRole,
      objective: packet.objective,
      grantedRefs: session.grantedRefs ?? packet.grantedRefs,
      doneProof: packet.doneProof,
      nonGoals: packet.nonGoals,
    }
  }

  private async requireActiveSession(): Promise<SessionRecord> {
    const state = await this.store.loadDexState()
    if (!state.activeSessionId) {
      throw new Error('No active session')
    }
    return this.store.loadSession(state.activeSessionId)
  }

  private async loadTargetSession(sessionId?: string): Promise<SessionRecord> {
    if (sessionId) {
      return this.store.loadSession(sessionId)
    }
    return this.requireActiveSession()
  }

  private async setDexState(next: DexState): Promise<void> {
    await this.store.saveDexState(next)
  }

  private assertScopeMutable(session: SessionRecord): void {
    if (session.scope.scopeFrozen) {
      throw new Error('Scope is frozen')
    }
  }

  private resolveRepoPath(filePath: string): string {
    return path.resolve(this.repoRoot, filePath)
  }
}
