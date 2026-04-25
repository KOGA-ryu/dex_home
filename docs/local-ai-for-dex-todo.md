# Local AI For Dex TODO

This is a later-use tool list for local AI inside Dex.

The point is not to replace Dex's strongest model path.

The point is to offload cheap, low-risk, low-level work onto a local stack that fits an Apple Silicon laptop with 24 GB unified memory.

## Core Rule

Use local AI for support work behind the kernel and router.

Do not use local AI as the primary authority for risky builder decisions.

## Recommended Local Stack

### Runtime And Serving

- [ ] Evaluate `Ollama` as the default local runtime for Dex support roles.
- [ ] Keep `llama.cpp` as the lower-level serving and control path.
- [ ] Keep `LM Studio` as the local GUI and OpenAI-compatible server option.
- [ ] Treat `MLX` or `mlx-lm` as optional Apple-native later tooling, not the default first runtime.

Reason:

- this gives Dex a practical local serving layer without turning local inference into its own project

## Recommended Model Types

### 1. Embeddings

- [ ] Add a local embeddings path for repo and document retrieval.
- [ ] Use embeddings to support chunk recall, file lookup, and context-pack evidence gathering.

Reason:

- this is the highest-value local AI layer for Dex

### 2. Reranker

- [ ] Add a local reranker path to improve file and chunk selection before expensive model calls.

Reason:

- reranking is cheap and directly reduces bad retrieval

### 3. Cheap General Instruct Model

- [ ] Add one cheap local instruct model for organizer-style work.
- [ ] Use it for summaries, compaction, JSON extraction, approval summaries, and low-risk routing support.

Reason:

- this is the right local layer for Dex's mechanical text work

### 4. Cheap Code Model

- [ ] Add one cheap local code helper for review pre-pass, seam finding, and small patch drafting.

Reason:

- this can reduce cost on low-risk coding support without replacing the primary builder path

### 5. Optional Heavier Local Code Model

- [ ] Evaluate one heavier quantized local code model only if the smaller helper proves too weak.

Reason:

- larger local models are workable, but they should be opt-in rather than the default on this hardware

## Best Dex-Fit Uses

- [ ] Use local AI for context-pack distillation.
- [ ] Use local AI for retrieval and indexing support.
- [ ] Use local AI for reranking retrieved files and chunks.
- [ ] Use local AI for approval summaries and structured extraction.
- [ ] Use local AI for cheap review pre-pass and seam finding.
- [ ] Use local AI for small patch drafting and schema-shaped output.

## Do Not Use As Primary

- [ ] Do not use local AI as the final builder authority.
- [ ] Do not use local AI as the final reviewer signoff path.
- [ ] Do not use local AI for large multi-file refactors by default.
- [ ] Do not use local AI for risky shell, write, or approval decisions.

## Priority Order

If Dex adds local AI support, the order should be:

1. local embeddings
2. local reranker
3. cheap local instruct model
4. cheap local code model
5. optional heavier local code model

## Build Guardrail

Local AI should support Dex's low-level work and sit behind the existing kernel and router interfaces.

It should not define Dex product behavior, and it should not displace the stronger remote builder path.
