from __future__ import annotations

import os
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field


class AlphaVantageSettings(BaseModel):
    model_config = ConfigDict(extra="forbid")

    api_key: str = Field(min_length=1)
    base_url: str = "https://www.alphavantage.co/query"
    timeout_seconds: float = 30.0

    @classmethod
    def from_env(cls) -> "AlphaVantageSettings":
        api_key = os.environ.get("ALPHAVANTAGE_API_KEY", "").strip()
        if not api_key:
            raise RuntimeError("Missing ALPHAVANTAGE_API_KEY")
        return cls(api_key=api_key)


class DataPaths(BaseModel):
    model_config = ConfigDict(extra="forbid")

    out_root: Path

    @property
    def raw_market_bars_root(self) -> Path:
        return self.out_root / "raw" / "market_bars"
