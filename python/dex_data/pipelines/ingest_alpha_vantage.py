from __future__ import annotations

from datetime import date
from pathlib import Path

from dex_data.config import AlphaVantageSettings
from dex_data.providers.alpha_vantage import AlphaVantageDailyClient
from dex_data.schemas.market import IngestSummary
from dex_data.storage.parquet import ParquetBarSink


def ingest_daily_bars(
    *,
    symbol: str,
    out_root: Path,
    start_date: date | None = None,
    end_date: date | None = None,
    outputsize: str = "compact",
) -> IngestSummary:
    settings = AlphaVantageSettings.from_env()
    client = AlphaVantageDailyClient(settings)
    bars = client.fetch_daily_adjusted(
        symbol=symbol,
        start_date=start_date,
        end_date=end_date,
        outputsize=outputsize,
    )

    sink = ParquetBarSink()
    output_path = sink.write(
        bars=bars,
        out_root=out_root,
        provider="alpha_vantage",
        symbol=symbol,
    )

    timestamps = [bar.timestamp for bar in bars]
    return IngestSummary(
        provider="alpha_vantage",
        symbol=symbol,
        rows_written=len(bars),
        output_path=str(output_path),
        min_timestamp=min(timestamps),
        max_timestamp=max(timestamps),
    )
