import {
  AgentKernel,
  AgentKernelResult,
  AgentRole,
  ReasoningLevel,
} from '../session/types'

function estimateUsage(prompt: string, tools: string[], reasoning: ReasoningLevel) {
  const inputTokens = Math.max(32, Math.ceil(prompt.length / 4))
  const outputTokens = Math.max(24, Math.ceil((prompt.length + tools.join(',').length) / 12))
  const cachedTokens = Math.floor(inputTokens * 0.2)
  const reasoningTokens =
    reasoning === 'high' ? 40 : reasoning === 'medium' ? 24 : reasoning === 'low' ? 12 : 0
  const estimatedCostUsd =
    inputTokens * 0.000002 + outputTokens * 0.000006 + reasoningTokens * 0.000004

  return {
    inputTokens,
    outputTokens,
    cachedTokens,
    reasoningTokens,
    estimatedCostUsd: Number(estimatedCostUsd.toFixed(6)),
  }
}

function buildOutput(role: AgentRole, prompt: string, tools: string[]): string {
  const objective = prompt
    .split('\n')
    .find((line) => line.trim() && line.trim() !== '# Objective')
    ?.trim()
  const focusedFiles = prompt
    .split('\n')
    .filter((line) => line.trim().startsWith('- '))
    .slice(0, 3)
    .map((line) => line.replace(/^- /, '').trim())

  switch (role) {
    case 'builder':
      return [
        'Builder stub run completed.',
        `Objective: ${objective ?? 'unknown'}`,
        `Tools: ${tools.join(', ') || 'none'}`,
        `Focused files: ${focusedFiles.join(', ') || 'none'}`,
        'Result: planning-grade implementation note only; donor engine not yet wired.',
      ].join('\n')
    case 'reviewer':
      return [
        'Reviewer stub run completed.',
        `Objective: ${objective ?? 'unknown'}`,
        'Findings: no runtime review engine yet; validate behavior, tests, and scope manually.',
      ].join('\n')
    case 'stager':
      return [
        'Stager stub run completed.',
        `Focused files: ${focusedFiles.join(', ') || 'none'}`,
        'Draft: staging pipeline placeholder; real git chunking not yet wired.',
      ].join('\n')
    case 'organizer':
      return [
        'Organizer stub run completed.',
        `Objective: ${objective ?? 'unknown'}`,
      ].join('\n')
    default:
      return 'Stub run completed.'
  }
}

export class StubAgentKernel implements AgentKernel {
  async run(
    role: AgentRole,
    prompt: string,
    options: { tools: string[]; model: string; reasoning: ReasoningLevel },
  ): Promise<AgentKernelResult> {
    return {
      output: buildOutput(role, prompt, options.tools),
      usage: estimateUsage(prompt, options.tools, options.reasoning),
    }
  }
}
