# Stock And ML Data Stack TODO

This is a staged tool plan for the data side of Dex.

The goal is not to install everything. The goal is to pick the smallest sound stack that supports:

- ingest
- validate
- shape
- store
- query
- serve

for stock-trading data structures and ML training pipelines.

## Current Build Rule

Dex core still comes first:

- session model
- scope manifest
- approval gate
- budget ledger
- event stream
- text-first CLI

This data stack is a parallel build TODO, not permission to widen the Dex core.

## Phase 1: Minimal Data Stack

- [ ] Use `Python` as the primary execution language.
- [ ] Use `Polars` as the default dataframe engine.
- [ ] Keep `pandas` available only for compatibility cases.
- [ ] Use `httpx` for API ingestion.
- [ ] Use `pydantic` for schema validation and normalization.
- [ ] Use `orjson` for fast JSON parsing and emission.
- [ ] Use `DuckDB` as the first local analytical store.
- [ ] Use `Parquet` as the default persisted data format.
- [ ] Use `CSV` only for debugging and exports.
- [ ] Add `Make` or `just` for reproducible pipeline commands.

## Market Data Direction

- [ ] Treat `Massive` as the intended serious market-data provider for trading development.
- [ ] Treat `Alpha Vantage` only as a starter or fallback ingest path.
- [ ] Avoid writing future planning docs that imply `Alpha Vantage` is the long-term default.
- [ ] Keep provider adapters explicit so production data sources can be swapped without reshaping the whole pipeline.

This minimal stack should cover:

- ingest -> validate -> shape -> store -> query

## Phase 2: Storage Choices By Role

- [ ] Add `SQLite` only for simple pipeline state or lightweight local workflow metadata.
- [ ] Add `PostgreSQL` only when Dex needs a long-term system of record.
- [ ] Keep `DuckDB` as the default for local analytics and research workloads.
- [ ] Write down explicit storage rules so the same data does not drift across three databases without reason.

## Phase 3: Parsing And Columnar Discipline

- [ ] Add `pyarrow` for Arrow and Parquet interoperability.
- [ ] Standardize canonical schemas before wide ingestion begins.
- [ ] Define normalization boundaries so raw payloads, shaped records, and model-ready features stay separate.

## Phase 4: Data Quality And Contracts

- [ ] Add `pandera` for dataframe-level contracts.
- [ ] Evaluate `Great Expectations` only if contract needs become broader than `pandera` can handle cleanly.
- [ ] Require validation between raw ingest and downstream feature generation.

## Phase 5: Retrieval And Search

- [ ] Use `pgvector` first if semantic retrieval becomes necessary.
- [ ] Defer `Elasticsearch` unless keyword or operational search pressure becomes real.
- [ ] Defer `Chroma` unless Postgres plus `pgvector` is clearly insufficient.

## Phase 6: Orchestration And Scheduling

- [ ] Start with scheduled jobs and simple workflow commands.
- [ ] Add `Prefect` before considering heavier orchestrators.
- [ ] Defer `Apache Airflow` until there is real operational scale pressure.
- [ ] Add `dbt` only if the pipeline becomes meaningfully SQL-heavy.

## Phase 7: Streams And Scale

- [ ] Start with `httpx` plus scheduled jobs for ingestion.
- [ ] Defer `Apache Kafka` and `Redpanda` until throughput or event-stream pressure is proven.
- [ ] Do not introduce streaming infrastructure just because the domain is finance.

## Phase 8: Compute And Scaling

- [ ] Use `Apache Arrow` conventions where columnar exchange matters.
- [ ] Defer `Dask` until dataset size or execution time proves single-node flow is not enough.
- [ ] Avoid pre-scaling before bottlenecks are measured.

## Phase 9: Monitoring

- [ ] Start with structured logs and lightweight local state.
- [ ] Add `Prometheus` and `Grafana` only when there is enough long-running operational surface to justify them.

## Immediate Default Stack

If implementation started today, the default stack should be:

- `Python`
- `Polars`
- `httpx`
- `pydantic`
- `DuckDB`
- `Parquet`
- `Make` or `just`

## Explicit Deferrals

- [ ] Do not add Kafka yet.
- [ ] Do not add Airflow yet.
- [ ] Do not add Dask yet.
- [ ] Do not add Elasticsearch yet.
- [ ] Do not add Chroma yet.
- [ ] Do not add Prometheus or Grafana yet.

## Build Guardrail

If the active data pipeline needs more than eight tools before the first narrow slice works, stop and cut scope.
