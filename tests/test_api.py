from __future__ import annotations

from datetime import datetime, timedelta, timezone
from unittest.mock import Mock, call, patch

import pytest
import requests

from api import BINANCE_KLINES_URL, fetch_historical_data


START = datetime(2024, 1, 1, tzinfo=timezone.utc)


def candle(timestamp_ms: int, close: str = "100.5") -> list[object]:
    return [timestamp_ms, "90", "110", "80", close, "10"]


def response(payload, status_error: Exception | None = None) -> Mock:
    result = Mock()
    result.json.return_value = payload
    if status_error:
        result.raise_for_status.side_effect = status_error
    return result


@patch("api.requests.get")
def test_fetch_single_page_maps_close_and_date(mock_get: Mock) -> None:
    timestamp = int(START.timestamp() * 1000)
    mock_get.return_value = response([candle(timestamp, "123.45")])
    result = fetch_historical_data("btcusdt", "1d", START, START)
    assert result == [{"date": "2024-01-01T00:00:00Z", "close": 123.45}]
    assert mock_get.call_args.kwargs["params"]["limit"] == 1000
    assert mock_get.call_args.args[0] == BINANCE_KLINES_URL


@patch("api.requests.get")
def test_fetch_paginates_after_full_page(mock_get: Mock) -> None:
    first_ms = int(START.timestamp() * 1000)
    day_ms = 86_400_000
    first_page = [candle(first_ms + index * day_ms) for index in range(1000)]
    second_page = [candle(first_ms + 1000 * day_ms, "200")]
    mock_get.side_effect = [response(first_page), response(second_page)]
    end = START + timedelta(days=1000)
    result = fetch_historical_data("BTCUSDT", "1d", START, end)
    assert len(result) == 1001
    assert mock_get.call_count == 2
    second_start = mock_get.call_args_list[1].kwargs["params"]["startTime"]
    assert second_start == first_ms + 999 * day_ms + 1


@patch("api.requests.get")
def test_fetch_stops_on_empty_page(mock_get: Mock) -> None:
    mock_get.return_value = response([])
    assert fetch_historical_data("BTCUSDT", "1d", START, START) == []
    mock_get.assert_called_once()


@patch("api.requests.get")
def test_fetch_propagates_http_failure(mock_get: Mock) -> None:
    mock_get.return_value = response([], requests.HTTPError("429"))
    with pytest.raises(requests.HTTPError):
        fetch_historical_data("BTCUSDT", "1d", START, START)


@patch("api.requests.get")
def test_fetch_rejects_non_list_payload(mock_get: Mock) -> None:
    mock_get.return_value = response({"code": -1})
    with pytest.raises(ValueError, match="unexpected"):
        fetch_historical_data("BTCUSDT", "1d", START, START)


@patch("api.requests.get")
def test_fetch_rejects_malformed_candle(mock_get: Mock) -> None:
    mock_get.return_value = response([[1, 2]])
    with pytest.raises(ValueError, match="malformed"):
        fetch_historical_data("BTCUSDT", "1d", START, START)
