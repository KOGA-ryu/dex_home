import fs from 'node:fs/promises'
import path from 'node:path'

import {
  ApprovalRecord,
  DexState,
  PackRecord,
  SessionRecord,
  SessionStore,
  SessionEvent,
  SnapshotRecord,
} from './types'

const STATE_DIRNAME = '.dex'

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

export class FileSystemDexStore implements SessionStore {
  readonly rootDir: string
  readonly sessionsDir: string
  readonly packsDir: string
  readonly snapshotsDir: string
  readonly approvalsDir: string
  readonly eventsDir: string
  readonly stateFile: string

  constructor(readonly repoRoot: string, stateDirName = STATE_DIRNAME) {
    this.rootDir = path.join(repoRoot, stateDirName)
    this.sessionsDir = path.join(this.rootDir, 'sessions')
    this.packsDir = path.join(this.rootDir, 'packs')
    this.snapshotsDir = path.join(this.rootDir, 'snapshots')
    this.approvalsDir = path.join(this.rootDir, 'approvals')
    this.eventsDir = path.join(this.rootDir, 'events')
    this.stateFile = path.join(this.rootDir, 'state.json')
  }

  async init(): Promise<void> {
    await Promise.all([
      ensureDir(this.rootDir),
      ensureDir(this.sessionsDir),
      ensureDir(this.packsDir),
      ensureDir(this.snapshotsDir),
      ensureDir(this.approvalsDir),
      ensureDir(this.eventsDir),
    ])
  }

  async loadDexState(): Promise<DexState> {
    await this.init()
    return readJsonFile<DexState>(this.stateFile, {})
  }

  async saveDexState(state: DexState): Promise<void> {
    await this.init()
    await writeJsonFile(this.stateFile, state)
  }

  async saveSession(record: SessionRecord): Promise<void> {
    await this.init()
    await writeJsonFile(path.join(this.sessionsDir, `${record.id}.json`), record)
  }

  async loadSession(sessionId: string): Promise<SessionRecord> {
    await this.init()
    return readJsonFile<SessionRecord>(path.join(this.sessionsDir, `${sessionId}.json`))
  }

  async listSessions(): Promise<SessionRecord[]> {
    await this.init()
    const names = await fs.readdir(this.sessionsDir)
    const records = await Promise.all(
      names
        .filter((name: string) => name.endsWith('.json'))
        .map((name: string) => readJsonFile<SessionRecord>(path.join(this.sessionsDir, name))),
    )
    return records.sort((left: SessionRecord, right: SessionRecord) =>
      right.updatedAt.localeCompare(left.updatedAt),
    )
  }

  async savePack(record: PackRecord): Promise<void> {
    await this.init()
    await writeJsonFile(path.join(this.packsDir, `${record.id}.json`), record)
  }

  async loadPack(packId: string): Promise<PackRecord> {
    await this.init()
    return readJsonFile<PackRecord>(path.join(this.packsDir, `${packId}.json`))
  }

  async listPacks(): Promise<PackRecord[]> {
    await this.init()
    const names = await fs.readdir(this.packsDir)
    const records = await Promise.all(
      names
        .filter((name: string) => name.endsWith('.json'))
        .map((name: string) => readJsonFile<PackRecord>(path.join(this.packsDir, name))),
    )
    return records.sort((left: PackRecord, right: PackRecord) =>
      right.createdAt.localeCompare(left.createdAt),
    )
  }

  async saveApproval(record: ApprovalRecord): Promise<void> {
    await this.init()
    await writeJsonFile(path.join(this.approvalsDir, `${record.request.id}.json`), record)
  }

  async loadApproval(requestId: string): Promise<ApprovalRecord> {
    await this.init()
    return readJsonFile<ApprovalRecord>(path.join(this.approvalsDir, `${requestId}.json`))
  }

  async listApprovals(sessionId?: string): Promise<ApprovalRecord[]> {
    await this.init()
    const names = await fs.readdir(this.approvalsDir)
    const records = await Promise.all(
      names
        .filter((name: string) => name.endsWith('.json'))
        .map((name: string) => readJsonFile<ApprovalRecord>(path.join(this.approvalsDir, name))),
    )
    return records
      .filter((record: ApprovalRecord) => !sessionId || record.request.sessionId === sessionId)
      .sort((left: ApprovalRecord, right: ApprovalRecord) =>
        right.request.createdAt.localeCompare(left.request.createdAt),
      )
  }

  async saveNamedSnapshot(
    sessionId: string,
    name: string,
    kind: 'snapshot' | 'checkpoint',
    payload: SessionRecord,
  ): Promise<string> {
    await this.init()
    const snapshotId = `${sessionId}-${kind}-${Date.now()}`
    const record: SnapshotRecord = {
      id: snapshotId,
      sessionId,
      name,
      kind,
      payload,
      createdAt: new Date().toISOString(),
    }
    await writeJsonFile(path.join(this.snapshotsDir, `${snapshotId}.json`), record)
    return snapshotId
  }

  async loadSnapshotRecord(snapshotId: string): Promise<SnapshotRecord> {
    await this.init()
    return readJsonFile<SnapshotRecord>(path.join(this.snapshotsDir, `${snapshotId}.json`))
  }

  async updateSnapshotPayload(snapshotId: string, payload: SessionRecord): Promise<void> {
    const record = await this.loadSnapshotRecord(snapshotId)
    await writeJsonFile(path.join(this.snapshotsDir, `${snapshotId}.json`), {
      ...record,
      payload,
    })
  }

  async listSnapshots(sessionId?: string): Promise<SnapshotRecord[]> {
    await this.init()
    const names = await fs.readdir(this.snapshotsDir)
    const records = await Promise.all(
      names
        .filter((name: string) => name.endsWith('.json'))
        .map((name: string) => readJsonFile<SnapshotRecord>(path.join(this.snapshotsDir, name))),
    )
    return records
      .filter((record: SnapshotRecord) => !sessionId || record.sessionId === sessionId)
      .sort((left: SnapshotRecord, right: SnapshotRecord) =>
        right.createdAt.localeCompare(left.createdAt),
      )
  }

  async appendEvent(sessionId: string, event: SessionEvent): Promise<void> {
    await this.init()
    const filePath = this.eventLogPath(sessionId)
    await fs.appendFile(filePath, JSON.stringify(event) + '\n', 'utf8')
  }

  async readEvents(sessionId: string, limit?: number): Promise<SessionEvent[]> {
    await this.init()
    try {
      const raw = await fs.readFile(this.eventLogPath(sessionId), 'utf8')
      const events = raw
        .split('\n')
        .filter(Boolean)
        .map((line: string) => JSON.parse(line) as SessionEvent)
      return typeof limit === 'number' ? events.slice(-limit) : events
    } catch (error) {
      if ((error as { code?: string }).code === 'ENOENT') {
        return []
      }
      throw error
    }
  }

  async saveSnapshot(sessionId: string, payload: unknown): Promise<string> {
    const sessionRecord = payload as SessionRecord
    return this.saveNamedSnapshot(sessionId, 'auto-snapshot', 'snapshot', sessionRecord)
  }

  async loadSnapshot(snapshotId: string): Promise<unknown> {
    const record = await this.loadSnapshotRecord(snapshotId)
    return record.payload
  }

  private eventLogPath(sessionId: string): string {
    return path.join(this.eventsDir, `${sessionId}.jsonl`)
  }
}
