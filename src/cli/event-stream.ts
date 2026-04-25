import fs from 'node:fs'
import path from 'node:path'

import { EventSink, SessionEvent } from '../session/types'
import { FileSystemDexStore } from '../session/persistence'

export class InMemoryEventStream implements EventSink {
  private readonly events: SessionEvent[] = []

  emit(event: SessionEvent): void {
    this.events.push(event)
  }

  read(): SessionEvent[] {
    return [...this.events]
  }
}

export class FileBackedEventStream implements EventSink {
  constructor(
    private readonly store: FileSystemDexStore,
    private readonly sessionId: string,
  ) {}

  emit(event: SessionEvent): void {
    fs.mkdirSync(this.store.eventsDir, { recursive: true })
    fs.appendFileSync(
      path.join(this.store.eventsDir, `${this.sessionId}.jsonl`),
      JSON.stringify(event) + '\n',
      'utf8',
    )
  }

  async read(limit?: number): Promise<SessionEvent[]> {
    return this.store.readEvents(this.sessionId, limit)
  }
}
