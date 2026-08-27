"""Binance market-data client."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

import requests

from utils import validate_date_range, validate_interval, validate_symbol

BINANCE_KLINES_URL = "https://data-api.binance.vision/api/v3/klines"
MAX_CANDLES_PER_REQUEST = 1000
REQUEST_TIMEOUT_SECONDS = 30


def _to_milliseconds(value: datetime) -> int:
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    return int(value.astimezone(timezone.utc).timestamp() * 1000)


def _format_candle_date(timestamp_ms: int) -> str:
    return datetime.fromtimestamp(timestamp_ms / 1000, tz=timezone.utc).isoformat().replace(
        "+00:00", "Z"
    )


def fetch_historical_data(
    symbol: str,
    interval: str,
    start_date: datetime,
    end_date: datetime,
) -> list[dict[str, Any]]:
    """Fetch all Binance candles in an inclusive UTC date range.

    Binance returns at most 1,000 candles per call. Pagination advances from the
    last returned candle's open time, avoiding duplicates and infinite loops.
    """

    symbol = validate_symbol(symbol)
    interval = validate_interval(interval)
    start_date, end_date = validate_date_range(start_date, end_date)
    start_ms = _to_milliseconds(start_date)
    end_ms = _to_milliseconds(end_date)
    candles: list[dict[str, Any]] = []
    next_start_ms = start_ms

    while next_start_ms <= end_ms:
        response = requests.get(
            BINANCE_KLINES_URL,
            params={
                "symbol": symbol,
                "interval": interval,
                "startTime": next_start_ms,
                "endTime": end_ms,
                "limit": MAX_CANDLES_PER_REQUEST,
            },
            timeout=REQUEST_TIMEOUT_SECONDS,
        )
        response.raise_for_status()
        payload = response.json()
        if not isinstance(payload, list):
            raise ValueError("Binance returned an unexpected response payload")
        if not payload:
            break

        last_open_ms: int | None = None
        for raw_candle in payload:
            if not isinstance(raw_candle, (list, tuple)) or len(raw_candle) < 5:
                raise ValueError("Binance returned a malformed candlestick")
            open_ms = int(raw_candle[0])
            last_open_ms = open_ms
            if start_ms <= open_ms <= end_ms:
                candles.append(
                    {"date": _format_candle_date(open_ms), "close": float(raw_candle[4])}
                )

        if last_open_ms is None or last_open_ms < next_start_ms:
            break
        next_start_ms = last_open_ms + 1
        if len(payload) < MAX_CANDLES_PER_REQUEST:
            break

    # A defensive de-duplication also protects against mirrors returning an
    # overlapping page despite startTime being advanced.
    unique = {candle["date"]: candle for candle in candles}
    return [unique[key] for key in sorted(unique)]
