# Equities Pipeline

A data pipeline that extracts daily stock price data from the Alpha Vantage API, transforms it, and loads it into PostgreSQL.

## Overview

This project fetches daily stock price data for a configurable set of tickers from the Alpha Vantage API. Each run retrieves up to 100 days of history, cleans and transforms the raw data, and computes two derived metrics: the daily percentage change in close price and the 7-day rolling average. The processed data is loaded into PostgreSQL using idempotent upserts, so the pipeline can be re-run safely without duplicating data.

## Architecture

```
Alpha Vantage API  →  extract  →  transform  →  load  →  PostgreSQL
```

Each stage is a separate module: `extract` pulls raw JSON from the API, `transform` cleans it into a typed DataFrame and computes metrics, and `load` upserts it into PostgreSQL.

## Tech Stack

- Python 3.14
- PostgreSQL 16
- Alpha Vantage API
- pandas
- pytest
- Docker

## Features

- **Idempotent loads** : uses `INSERT ... ON CONFLICT DO UPDATE`, so re-running the pipeline never duplicates data.
- **Incremental loading** : checks the latest date already in the database per ticker and only processes newer records.
- **Failure isolation** : one ticker failing (bad symbol, rate limit) is logged and skipped; the rest of the run continues.
- **API rate-limit handling** : throttles requests to respect Alpha Vantage's free-tier limits.
- **Structured logging** : levelled, timestamped logs across all stages.
- **Tested** : 12 unit tests covering transform logic and extract error paths, with mocked HTTP responses.

## Setup

1. Clone the repository:
   ```bash
   git clone https://github.com/Ibrahim-Mnaimne/equities-pipeline.git
   cd equities-pipeline
   ```
2. Create and activate a virtual environment:
   ```bash
   py -m venv .venv
   .venv\Scripts\activate
   ```
3. Install dependencies:
   ```bash
   py -m pip install -r requirements.txt
   ```
4. Get a free API key from https://www.alphavantage.co/support/#api-key
5. Copy `.env.example` to `.env` and fill in your API key and database credentials:
   ```bash
   copy .env.example .env
   ```
6. Start PostgreSQL (this project uses a Docker container):
   ```bash
   docker run --name pg-equities -e POSTGRES_PASSWORD=yourpassword -p 5432:5432 -d postgres:16
   ```

## Usage

Run the pipeline from the project root:

```bash
py main.py
```

The pipeline fetches data for each configured ticker, loads it into PostgreSQL, and logs how many rows were processed per ticker, along with any failures.

## Running the Tests

```bash
py -m pytest tests/ -v
```

Tests cover transform logic and extract error handling. HTTP calls are mocked, so no API key or network access is needed to run them.

## Project Structure

```
equities-pipeline/
├── config.py            # central config, loads .env
├── main.py              # pipeline orchestrator — entry point
├── requirements.txt
├── .env.example         # template for required environment variables
├── src/
│   ├── extract.py       # fetches raw data from Alpha Vantage
│   ├── transform.py     # cleans data, computes daily return & 7-day MA
│   ├── load.py          # idempotent upsert into PostgreSQL
│   └── logging_config.py
└── tests/
    ├── test_extract.py
    └── test_transform.py
```

## Data Model

```sql
CREATE TABLE daily_prices (
    ticker        TEXT NOT NULL,
    date          DATE NOT NULL,
    open          NUMERIC(12, 4),
    high          NUMERIC(12, 4),
    low           NUMERIC(12, 4),
    close         NUMERIC(12, 4),
    volume        BIGINT,
    daily_return  NUMERIC(12, 6),
    ma_7          NUMERIC(12, 4),
    PRIMARY KEY (ticker, date)
);
```

`daily_return` is the percentage change in close price from the previous trading day. `ma_7` is the 7-day rolling average of the close price. The composite primary key `(ticker, date)` enforces one row per ticker per day and enables idempotent upserts.
