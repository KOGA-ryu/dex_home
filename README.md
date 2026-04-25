# Dex

Dex is a scoped execution shell for repository work.

This scaffold keeps the useful engine primitives from `open-multi-agent`:

- task queue and scheduler seams
- agent runner and pool seams
- tool registry and executor seams
- message bus and memory store seams

It intentionally does not carry over donor orchestration policy. Dex adds a stricter session layer with:

- explicit `explore` and `execute` modes
- scope manifests for every execute run
- approval gates for risky operations
- budget tracking and compaction hooks
- separate builder, reviewer, stager, and organizer roles

The scaffold also includes first-pass external integration metadata for the sibling bench ecosystem:

- `seambench`
- `repo_closure`
- `deltabench`
- `bluebench`
- `conductor`

Start in [docs/open-multi-agent-adaptation.md](/Users/kogaryu/dev/dex_home/docs/open-multi-agent-adaptation.md).

The first client milestone is a text-first subcommand shell. The intended command families are:

- `dex project ...`
- `dex memory ...`
- `dex packet ...`
- `dex symbol ...`
- `dex session ...`
- `dex scope ...`
- `dex pack ...`
- `dex agent ...`
- `dex checkpoint ...`
- `dex snapshot ...`
- `dex rollback ...`
- `dex ingest ...`
- `dex approval ...`
- `dex events ...`
- `dex budget ...`

The hierarchy control-plane layer now adds:

- repo-local `.project_os/` scaffolds for Root Dex, managers, packets, symbols, and memory mirrors
- a global hierarchy catalog under `data/hierarchy/`
- first-pass memory extraction from prior repos like `vox`
- first-class template records derived from canonical memory sources
- template-seeded scaffold guidance and starter packet suggestions surfaced through `project status`
- explicit, schema-driven packet materialization from template seeds via `dex packet create --from-seed ...`
- seed drift visibility in `project status` so template-born packets can be compared against current template suggestions
- reviewable seed dependency summaries so Root Dex can see runtime-parent versus graph-only template prerequisites
- seed materialization readiness in `project status` so Root Dex can see which template suggestions are ready, blocked, or already materialized
- packet assignments so packets are the work unit and sessions are the execution container
- explicit manager/root acceptance after reporting so `reported` work is not terminal by itself
- packetized reporting so context flows downward and compressed proof flows upward

There is also a Qt control-room client under `python/dex_ui`. It wraps the existing CLI instead of replacing it and now exposes:

- a hierarchy-first control-room tab driven by `dex project status`
- explicit seed materialize, packet start, and packet decision actions
- a lower-level session shell tab that preserves the earlier session/packs/approvals flow
- Mission Control for launching color-coded Terminal.app windows with bounded Dex startup briefs

The reusable UI teardown/spec packet for future workstation work now lives in:

- [docs/ui_specs/README.md](/Users/kogaryu/dev/dex_home/docs/ui_specs/README.md)

That packet defines:

- the source-backed IDE/operator teardown ledger
- the reusable shell-pattern template
- the reusable workbench function registry
- the concrete single-workbench `dex_home` UI spec that the current tabbed UI
  should converge toward
- a Codex app UI teardown for borrowing conversation-first agent-workbench
  patterns
- a preferred combined `dex_home` shell design that merges Codex behavior,
  IDE container law, and Bloomberg styling
- a current-to-target refactor map for the next Qt shell pass

Install only the UI stack with:

- `make ui-setup`

Install only the data stack with:

- `make data-setup`

Launch it with:

- `make ui-run`
- or `PYTHONPATH=python ./.venv/bin/python -m dex_ui.app --repo-root .`
