# Bench Ecosystem Integration

Dex now has first-pass integration metadata for these sibling tools:

- `seambench`
- `repo_closure`
- `deltabench`
- `bluebench`
- `conductor`

## Integration Rule

These are registered as external tool planners, not runtime-native implementations.

That means Dex currently knows:

- what each tool is for
- which roles should use it
- which session modes it belongs in
- which command template to prepare
- which artifacts to expect back

Dex does not yet execute these plans automatically. That bridge should come later through:

- a shell adapter that can consume the command plans
- approval-gate integration for external shell runs
- packet ingestion adapters that turn returned artifacts into Dex context packs, review state, or workflow state

## Tool Roles

### Seambench

- best for changed-path seam scans during explore or review
- outputs seam packet, impact report, test obligations, and a Conductor handoff packet

### Repo Closure

- best for late-stage hardening and pre-ship verification
- scan -> plan -> verify is the intended Dex path

### DeltaBench

- owns diff risk, review targeting, benchmark recommendation, and test recommendation packets
- best fit for reviewer and organizer flows

### BlueBench

- owns runtime evidence, context packs, and runtime comparisons
- best fit for builder investigation and organizer context distillation

### Conductor

- owns workflow continuity only
- best fit for organizer routing and reviewer continuity checks

## Local Code

- integration metadata: [catalog.ts](/Users/kogaryu/dev/dex_home/src/integrations/bench/catalog.ts)
- command planners: [planner.ts](/Users/kogaryu/dev/dex_home/src/integrations/bench/planner.ts)
- tool registry wrappers: [bench-tools.ts](/Users/kogaryu/dev/dex_home/src/engine/tool/wrappers/bench-tools.ts)

## Next Step

The next real integration step is to add a Dex shell adapter that can:

1. request approval for an external command plan
2. execute it
3. ingest the resulting packet into session state
