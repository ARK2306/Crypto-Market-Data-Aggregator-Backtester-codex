"""SQLite persistence for cryptocurrency candles."""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Any, Iterable

DEFAULT_DB_PATH = Path("market_data.db")


def _connect(db_path: str | Path) -> sqlite3.Connection:
    connection = sqlite3.connect(str(db_path))
    connection.row_factory = sqlite3.Row
    return connection


def initialize_database(db_path: str | Path = DEFAULT_DB_PATH) -> None:
    """Create the candle table and its composite primary key if needed."""

    with _connect(db_path) as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS market_data (
                symbol TEXT NOT NULL,
                interval TEXT NOT NULL,
                date TEXT NOT NULL,
                close REAL NOT NULL,
                PRIMARY KEY (symbol, interval, date)
            )
            """
        )


def upsert_market_data(
    symbol: str,
    interval: str,
    candles: Iterable[dict[str, Any]],
    db_path: str | Path = DEFAULT_DB_PATH,
) -> int:
    """Insert candles, replacing prices for an existing composite key."""

    rows = [(symbol, interval, str(item["date"]), float(item["close"])) for item in candles]
    initialize_database(db_path)
    if not rows:
        return 0
    with _connect(db_path) as connection:
        connection.executemany(
            """
            INSERT INTO market_data (symbol, interval, date, close)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(symbol, interval, date)
            DO UPDATE SET close = excluded.close
            """,
            rows,
        )
    return len(rows)


def fetch_market_data(
    symbol: str,
    interval: str,
    start_date: str,
    end_date: str,
    db_path: str | Path = DEFAULT_DB_PATH,
) -> list[dict[str, Any]]:
    """Read candles ordered by date, inclusive of both range boundaries."""

    initialize_database(db_path)
    with _connect(db_path) as connection:
        rows = connection.execute(
            """
            SELECT date, close
            FROM market_data
            WHERE symbol = ? AND interval = ? AND date BETWEEN ? AND ?
            ORDER BY date ASC
            """,
            (symbol, interval, start_date, end_date),
        ).fetchall()
    return [{"date": row["date"], "close": float(row["close"])} for row in rows]
