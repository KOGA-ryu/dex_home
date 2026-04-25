import { AgentDefinition, AgentRunResult, AgentRunner, AgentRuntime } from '../engine/agent/runner'
import { AgentKernel, AgentKernelResult, AgentRole, ReasoningLevel } from '../session/types'
import { StubAgentKernel } from './stub-kernel'

type LocalKernelMode = 'auto' | 'local' | 'stub'

interface LocalKernelConfig {
  mode: LocalKernelMode
  baseUrl: string
  apiKey?: string
  timeoutMs: number
  fastModel: string
  strongModel: string
  builderModel?: string
  reviewerModel?: string
  organizerModel?: string
  stagerModel?: string
}

interface OpenAiCompatibleUsage {
  prompt_tokens?: number
  completion_tokens?: number
  total_tokens?: number
  prompt_tokens_details?: {
    cached_tokens?: number
  }
  completion_tokens_details?: {
    reasoning_tokens?: number
  }
}

interface OpenAiCompatibleResponse {
  choices?: Array<{
    message?: {
      content?: string | Array<{ type?: string; text?: string }>
    }
  }>
  usage?: OpenAiCompatibleUsage
}

function loadConfig(env: NodeJS.ProcessEnv = process.env): LocalKernelConfig {
  const mode = (env.DEX_LOCAL_MODEL_MODE ?? 'auto') as LocalKernelMode
  return {
    mode: mode === 'local' || mode === 'stub' ? mode : 'auto',
    baseUrl: (env.DEX_LOCAL_BASE_URL ?? 'http://127.0.0.1:11434/v1').replace(/\/+$/, ''),
    apiKey: env.DEX_LOCAL_API_KEY,
    timeoutMs: Number(env.DEX_LOCAL_TIMEOUT_MS ?? '45000'),
    fastModel: env.DEX_LOCAL_MODEL_FAST ?? env.DEX_LOCAL_MODEL ?? 'qwen2.5-coder:7b-instruct',
    strongModel:
      env.DEX_LOCAL_MODEL_STRONG ??
      env.DEX_LOCAL_MODEL ??
      env.DEX_LOCAL_MODEL_FAST ??
      'qwen2.5-coder:14b-instruct',
    builderModel: env.DEX_LOCAL_MODEL_BUILDER,
    reviewerModel: env.DEX_LOCAL_MODEL_REVIEWER,
    organizerModel: env.DEX_LOCAL_MODEL_ORGANIZER,
    stagerModel: env.DEX_LOCAL_MODEL_STAGER,
  }
}

function estimateUsage(prompt: string, output: string, reasoning: ReasoningLevel) {
  const inputTokens = Math.max(32, Math.ceil(prompt.length / 4))
  const outputTokens = Math.max(24, Math.ceil(output.length / 4))
  const cachedTokens = Math.floor(inputTokens * 0.1)
  const reasoningTokens =
    reasoning === 'high' ? 40 : reasoning === 'medium' ? 24 : reasoning === 'low' ? 12 : 0
  const estimatedCostUsd =
    inputTokens * 0.0000015 + outputTokens * 0.000003 + reasoningTokens * 0.000002

  return {
    inputTokens,
    outputTokens,
    cachedTokens,
    reasoningTokens,
    estimatedCostUsd: Number(estimatedCostUsd.toFixed(6)),
  }
}

function extractContent(response: OpenAiCompatibleResponse): string {
  const content = response.choices?.[0]?.message?.content
  if (typeof content === 'string') {
    return content.trim()
  }
  if (Array.isArray(content)) {
    return content
      .map((part) => part.text ?? '')
      .join('')
      .trim()
  }
  return ''
}

function isTransportError(error: unknown): boolean {
  const candidate = error as {
    name?: string
    message?: string
    cause?: { code?: string; errno?: number; message?: string }
  }
  const message = `${candidate.message ?? ''} ${candidate.cause?.message ?? ''}`.toLowerCase()
  const code = candidate.cause?.code ?? candidate.cause?.errno
  return (
    candidate.name === 'AbortError' ||
    code === 'ECONNREFUSED' ||
    code === 'ENOTFOUND' ||
    code === 'EHOSTUNREACH' ||
    message.includes('fetch failed') ||
    message.includes('connection refused') ||
    message.includes('timed out')
  )
}

class OpenAiCompatibleRuntime implements AgentRuntime {
  constructor(private readonly config: LocalKernelConfig) {}

  async run(prompt: string, options: { model: string; tools: string[] }): Promise<AgentRunResult> {
    const response = await fetch(`${this.config.baseUrl}/chat/completions`, {
      method: 'POST',
      headers: {
        'content-type': 'application/json',
        ...(this.config.apiKey ? { authorization: `Bearer ${this.config.apiKey}` } : {}),
      },
      body: JSON.stringify({
        model: options.model,
        messages: [{ role: 'user', content: prompt }],
        temperature: 0.1,
        stream: false,
      }),
      signal: AbortSignal.timeout(this.config.timeoutMs),
    })

    if (!response.ok) {
      const detail = (await response.text()).slice(0, 400)
      throw new Error(`Local model request failed (${response.status}): ${detail}`)
    }

    const payload = (await response.json()) as OpenAiCompatibleResponse
    const output = extractContent(payload)
    const usage = payload.usage

    return {
      success: true,
      output,
      usage: {
        inputTokens: usage?.prompt_tokens ?? Math.max(32, Math.ceil(prompt.length / 4)),
        outputTokens: usage?.completion_tokens ?? Math.max(24, Math.ceil(output.length / 4)),
        cachedTokens: usage?.prompt_tokens_details?.cached_tokens ?? 0,
        reasoningTokens: usage?.completion_tokens_details?.reasoning_tokens ?? 0,
        estimatedCostUsd: 0,
      },
    }
  }
}

function buildSystemPrompt(role: AgentRole, tools: string[], reasoning: ReasoningLevel): string {
  const toolText = tools.length ? tools.join(', ') : 'none'
  switch (role) {
    case 'builder':
      return [
        'You are Dex builder.',
        'Write only within approved scope and keep changes reviewable.',
        `Available tools: ${toolText}.`,
        `Reasoning level: ${reasoning}.`,
      ].join(' ')
    case 'reviewer':
      return [
        'You are Dex reviewer.',
        'You are read-only and focus on correctness, regressions, and missing tests.',
        `Available tools: ${toolText}.`,
        `Reasoning level: ${reasoning}.`,
      ].join(' ')
    case 'stager':
      return [
        'You are Dex stager.',
        'Prepare packaging and stage summaries without broad edits.',
        `Available tools: ${toolText}.`,
        `Reasoning level: ${reasoning}.`,
      ].join(' ')
    case 'organizer':
      return [
        'You are Dex organizer.',
        'Distill context, summarize evidence, and keep outputs compact and structured.',
        `Available tools: ${toolText}.`,
        `Reasoning level: ${reasoning}.`,
      ].join(' ')
    default:
      return `You are Dex. Available tools: ${toolText}. Reasoning level: ${reasoning}.`
  }
}

export class DefaultAgentKernel implements AgentKernel {
  private readonly config: LocalKernelConfig
  private readonly runtime: AgentRuntime

  constructor(
    config: LocalKernelConfig = loadConfig(),
    runtime: AgentRuntime = new OpenAiCompatibleRuntime(config),
    private readonly fallback: AgentKernel = new StubAgentKernel(),
  ) {
    this.config = config
    this.runtime = runtime
  }

  async run(
    role: AgentRole,
    prompt: string,
    options: { tools: string[]; model: string; reasoning: ReasoningLevel },
  ): Promise<AgentKernelResult> {
    if (this.config.mode === 'stub') {
      return this.fallback.run(role, prompt, options)
    }

    const agent: AgentDefinition = {
      name: role,
      model: this.resolveModel(role, options.model),
      systemPrompt: buildSystemPrompt(role, options.tools, options.reasoning),
      tools: options.tools,
    }

    const runner = new AgentRunner(agent, this.runtime)

    try {
      const result = await runner.run(prompt)
      if (!result.output.trim()) {
        return this.fallback.run(role, prompt, options)
      }
      const output = result.output.trim()
      return {
        output,
        usage: {
          ...result.usage,
          estimatedCostUsd: result.usage.estimatedCostUsd
            || estimateUsage(prompt, output, options.reasoning).estimatedCostUsd,
        },
      }
    } catch (error) {
      if (this.config.mode === 'auto' && isTransportError(error)) {
        return this.fallback.run(role, prompt, options)
      }
      throw error
    }
  }

  private resolveModel(role: AgentRole, logicalModel: string): string {
    if (role === 'builder' && this.config.builderModel) {
      return this.config.builderModel
    }
    if (role === 'reviewer' && this.config.reviewerModel) {
      return this.config.reviewerModel
    }
    if (role === 'organizer' && this.config.organizerModel) {
      return this.config.organizerModel
    }
    if (role === 'stager' && this.config.stagerModel) {
      return this.config.stagerModel
    }
    return logicalModel.includes('mini') ? this.config.fastModel : this.config.strongModel
  }
}
