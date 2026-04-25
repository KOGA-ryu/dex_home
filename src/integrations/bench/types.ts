import { AgentRole, ApprovalKind, SessionMode } from '../../session/types'

export type BenchToolId =
  | 'seambench.scan'
  | 'repo-closure.scan'
  | 'repo-closure.plan'
  | 'repo-closure.verify'
  | 'deltabench.diff'
  | 'deltabench.review-packet'
  | 'deltabench.benchmark-recommend'
  | 'deltabench.test-recommend'
  | 'bluebench.compare'
  | 'bluebench.recommend-next'
  | 'bluebench.context-project'
  | 'bluebench.context-session'
  | 'conductor.next-step'
  | 'conductor.chain-state'

export interface ExternalCommandPlan {
  argv: string[]
  cwd: string
  env?: Record<string, string>
  summary: string
  approvalKind: ApprovalKind
  expectedArtifacts: string[]
}

export interface BenchToolDefinition {
  id: BenchToolId
  owner: 'seambench' | 'repo_closure' | 'deltabench' | 'bluebench' | 'conductor'
  purpose: string
  sessionModes: SessionMode[]
  roles: AgentRole[]
  outputs: string[]
  approvalKind: ApprovalKind
  notes: string[]
}

export interface SeambenchScanArgs {
  repoRoot: string
  configPath: string
  outDir: string
}

export interface RepoClosureScanArgs {
  repoRoot: string
  outDir: string
  configPath?: string
}

export interface RepoClosurePlanArgs {
  findingsPath: string
}

export interface RepoClosureVerifyArgs {
  repoRoot: string
  configPath?: string
}

export interface DeltaBenchDiffArgs {
  repoRoot: string
  base: string
  head: string
}

export interface DeltaBenchReviewPacketArgs extends DeltaBenchDiffArgs {
  hotspotArtifact?: string
}

export interface DeltaBenchBenchmarkArgs extends DeltaBenchDiffArgs {
  handoff?: boolean
}

export interface DeltaBenchTestRecommendArgs extends DeltaBenchDiffArgs {}

export interface BluebenchCompareArgs {
  projectRoot: string
  baselineRunId: string
  currentRunId: string
  chainId?: string
  target?: string
}

export interface BluebenchRecommendNextArgs {
  projectRoot: string
  target: string
  runId?: string
  baselineRunId?: string
}

export interface BluebenchContextProjectArgs {
  repoRoot: string
}

export interface BluebenchContextSessionArgs {
  projectRoot: string
  taskId: string
}

export interface ConductorNextStepArgs {
  projectRoot: string
  chainId?: string
  packetPath?: string
}

export interface ConductorChainStateArgs {
  projectRoot: string
  chainId: string
}
