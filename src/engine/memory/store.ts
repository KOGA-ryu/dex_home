export class MemoryStore<T = string> {
  private readonly values = new Map<string, T>()

  set(key: string, value: T): void {
    this.values.set(key, value)
  }

  get(key: string): T | undefined {
    return this.values.get(key)
  }

  has(key: string): boolean {
    return this.values.has(key)
  }

  entries(): Array<[string, T]> {
    return [...this.values.entries()]
  }
}
