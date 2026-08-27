from __future__ import annotations

import json
from pathlib import Path

import pytest


@pytest.fixture
def config_path(tmp_path: Path) -> Path:
    path = tmp_path / "app_config.json"
    path.write_text(
        json.dumps(
            {
                "default_symbol": "BTCUSDT",
                "default_interval": "1d",
                "short_window": 2,
                "long_window": 3,
                "initial_cash": 1000,
            }
        ),
        encoding="utf-8",
    )
    return path
