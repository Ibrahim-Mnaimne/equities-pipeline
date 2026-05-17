"""Tests for the transform stage."""
import math

import pandas as pd
import pytest

from src.transform import transform_prices


def make_raw_data() -> dict:
    """
    Build a small, hand-controlled raw payload shaped like Alpha Vantage's
    'Time Series (Daily)' dict. 8 days so ma_7 yields one real value.
    Closes chosen to make the math easy to verify by hand.
    """
    return {
        "2024-01-08": {"1. open": "108", "2. high": "109", "3. low": "107", "4. close": "108", "5. volume": "1800"},
        "2024-01-05": {"1. open": "105", "2. high": "106", "3. low": "104", "4. close": "105", "5. volume": "1500"},
        "2024-01-04": {"1. open": "104", "2. high": "105", "3. low": "103", "4. close": "104", "5. volume": "1400"},
        "2024-01-03": {"1. open": "103", "2. high": "104", "3. low": "102", "4. close": "103", "5. volume": "1300"},
        "2024-01-02": {"1. open": "102", "2. high": "103", "3. low": "101", "4. close": "102", "5. volume": "1200"},
        "2024-01-01": {"1. open": "100", "2. high": "101", "3. low": "99",  "4. close": "100", "5. volume": "1000"},
        "2024-01-07": {"1. open": "107", "2. high": "108", "3. low": "106", "4. close": "107", "5. volume": "1700"},
        "2024-01-06": {"1. open": "106", "2. high": "107", "3. low": "105", "4. close": "106", "5. volume": "1600"},
    }


def test_columns_are_renamed():
    """The ugly Alpha Vantage keys become clean column names."""
    df = transform_prices(make_raw_data(), "TEST")
    expected_cols = {"ticker", "date", "open", "high", "low",
                     "close", "volume", "daily_return", "ma_7"}
    assert set(df.columns) == expected_cols


def test_types_are_coerced():
    """Prices are floats, volume is int, date is datetime."""
    df = transform_prices(make_raw_data(), "TEST")
    assert df["close"].dtype == float
    assert df["volume"].dtype == "int64"
    assert pd.api.types.is_datetime64_any_dtype(df["date"])


def test_sorted_by_date_ascending():
    """Rows come out ordered by date, oldest first — regardless of input order."""
    df = transform_prices(make_raw_data(), "TEST")
    dates = list(df["date"])
    assert dates == sorted(dates)


def test_ticker_column_is_set():
    """Every row carries the ticker that was passed in."""
    df = transform_prices(make_raw_data(), "TEST")
    assert (df["ticker"] == "TEST").all()


def test_daily_return_first_row_is_nan():
    """The first row has no previous day, so daily_return is NaN."""
    df = transform_prices(make_raw_data(), "TEST")
    assert math.isnan(df.iloc[0]["daily_return"])


def test_daily_return_math():
    """Row 1: close went 100 -> 102, a +2.0% return."""
    df = transform_prices(make_raw_data(), "TEST")
    assert df.iloc[1]["daily_return"] == pytest.approx(2.0)


def test_ma7_first_six_rows_are_nan():
    """ma_7 needs 7 days; the first 6 rows can't have it."""
    df = transform_prices(make_raw_data(), "TEST")
    for i in range(6):
        assert math.isnan(df.iloc[i]["ma_7"])


def test_ma7_seventh_row_value():
    """Row 6 (7th row): average of closes 100..106 = 103.0."""
    df = transform_prices(make_raw_data(), "TEST")
    assert df.iloc[6]["ma_7"] == pytest.approx(727 / 7)