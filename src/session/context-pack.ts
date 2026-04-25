import { ContextPack } from './types'

export interface ContextPackDraft {
  name: string
  objective: string
  assumptions?: string[]
  rejectedPaths?: string[]
  evidenceRefs?: string[]
  fileRefs?: string[]
  unresolvedRisks?: string[]
}

export class ContextPackFactory {
  create(draft: ContextPackDraft): ContextPack {
    return {
      id: this.buildId(draft.name),
      name: draft.name,
      objective: draft.objective,
      assumptions: this.normalize(draft.assumptions),
      rejectedPaths: this.normalize(draft.rejectedPaths),
      evidenceRefs: this.normalize(draft.evidenceRefs),
      fileRefs: this.normalize(draft.fileRefs),
      unresolvedRisks: this.normalize(draft.unresolvedRisks),
      createdAt: new Date().toISOString(),
    }
  }

  private normalize(values?: string[]): string[] {
    if (!values?.length) {
      return []
    }

    const seen = new Set<string>()
    const normalized: string[] = []

    for (const value of values) {
      const entry = value.trim()
      if (!entry || seen.has(entry)) {
        continue
      }
      seen.add(entry)
      normalized.push(entry)
    }

    return normalized
  }

  private buildId(name: string): string {
    const slug = name
      .toLowerCase()
      .replace(/[^a-z0-9]+/g, '-')
      .replace(/^-+|-+$/g, '')
    return `${slug || 'pack'}-${Date.now()}`
  }
}
