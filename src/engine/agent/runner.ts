import { UsageBreakdown } from '../../session/types'

export interface AgentRunResult {
  success: boolean
  output: string
  usage: UsageBreakdown
}

export interface AgentRuntime {
  run(prompt: string, options: { model: string; tools: string[] }): Promise<AgentRunResult>
}

export interface AgentDefinition {
  name: string
  model: string
  systemPrompt: string
  tools: string[]
}

export class AgentRunner {
  constructor(
    private readonly agent: AgentDefinition,
    private readonly runtime: AgentRuntime,
  ) {}

  async run(taskPrompt: string): Promise<AgentRunResult> {
    const prompt = [this.agent.systemPrompt, '', taskPrompt].join('\n')
    return this.runtime.run(prompt, {
      model: this.agent.model,
      tools: this.agent.tools,
    })
  }
}
