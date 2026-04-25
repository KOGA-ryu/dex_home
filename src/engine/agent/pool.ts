export class AgentPool {
  private active = 0
  private readonly waiting: Array<() => void> = []

  constructor(private readonly maxConcurrency: number) {
    if (maxConcurrency < 1) {
      throw new Error('maxConcurrency must be at least 1')
    }
  }

  async run<T>(work: () => Promise<T>): Promise<T> {
    await this.acquire()

    try {
      return await work()
    } finally {
      this.release()
    }
  }

  private async acquire(): Promise<void> {
    if (this.active < this.maxConcurrency) {
      this.active += 1
      return
    }

    await new Promise<void>((resolve) => this.waiting.push(resolve))
    this.active += 1
  }

  private release(): void {
    this.active -= 1
    const next = this.waiting.shift()
    next?.()
  }
}
