from __future__ import annotations

import sqlite3

from db import fetch_market_data, initialize_database, upsert_market_data


def test_initialize_database_creates_table(tmp_path) -> None:
    path = tmp_path / "market.db"
    initialize_database(path)
    with sqlite3.connect(path) as connection:
        table = connection.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='market_data'"
        ).fetchone()
    assert table == ("market_data",)


def test_upsert_and_fetch_orders_rows(tmp_path) -> None:
    path = tmp_path / "market.db"
    candles = [
        {"date": "2024-01-02T00:00:00Z", "close": 102},
        {"date": "2024-01-01T00:00:00Z", "close": 101},
    ]
    assert upsert_market_data("BTCUSDT", "1d", candles, path) == 2
    rows = fetch_market_data(
        "BTCUSDT", "1d", "2024-01-01T00:00:00Z", "2024-01-03T00:00:00Z", path
    )
    assert [row["close"] for row in rows] == [101.0, 102.0]


def test_upsert_replaces_conflicting_price(tmp_path) -> None:
    path = tmp_path / "market.db"
    original = [{"date": "2024-01-01T00:00:00Z", "close": 100}]
    replacement = [{"date": "2024-01-01T00:00:00Z", "close": 999}]
    upsert_market_data("BTCUSDT", "1d", original, path)
    upsert_market_data("BTCUSDT", "1d", replacement, path)
    rows = fetch_market_data(
        "BTCUSDT", "1d", "2024-01-01T00:00:00Z", "2024-01-01T00:00:00Z", path
    )
    assert rows == [{"date": "2024-01-01T00:00:00Z", "close": 999.0}]


def test_fetch_filters_symbol_interval_and_range(tmp_path) -> None:
    path = tmp_path / "market.db"
    candle = [{"date": "2024-01-01T00:00:00Z", "close": 100}]
    upsert_market_data("BTCUSDT", "1d", candle, path)
    upsert_market_data("ETHUSDT", "1d", candle, path)
    assert fetch_market_data(
        "BTCUSDT", "1h", "2024-01-01T00:00:00Z", "2024-01-02T00:00:00Z", path
    ) == []


def test_upsert_empty_iterable_is_noop(tmp_path) -> None:
    path = tmp_path / "market.db"
    assert upsert_market_data("BTCUSDT", "1d", [], path) == 0
    assert path.exists()
