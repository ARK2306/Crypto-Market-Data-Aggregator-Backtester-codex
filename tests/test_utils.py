from __future__ import annotations

import json
from datetime import date, datetime, timedelta, timezone

import pytest

from utils import (
    format_date,
    load_config,
    parse_date,
    validate_date_range,
    validate_interval,
    validate_symbol,
    validate_windows,
)


def test_parse_date_only_is_utc() -> None:
    assert parse_date("2024-01-02") == datetime(2024, 1, 2, tzinfo=timezone.utc)


def test_parse_date_converts_offset_to_utc() -> None:
    assert parse_date("2024-01-02T03:00:00+03:00").hour == 0


def test_parse_date_accepts_date_object() -> None:
    assert parse_date(date(2024, 2, 3)).date() == date(2024, 2, 3)


@pytest.mark.parametrize("value", ["", "not-a-date", "2024-13-01"])
def test_parse_date_rejects_invalid_strings(value: str) -> None:
    with pytest.raises(ValueError):
        parse_date(value)


def test_format_date_normalizes_datetime() -> None:
    value = datetime(2024, 1, 2, 23, tzinfo=timezone(timedelta(hours=-6)))
    assert format_date(value) == "2024-01-03"


def test_validate_date_range_rejects_reverse_order() -> None:
    with pytest.raises(ValueError, match="start date"):
        validate_date_range("2024-02-01", "2024-01-01")


def test_validate_symbol_normalizes_case() -> None:
    assert validate_symbol(" btcusdt ") == "BTCUSDT"


def test_validate_symbol_rejects_punctuation() -> None:
    with pytest.raises(ValueError, match="symbol"):
        validate_symbol("BTC-USDT")


def test_validate_interval_accepts_binance_interval() -> None:
    assert validate_interval("1d") == "1d"


def test_validate_interval_rejects_unknown_interval() -> None:
    with pytest.raises(ValueError, match="unsupported"):
        validate_interval("2d")


def test_validate_windows_accepts_valid_pair() -> None:
    assert validate_windows(5, 20) == (5, 20)


@pytest.mark.parametrize("short,long", [(0, 20), (5, 5), (20, 5)])
def test_validate_windows_rejects_invalid_pair(short: int, long: int) -> None:
    with pytest.raises(ValueError):
        validate_windows(short, long)


def test_load_config_validates_and_converts(config_path) -> None:
    config = load_config(config_path)
    assert config["default_symbol"] == "BTCUSDT"
    assert config["initial_cash"] == 1000.0


def test_load_config_rejects_missing_key(tmp_path) -> None:
    path = tmp_path / "config.json"
    path.write_text(json.dumps({"default_symbol": "BTCUSDT"}), encoding="utf-8")
    with pytest.raises(ValueError, match="missing keys"):
        load_config(path)


def test_load_config_rejects_missing_file(tmp_path) -> None:
    with pytest.raises(FileNotFoundError):
        load_config(tmp_path / "missing.json")
