"""Shared configuration, date, and validation helpers."""

from __future__ import annotations

import json
import re
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any

DEFAULT_CONFIG_PATH = Path.home() / ".secrets" / "app_config.json"
REQUIRED_CONFIG_KEYS = {
    "default_symbol",
    "default_interval",
    "short_window",
    "long_window",
    "initial_cash",
}
VALID_INTERVALS = {
    "1s",
    "1m",
    "3m",
    "5m",
    "15m",
    "30m",
    "1h",
    "2h",
    "4h",
    "6h",
    "8h",
    "12h",
    "1d",
    "3d",
    "1w",
    "1M",
}


def parse_date(value: str | date | datetime) -> datetime:
    """Parse an ISO date/datetime and normalize it to UTC."""

    if isinstance(value, datetime):
        parsed = value
    elif isinstance(value, date):
        parsed = datetime.combine(value, datetime.min.time())
    elif isinstance(value, str):
        candidate = value.strip()
        if not candidate:
            raise ValueError("date cannot be empty")
        try:
            parsed = datetime.fromisoformat(candidate.replace("Z", "+00:00"))
        except ValueError as exc:
            raise ValueError(f"invalid date '{value}'; use YYYY-MM-DD") from exc
    else:
        raise TypeError("date must be a string, date, or datetime")

    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def format_date(value: str | date | datetime) -> str:
    return parse_date(value).strftime("%Y-%m-%d")


def validate_date_range(
    start_date: str | date | datetime, end_date: str | date | datetime
) -> tuple[datetime, datetime]:
    start = parse_date(start_date)
    end = parse_date(end_date)
    if start > end:
        raise ValueError("start date must not be after end date")
    return start, end


def validate_symbol(symbol: str) -> str:
    normalized = symbol.strip().upper()
    if not normalized or not re.fullmatch(r"[A-Z0-9]{5,20}", normalized):
        raise ValueError("symbol must contain 5-20 letters or digits")
    return normalized


def validate_interval(interval: str) -> str:
    normalized = interval.strip()
    if normalized not in VALID_INTERVALS:
        raise ValueError(f"unsupported Binance interval: {interval}")
    return normalized


def validate_windows(short_window: int, long_window: int) -> tuple[int, int]:
    if isinstance(short_window, bool) or isinstance(long_window, bool):
        raise ValueError("SMA windows must be integers")
    short_window = int(short_window)
    long_window = int(long_window)
    if short_window <= 0 or long_window <= 0:
        raise ValueError("SMA windows must be positive")
    if short_window >= long_window:
        raise ValueError("short_window must be smaller than long_window")
    return short_window, long_window


def load_config(config_path: str | Path = DEFAULT_CONFIG_PATH) -> dict[str, Any]:
    """Load and validate the application's JSON configuration."""

    config_path = Path(config_path).expanduser()
    try:
        with config_path.open(encoding="utf-8") as config_file:
            config = json.load(config_file)
    except FileNotFoundError as exc:
        raise FileNotFoundError(f"configuration file not found: {config_path}") from exc
    except json.JSONDecodeError as exc:
        raise ValueError(f"configuration file is not valid JSON: {config_path}") from exc
    if not isinstance(config, dict):
        raise ValueError("configuration must be a JSON object")
    missing = REQUIRED_CONFIG_KEYS - config.keys()
    if missing:
        raise ValueError(f"configuration missing keys: {', '.join(sorted(missing))}")

    validated = dict(config)
    validated["default_symbol"] = validate_symbol(str(config["default_symbol"]))
    validated["default_interval"] = validate_interval(str(config["default_interval"]))
    validated["short_window"], validated["long_window"] = validate_windows(
        config["short_window"], config["long_window"]
    )
    validated["initial_cash"] = float(config["initial_cash"])
    if validated["initial_cash"] < 0:
        raise ValueError("initial_cash must be non-negative")
    return validated
