from __future__ import annotations

from datetime import UTC, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class MarketBar(BaseModel):
    model_config = ConfigDict(extra="forbid")

    provider: str = Field(min_length=1)
    symbol: str = Field(min_length=1)
    timeframe: Literal["1d"] = "1d"
    timestamp: datetime
    open: float
    high: float
    low: float
    close: float
    volume: int
    adjusted_close: float | None = None
    source_timezone: str = "UTC"
    ingested_at: datetime

    def as_row(self) -> dict[str, object]:
        return {
            "provider": self.provider,
            "symbol": self.symbol,
            "timeframe": self.timeframe,
            "timestamp": self.timestamp,
            "open": self.open,
            "high": self.high,
            "low": self.low,
            "close": self.close,
            "volume": self.volume,
            "adjusted_close": self.adjusted_close,
            "source_timezone": self.source_timezone,
            "ingested_at": self.ingested_at,
        }


class IngestSummary(BaseModel):
    model_config = ConfigDict(extra="forbid")

    provider: str
    symbol: str
    rows_written: int
    output_path: str
    min_timestamp: datetime | None = None
    max_timestamp: datetime | None = None
    ingested_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
