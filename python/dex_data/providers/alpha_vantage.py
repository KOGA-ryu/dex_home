from __future__ import annotations

from datetime import UTC, date, datetime

import httpx
import orjson

from dex_data.config import AlphaVantageSettings
from dex_data.schemas.market import MarketBar


class AlphaVantageDailyClient:
    def __init__(self, settings: AlphaVantageSettings, client: httpx.Client | None = None) -> None:
        self._settings = settings
        self._client = client or httpx.Client(timeout=settings.timeout_seconds)

    def fetch_daily_adjusted(
        self,
        *,
        symbol: str,
        start_date: date | None = None,
        end_date: date | None = None,
        outputsize: str = "compact",
    ) -> list[MarketBar]:
        response = self._client.get(
            self._settings.base_url,
            params={
                "function": "TIME_SERIES_DAILY_ADJUSTED",
                "symbol": symbol,
                "outputsize": outputsize,
                "apikey": self._settings.api_key,
            },
        )
        response.raise_for_status()
        payload = orjson.loads(response.content)

        if "Error Message" in payload:
            raise RuntimeError(str(payload["Error Message"]))
        if "Note" in payload:
            raise RuntimeError(str(payload["Note"]))

        meta = payload.get("Meta Data") or {}
        series = payload.get("Time Series (Daily)")
        if not isinstance(series, dict):
            raise RuntimeError("Missing Time Series (Daily) in Alpha Vantage response")

        source_timezone = str(meta.get("5. Time Zone") or "UTC")
        ingested_at = datetime.now(UTC)
        bars: list[MarketBar] = []

        for day_str, values in sorted(series.items()):
            if not isinstance(values, dict):
                continue

            bar_date = date.fromisoformat(day_str)
            if start_date and bar_date < start_date:
                continue
            if end_date and bar_date > end_date:
                continue

            bar_timestamp = datetime.combine(bar_date, datetime.min.time(), tzinfo=UTC)
            bars.append(
                MarketBar(
                    provider="alpha_vantage",
                    symbol=symbol,
                    timestamp=bar_timestamp,
                    open=float(values["1. open"]),
                    high=float(values["2. high"]),
                    low=float(values["3. low"]),
                    close=float(values["4. close"]),
                    adjusted_close=float(values["5. adjusted close"]),
                    volume=int(values["6. volume"]),
                    source_timezone=source_timezone,
                    ingested_at=ingested_at,
                )
            )

        if not bars:
            raise RuntimeError(f"No daily bars returned for {symbol}")

        return bars
