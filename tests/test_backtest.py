from __future__ import annotations

import pytest

from backtest import run_backtest


def prices(values: list[float]) -> list[dict[str, object]]:
    return [{"date": f"2024-01-{index + 1:02d}", "close": value} for index, value in enumerate(values)]


def test_empty_data_returns_initial_cash() -> None:
    assert run_backtest([], 2, 3, 500) == (500.0, [], [])


def test_single_candle_is_insufficient() -> None:
    assert run_backtest(prices([100]), 2, 3, 500) == (500.0, [], [])


def test_flat_market_has_no_trades() -> None:
    final, trades, series = run_backtest(prices([10, 10, 10, 10, 10]), 2, 3, 1000)
    assert final == 1000
    assert trades == []
    assert len(series) == 5


def test_pure_uptrend_without_prior_cross_has_no_trades() -> None:
    final, trades, _ = run_backtest(prices([1, 2, 3, 4, 5, 6]), 2, 3, 1000)
    assert final == 1000
    assert trades == []


def test_crossover_generates_buy_and_sell() -> None:
    final, trades, _ = run_backtest(prices([3, 2, 1, 2, 3, 2, 1]), 2, 3, 900)
    assert [trade["side"] for trade in trades] == ["BUY", "SELL"]
    assert trades[0]["units"] == 300
    assert final == 300


def test_open_position_is_marked_to_market() -> None:
    final, trades, _ = run_backtest(prices([3, 2, 1, 2, 3, 6]), 2, 3, 900)
    assert len(trades) == 1
    assert final == 1800


def test_sma_series_contains_expected_values() -> None:
    _, _, series = run_backtest(prices([1, 2, 3]), 2, 3, 100)
    assert series[-1]["short_sma"] == 2.5
    assert series[-1]["long_sma"] == 2.0
    assert series[0]["short_sma"] is None


def test_negative_price_is_rejected() -> None:
    with pytest.raises(ValueError, match="close prices"):
        run_backtest(prices([1, -1, 2]), 2, 3, 100)
