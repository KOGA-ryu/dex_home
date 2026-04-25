import { ToolRegistry } from './registry'

export class ToolExecutor {
  constructor(private readonly registry: ToolRegistry) {}

  async execute(name: string, args: unknown): Promise<unknown> {
    return this.registry.get(name).execute(args)
  }
}
