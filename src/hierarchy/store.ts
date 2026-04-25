import fs from 'node:fs/promises'
import path from 'node:path'

import { normalizeMemoryRecord } from './memory'
import {
  derivePacketSeedDrift,
  deriveSeedDependencyBacklog,
  deriveSeedDependencyReview,
  deriveSeedMaterialization,
} from './seed-status'
import { DEFAULT_SYMBOL_REGISTRY, expandSymbol } from './symbols'
import { deriveSeededTemplatePlan, normalizeTemplateRecord } from './templates'
import {
  CompletionReport,
  DecisionBacklogEntry,
  GlobalProjectCatalogEntry,
  MemoryRecord,
  PacketAssignment,
  PacketDecisionRecord,
  ProjectManifest,
  SeededTemplatePlan,
  SymbolRegistry,
  TemplateRecord,
  WorkPacket,
  normalizeLegacyPacketStatus,
} from './types'

async function ensureDir(dirPath: string): Promise<void> {
  await fs.mkdir(dirPath, { recursive: true })
}

async function readJsonFile<T>(filePath: string, fallback?: T): Promise<T> {
  try {
    const raw = await fs.readFile(filePath, 'utf8')
    return JSON.parse(raw) as T
  } catch (error) {
    if ((error as { code?: string }).code === 'ENOENT' && fallback !== undefined) {
      return fallback
    }
    throw error
  }
}

async function writeJsonFile(filePath: string, value: unknown): Promise<void> {
  await ensureDir(path.dirname(filePath))
  await fs.writeFile(filePath, JSON.stringify(value, null, 2) + '\n', 'utf8')
}

async function writeTextFile(filePath: string, value: string): Promise<void> {
  await ensureDir(path.dirname(filePath))
  await fs.writeFile(filePath, value, 'utf8')
}

function yamlScalar(value: unknown): string {
  if (typeof value === 'number' || typeof value === 'boolean') {
    return String(value)
  }
  const text = String(value ?? '')
  if (!text.length) {
    return '""'
  }
  if (/^[A-Za-z0-9._/-]+$/.test(text)) {
    return text
  }
  return JSON.stringify(text)
}

function toYaml(value: unknown, indent = 0): string {
  const prefix = ' '.repeat(indent)

  if (Array.isArray(value)) {
    if (!value.length) {
      return `${prefix}[]`
    }
    return value
      .map((entry) => {
        if (entry && typeof entry === 'object' && !Array.isArray(entry)) {
          return `${prefix}-\n${toYaml(entry, indent + 2)}`
        }
        return `${prefix}- ${yamlScalar(entry)}`
      })
      .join('\n')
  }

  if (value && typeof value === 'object') {
    const entries = Object.entries(value as Record<string, unknown>)
    if (!entries.length) {
      return `${prefix}{}`
    }
    return entries
      .map(([key, entryValue]) => {
        if (entryValue && typeof entryValue === 'object') {
          return `${prefix}${key}:\n${toYaml(entryValue, indent + 2)}`
        }
        return `${prefix}${key}: ${yamlScalar(entryValue)}`
      })
      .join('\n')
  }

  return `${prefix}${yamlScalar(value)}`
}

function nowIso(): string {
  return new Date().toISOString()
}

export function resolveDexHomeRoot(): string {
  if (process.env.DEX_HOME_ROOT) {
    return path.resolve(process.env.DEX_HOME_ROOT)
  }
  return path.resolve(__dirname, '../..')
}

export class HierarchyStore {
  readonly repoRoot: string
  readonly dexHomeRoot: string
  readonly globalRoot: string
  readonly globalProjectsDir: string
  readonly globalPacketsDir: string
  readonly globalAssignmentsDir: string
  readonly globalReportsDir: string
  readonly globalDecisionsDir: string
  readonly globalMemoryDir: string
  readonly globalTemplatesDir: string
  readonly globalIndexesDir: string
  readonly globalCatalogFile: string
  readonly localRoot: string
  readonly localRootDir: string
  readonly localManagersDir: string
  readonly localPacketsDir: string
  readonly localSymbolsDir: string
  readonly localMemoryDir: string
  readonly localTemplatesDir: string
  readonly localDocsDir: string
  readonly localManifestYaml: string
  readonly localManifestJson: string
  readonly localSymbolRegistryJson: string

  constructor(repoRoot: string, dexHomeRoot = resolveDexHomeRoot()) {
    this.repoRoot = path.resolve(repoRoot)
    this.dexHomeRoot = path.resolve(dexHomeRoot)
    this.globalRoot = path.join(this.dexHomeRoot, 'data', 'hierarchy')
    this.globalProjectsDir = path.join(this.globalRoot, 'projects')
    this.globalPacketsDir = path.join(this.globalRoot, 'packets')
    this.globalAssignmentsDir = path.join(this.globalRoot, 'assignments')
    this.globalReportsDir = path.join(this.globalRoot, 'reports')
    this.globalDecisionsDir = path.join(this.globalRoot, 'decisions')
    this.globalMemoryDir = path.join(this.globalRoot, 'memory')
    this.globalTemplatesDir = path.join(this.globalRoot, 'templates')
    this.globalIndexesDir = path.join(this.globalRoot, 'indexes')
    this.globalCatalogFile = path.join(this.globalIndexesDir, 'projects.catalog.json')
    this.localRoot = path.join(this.repoRoot, '.project_os')
    this.localRootDir = path.join(this.localRoot, 'root')
    this.localManagersDir = path.join(this.localRoot, 'managers')
    this.localPacketsDir = path.join(this.localRoot, 'packets')
    this.localSymbolsDir = path.join(this.localRoot, 'symbols')
    this.localMemoryDir = path.join(this.localRoot, 'memory')
    this.localTemplatesDir = path.join(this.localRoot, 'templates')
    this.localDocsDir = path.join(this.localRoot, 'docs')
    this.localManifestYaml = path.join(this.localRootDir, 'project_manifest.yaml')
    this.localManifestJson = path.join(this.localRootDir, 'project_manifest.json')
    this.localSymbolRegistryJson = path.join(this.localSymbolsDir, 'symbol_registry.json')
  }

  async init(): Promise<void> {
    await Promise.all([
      ensureDir(this.globalProjectsDir),
      ensureDir(this.globalPacketsDir),
      ensureDir(this.globalAssignmentsDir),
      ensureDir(this.globalReportsDir),
      ensureDir(this.globalDecisionsDir),
      ensureDir(this.globalMemoryDir),
      ensureDir(this.globalTemplatesDir),
      ensureDir(this.globalIndexesDir),
      ensureDir(this.localRootDir),
      ensureDir(this.localManagersDir),
      ensureDir(this.localPacketsDir),
      ensureDir(this.localSymbolsDir),
      ensureDir(this.localMemoryDir),
      ensureDir(this.localTemplatesDir),
      ensureDir(this.localDocsDir),
    ])
  }

  async loadGlobalCatalog(): Promise<GlobalProjectCatalogEntry[]> {
    await this.init()
    const entries = await readJsonFile<GlobalProjectCatalogEntry[]>(this.globalCatalogFile, [])
    return entries.sort((left, right) => right.updatedAt.localeCompare(left.updatedAt))
  }

  async saveGlobalCatalog(entries: GlobalProjectCatalogEntry[]): Promise<void> {
    await this.init()
    await writeJsonFile(this.globalCatalogFile, entries)
  }

  async saveProjectManifest(manifest: ProjectManifest): Promise<void> {
    await this.init()
    await writeJsonFile(this.localManifestJson, manifest)
    await writeTextFile(this.localManifestYaml, `${toYaml(manifest)}\n`)
  }

  async loadProjectManifest(): Promise<ProjectManifest | undefined> {
    await this.init()
    return readJsonFile<ProjectManifest | undefined>(this.localManifestJson, undefined)
  }

  async saveProject(manifest: ProjectManifest): Promise<void> {
    await this.init()
    await this.saveProjectManifest(manifest)
    await writeJsonFile(path.join(this.globalProjectsDir, `${manifest.projectId}.json`), manifest)

    const catalog = await this.loadGlobalCatalog()
    const entry: GlobalProjectCatalogEntry = {
      projectId: manifest.projectId,
      name: manifest.projectId,
      repoRoot: manifest.repoRoot,
      manifestPath: this.localManifestJson,
      createdAt: manifest.createdAt,
      updatedAt: manifest.updatedAt,
    }
    const index = catalog.findIndex((current) => current.projectId === manifest.projectId)
    if (index >= 0) {
      catalog[index] = entry
    } else {
      catalog.push(entry)
    }
    await this.saveGlobalCatalog(catalog)

    const repoIndexPath = path.join(this.globalIndexesDir, 'repo_roots.json')
    const repoIndex = await readJsonFile<Record<string, string>>(repoIndexPath, {})
    repoIndex[manifest.repoRoot] = manifest.projectId
    await writeJsonFile(repoIndexPath, repoIndex)
  }

  async loadProject(projectId: string): Promise<ProjectManifest> {
    await this.init()
    return readJsonFile<ProjectManifest>(path.join(this.globalProjectsDir, `${projectId}.json`))
  }

  async loadProjectByRepoRoot(): Promise<ProjectManifest> {
    await this.init()
    const local = await this.loadProjectManifest()
    if (local) {
      return local
    }
    const repoIndexPath = path.join(this.globalIndexesDir, 'repo_roots.json')
    const repoIndex = await readJsonFile<Record<string, string>>(repoIndexPath, {})
    const projectId = repoIndex[this.repoRoot]
    if (!projectId) {
      throw new Error(`No project registered for repo root ${this.repoRoot}`)
    }
    return this.loadProject(projectId)
  }

  async savePacket(packet: WorkPacket): Promise<void> {
    await this.init()
    await writeJsonFile(path.join(this.globalPacketsDir, `${packet.id}.json`), packet)
    await writeTextFile(path.join(this.localPacketsDir, `${packet.id}.md`), this.renderPacketMarkdown(packet))
    const manifest = await this.loadProjectManifest()
    if (manifest && manifest.projectId === packet.projectId) {
      const registry = (await this.loadSymbolRegistry()) ?? DEFAULT_SYMBOL_REGISTRY
      await this.syncLocalTemplateSelections(manifest, registry)
    }
  }

  async loadPacket(packetId: string): Promise<WorkPacket> {
    await this.init()
    const packet = await readJsonFile<WorkPacket>(path.join(this.globalPacketsDir, `${packetId}.json`))
    return {
      ...packet,
      status: normalizeLegacyPacketStatus(packet.status),
    }
  }

  async listProjectPackets(projectId: string): Promise<WorkPacket[]> {
    await this.init()
    const names = await fs.readdir(this.globalPacketsDir)
    const packets = await Promise.all(
      names
        .filter((name) => name.endsWith('.json'))
        .map(async (name) => {
          const packet = await readJsonFile<WorkPacket>(path.join(this.globalPacketsDir, name))
          return {
            ...packet,
            status: normalizeLegacyPacketStatus(packet.status),
          }
        }),
    )
    return packets
      .filter((packet) => packet.projectId === projectId)
      .sort((left, right) => right.createdAt.localeCompare(left.createdAt))
  }

  async saveAssignment(assignment: PacketAssignment): Promise<void> {
    await this.init()
    await writeJsonFile(path.join(this.globalAssignmentsDir, `${assignment.id}.json`), assignment)
    await writeTextFile(
      path.join(this.localPacketsDir, `${assignment.packetId}.assignment-attempt-${String(assignment.attempt).padStart(3, '0')}.md`),
      this.renderAssignmentMarkdown(assignment),
    )
    await this.refreshLocalRootMirrorForProject(assignment.projectId)
  }

  async loadAssignment(assignmentId: string): Promise<PacketAssignment> {
    await this.init()
    return readJsonFile<PacketAssignment>(path.join(this.globalAssignmentsDir, `${assignmentId}.json`))
  }

  async listAssignmentsForPacket(packetId: string): Promise<PacketAssignment[]> {
    await this.init()
    const names = await fs.readdir(this.globalAssignmentsDir)
    const assignments = await Promise.all(
      names
        .filter((name) => name.endsWith('.json'))
        .map((name) => readJsonFile<PacketAssignment>(path.join(this.globalAssignmentsDir, name))),
    )
    return assignments
      .filter((assignment) => assignment.packetId === packetId)
      .sort((left, right) => right.attempt - left.attempt || right.createdAt.localeCompare(left.createdAt))
  }

  async listProjectAssignments(projectId: string): Promise<PacketAssignment[]> {
    await this.init()
    const names = await fs.readdir(this.globalAssignmentsDir)
    const assignments = await Promise.all(
      names
        .filter((name) => name.endsWith('.json'))
        .map((name) => readJsonFile<PacketAssignment>(path.join(this.globalAssignmentsDir, name))),
    )
    return assignments
      .filter((assignment) => assignment.projectId === projectId)
      .sort((left, right) => right.createdAt.localeCompare(left.createdAt))
  }

  async saveReport(report: CompletionReport): Promise<void> {
    await this.init()
    await writeJsonFile(path.join(this.globalReportsDir, `${report.id}.json`), report)
    await writeTextFile(
      path.join(this.localPacketsDir, `${report.packetId}.report.md`),
      this.renderReportMarkdown(report),
    )
    const packet = await this.loadPacket(report.packetId)
    await this.refreshLocalRootMirrorForProject(packet.projectId)
  }

  async loadReport(reportId: string): Promise<CompletionReport> {
    await this.init()
    return readJsonFile<CompletionReport>(path.join(this.globalReportsDir, `${reportId}.json`))
  }

  async listReportsForProject(projectId: string): Promise<CompletionReport[]> {
    const packets = await this.listProjectPackets(projectId)
    const packetIds = new Set(packets.map((packet) => packet.id))
    const names = await fs.readdir(this.globalReportsDir)
    const reports = await Promise.all(
      names
        .filter((name) => name.endsWith('.json'))
        .map((name) => readJsonFile<CompletionReport>(path.join(this.globalReportsDir, name))),
    )
    return reports
      .filter((report) => packetIds.has(report.packetId))
      .sort((left, right) => right.createdAt.localeCompare(left.createdAt))
  }

  async saveDecision(decision: PacketDecisionRecord): Promise<void> {
    await this.init()
    await writeJsonFile(path.join(this.globalDecisionsDir, `${decision.id}.json`), decision)
    await writeTextFile(
      path.join(this.localPacketsDir, `${decision.packetId}.decision-${decision.id}.md`),
      this.renderDecisionMarkdown(decision),
    )
    const packet = await this.loadPacket(decision.packetId)
    await this.refreshLocalRootMirrorForProject(packet.projectId)
  }

  async loadDecision(decisionId: string): Promise<PacketDecisionRecord> {
    await this.init()
    return readJsonFile<PacketDecisionRecord>(path.join(this.globalDecisionsDir, `${decisionId}.json`))
  }

  async listProjectDecisions(projectId: string): Promise<PacketDecisionRecord[]> {
    const packets = await this.listProjectPackets(projectId)
    const packetIds = new Set(packets.map((packet) => packet.id))
    const names = await fs.readdir(this.globalDecisionsDir)
    const decisions = await Promise.all(
      names
        .filter((name) => name.endsWith('.json'))
        .map((name) => readJsonFile<PacketDecisionRecord>(path.join(this.globalDecisionsDir, name))),
    )
    return decisions
      .filter((decision) => packetIds.has(decision.packetId))
      .sort((left, right) => right.createdAt.localeCompare(left.createdAt))
  }

  async saveMemory(record: MemoryRecord): Promise<void> {
    await this.init()
    await writeJsonFile(
      path.join(this.globalMemoryDir, `${record.projectId}.json`),
      normalizeMemoryRecord(record),
    )
    await this.refreshLocalTemplateSelectionsIfNeeded({ memoryProjectId: record.projectId })
  }

  async loadMemory(projectId: string): Promise<MemoryRecord> {
    await this.init()
    return normalizeMemoryRecord(
      await readJsonFile<MemoryRecord>(path.join(this.globalMemoryDir, `${projectId}.json`)),
    )
  }

  async listMemory(): Promise<MemoryRecord[]> {
    await this.init()
    const names = await fs.readdir(this.globalMemoryDir)
    const records = await Promise.all(
      names
        .filter((name) => name.endsWith('.json'))
        .map(async (name) =>
          normalizeMemoryRecord(
            await readJsonFile<MemoryRecord>(path.join(this.globalMemoryDir, name)),
          ),
        ),
    )
    return records.sort((left, right) => right.createdAt.localeCompare(left.createdAt))
  }

  async saveTemplate(record: TemplateRecord): Promise<void> {
    await this.init()
    await writeJsonFile(
      path.join(this.globalTemplatesDir, `${record.templateId}.json`),
      normalizeTemplateRecord(record),
    )
    await this.refreshLocalTemplateSelectionsIfNeeded({ templateId: record.templateId })
  }

  async loadTemplate(templateId: string): Promise<TemplateRecord> {
    await this.init()
    return normalizeTemplateRecord(
      await readJsonFile<TemplateRecord>(path.join(this.globalTemplatesDir, `${templateId}.json`)),
    )
  }

  async listTemplates(): Promise<TemplateRecord[]> {
    await this.init()
    const names = await fs.readdir(this.globalTemplatesDir)
    const records = await Promise.all(
      names
        .filter((name) => name.endsWith('.json'))
        .map(async (name) =>
          normalizeTemplateRecord(
            await readJsonFile<TemplateRecord>(path.join(this.globalTemplatesDir, name)),
          ),
        ),
    )
    return records.sort((left, right) => left.templateId.localeCompare(right.templateId))
  }

  async selectMemoryForProject(projectId: string, memoryProjectId: string): Promise<ProjectManifest> {
    const manifest = await this.loadProject(projectId)
    const memoryRecord = await this.loadMemory(memoryProjectId)
    manifest.memorySources = [...new Set([...manifest.memorySources, memoryProjectId])].sort()
    manifest.updatedAt = nowIso()
    await this.saveProject(manifest)
    await writeJsonFile(path.join(this.localMemoryDir, `${memoryProjectId}.json`), memoryRecord)
    const registry = (await this.loadSymbolRegistry()) ?? DEFAULT_SYMBOL_REGISTRY
    await this.syncLocalTemplateSelections(manifest, registry)
    return manifest
  }

  async saveSymbolRegistry(registry: SymbolRegistry): Promise<void> {
    await this.init()
    await writeJsonFile(this.localSymbolRegistryJson, registry)
  }

  async loadSymbolRegistry(): Promise<SymbolRegistry | undefined> {
    await this.init()
    return readJsonFile<SymbolRegistry | undefined>(this.localSymbolRegistryJson, undefined)
  }

  async writeScaffoldFiles(
    manifest: ProjectManifest,
    registry: SymbolRegistry = DEFAULT_SYMBOL_REGISTRY,
  ): Promise<void> {
    await this.init()
    await this.saveSymbolRegistry(registry)

    await Promise.all([
      writeTextFile(
        path.join(this.localRoot, 'README.md'),
        [
          '# Dex Hierarchy Control Plane v1',
          '',
          `Project: ${manifest.projectId}`,
          `Repo Root: ${manifest.repoRoot}`,
          '',
        ].join('\n'),
      ),
      writeTextFile(path.join(this.localRootDir, 'roadmap.md'), this.renderRoadmap(manifest)),
      writeTextFile(
        path.join(this.localRootDir, 'decisions.md'),
        '# Decisions\n\n- Project scaffold initialized.\n',
      ),
      writeTextFile(
        path.join(this.localRootDir, 'packet_ledger.md'),
        '# Packet Ledger\n\n| Packet | Kind | Owner | Status | Latest Attempt | Latest Decision |\n| --- | --- | --- | --- | --- | --- |\n',
      ),
      writeTextFile(path.join(this.localManagersDir, 'backend.md'), this.renderManagerDoc('backend')),
      writeTextFile(path.join(this.localManagersDir, 'ui.md'), this.renderManagerDoc('ui')),
      writeTextFile(path.join(this.localManagersDir, 'data.md'), this.renderManagerDoc('data')),
      writeTextFile(path.join(this.localManagersDir, 'docs.md'), this.renderManagerDoc('docs')),
      writeTextFile(
        path.join(this.localSymbolsDir, 'ui_symbols.yaml'),
        `${toYaml({
          version: registry.version,
          entries: Object.fromEntries(
            Object.entries(registry.entries).filter(([, entry]) => entry.family === 'ui'),
          ),
        })}\n`,
      ),
      writeTextFile(
        path.join(this.localSymbolsDir, 'code_symbols.yaml'),
        `${toYaml({
          version: registry.version,
          entries: Object.fromEntries(
            Object.entries(registry.entries).filter(([, entry]) => entry.family === 'code'),
          ),
        })}\n`,
      ),
      writeTextFile(
        path.join(this.localDocsDir, 'project-brief.md'),
        this.renderProjectBrief(manifest, []),
      ),
      writeTextFile(
        path.join(this.localDocsDir, 'operating-model.md'),
        this.renderOperatingModel([]),
      ),
      writeTextFile(
        path.join(this.localMemoryDir, 'README.md'),
        '# Memory\n\nSelected memory records are mirrored here as structured JSON references.\n',
      ),
    ])

    await this.syncLocalTemplateSelections(manifest, registry)
  }

  private renderPacketMarkdown(packet: WorkPacket): string {
    return [
      `# ${packet.id}`,
      '',
      `- kind: ${packet.kind}`,
      `- project: ${packet.projectId}`,
      `- seed_template: ${packet.seedTemplateId ?? 'none'}`,
      `- seed_suggestion: ${packet.seedSuggestionId ?? 'none'}`,
      `- seed_signature: ${packet.seedSignature ?? 'none'}`,
      `- seed_dependency_suggestions: ${packet.seedDependencySuggestionIds.join(', ') || 'none'}`,
      `- materialized_seed_dependencies: ${packet.materializedSeedDependencyPacketIds.join(', ') || 'none'}`,
      `- runtime_seed_parent_suggestion: ${packet.seedDependencySuggestionIds[0] ?? 'none'}`,
      `- runtime_seed_parent_packet: ${packet.materializedSeedDependencyPacketIds[0] ?? 'none'}`,
      `- graph_only_seed_dependencies: ${packet.seedDependencySuggestionIds.slice(1).join(', ') || 'none'}`,
      `- graph_only_materialized_seed_dependencies: ${packet.materializedSeedDependencyPacketIds.slice(1).join(', ') || 'none'}`,
      `- owner: ${packet.ownerRole}`,
      `- domain: ${packet.domain}`,
      `- objective: ${packet.objective}`,
      `- parent: ${packet.parentPacketId ?? 'none'}`,
      `- status: ${packet.status}`,
      '',
      '## Write Scope',
      ...(packet.writeScope.length ? packet.writeScope.map((entry) => `- ${entry}`) : ['- none']),
      '',
      '## Granted Refs',
      ...(packet.grantedRefs.length ? packet.grantedRefs.map((entry) => `- ${entry}`) : ['- none']),
      '',
      '## Done Proof',
      ...(packet.doneProof.length ? packet.doneProof.map((entry) => `- ${entry}`) : ['- none']),
      '',
      '## Non Goals',
      ...(packet.nonGoals.length ? packet.nonGoals.map((entry) => `- ${entry}`) : ['- none']),
      '',
    ].join('\n')
  }

  private renderPacketLedger(
    packets: WorkPacket[],
    assignments: PacketAssignment[],
    decisions: PacketDecisionRecord[],
  ): string {
    const latestAssignmentByPacketId = new Map<string, PacketAssignment>()
    for (const assignment of assignments) {
      const current = latestAssignmentByPacketId.get(assignment.packetId)
      if (!current || assignment.attempt > current.attempt || assignment.updatedAt > current.updatedAt) {
        latestAssignmentByPacketId.set(assignment.packetId, assignment)
      }
    }

    const latestDecisionByPacketId = new Map<string, PacketDecisionRecord>()
    for (const decision of decisions) {
      const current = latestDecisionByPacketId.get(decision.packetId)
      if (!current || decision.createdAt > current.createdAt) {
        latestDecisionByPacketId.set(decision.packetId, decision)
      }
    }

    return [
      '# Packet Ledger',
      '',
      '| Packet | Kind | Owner | Status | Latest Attempt | Latest Decision |',
      '| --- | --- | --- | --- | --- | --- |',
      ...(
        packets.length
          ? packets.map((packet) => {
              const latestAssignment = latestAssignmentByPacketId.get(packet.id)
              const latestDecision = latestDecisionByPacketId.get(packet.id)
              const latestDecisionLabel = latestDecision
                ? `${latestDecision.decision} (${latestDecision.decidedByRole})`
                : packet.status === 'reported'
                  ? 'pending'
                  : 'none'
              return `| ${packet.id} | ${packet.kind} | ${packet.ownerRole} | ${packet.status} | ${latestAssignment?.attempt ?? '-'} | ${latestDecisionLabel} |`
            })
          : []
      ),
      '',
    ].join('\n')
  }

  private renderSeedStatusMarkdown(
    templateSeeds: SeededTemplatePlan[],
    packets: WorkPacket[],
  ): string {
    const seedDrift = derivePacketSeedDrift(packets, templateSeeds)
    const seedDependencyBacklog = deriveSeedDependencyBacklog(packets, templateSeeds)
    const seedDependencyReview = deriveSeedDependencyReview(packets)
    const seedMaterialization = deriveSeedMaterialization(packets, templateSeeds)

    return [
      '# Seed Status',
      '',
      '## Materialization',
      ...(
        seedMaterialization.length
          ? seedMaterialization.map(
              (entry) =>
                `- ${entry.templateId}:${entry.suggestionId}\n  - state: ${entry.state}\n  - packet: ${entry.packetId ?? 'none'}\n  - runtime_parent_dependency: ${entry.runtimeParentDependency ?? 'none'}\n  - graph_only_prereqs: ${entry.graphOnlyPrereqs.join(', ') || 'none'}\n  - missing_dependencies: ${entry.missingDependencies.join(', ') || 'none'}`,
            )
          : ['- none']
      ),
      '',
      '## Seed Drift',
      ...(
        seedDrift.length
          ? seedDrift.map(
              (entry) =>
                `- ${entry.packetId}\n  - template: ${entry.templateId}\n  - suggestion: ${entry.suggestionId}\n  - status: ${entry.status}`,
            )
          : ['- none']
      ),
      '',
      '## Dependency Review',
      ...(
        seedDependencyReview.length
          ? seedDependencyReview.map(
              (entry) =>
                `- ${entry.packetId}\n  - runtime_parent_suggestion: ${entry.runtimeParentSuggestionId ?? 'none'}\n  - runtime_parent_packet: ${entry.runtimeParentPacketId ?? 'none'}\n  - graph_only_suggestions: ${entry.graphOnlyDependencySuggestionIds.join(', ') || 'none'}\n  - graph_only_packets: ${entry.graphOnlyDependencyPacketIds.join(', ') || 'none'}`,
            )
          : ['- none']
      ),
      '',
      '## Dependency Backlog',
      ...(
        seedDependencyBacklog.length
          ? seedDependencyBacklog.map(
              (entry) =>
                `- ${entry.templateId}:${entry.suggestionId}\n  - missing_dependencies: ${entry.missingDependencies.join(', ') || 'none'}`,
            )
          : ['- none']
      ),
      '',
    ].join('\n')
  }

  private renderAssignmentMarkdown(assignment: PacketAssignment): string {
    return [
      `# Assignment ${assignment.id}`,
      '',
      `- packet: ${assignment.packetId}`,
      `- project: ${assignment.projectId}`,
      `- session: ${assignment.sessionId}`,
      `- assignee_role: ${assignment.assigneeRole}`,
      `- attempt: ${assignment.attempt}`,
      `- status: ${assignment.status}`,
      `- report: ${assignment.reportId ?? 'none'}`,
      `- created_at: ${assignment.createdAt}`,
      `- updated_at: ${assignment.updatedAt}`,
      '',
    ].join('\n')
  }

  private renderReportMarkdown(report: CompletionReport): string {
    return [
      `# Report ${report.id}`,
      '',
      `- packet: ${report.packetId}`,
      `- assignment: ${report.assignmentId}`,
      `- attempt: ${report.attempt}`,
      `- outcome: ${report.outcome}`,
      `- created_at: ${report.createdAt}`,
      '',
      '## Summary',
      report.summary,
      '',
      '## Files Changed',
      ...(report.filesChanged.length ? report.filesChanged.map((entry) => `- ${entry}`) : ['- none']),
      '',
      '## Proof Refs',
      ...(report.proofRefs.length ? report.proofRefs.map((entry) => `- ${entry}`) : ['- none']),
      '',
      '## Risks',
      ...(report.risks.length ? report.risks.map((entry) => `- ${entry}`) : ['- none']),
      '',
      '## Escalation',
      report.escalation ?? 'none',
      '',
    ].join('\n')
  }

  private renderDecisionMarkdown(decision: PacketDecisionRecord): string {
    return [
      `# Decision ${decision.id}`,
      '',
      `- packet: ${decision.packetId}`,
      `- report: ${decision.reportId}`,
      `- assignment: ${decision.assignmentId}`,
      `- decision: ${decision.decision}`,
      `- decided_by: ${decision.decidedByRole}`,
      `- created_at: ${decision.createdAt}`,
      '',
      '## Summary',
      decision.summary,
      '',
    ].join('\n')
  }

  private renderRoadmap(manifest: ProjectManifest): string {
    return [
      `# ${manifest.projectId} Roadmap`,
      '',
      `- project_type: ${manifest.projectType}`,
      `- phase: ${manifest.phase}`,
      `- milestone: ${manifest.milestone}`,
      `- root_dex: ${manifest.rootDex.owner}`,
      '',
      '## Managers',
      ...manifest.managers.map((manager) => `- ${manager.domain}: ${manager.owner}`),
      '',
      '## Selected Symbols',
      `- ui: ${manifest.selectedSymbols.ui ?? 'none'}`,
      `- code: ${manifest.selectedSymbols.code ?? 'none'}`,
      '',
      '## Memory Sources',
      ...(manifest.memorySources.length ? manifest.memorySources.map((entry) => `- ${entry}`) : ['- none']),
      '',
    ].join('\n')
  }

  private renderProjectBrief(manifest: ProjectManifest, templateSeeds: SeededTemplatePlan[]): string {
    return [
      '# Project Brief',
      '',
      `- Phase: ${manifest.phase}`,
      `- Milestone: ${manifest.milestone}`,
      '',
      '## Selected Templates',
      ...(
        templateSeeds.length
          ? templateSeeds.map(
              (seed) =>
                `- ${seed.templateId}: ${seed.summary}\n  - affected_domains: ${seed.affectedManagerDomains.join(', ') || 'none'}`,
            )
          : ['- none']
      ),
      '',
      ...(
        templateSeeds.length
          ? [
              '## Root Guidance',
              ...templateSeeds.flatMap((seed) =>
                seed.rootGuidance.map((entry) => `- [${seed.templateId}] ${entry}`),
              ),
              '',
            ]
          : []
      ),
    ].join('\n')
  }

  private renderOperatingModel(templateSeeds: SeededTemplatePlan[]): string {
    return [
      '# Operating Model',
      '',
      '1. Root Dex grants context downward through packets.',
      '2. Managers translate that context into domain-local work packets.',
      '3. Packet assignments execute bounded work inside sessions.',
      '4. Reports require explicit manager/root accept or reject decisions.',
      '5. Template seeds are guidance only; create real packets manually.',
      '',
      ...(
        templateSeeds.length
          ? [
              '## Template-Seeding Notes',
              ...templateSeeds.flatMap((seed) =>
                seed.operatingModelNotes.map((entry) => `- [${seed.templateId}] ${entry}`),
              ),
              '',
            ]
          : []
      ),
    ].join('\n')
  }

  private renderManagerDoc(domain: string, templateSeeds: SeededTemplatePlan[] = []): string {
    const relevantSeeds = templateSeeds.filter((seed) => seed.affectedManagerDomains.includes(domain))
    const suggestions = relevantSeeds.flatMap((seed) =>
      seed.starterPacketSuggestions.filter((suggestion) => suggestion.domain === domain),
    )

    return [
      `# ${domain} Manager`,
      '',
      '- Owns local packet sequencing for this domain.',
      '- Sends compressed reports upward instead of raw transcript history.',
      '- Keeps work inside granted packet scope.',
      '',
      ...(
        relevantSeeds.length
          ? [
              '## Template Guidance',
              ...relevantSeeds.flatMap((seed) =>
                (seed.managerGuidance[domain] ?? []).map((entry) => `- [${seed.templateId}] ${entry}`),
              ),
              '',
              '## Starter Packet Suggestions',
              ...suggestions.map(
                (suggestion) =>
                  `- ${suggestion.suggestionId}: ${suggestion.objective}\n  - kind: ${suggestion.kind}\n  - owner: ${suggestion.recommendedOwnerRole}\n  - runtime_parent_dependency: ${suggestion.dependsOn[0] ?? 'none'}\n  - graph_only_prereqs: ${suggestion.dependsOn.slice(1).join(', ') || 'none'}\n  - write_scope: ${suggestion.suggestedWriteScopeRefs.join(', ') || 'none'}\n  - context: ${suggestion.suggestedContextRefs.join(', ') || 'none'}`,
              ),
              '',
            ]
          : ['## Template Guidance', '- none', '']
      ),
    ].join('\n')
  }

  private async resolveLinkedTemplates(manifest: ProjectManifest): Promise<TemplateRecord[]> {
    const memoryRecords = await Promise.all(
      manifest.memorySources.map((memoryProjectId) => this.loadMemory(memoryProjectId)),
    )
    const templateIds = [...new Set(memoryRecords.flatMap((record) => record.linkedTemplateIds))].sort()
    return Promise.all(templateIds.map((templateId) => this.loadTemplate(templateId)))
  }

  private async refreshLocalTemplateSelectionsIfNeeded(options: {
    memoryProjectId?: string
    templateId?: string
  }): Promise<void> {
    const manifest = await this.loadProjectManifest()
    if (!manifest?.memorySources.length) {
      return
    }

    if (options.memoryProjectId && !manifest.memorySources.includes(options.memoryProjectId)) {
      return
    }

    if (options.templateId) {
      const memoryRecords = await Promise.all(
        manifest.memorySources.map((memoryProjectId) => this.loadMemory(memoryProjectId)),
      )
      const usesTemplate = memoryRecords.some((record) => record.linkedTemplateIds.includes(options.templateId!))
      if (!usesTemplate) {
        return
      }
    }

    const registry = (await this.loadSymbolRegistry()) ?? DEFAULT_SYMBOL_REGISTRY
    await this.syncLocalTemplateSelections(manifest, registry)
  }

  private async refreshLocalRootMirrorForProject(projectId: string): Promise<void> {
    const manifest = await this.loadProjectManifest()
    if (!manifest || manifest.projectId !== projectId) {
      return
    }
    const registry = (await this.loadSymbolRegistry()) ?? DEFAULT_SYMBOL_REGISTRY
    await this.syncLocalTemplateSelections(manifest, registry)
  }

  private async syncLocalTemplateSelections(
    manifest: ProjectManifest,
    registry: SymbolRegistry = DEFAULT_SYMBOL_REGISTRY,
  ): Promise<void> {
    const uiSymbol = manifest.selectedSymbols.ui
      ? expandSymbol(manifest.selectedSymbols.ui, registry)
      : undefined
    const codeSymbol = manifest.selectedSymbols.code
      ? expandSymbol(manifest.selectedSymbols.code, registry)
      : undefined
    const linkedTemplates = await this.resolveLinkedTemplates(manifest)
    const templateSeeds = linkedTemplates.map((template) => deriveSeededTemplatePlan(template))
    const packets = await this.listProjectPackets(manifest.projectId)
    const [assignments, decisions] = await Promise.all([
      this.listProjectAssignments(manifest.projectId),
      this.listProjectDecisions(manifest.projectId),
    ])

    await Promise.all([
      writeTextFile(
        path.join(this.localRootDir, 'seed_status.md'),
        this.renderSeedStatusMarkdown(templateSeeds, packets),
      ),
      writeTextFile(
        path.join(this.localRootDir, 'packet_ledger.md'),
        this.renderPacketLedger(packets, assignments, decisions),
      ),
      writeTextFile(
        path.join(this.localDocsDir, 'project-brief.md'),
        this.renderProjectBrief(manifest, templateSeeds),
      ),
      writeTextFile(
        path.join(this.localDocsDir, 'operating-model.md'),
        this.renderOperatingModel(templateSeeds),
      ),
      writeTextFile(
        path.join(this.localManagersDir, 'backend.md'),
        this.renderManagerDoc('backend', templateSeeds),
      ),
      writeTextFile(
        path.join(this.localManagersDir, 'ui.md'),
        this.renderManagerDoc('ui', templateSeeds),
      ),
      writeTextFile(
        path.join(this.localManagersDir, 'data.md'),
        this.renderManagerDoc('data', templateSeeds),
      ),
      writeTextFile(
        path.join(this.localManagersDir, 'docs.md'),
        this.renderManagerDoc('docs', templateSeeds),
      ),
      writeTextFile(
        path.join(this.localTemplatesDir, 'selected_templates.md'),
        this.renderTemplateSelections(uiSymbol, codeSymbol, linkedTemplates, templateSeeds),
      ),
      ...linkedTemplates.flatMap((template) => [
        writeJsonFile(path.join(this.localTemplatesDir, `${template.templateId}.json`), template),
        writeTextFile(
          path.join(this.localTemplatesDir, `${template.templateId}.md`),
          this.renderTemplateMarkdown(
            template,
            templateSeeds.find((entry) => entry.templateId === template.templateId),
          ),
        ),
      ]),
    ])
  }

  private renderTemplateSelections(
    uiSymbol?: ReturnType<typeof expandSymbol>,
    codeSymbol?: ReturnType<typeof expandSymbol>,
    linkedTemplates: TemplateRecord[] = [],
    templateSeeds: SeededTemplatePlan[] = [],
  ): string {
    return [
      '# Selected Templates',
      '',
      '## UI',
      uiSymbol
        ? `- ${uiSymbol.token}: ${uiSymbol.label}\n- bindings: ${uiSymbol.templateBindings.join(', ')}`
        : '- none',
      '',
      '## Code',
      codeSymbol
        ? `- ${codeSymbol.token}: ${codeSymbol.label}\n- bindings: ${codeSymbol.templateBindings.join(', ')}`
        : '- none',
      '',
      '## Memory-Linked Templates',
      ...(
        linkedTemplates.length
          ? linkedTemplates.map((template) => {
              const seed = templateSeeds.find((entry) => entry.templateId === template.templateId)
              return `- ${template.templateId}: ${template.name}\n  - pattern: ${template.architecturePattern}\n  - source_memory: ${template.sourceMemoryProjects.join(', ')}\n  - affected_domains: ${seed?.affectedManagerDomains.join(', ') || 'none'}`
            })
          : ['- none']
      ),
      '',
    ].join('\n')
  }

  private renderTemplateMarkdown(template: TemplateRecord, seed?: SeededTemplatePlan): string {
    return [
      `# ${template.name}`,
      '',
      `- template_id: ${template.templateId}`,
      `- project_type: ${template.projectType}`,
      `- architecture_pattern: ${template.architecturePattern}`,
      `- source_memory: ${template.sourceMemoryProjects.join(', ') || 'none'}`,
      '',
      '## Summary',
      template.summary,
      '',
      '## Module Roles',
      ...(template.moduleRoles.length ? template.moduleRoles.map((entry) => `- ${entry}`) : ['- none']),
      '',
      '## Flow Bundle',
      ...(template.flowBundle.length ? template.flowBundle.map((entry) => `- ${entry}`) : ['- none']),
      '',
      '## Testing Shape',
      ...(template.testingShape.length ? template.testingShape.map((entry) => `- ${entry}`) : ['- none']),
      '',
      '## UI Traits',
      ...(template.uiTraits.length ? template.uiTraits.map((entry) => `- ${entry}`) : ['- none']),
      '',
      '## Example Refs',
      ...(template.exampleRefs.length ? template.exampleRefs.map((entry) => `- ${entry}`) : ['- none']),
      '',
      '## Proof Refs',
      ...(template.proofRefs.length ? template.proofRefs.map((entry) => `- ${entry}`) : ['- none']),
      '',
      ...(
        seed
          ? [
              '## Seeded Guidance',
              `- affected_domains: ${seed.affectedManagerDomains.join(', ') || 'none'}`,
              '',
              '## Starter Packet Suggestions',
              ...seed.starterPacketSuggestions.map(
                (suggestion) =>
                  `- ${suggestion.suggestionId}: ${suggestion.objective}\n  - kind: ${suggestion.kind}\n  - owner: ${suggestion.recommendedOwnerRole}\n  - depends_on: ${suggestion.dependsOn.join(', ') || 'none'}\n  - runtime_parent_dependency: ${suggestion.dependsOn[0] ?? 'none'}\n  - graph_only_prereqs: ${suggestion.dependsOn.slice(1).join(', ') || 'none'}\n  - write_scope: ${suggestion.suggestedWriteScopeRefs.join(', ') || 'none'}\n  - context: ${suggestion.suggestedContextRefs.join(', ') || 'none'}\n  - proof: ${suggestion.doneProofRefs.join(', ') || 'none'}`,
              ),
              '',
            ]
          : []
      ),
    ].join('\n')
  }
}
