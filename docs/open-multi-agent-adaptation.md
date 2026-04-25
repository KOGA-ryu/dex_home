# Open Multi-Agent Adaptation

This project uses `https://github.com/JackChen-me/open-multi-agent` as an engine donor, not as a product blueprint.

## Keep

- Agent runner seam: a focused runtime wrapper that turns prompts into typed run results.
- Task queue and scheduler seam: explicit task records, dependency tracking, and ready-task selection.
- Pool seam: bounded concurrency as a primitive rather than ad hoc `Promise.all`.
- Tool registry and executor seam: a clear ABI for tool registration and invocation.
- Message bus and memory store seam: lightweight shared coordination primitives.

## Change

- Do not make coordinator-driven auto-decomposition the default execution path.
- Do not inject shared memory into every role by default.
- Do not expose write-capable tools without scope and approval wrappers.
- Do not treat token reporting as an afterthought; Dex tracks usage per run, role, and tool.

## Local shape

The local repo now follows the Dex packet shape:

- `src/engine/*`: donor-inspired primitives
- `src/session/*`: Dex session controls and policies
- `src/roles/*`: stable permission profiles
- `src/cli/*`: event transport and future command surface

## Immediate next build steps

1. Vendor actual donor logic into `src/engine` module-by-module.
2. Replace stub kernel and approval transport with real adapters.
3. Add worktree-aware file, shell, and git tool wrappers.
4. Add CLI commands that can create explore and execute sessions end to end.
