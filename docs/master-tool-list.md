# Master Tool List

This is the canonical tool list for Dex.

It exists to prevent:

- duplicate tool categories under different names
- “maybe later” sprawl
- planning drift between Dex core, data work, ML work, and trading work

If a tool is not in this document, it is not part of the current planned stack.

## Status Keys

- `now`: part of the intended near-term stack
- `later`: planned but not part of the immediate build
- `defer`: explicitly not for the current build
- `starter-only`: temporary or narrow proving path, not the long-term default

## 1. Dex Core Shell

### Engine and session architecture

- `TypeScript` — `now`
- `open-multi-agent` donor architecture — `now`
- custom Dex session layer — `now`

### Schema, testing, and packaging

- `Zod` — `later`
- `Vitest` — `later`
- `uv` — `later`
- `Ruff` — `later`
- `pytest` — `later`

### Telemetry and observability

- built-in Dex budget and event telemetry — `now`
- `OpenTelemetry` — `later`
- `Langfuse` — `later`

### Guardrails

- scope manifest and approval gate — `now`
- `Semgrep` — `later`

### Model routing

- Dex-native model router — `now`
- `LiteLLM` — `later`

### Local AI Support

- `Ollama` — `later`
- `llama.cpp` — `later`
- `LM Studio` — `later`
- `MLX` or `mlx-lm` — `later`
- local embeddings path — `later`
- local reranker path — `later`
- local cheap instruct/code helper path — `later`

Local AI is for low-level Dex support work such as retrieval, reranking, compaction, and cheap review/organizer passes.

Remote stronger models remain the default path for primary builder work.

## 2. Bench Ecosystem Around Dex

These are external support tools, not Dex core runtime dependencies.

- `seambench` — `later`
- `repo_closure` — `later`
- `deltabench` — `later`
- `bluebench` — `later`
- `conductor` — `later`

## 3. Data Pipeline Stack

### Canonical near-term data stack

- `Python` — `now`
- `Polars` — `now`
- `pandas` — `later`, compatibility only
- `httpx` — `now`
- `pydantic` — `now`
- `orjson` — `now`
- `pyarrow` — `later`
- `DuckDB` — `now`
- `Parquet` — `now`
- `CSV` — `now`, debugging and exports only
- `Make` or `just` — `now`

### Storage roles

- `SQLite` — `later`, lightweight local state only
- `PostgreSQL` — `later`, long-term system of record

### Orchestration

- scheduled jobs and simple commands — `now`
- `Prefect` — `later`
- `dbt` — `later`, only if SQL-heavy
- `Apache Airflow` — `defer`

### Streams and scale

- `Apache Kafka` — `defer`
- `Redpanda` — `defer`
- `Dask` — `defer`

### Retrieval

- `pgvector` — `later`
- `Elasticsearch` — `defer`
- `Chroma` — `defer`
- `FAISS` — `defer`
- `Milvus` — `defer`

### Data quality

- `pandera` — `later`
- `Great Expectations` — `defer unless needed`

### Monitoring

- structured logs and lightweight local state — `now`
- `Prometheus` — `defer`
- `Grafana` — `defer`

## 4. Market Data And Trading Stack

### Market data

- `Massive` — `later`, intended serious market-data provider
- `Alpha Vantage` — `starter-only`
- `Alpaca` — `later`
- `Nasdaq Data Link` — `later`
- `IEX Cloud` — not included

### Charting and decision surfaces

- `TradingView` — `later`
- `Lightweight Charts` — `later`
- `Plotly` — `later`

### Backtesting

- `vectorbt` — `later`, preferred fit
- `Backtrader` — `defer`
- `Zipline` — `defer`

### Execution and brokerage

- `Interactive Brokers API` — `later`
- `Alpaca Trading API` — `later`

### Scanning and signal detection

- custom scanner — `later`, preferred
- `Finviz` — `defer`
- `Trade Ideas` — `defer`

### Feature engineering and indicators

- `pandas-ta` — `later`
- `TA-Lib` — `later`

## 5. ML Development And Context Preservation

### Core ML frameworks

- `scikit-learn` — `later`
- `PyTorch` — `later`
- `Hugging Face Transformers` — `later`
- `TensorFlow` — `defer unless needed`

### Context-preservation tools

- `MLflow` — `later`
- `DVC` — `later`
- `MinIO` or `S3` — `later`
- model checkpoint discipline — `later`

### Feature storage

- `Feast` — `defer`
- `Tecton` — `defer`

### Evaluation over time

- `Evidently AI` — `defer`
- `Deepchecks` — `defer`

## 6. Future Dex Satellites

These are possible support layers, but none are part of the current build.

### Code graph and semantic repo context

- one code-graph context layer — `later`, choose one only
- candidates:
  `CodeGraphContext`
  `Codebase-Memory`
  `Sourcegraph`

### Persistent project memory

- one persistent memory layer — `later`, choose one only
- candidate:
  `agentmemory`

### Eval and replay

- one eval/replay harness — `later`
- `Langfuse` can overlap here if chosen

## 7. Canonical Single-Choice Rules

To avoid duplicates, use these rules:

- one serious market-data primary: `Massive`
- one starter market-data proving path: `Alpha Vantage`
- one backtesting primary: `vectorbt`
- one first vector retrieval path: `pgvector`
- one first experiment tracker: `MLflow`
- one first dataset versioning tool: `DVC`
- one first telemetry base: `OpenTelemetry`
- one optional LLM-native telemetry layer on top: `Langfuse`
- one code-graph tool at most
- one persistent memory tool at most

## 8. Explicit Non-Goals For Now

Do not add these during the current core CLI/session-shell milestone:

- Kafka
- Redpanda
- Airflow
- Dask
- Elasticsearch
- Chroma
- FAISS
- Milvus
- Feast
- Tecton
- Prometheus
- Grafana
- Bookmap
- Quantower

## 9. Current Near-Term Priority Stack

If Dex had to stay disciplined, the near-term stack is:

- `TypeScript`
- `open-multi-agent` donor structure
- Dex session shell primitives
- `Python`
- `Polars`
- `httpx`
- `pydantic`
- `orjson`
- `DuckDB`
- `Parquet`
- `Make` or `just`
- `Massive` as the intended serious market-data provider
- `Zod`
- `Vitest`
- `uv`
- `Ruff`
- `pytest`
