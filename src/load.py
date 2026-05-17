"""Load stage: write transformed price data into Postgres, idempotently."""
import math
import logging

import pandas as pd
import psycopg2
from psycopg2.extras import execute_values

from config import DB_CONFIG

logger = logging.getLogger(__name__)

CREATE_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS daily_prices (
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
"""

UPSERT_SQL = """
INSERT INTO daily_prices
    (ticker, date, open, high, low, close, volume, daily_return, ma_7)
VALUES %s
ON CONFLICT (ticker, date) DO UPDATE SET
    open         = EXCLUDED.open,
    high         = EXCLUDED.high,
    low          = EXCLUDED.low,
    close        = EXCLUDED.close,
    volume       = EXCLUDED.volume,
    daily_return = EXCLUDED.daily_return,
    ma_7         = EXCLUDED.ma_7;
"""


def get_connection():
    """Open a connection to Postgres using settings from config."""
    return psycopg2.connect(**DB_CONFIG)


def create_table(conn) -> None:
    """Create the daily_prices table if it does not already exist."""
    with conn.cursor() as cur:
        cur.execute(CREATE_TABLE_SQL)
    conn.commit()
    logger.debug("Ensured daily_prices table exists")


def _df_to_rows(df: pd.DataFrame) -> list[tuple]:
    """
    Convert a DataFrame into a list of tuples for insertion.
    Converts pandas NaN to Python None so they become SQL NULL.
    """
    rows = []
    for record in df.itertuples(index=False):
        row = tuple(
            None if (isinstance(v, float) and math.isnan(v)) else v
            for v in record
        )
        rows.append(row)
    return rows


def load_prices(df: pd.DataFrame, conn) -> int:
    """
    Upsert a DataFrame of prices into daily_prices.
    Returns the number of rows processed.
    """
    rows = _df_to_rows(df)
    with conn.cursor() as cur:
        execute_values(cur, UPSERT_SQL, rows)
    conn.commit()
    logger.debug("Upserted %d rows for ticker", len(rows))
    return len(rows)
    

def get_latest_date(conn, ticker: str):
    """
    Return the most recent date already loaded for this ticker,
    or None if the ticker has no rows yet.
    """
    with conn.cursor() as cur:
        cur.execute(
            "SELECT MAX(date) FROM daily_prices WHERE ticker = %s;",
            (ticker,),
        )
        return cur.fetchone()[0]

