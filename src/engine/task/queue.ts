import { TaskRecord, TaskStatus } from './task'

export class TaskQueue {
  private readonly tasks = new Map<string, TaskRecord>()

  add(task: TaskRecord): void {
    if (this.tasks.has(task.id)) {
      throw new Error(`Duplicate task id ${task.id}`)
    }
    this.tasks.set(task.id, task)
  }

  get(taskId: string): TaskRecord | undefined {
    return this.tasks.get(taskId)
  }

  all(): TaskRecord[] {
    return [...this.tasks.values()]
  }

  getByStatus(status: TaskStatus): TaskRecord[] {
    return this.all().filter((task) => task.status === status)
  }

  markReady(taskId: string): void {
    const task = this.require(taskId)
    task.status = 'ready'
  }

  markRunning(taskId: string): void {
    const task = this.require(taskId)
    task.status = 'running'
    task.attempts += 1
  }

  complete(taskId: string, output: string): void {
    const task = this.require(taskId)
    task.status = 'completed'
    task.output = output
    delete task.error
  }

  fail(taskId: string, error: string): void {
    const task = this.require(taskId)
    task.error = error
    task.status = task.attempts <= (task.maxRetries ?? 0) ? 'pending' : 'failed'
  }

  skipRemaining(reason: string): void {
    for (const task of this.tasks.values()) {
      if (task.status === 'pending' || task.status === 'ready') {
        task.status = 'skipped'
        task.error = reason
      }
    }
  }

  private require(taskId: string): TaskRecord {
    const task = this.tasks.get(taskId)
    if (!task) {
      throw new Error(`Unknown task ${taskId}`)
    }
    return task
  }
}
