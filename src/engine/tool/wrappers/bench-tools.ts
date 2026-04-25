import { ToolRegistry } from '../registry'
import { BENCH_TOOL_DEFINITION_MAP } from '../../../integrations/bench/catalog'
import {
  planBluebenchCompare,
  planBluebenchContextProject,
  planBluebenchContextSession,
  planBluebenchRecommendNext,
  planConductorChainState,
  planConductorNextStep,
  planDeltaBenchBenchmarkRecommend,
  planDeltaBenchDiff,
  planDeltaBenchReviewPacket,
  planDeltaBenchTestRecommend,
  planRepoClosurePlan,
  planRepoClosureScan,
  planRepoClosureVerify,
  planSeambenchScan,
} from '../../../integrations/bench/planner'

export function registerBenchToolPlanningWrappers(registry: ToolRegistry): void {
  registry.register({
    name: 'seambench.scan',
    description: BENCH_TOOL_DEFINITION_MAP['seambench.scan'].purpose,
    execute: async (args) => ({
      definition: BENCH_TOOL_DEFINITION_MAP['seambench.scan'],
      plan: planSeambenchScan(args as Parameters<typeof planSeambenchScan>[0]),
    }),
  })

  registry.register({
    name: 'repo-closure.scan',
    description: BENCH_TOOL_DEFINITION_MAP['repo-closure.scan'].purpose,
    execute: async (args) => ({
      definition: BENCH_TOOL_DEFINITION_MAP['repo-closure.scan'],
      plan: planRepoClosureScan(args as Parameters<typeof planRepoClosureScan>[0]),
    }),
  })

  registry.register({
    name: 'repo-closure.plan',
    description: BENCH_TOOL_DEFINITION_MAP['repo-closure.plan'].purpose,
    execute: async (args) => ({
      definition: BENCH_TOOL_DEFINITION_MAP['repo-closure.plan'],
      plan: planRepoClosurePlan(args as Parameters<typeof planRepoClosurePlan>[0]),
    }),
  })

  registry.register({
    name: 'repo-closure.verify',
    description: BENCH_TOOL_DEFINITION_MAP['repo-closure.verify'].purpose,
    execute: async (args) => ({
      definition: BENCH_TOOL_DEFINITION_MAP['repo-closure.verify'],
      plan: planRepoClosureVerify(args as Parameters<typeof planRepoClosureVerify>[0]),
    }),
  })

  registry.register({
    name: 'deltabench.diff',
    description: BENCH_TOOL_DEFINITION_MAP['deltabench.diff'].purpose,
    execute: async (args) => ({
      definition: BENCH_TOOL_DEFINITION_MAP['deltabench.diff'],
      plan: planDeltaBenchDiff(args as Parameters<typeof planDeltaBenchDiff>[0]),
    }),
  })

  registry.register({
    name: 'deltabench.review-packet',
    description: BENCH_TOOL_DEFINITION_MAP['deltabench.review-packet'].purpose,
    execute: async (args) => ({
      definition: BENCH_TOOL_DEFINITION_MAP['deltabench.review-packet'],
      plan: planDeltaBenchReviewPacket(args as Parameters<typeof planDeltaBenchReviewPacket>[0]),
    }),
  })

  registry.register({
    name: 'deltabench.benchmark-recommend',
    description: BENCH_TOOL_DEFINITION_MAP['deltabench.benchmark-recommend'].purpose,
    execute: async (args) => ({
      definition: BENCH_TOOL_DEFINITION_MAP['deltabench.benchmark-recommend'],
      plan: planDeltaBenchBenchmarkRecommend(args as Parameters<typeof planDeltaBenchBenchmarkRecommend>[0]),
    }),
  })

  registry.register({
    name: 'deltabench.test-recommend',
    description: BENCH_TOOL_DEFINITION_MAP['deltabench.test-recommend'].purpose,
    execute: async (args) => ({
      definition: BENCH_TOOL_DEFINITION_MAP['deltabench.test-recommend'],
      plan: planDeltaBenchTestRecommend(args as Parameters<typeof planDeltaBenchTestRecommend>[0]),
    }),
  })

  registry.register({
    name: 'bluebench.compare',
    description: BENCH_TOOL_DEFINITION_MAP['bluebench.compare'].purpose,
    execute: async (args) => ({
      definition: BENCH_TOOL_DEFINITION_MAP['bluebench.compare'],
      plan: planBluebenchCompare(args as Parameters<typeof planBluebenchCompare>[0]),
    }),
  })

  registry.register({
    name: 'bluebench.recommend-next',
    description: BENCH_TOOL_DEFINITION_MAP['bluebench.recommend-next'].purpose,
    execute: async (args) => ({
      definition: BENCH_TOOL_DEFINITION_MAP['bluebench.recommend-next'],
      plan: planBluebenchRecommendNext(args as Parameters<typeof planBluebenchRecommendNext>[0]),
    }),
  })

  registry.register({
    name: 'bluebench.context-project',
    description: BENCH_TOOL_DEFINITION_MAP['bluebench.context-project'].purpose,
    execute: async (args) => ({
      definition: BENCH_TOOL_DEFINITION_MAP['bluebench.context-project'],
      plan: planBluebenchContextProject(args as Parameters<typeof planBluebenchContextProject>[0]),
    }),
  })

  registry.register({
    name: 'bluebench.context-session',
    description: BENCH_TOOL_DEFINITION_MAP['bluebench.context-session'].purpose,
    execute: async (args) => ({
      definition: BENCH_TOOL_DEFINITION_MAP['bluebench.context-session'],
      plan: planBluebenchContextSession(args as Parameters<typeof planBluebenchContextSession>[0]),
    }),
  })

  registry.register({
    name: 'conductor.next-step',
    description: BENCH_TOOL_DEFINITION_MAP['conductor.next-step'].purpose,
    execute: async (args) => ({
      definition: BENCH_TOOL_DEFINITION_MAP['conductor.next-step'],
      plan: planConductorNextStep(args as Parameters<typeof planConductorNextStep>[0]),
    }),
  })

  registry.register({
    name: 'conductor.chain-state',
    description: BENCH_TOOL_DEFINITION_MAP['conductor.chain-state'].purpose,
    execute: async (args) => ({
      definition: BENCH_TOOL_DEFINITION_MAP['conductor.chain-state'],
      plan: planConductorChainState(args as Parameters<typeof planConductorChainState>[0]),
    }),
  })
}
