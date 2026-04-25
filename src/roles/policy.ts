import { AgentRole, ApprovalKind } from '../session/types'

export interface RolePolicy {
  role: AgentRole
  description: string
  canWrite: boolean
  canStage: boolean
  canCommit: boolean
  defaultTools: string[]
  approvalKinds: ApprovalKind[]
}

export const ROLE_POLICIES: Record<AgentRole, RolePolicy> = {
  builder: {
    role: 'builder',
    description: 'Primary implementation role. The only default writer.',
    canWrite: true,
    canStage: false,
    canCommit: false,
    defaultTools: [
      'repo_map',
      'read_file',
      'grep',
      'apply_patch',
      'shell',
      'git_diff',
      'run_tests',
      'seambench.scan',
      'deltabench.review-packet',
      'deltabench.benchmark-recommend',
      'bluebench.compare',
      'bluebench.recommend-next',
    ],
    approvalKinds: ['write', 'shell', 'network'],
  },
  reviewer: {
    role: 'reviewer',
    description: 'Read-only review role for semantic diff inspection and risk notes.',
    canWrite: false,
    canStage: false,
    canCommit: false,
    defaultTools: [
      'read_file',
      'git_diff',
      'test_results',
      'search_docs',
      'seambench.scan',
      'deltabench.review-packet',
      'deltabench.benchmark-recommend',
      'repo-closure.scan',
      'conductor.next-step',
    ],
    approvalKinds: [],
  },
  stager: {
    role: 'stager',
    description: 'Packaging role for stage, unstage, commit draft, and safe formatting.',
    canWrite: false,
    canStage: true,
    canCommit: false,
    defaultTools: [
      'git_diff',
      'git_stage',
      'git_unstage',
      'draft_commit',
      'format_touched_files',
      'repo-closure.plan',
      'repo-closure.verify',
    ],
    approvalKinds: ['stage', 'commit'],
  },
  organizer: {
    role: 'organizer',
    description: 'Traffic control role for task graph, scope packs, and metadata.',
    canWrite: false,
    canStage: false,
    canCommit: false,
    defaultTools: [
      'task_graph',
      'scope_manager',
      'context_pack',
      'conductor.next-step',
      'conductor.chain-state',
      'bluebench.context-project',
      'bluebench.context-session',
      'deltabench.diff',
    ],
    approvalKinds: [],
  },
}
