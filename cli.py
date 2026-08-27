"""Typer command-line interface for fetching and backtesting market data."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Optional

import typer
import requests

from api import fetch_historical_data
from backtest import run_backtest
from charts import generate_chart
from db import fetch_market_data, upsert_market_data
from utils import (
    DEFAULT_CONFIG_PATH,
    format_date,
    load_config,
    parse_date,
    validate_date_range,
    validate_interval,
    validate_symbol,
)

app = typer.Typer(help="Fetch Binance candles and run an SMA crossover backtest.")


@app.callback()
def main() -> None:
    """Cryptocurrency market-data backtester."""


@app.command()
def run(
    symbol: Optional[str] = typer.Option(None, help="Binance symbol, e.g. BTCUSDT."),
    interval: Optional[str] = typer.Option(None, help="Binance candle interval, e.g. 1d."),
    start_date: Optional[str] = typer.Option(None, help="Start date in YYYY-MM-DD format."),
    end_date: Optional[str] = typer.Option(None, help="End date in YYYY-MM-DD format."),
    config_path: Path = typer.Option(DEFAULT_CONFIG_PATH, hidden=True),
    db_path: Path = typer.Option(Path("market_data.db"), hidden=True),
    chart_path: Path = typer.Option(Path("backtest_results.png"), hidden=True),
) -> None:
    """Fetch candles, persist them, backtest them, and create a chart."""

    try:
        config = load_config(config_path)
        selected_symbol = validate_symbol(symbol or config["default_symbol"])
        selected_interval = validate_interval(interval or config["default_interval"])

        today = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
        end = parse_date(end_date) if end_date else today
        start = parse_date(start_date) if start_date else end - timedelta(days=90)
        start, end = validate_date_range(start, end)

        typer.echo(
            f"Fetching {selected_symbol} {selected_interval} candles "
            f"from {format_date(start)} to {format_date(end)}..."
        )
        downloaded = fetch_historical_data(selected_symbol, selected_interval, start, end)
        upsert_market_data(selected_symbol, selected_interval, downloaded, db_path)
        prices = fetch_market_data(
            selected_symbol,
            selected_interval,
            start.isoformat().replace("+00:00", "Z"),
            end.isoformat().replace("+00:00", "Z"),
            db_path,
        )
        final_value, trades, sma_series = run_backtest(
            prices,
            config["short_window"],
            config["long_window"],
            config["initial_cash"],
        )
        generate_chart(
            prices,
            sma_series,
            trades,
            config["short_window"],
            config["long_window"],
            chart_path,
        )

        initial_cash = config["initial_cash"]
        return_percentage = (
            ((final_value - initial_cash) / initial_cash) * 100 if initial_cash else 0.0
        )
        typer.echo(f"Candles: {len(prices)}")
        typer.echo(f"Final value: ${final_value:,.2f}")
        typer.echo(f"Return: {return_percentage:+.2f}%")
        typer.echo(f"Trades: {len(trades)}")
        typer.echo(f"Chart: {chart_path}")
    except (FileNotFoundError, requests.RequestException, TypeError, ValueError) as exc:
        typer.echo(f"Error: {exc}", err=True)
        raise typer.Exit(code=1) from exc


if __name__ == "__main__":
    app()
