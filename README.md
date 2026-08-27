# Crypto Market Data Aggregator & Backtester

A modular Python CLI that downloads historical Binance candles, caches them in
SQLite, runs an SMA crossover backtest, and saves a headless Matplotlib chart.

## Configuration

Create `~/.secrets/app_config.json` using `app_config.example.json` as a template.
It must define `default_symbol`, `default_interval`, `short_window`,
`long_window`, and `initial_cash`.

## Local usage

```bash
python -m pip install -r requirements.txt
python cli.py run --symbol BTCUSDT --interval 1d
```

Dates use `YYYY-MM-DD`. When omitted, the CLI fetches the 90 days ending today
(UTC). Outputs are written to `market_data.db` and `backtest_results.png`.

## Tests

```bash
python -m pip install -r requirements-dev.txt
pytest -q
```

## Docker

Build the image:

```bash
docker build -t crypto-backtester .
```

Run it as the image's non-root user. The current directory receives the output
files, while the configuration is mounted read-only in the user's home:

```bash
docker run --rm \
  -v "$PWD:/data" \
  -v "$HOME/.secrets/app_config.json:/home/appuser/.secrets/app_config.json:ro" \
  crypto-backtester run --symbol BTCUSDT --interval 1d
```
