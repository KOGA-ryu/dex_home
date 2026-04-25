export type TaskStatus = 'pending' | 'ready' | 'running' | 'completed' | 'failed' | 'skipped'

export interface TaskSpec {
  id: string
  title: string
  description: string
  assignee?: string
  dependencies?: string[]
  maxRetries?: number
}

export interface TaskRecord extends TaskSpec {
  status: TaskStatus
  attempts: number
  output?: string
  error?: string
}

export function createTaskRecord(spec: TaskSpec): TaskRecord {
  return {
    ...spec,
    dependencies: spec.dependencies ?? [],
    maxRetries: spec.maxRetries ?? 0,
    status: 'pending',
    attempts: 0,
  }
}
