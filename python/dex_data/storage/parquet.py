from __future__ import annotations

from pathlib import Path

import polars as pl

from dex_data.schemas.market import MarketBar


def bars_to_frame(bars: list[MarketBar]) -> pl.DataFrame:
    return pl.DataFrame([bar.as_row() for bar in bars]).sort("timestamp")


class ParquetBarSink:
    def write(
        self,
        *,
        bars: list[MarketBar],
        out_root: Path,
        provider: str,
        symbol: str,
        timeframe: str = "1d",
    ) -> Path:
        frame = bars_to_frame(bars)
        latest_stamp = frame.select(pl.col("ingested_at").max()).item()
        stamp = latest_stamp.strftime("%Y%m%dT%H%M%SZ")

        target_dir = (
            out_root
            / "raw"
            / "market_bars"
            / f"provider={provider}"
            / f"symbol={symbol}"
            / f"timeframe={timeframe}"
        )
        target_dir.mkdir(parents=True, exist_ok=True)

        target_path = target_dir / f"{stamp}.parquet"
        frame.write_parquet(target_path)
        return target_path
