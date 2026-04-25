import { TaskQueue } from './queue'
import { TaskRecord } from './task'

export class TaskScheduler {
  syncReady(queue: TaskQueue): TaskRecord[] {
    const ready: TaskRecord[] = []

    for (const task of queue.all()) {
      if (task.status !== 'pending') {
        continue
      }

      const dependencies = task.dependencies ?? []
      const unblocked = dependencies.every((dependencyId) => {
        const dependency = queue.get(dependencyId)
        return dependency?.status === 'completed'
      })

      if (unblocked) {
        queue.markReady(task.id)
        ready.push(queue.get(task.id)!)
      }
    }

    return ready
  }

  nextBatch(queue: TaskQueue, maxConcurrency: number): TaskRecord[] {
    const ready = queue.getByStatus('ready')
    return ready.slice(0, maxConcurrency)
  }

  autoAssign(queue: TaskQueue, agents: string[]): void {
    if (!agents.length) {
      return
    }

    let cursor = 0
    for (const task of queue.all()) {
      if (!task.assignee) {
        task.assignee = agents[cursor % agents.length]
        cursor += 1
      }
    }
  }
}
