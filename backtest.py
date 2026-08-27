"""Simple moving-average crossover backtest."""

from __future__ import annotations

from collections import deque
from typing import Any, Iterable

from utils import validate_windows


def _rolling_sma(values: Iterable[float], window: int) -> list[float | None]:
    result: list[float | None] = []
    current: deque[float] = deque()
    running_total = 0.0
    for value in values:
        current.append(value)
        running_total += value
        if len(current) > window:
            running_total -= current.popleft()
        result.append(running_total / window if len(current) == window else None)
    return result


def run_backtest(
    price_data: list[dict[str, Any]],
    short_window: int,
    long_window: int,
    initial_cash: float = 10_000.0,
) -> tuple[float, list[dict[str, Any]], list[dict[str, Any]]]:
    """Run an all-in/all-out SMA crossover strategy.

    Open positions are marked to market using the final close. A crossover is
    recognized only after both the current and previous SMA pairs are defined.
    """

    short_window, long_window = validate_windows(short_window, long_window)
    initial_cash = float(initial_cash)
    if initial_cash < 0:
        raise ValueError("initial_cash must be non-negative")

    if len(price_data) < long_window:
        return initial_cash, [], []

    dates = [item["date"] for item in price_data]
    closes = [float(item["close"]) for item in price_data]
    if any(price < 0 for price in closes):
        raise ValueError("close prices must be non-negative")
    short_smas = _rolling_sma(closes, short_window)
    long_smas = _rolling_sma(closes, long_window)
    sma_series = [
        {"date": date, "short_sma": short_sma, "long_sma": long_sma}
        for date, short_sma, long_sma in zip(dates, short_smas, long_smas)
    ]

    cash = initial_cash
    units = 0.0
    trades: list[dict[str, Any]] = []
    previous_relation: int | None = None

    for index, price in enumerate(closes):
        short_sma = short_smas[index]
        long_sma = long_smas[index]
        if short_sma is None or long_sma is None:
            continue
        relation = 1 if short_sma > long_sma else (-1 if short_sma < long_sma else 0)

        if previous_relation is not None and previous_relation <= 0 < relation and units == 0:
            if price <= 0:
                raise ValueError("cannot buy at a non-positive price")
            units = cash / price
            cash = 0.0
            trades.append(
                {
                    "date": dates[index],
                    "side": "BUY",
                    "price": price,
                    "units": units,
                    "value": units * price,
                }
            )
        elif previous_relation is not None and previous_relation >= 0 > relation and units > 0:
            value = units * price
            trades.append(
                {
                    "date": dates[index],
                    "side": "SELL",
                    "price": price,
                    "units": units,
                    "value": value,
                }
            )
            cash = value
            units = 0.0
        previous_relation = relation

    final_value = cash + units * closes[-1]
    return final_value, trades, sma_series
