"""Chart generation for backtest results."""

from __future__ import annotations

import os
import tempfile
from pathlib import Path
from typing import Any

os.environ.setdefault(
    "MPLCONFIGDIR", str(Path(tempfile.gettempdir()) / "crypto-backtester-matplotlib")
)

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import matplotlib.dates as mdates  # noqa: E402

from utils import parse_date

DEFAULT_CHART_PATH = Path("backtest_results.png")


def generate_chart(
    price_data: list[dict[str, Any]],
    sma_series: list[dict[str, Any]],
    trades: list[dict[str, Any]],
    short_window: int,
    long_window: int,
    output_path: str | Path = DEFAULT_CHART_PATH,
) -> Path:
    """Render prices, moving averages, and trade markers to a PNG file."""

    output_path = Path(output_path)
    figure, axis = plt.subplots(figsize=(12, 7))

    if price_data:
        dates = [parse_date(item["date"]) for item in price_data]
        closes = [float(item["close"]) for item in price_data]
        axis.plot(dates, closes, label="Close", color="#1f77b4", linewidth=1.6)

    if sma_series:
        sma_dates = [parse_date(item["date"]) for item in sma_series]
        axis.plot(
            sma_dates,
            [item["short_sma"] for item in sma_series],
            label=f"SMA {short_window}",
            color="#ff7f0e",
        )
        axis.plot(
            sma_dates,
            [item["long_sma"] for item in sma_series],
            label=f"SMA {long_window}",
            color="#9467bd",
        )

    for side, color, marker in (("BUY", "green", "^"), ("SELL", "red", "v")):
        matching = [trade for trade in trades if trade["side"] == side]
        if matching:
            axis.scatter(
                [parse_date(trade["date"]) for trade in matching],
                [float(trade["price"]) for trade in matching],
                label=side.title(),
                color=color,
                marker=marker,
                s=90,
                zorder=5,
            )

    axis.set_title("SMA Crossover Backtest")
    axis.set_xlabel("Date")
    axis.set_ylabel("Price")
    axis.grid(alpha=0.25)
    axis.xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m-%d"))
    handles, labels = axis.get_legend_handles_labels()
    if handles:
        axis.legend(handles, labels, loc="best")
    figure.autofmt_xdate()
    figure.tight_layout()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    figure.savefig(output_path, dpi=150)
    plt.close(figure)
    return output_path
