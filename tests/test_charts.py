from __future__ import annotations

from charts import generate_chart


def test_generate_chart_with_empty_data(tmp_path) -> None:
    output = tmp_path / "empty.png"
    result = generate_chart([], [], [], 2, 3, output)
    assert result == output
    assert output.read_bytes().startswith(b"\x89PNG")


def test_generate_chart_with_smas_and_trades(tmp_path) -> None:
    output = tmp_path / "chart.png"
    prices = [
        {"date": "2024-01-01T00:00:00Z", "close": 10},
        {"date": "2024-01-02T00:00:00Z", "close": 11},
    ]
    series = [
        {"date": "2024-01-01T00:00:00Z", "short_sma": None, "long_sma": None},
        {"date": "2024-01-02T00:00:00Z", "short_sma": 10.5, "long_sma": 10.2},
    ]
    trades = [
        {"date": "2024-01-01T00:00:00Z", "side": "BUY", "price": 10},
        {"date": "2024-01-02T00:00:00Z", "side": "SELL", "price": 11},
    ]
    generate_chart(prices, series, trades, 2, 3, output)
    assert output.stat().st_size > 1_000
