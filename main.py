"""Pipeline orchestrator: runs extract -> transform -> load for all tickers."""
import time
import pandas as pd
import logging
from src.logging_config import setup_logging
from config import TICKERS
from src.extract import fetch_daily_prices, ExtractError
from src.transform import transform_prices
from src.load import get_connection, create_table, load_prices, get_latest_date


logger = logging.getLogger(__name__)
# Seconds to wait between API calls , respects Alpha Vantage's per-second limit
API_CALL_DELAY = 1.5


def run_pipeline() -> None:
    """Run the full ETL pipeline for every configured ticker."""
    setup_logging()
    logger.info("Pipeline starting for tickers: %s", TICKERS)
    conn = get_connection()
    try:
        create_table(conn)

        total_loaded = 0
        succeeded = []
        failed = []

        for index, ticker in enumerate(TICKERS):
            try:
                latest = get_latest_date(conn, ticker)
                raw = fetch_daily_prices(ticker)
                df = transform_prices(raw, ticker)

                # incremental filter: keep only rows newer from API than what's loaded in postgres
                if latest is not None:
                    df = df[df["date"] > pd.Timestamp(latest)]

                if df.empty:
                    logger.info("%s: already up to date", ticker)
                    succeeded.append(ticker)
                else:
                    count = load_prices(df, conn)
                    total_loaded += count
                    succeeded.append(ticker)
                    logger.info("%s: loaded %d new rows", ticker, count)
            except ExtractError as e:
                failed.append(ticker)
                logger.warning("%s: skipped — %s", ticker, e)

            if index < len(TICKERS) - 1:
                time.sleep(API_CALL_DELAY)

        
        logger.info("Pipeline finished. Succeeded: %s. Failed: %s.", succeeded, failed)
        logger.info("Total rows processed: %d", total_loaded)
    finally:
        conn.close()


if __name__ == "__main__":
    run_pipeline()