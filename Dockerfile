FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    MPLCONFIGDIR=/tmp/matplotlib

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY api.py backtest.py charts.py cli.py db.py utils.py ./

RUN useradd --create-home --uid 10001 appuser \
    && mkdir -p /data /home/appuser/.secrets \
    && chown -R appuser:appuser /data /home/appuser

USER appuser
WORKDIR /data

ENTRYPOINT ["python", "/app/cli.py"]
CMD ["run"]
