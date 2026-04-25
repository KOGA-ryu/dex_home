# Data Pipeline Slice

This is the first concrete data slice for Dex's stock-trading and ML work.

## Current scope

- provider-backed daily market-bar ingest
- schema validation with `pydantic`
- columnar shaping with `polars`
- Parquet persistence under `data/raw/market_bars/...`
- simple CLI entrypoint for repeatable ingest

## Provider direction

The intended serious market-data provider for Dex is `Massive`.

The current `Alpha Vantage` path is only a narrow starter ingest used to prove:

- provider adapter shape
- schema validation boundary
- Parquet write path
- CLI ergonomics

Do not treat `Alpha Vantage` as the long-term default provider.

## Repo shape

```text
data/
  raw/
  bronze/
  silver/
  features/
python/
  dex_data/
    cli.py
    config.py
    schemas/
    providers/
    pipelines/
    storage/
```

## First path

The first path is:

`Alpha Vantage daily bars -> pydantic validation -> polars frame -> Parquet`

This is intentionally narrow. It proves the ingest boundary and file format before we widen the stack.

The expected follow-up is to replace or sit alongside this with:

`Massive bars -> pydantic validation -> polars frame -> Parquet`

## Usage

Environment:

```bash
export ALPHAVANTAGE_API_KEY=your_key
```

Command:

```bash
make data-ingest-alpha-vantage SYMBOL=IBM
```

Direct CLI:

```bash
PYTHONPATH=python python3 -m dex_data.cli ingest-alpha-vantage --symbol IBM --out-root data
```

## Next likely follow-ups

1. Normalize raw bars into `data/bronze/`.
2. Add `pandera` contracts for downstream feature tables.
3. Add a feature-generation slice under `data/features/`.
4. Add a `Massive` provider adapter as the primary market-data path.
5. Keep additional providers secondary unless they solve a specific gap.
