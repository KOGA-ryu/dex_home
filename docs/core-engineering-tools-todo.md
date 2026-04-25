# Core Engineering Tools TODO

This is the canonical later-tools list for Dex core engineering.

These tools support correctness, testing, packaging, and observability for the Dex shell itself.

They are not permission to widen the current milestone before the session core and CLI shell are stable.

## Add Soon

- [ ] Add `Zod` for TypeScript schemas and packet validation.
- [ ] Add `Vitest` for TypeScript unit tests.
- [ ] Add `uv` for Python environment and package management.
- [ ] Add `Ruff` for Python linting and formatting.
- [ ] Add `pytest` for Python tests.

## Add After Core CLI Stabilizes

- [ ] Evaluate `LiteLLM` if Dex needs multi-provider model routing behind one adapter.
- [ ] Add `Semgrep` for deterministic rule checks and custom guardrails.
- [ ] Add `OpenTelemetry` as the baseline tracing and telemetry layer.
- [ ] Evaluate `Langfuse` later if Dex needs LLM-native tracing, evals, and prompt/version analysis on top of telemetry.

## Guardrail

Do not add the telemetry and eval stack before:

- session state is stable
- event stream shape is stable
- approval flow is real
- budget tracking is real

Otherwise you end up tracing a prototype that is still changing shape.
