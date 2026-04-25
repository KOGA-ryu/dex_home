export interface ToolDefinition<TArgs = unknown, TResult = unknown> {
  name: string
  description: string
  execute(args: TArgs): Promise<TResult>
}

export class ToolRegistry {
  private readonly tools = new Map<string, ToolDefinition>()

  register<TArgs, TResult>(tool: ToolDefinition<TArgs, TResult>): void {
    if (this.tools.has(tool.name)) {
      throw new Error(`Tool already registered: ${tool.name}`)
    }
    this.tools.set(tool.name, tool)
  }

  get(name: string): ToolDefinition {
    const tool = this.tools.get(name)
    if (!tool) {
      throw new Error(`Unknown tool: ${name}`)
    }
    return tool
  }

  list(): ToolDefinition[] {
    return [...this.tools.values()]
  }
}
