import path from 'node:path'
import {
  BluebenchCompareArgs,
  BluebenchContextProjectArgs,
  BluebenchContextSessionArgs,
  BluebenchRecommendNextArgs,
  ConductorChainStateArgs,
  ConductorNextStepArgs,
  DeltaBenchBenchmarkArgs,
  DeltaBenchDiffArgs,
  DeltaBenchReviewPacketArgs,
  DeltaBenchTestRecommendArgs,
  ExternalCommandPlan,
  RepoClosurePlanArgs,
  RepoClosureScanArgs,
  RepoClosureVerifyArgs,
  SeambenchScanArgs,
} from './types'

const DEV_ROOT = '/Users/kogaryu/dev'
const TOOL_ROOTS = {
  seambench: path.join(DEV_ROOT, 'seambench'),
  repoClosure: path.join(DEV_ROOT, 'repo_closure'),
  conductor: path.join(DEV_ROOT, 'conductor'),
  deltabench: path.join(DEV_ROOT, 'deltabench'),
  bluebench: path.join(DEV_ROOT, 'bluebench'),
} as const

function pythonPathEnv(toolRoot: string): Record<string, string> {
  return { PYTHONPATH: toolRoot }
}

export function planSeambenchScan(args: SeambenchScanArgs): ExternalCommandPlan {
  return {
    argv: ['python3', '-m', 'seambench.cli', 'scan', '--repo', args.repoRoot, '--config', args.configPath, '--out', args.outDir],
    cwd: TOOL_ROOTS.seambench,
    env: pythonPathEnv(TOOL_ROOTS.seambench),
    summary: 'Run Seambench diff seam scan',
    approvalKind: 'shell',
    expectedArtifacts: [
      path.join(args.outDir, 'seam_packet.json'),
      path.join(args.outDir, 'impact_report.md'),
      path.join(args.outDir, 'test_obligations.json'),
      path.join(args.outDir, 'conductor_next_step.json'),
    ],
  }
}

export function planRepoClosureScan(args: RepoClosureScanArgs): ExternalCommandPlan {
  const argv = ['python3', '-m', 'repo_closure.cli', 'scan', '--repo', args.repoRoot]
  if (args.configPath) {
    argv.push('--config', args.configPath)
  }
  argv.push('--out', args.outDir)
  return {
    argv,
    cwd: TOOL_ROOTS.repoClosure,
    env: pythonPathEnv(TOOL_ROOTS.repoClosure),
    summary: 'Run Repo Closure scan',
    approvalKind: 'shell',
    expectedArtifacts: [
      path.join(args.outDir, 'closure_findings.json'),
      path.join(args.outDir, 'closure_report.md'),
      path.join(args.outDir, 'patch_candidates.json'),
    ],
  }
}

export function planRepoClosurePlan(args: RepoClosurePlanArgs): ExternalCommandPlan {
  const findingsDir = path.dirname(args.findingsPath)
  return {
    argv: ['python3', '-m', 'repo_closure.cli', 'plan', '--findings', args.findingsPath],
    cwd: TOOL_ROOTS.repoClosure,
    env: pythonPathEnv(TOOL_ROOTS.repoClosure),
    summary: 'Build Repo Closure plan from findings',
    approvalKind: 'shell',
    expectedArtifacts: [
      path.join(findingsDir, 'closure_plan.md'),
      path.join(findingsDir, 'closure_plan.json'),
    ],
  }
}

export function planRepoClosureVerify(args: RepoClosureVerifyArgs): ExternalCommandPlan {
  const argv = ['python3', '-m', 'repo_closure.cli', 'verify', '--repo', args.repoRoot]
  if (args.configPath) {
    argv.push('--config', args.configPath)
  }
  return {
    argv,
    cwd: TOOL_ROOTS.repoClosure,
    env: pythonPathEnv(TOOL_ROOTS.repoClosure),
    summary: 'Verify Repo Closure patch-safe boundaries',
    approvalKind: 'shell',
    expectedArtifacts: [path.join(args.repoRoot, 'closure_verify.json')],
  }
}

export function planDeltaBenchDiff(args: DeltaBenchDiffArgs): ExternalCommandPlan {
  return {
    argv: ['python3', '-m', 'adapters.cli.commands', 'diff', '--base', args.base, '--head', args.head, '--repo-root', args.repoRoot],
    cwd: TOOL_ROOTS.deltabench,
    env: pythonPathEnv(TOOL_ROOTS.deltabench),
    summary: 'Persist DeltaBench diff evidence',
    approvalKind: 'shell',
    expectedArtifacts: [path.join(args.repoRoot, '.deltabench')],
  }
}

export function planDeltaBenchReviewPacket(args: DeltaBenchReviewPacketArgs): ExternalCommandPlan {
  const argv = [
    'python3',
    '-m',
    'adapters.cli.commands',
    'review-packet',
    '--base',
    args.base,
    '--head',
    args.head,
    '--repo-root',
    args.repoRoot,
  ]
  if (args.hotspotArtifact) {
    argv.push('--hotspot-artifact', args.hotspotArtifact)
  }
  return {
    argv,
    cwd: TOOL_ROOTS.deltabench,
    env: pythonPathEnv(TOOL_ROOTS.deltabench),
    summary: 'Build DeltaBench review packet',
    approvalKind: 'shell',
    expectedArtifacts: [path.join(args.repoRoot, '.deltabench')],
  }
}

export function planDeltaBenchBenchmarkRecommend(args: DeltaBenchBenchmarkArgs): ExternalCommandPlan {
  const argv = [
    'python3',
    '-m',
    'adapters.cli.commands',
    'benchmark-recommend',
    '--base',
    args.base,
    '--head',
    args.head,
    '--repo-root',
    args.repoRoot,
  ]
  if (args.handoff) {
    argv.push('--handoff')
  }
  return {
    argv,
    cwd: TOOL_ROOTS.deltabench,
    env: pythonPathEnv(TOOL_ROOTS.deltabench),
    summary: 'Build DeltaBench benchmark recommendation packet',
    approvalKind: 'shell',
    expectedArtifacts: [path.join(args.repoRoot, '.deltabench'), path.join(args.repoRoot, '.benchchain')],
  }
}

export function planDeltaBenchTestRecommend(args: DeltaBenchTestRecommendArgs): ExternalCommandPlan {
  return {
    argv: [
      'python3',
      '-m',
      'adapters.cli.commands',
      'test-recommend',
      '--base',
      args.base,
      '--head',
      args.head,
      '--repo-root',
      args.repoRoot,
    ],
    cwd: TOOL_ROOTS.deltabench,
    env: pythonPathEnv(TOOL_ROOTS.deltabench),
    summary: 'Build DeltaBench test recommendation packet',
    approvalKind: 'shell',
    expectedArtifacts: [path.join(args.repoRoot, '.deltabench'), path.join(args.repoRoot, '.benchchain')],
  }
}

export function planBluebenchCompare(args: BluebenchCompareArgs): ExternalCommandPlan {
  const argv = [
    'python3',
    'scripts/run_bluebench.py',
    'compare',
    args.baselineRunId,
    args.currentRunId,
    '--project-root',
    args.projectRoot,
  ]
  if (args.chainId) {
    argv.push('--chain-id', args.chainId)
  }
  if (args.target) {
    argv.push('--target', args.target)
  }
  return {
    argv,
    cwd: TOOL_ROOTS.bluebench,
    summary: 'Run BlueBench compare',
    approvalKind: 'shell',
    expectedArtifacts: [path.join(args.projectRoot, '.benchchain')],
  }
}

export function planBluebenchRecommendNext(args: BluebenchRecommendNextArgs): ExternalCommandPlan {
  const argv = [
    'python3',
    'scripts/run_bluebench.py',
    'recommend-next',
    '--target',
    args.target,
    '--project-root',
    args.projectRoot,
  ]
  if (args.runId) {
    argv.push('--run', args.runId)
  }
  if (args.baselineRunId) {
    argv.push('--baseline', args.baselineRunId)
  }
  return {
    argv,
    cwd: TOOL_ROOTS.bluebench,
    summary: 'Run BlueBench recommend-next',
    approvalKind: 'shell',
    expectedArtifacts: [],
  }
}

export function planBluebenchContextProject(args: BluebenchContextProjectArgs): ExternalCommandPlan {
  return {
    argv: ['python3', 'scripts/run_bluebench.py', 'context', 'project', '--repo', args.repoRoot],
    cwd: TOOL_ROOTS.bluebench,
    summary: 'Build BlueBench project context pack',
    approvalKind: 'shell',
    expectedArtifacts: [],
  }
}

export function planBluebenchContextSession(args: BluebenchContextSessionArgs): ExternalCommandPlan {
  return {
    argv: [
      'python3',
      'scripts/run_bluebench.py',
      'context',
      'session',
      '--task-id',
      args.taskId,
      '--project-root',
      args.projectRoot,
    ],
    cwd: TOOL_ROOTS.bluebench,
    summary: 'Build BlueBench session context pack',
    approvalKind: 'shell',
    expectedArtifacts: [],
  }
}

export function planConductorNextStep(args: ConductorNextStepArgs): ExternalCommandPlan {
  const argv = ['python3', '-m', 'conductor.adapters.cli.commands', 'next-step', '--project-root', args.projectRoot]
  if (args.packetPath) {
    argv.push('--packet', args.packetPath)
  }
  if (args.chainId) {
    argv.push('--chain-id', args.chainId)
  }
  return {
    argv,
    cwd: TOOL_ROOTS.conductor,
    env: pythonPathEnv(TOOL_ROOTS.conductor),
    summary: 'Run Conductor next-step',
    approvalKind: 'shell',
    expectedArtifacts: [],
  }
}

export function planConductorChainState(args: ConductorChainStateArgs): ExternalCommandPlan {
  return {
    argv: [
      'python3',
      '-m',
      'conductor.adapters.cli.commands',
      'chain-state',
      '--chain-id',
      args.chainId,
      '--project-root',
      args.projectRoot,
    ],
    cwd: TOOL_ROOTS.conductor,
    env: pythonPathEnv(TOOL_ROOTS.conductor),
    summary: 'Inspect Conductor chain state',
    approvalKind: 'shell',
    expectedArtifacts: [],
  }
}
