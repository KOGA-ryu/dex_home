# ML Context Tools TODO

This is a later-use tool list for ML development inside Dex.

The purpose is not "collect ML tools."

The purpose is to preserve context across sessions so ML work does not reset every time:

- what data was used
- what features existed
- what model state existed
- what experiments ran
- what results were trusted

## Core Rule

Context in ML is not prompts.

Context is:

- data version
- feature logic
- model checkpoints
- experiment results
- artifact history

If those are not preserved, the workflow is just repeated guessing.

## Highest-Value Later Tools

These are the tools most likely to save context and move builds along.

### 1. Experiment Tracking

- [ ] Evaluate `MLflow` as the first experiment tracking layer.
- [ ] Record params, metrics, artifacts, and run lineage.
- [ ] Treat experiment history as build memory, not optional reporting.

Reason:

- this is the cheapest high-value memory system for ML iteration

### 2. Dataset Versioning

- [ ] Evaluate `DVC` as the first dataset versioning layer.
- [ ] Pin training and evaluation datasets to real versions.
- [ ] Make dataset identity part of any serious experiment record.

Reason:

- if the dataset version is unknown, experiment context is not trustworthy

### 3. Vector Retrieval For Semantic Reuse

- [ ] Evaluate `pgvector` first if Dex needs retrieval over notes, research chunks, experiment summaries, or embedded market patterns.
- [ ] Keep vector retrieval inside Postgres before adding a separate vector system.

Reason:

- this is the simplest way to support semantic recall without adding a new infrastructure island

### 4. Artifact Storage

- [ ] Evaluate `MinIO` or `S3` when real artifacts begin to accumulate.
- [ ] Store model checkpoints, datasets, experiment reports, and derived embeddings in durable artifact storage.

Reason:

- if artifacts are not stored durably, the build cannot resume cleanly

### 5. Model Checkpoint Discipline

- [ ] Require checkpoint versioning through the actual training framework in use.
- [ ] Do not treat training runs as meaningful unless weights can be resumed or compared.

Likely frameworks later:

- `Torch`
- `Hugging Face Transformers`
- `TensorFlow`

Reason:

- model state is part of context, not just output

## Later Candidates To Defer

These may be useful later, but should not be introduced early.

- [ ] Defer `Weights & Biases` unless hosted collaboration becomes necessary.
- [ ] Defer `TensorBoard` unless the stack becomes meaningfully TensorFlow-heavy.
- [ ] Defer `Feast` until feature reuse pressure is real.
- [ ] Defer `Tecton` until feature-platform complexity is justified.
- [ ] Defer `FAISS` until `pgvector` is clearly insufficient.
- [ ] Defer `Milvus` until scale proves Postgres-based retrieval is not enough.
- [ ] Defer `Prefect`, `Kubeflow`, and `Airflow` until ML workflow orchestration becomes a real operational problem.
- [ ] Defer `Evidently AI` and `Deepchecks` until model evaluation over time becomes a standing requirement.

## Ranked Summary

If Dex later adds ML context-preservation tools, the priority order should be:

1. `MLflow`
2. `DVC`
3. `pgvector`
4. `MinIO` or `S3`
5. checkpoint discipline through the chosen training framework

## Build Guardrail

Do not add these tools to the current Dex core build.

They are future support systems for ML continuity, not part of the immediate CLI/session-shell milestone.
