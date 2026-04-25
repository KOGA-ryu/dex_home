# Data Layout

This repo keeps data artifacts in four lanes:

- `raw/`: provider-shaped ingests and append-only captures
- `bronze/`: normalized canonical records
- `silver/`: model-ready joins and derived tables
- `features/`: training features and experiment exports

The first concrete slice writes daily market bars to `raw/market_bars/...` as Parquet.
