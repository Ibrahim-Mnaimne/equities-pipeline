"""Transform stage: clean raw price data and compute derived metrics."""
import pandas as pd
import logging

logger = logging.getLogger(__name__)

# Maps Alpha Vantage's ugly keys to clean column names
COLUMN_RENAME = {
    "1. open": "open",
    "2. high": "high",
    "3. low": "low",
    "4. close": "close",
    "5. volume": "volume",
}


def transform_prices(raw: dict, ticker: str) -> pd.DataFrame:
    """
    Turn a raw Alpha Vantage "Time Series (Daily)" dict into a clean,
    typed DataFrame with daily_return and ma_7 columns.
    """
    # 1. dict-of-dicts -> DataFrame. orient="index" makes each date a row.
    df = pd.DataFrame.from_dict(raw, orient="index")

    # 2. rename the ugly columns
    df = df.rename(columns=COLUMN_RENAME)

    # 3. the date is currently the index (a string). Make it a real column.
    df = df.reset_index().rename(columns={"index": "date"})

    # 4. coerce types
    df["date"] = pd.to_datetime(df["date"])
    for col in ["open", "high", "low", "close"]:
        df[col] = df[col].astype(float)
    df["volume"] = df["volume"].astype(int)

    # 5. add the ticker column
    df["ticker"] = ticker

    # 6. sort by date ascending — REQUIRED before return / moving-average math
    df = df.sort_values("date").reset_index(drop=True)

    # 7. daily return: percent change from previous close
    #    pct_change() compares each row to the one before it.
    df["daily_return"] = df["close"].pct_change() * 100

    # 8. 7-day moving average of close
    #    rolling(7) makes a 7-row trailing window; .mean() averages it.
    df["ma_7"] = df["close"].rolling(window=7).mean()

    logger.debug("Transformed %s: %d rows", ticker, len(df))
    # final column order
    return df[["ticker", "date", "open", "high", "low", "close",
               "volume", "daily_return", "ma_7"]]



