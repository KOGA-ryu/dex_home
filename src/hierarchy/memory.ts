import { MemoryRecord } from './types'

export function summarizeMemoryRecord(record: MemoryRecord): string {
  return [
    `project=${record.projectId}`,
    `type=${record.projectType}`,
    `pattern=${record.architecture.pattern}`,
    `flows=${record.flows.length}`,
    `tests=${record.tests.length}`,
    `examples=${record.exampleRefs.length}`,
  ].join(' ')
}

export function normalizeMemoryRecord(record: MemoryRecord): MemoryRecord {
  return {
    ...record,
    flows: [...new Set(record.flows)].sort(),
    tests: [...new Set(record.tests)].sort(),
    uiTraits: [...new Set(record.uiTraits)].sort(),
    failureModes: [...new Set(record.failureModes)].sort(),
    contractRefs: [...new Set(record.contractRefs)].sort(),
    exampleRefs: [...new Set(record.exampleRefs)].sort(),
    linkedTemplateIds: [...new Set(record.linkedTemplateIds ?? [])].sort(),
    architecture: {
      ...record.architecture,
      moduleRoles: [...new Set(record.architecture.moduleRoles)].sort(),
    },
  }
}
