import { SessionStore } from './types'

export class InMemorySessionStore implements SessionStore {
  private readonly snapshots = new Map<string, unknown>()

  async saveSnapshot(sessionId: string, payload: unknown): Promise<string> {
    const snapshotId = `${sessionId}-${Date.now()}`
    this.snapshots.set(snapshotId, structuredClone(payload))
    return snapshotId
  }

  async loadSnapshot(snapshotId: string): Promise<unknown> {
    if (!this.snapshots.has(snapshotId)) {
      throw new Error(`Unknown snapshot ${snapshotId}`)
    }
    return structuredClone(this.snapshots.get(snapshotId))
  }
}
