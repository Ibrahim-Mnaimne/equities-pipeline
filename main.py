"""Pipeline orchestrator: runs extract -> transform -> load for all tickers."""
import time
import pandas as pd
from config import TICKERS
from src.extract import fetch_daily_prices, ExtractError
from src.transform import transform_prices
from src.load import get_connection, create_table, load_prices, get_latest_date


# Seconds to wait between API calls , respects Alpha Vantage's per-second limit
API_CALL_DELAY = 1.5


def run_pipeline() -> None:
    """Run the full ETL pipeline for every configured ticker."""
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
                    print(f"{ticker}: already up to date, nothing to load")
                    succeeded.append(ticker)
                else:
                    count = load_prices(df, conn)
                    total_loaded += count
                    succeeded.append(ticker)
                    print(f"{ticker}: loaded {count} new rows")
            except ExtractError as e:
                failed.append(ticker)
                print(f"{ticker}: SKIPPED — {e}")

            if index < len(TICKERS) - 1:
                time.sleep(API_CALL_DELAY)

        print("-" * 40)
        print(f"Done. Succeeded: {succeeded}. Failed: {failed}.")
        print(f"Total rows processed: {total_loaded}")
    finally:
        conn.close()


if __name__ == "__main__":
    run_pipeline()