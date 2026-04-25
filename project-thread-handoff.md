# Project Thread Handoff

## Purpose

This document captures the working conclusions, design decisions, and generated artifacts from the thread focused on building a custom Codex CLI control shell with scoped agents, cost control, and integration of `open-multi-agent` as an engine donor.

## Thread outcome

The thread converged on a custom **agent control shell** rather than merely reskinning the stock Codex CLI.

Core framing:
- The UI is a **token-aware execution shell**, not decorative terminal chrome.
- The system should enforce **mode separation**:
  - `explore`: cheap, disposable, read-only, broad search/research
  - `execute`: single objective, tightly scoped, one writer
- The architecture should optimize for:
  - visible context scope
  - explicit agent isolation
  - conversation lifecycle control
  - automatic ingestion preprocessing
  - automatic model routing
  - always-on token/cost telemetry

## High-level UI architecture

The recommended UI layout was:

- **Left pane**: session, mode, objective, budget, worktree, branch, locks, agents, scope manifest
- **Center pane**: builder thread, plan, diff, file focus, acceptance criteria, touched files
- **Right pane**: review verdict, staging chunks, commit draft, telemetry, approvals
- **Bottom pane**: event log, shell output, tests, streamed agent events

## Agent model

Recommended v1 agent roster:
- **builder**: only default writer, owns execution
- **reviewer**: read-only semantic diff inspection
- **stager**: chunk diffs, prepare commits, git-stage only
- **organizer**: metadata/task state later, not a code writer
- **cleanup**: disabled initially or folded into safe staging mode

Key rule:
- one agent gets a pen
- everyone else gets a leash

## Session model

Two session types:
- `explore`
- `execute`

Lifecycle controls required:
- `fresh`
- `snapshot`
- `compact`
- `checkpoint`
- `rollback`

Key state transitions:
- `EXPLORE -> PACKED -> EXECUTE`
- `EXECUTE -> REVIEW_PENDING -> STAGE_PENDING -> STAGED -> DONE`

## Context policy

Context should be explicit and visible:
- loaded files
- attached docs
- allowed tools
- token estimate
- budget ceiling

Static prefix should remain stable for caching:
- system policy
- repo rules
- tool schemas
- agent instructions

Variable tail:
- objective
- selected files
- fresh logs
- diffs
- current failures

## Ingestion policy

Default rule:
- preprocess and retrieve by default
- raw PDF/image only when layout/visual fidelity actually matters

Recommended flow:
- convert to markdown when possible
- chunk
- index
- retrieve relevant slices
- avoid raw giant document stuffing

## Model routing policy

Automatic routing preferred:
- planning/coding/review: stronger model
- execution-heavy small jobs: mid model
- formatting/cleanup/routing: cheap model

The thread recommended:
- builder: stronger default
- reviewer: strong enough for semantic risk checks
- stage/organizer: cheaper models with low/no reasoning

## Telemetry requirements

Per run and per agent:
- input tokens
- output tokens
- cached tokens
- reasoning tokens
- tool calls
- latency
- estimated cost

Soft budget:
- auto compact

Hard budget:
- block next run until snapshot/fresh start

## Open source chart design references

The earlier design reference search landed on:
- **Vega-Lite** as the best high-level declarative grammar reference
- **Apache ECharts** as the best runtime/renderer reference

Recommended pattern:
- steal Vega-Lite’s authoring model
- borrow ECharts runtime instincts
- build your own spec/compiler/runtime split

## `open-multi-agent` integration decision

Repo used as engine donor:
- `https://github.com/JackChen-me/open-multi-agent`

Decision:
- **use as engine donor, not product template**

Safe to reuse:
- agent runner
- team/task primitives
- scheduler
- task queue
- message bus
- shared memory
- semaphore pool
- tool registry / executor

Do **not** import unchanged:
- generic orchestration policy
- unconstrained write-capable defaults
- broad shared-memory prompt injection without your scope rules

Wrap it in your own session shell:
- explore/execute modes
- scope manifest
- context packs
- worktree sandbox
- approvals
- model router
- budget ledger
- one-writer discipline

## Generated artifacts from the thread

These were produced:

- `open-multi-agent-integration.md`
- `session-engine-scaffold.ts`
- `dex-build-packet-open-multi-agent-v1.zip`
- inside that packet:
  - `dex-build-packet/DEX_BUILD_BRIEF.md`
  - `dex-build-packet/BUILD_MANIFEST.yaml`
  - `dex-build-packet/DEX_PROMPT.md`
  - supporting docs and scaffold files

## Practical repo placement

Recommended placement in your repo root:

```text
repo-root/
  dex-build-packet/
    DEX_PROMPT.md
    DEX_BUILD_BRIEF.md
    BUILD_MANIFEST.yaml
    ...
```

Use:
- unpack the build packet into repo root
- point Dex at `dex-build-packet/DEX_PROMPT.md`
- let Dex build from that packet instead of improvising

## Suggested next execution order for Dex

1. Create session shell scaffolding
2. Add explicit session state + mode model
3. Add scope manifest + context policy
4. Add builder loop
5. Add review gate
6. Add staging panel / git chunk logic
7. Add telemetry
8. Add ingestion pipeline
9. Add organizer metadata logic
10. Delay cleanup autonomy until later

## Brutal summary

The thread’s main conclusion was simple:

Do not build a pretty CLI.
Build a **scoped execution shell** with visible context, controlled agents, and hard cost discipline.

That is the difference between a usable system and an expensive haunted house.

## Existing downloadable files from this thread

- `/mnt/data/open-multi-agent-integration.md`
- `/mnt/data/session-engine-scaffold.ts`
- `/mnt/data/dex-build-packet-open-multi-agent-v1.zip`
- `/mnt/data/dex-build-packet/DEX_BUILD_BRIEF.md`
- `/mnt/data/dex-build-packet/BUILD_MANIFEST.yaml`
