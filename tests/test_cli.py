from __future__ import annotations

from datetime import timedelta
from unittest.mock import Mock, patch

from typer.testing import CliRunner

from cli import app


runner = CliRunner()
CANDLES = [
    {"date": "2024-01-01T00:00:00Z", "close": 3},
    {"date": "2024-01-02T00:00:00Z", "close": 2},
    {"date": "2024-01-03T00:00:00Z", "close": 1},
]


@patch("cli.generate_chart")
@patch("cli.fetch_historical_data", return_value=CANDLES)
def test_run_prints_summary(mock_fetch: Mock, mock_chart: Mock, config_path, tmp_path) -> None:
    result = runner.invoke(
        app,
        [
            "run",
            "--start-date",
            "2024-01-01",
            "--end-date",
            "2024-01-03",
            "--config-path",
            str(config_path),
            "--db-path",
            str(tmp_path / "data.db"),
            "--chart-path",
            str(tmp_path / "chart.png"),
        ],
    )
    assert result.exit_code == 0, result.output
    assert "Final value: $1,000.00" in result.output
    assert "Trades: 0" in result.output
    mock_fetch.assert_called_once()
    mock_chart.assert_called_once()


@patch("cli.generate_chart")
@patch("cli.fetch_historical_data", return_value=[])
def test_run_uses_config_defaults(mock_fetch: Mock, mock_chart: Mock, config_path, tmp_path) -> None:
    result = runner.invoke(
        app,
        [
            "run",
            "--config-path",
            str(config_path),
            "--db-path",
            str(tmp_path / "data.db"),
        ],
    )
    assert result.exit_code == 0, result.output
    args = mock_fetch.call_args.args
    assert args[0:2] == ("BTCUSDT", "1d")
    assert args[3] - args[2] == timedelta(days=90)


def test_run_rejects_reversed_dates(config_path, tmp_path) -> None:
    result = runner.invoke(
        app,
        [
            "run",
            "--start-date",
            "2024-02-01",
            "--end-date",
            "2024-01-01",
            "--config-path",
            str(config_path),
            "--db-path",
            str(tmp_path / "data.db"),
        ],
    )
    assert result.exit_code == 1
    assert "start date" in result.output


def test_run_reports_missing_configuration(tmp_path) -> None:
    result = runner.invoke(
        app,
        ["run", "--config-path", str(tmp_path / "missing.json")],
    )
    assert result.exit_code == 1
    assert "configuration file not found" in result.output
