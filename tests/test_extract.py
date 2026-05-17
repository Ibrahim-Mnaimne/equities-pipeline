"""Tests for the extract stage, using mocked HTTP responses."""
from unittest.mock import patch, MagicMock

import pytest

from src.extract import fetch_daily_prices, ExtractError


def make_fake_response(json_payload: dict) -> MagicMock:
    """
    Build a fake `requests` Response object.
    .json() returns the given payload; .raise_for_status() does nothing.
    """
    fake = MagicMock()
    fake.json.return_value = json_payload
    fake.raise_for_status.return_value = None
    return fake


def test_successful_fetch_returns_time_series():
    """A well-formed payload yields the inner time-series dict."""
    payload = {
        "Meta Data": {"2. Symbol": "IBM"},
        "Time Series (Daily)": {
            "2024-01-01": {"1. open": "100", "2. high": "101",
                           "3. low": "99", "4. close": "100", "5. volume": "1000"}
        },
    }
    with patch("src.extract.requests.get", return_value=make_fake_response(payload)):
        result = fetch_daily_prices("IBM")
    assert "2024-01-01" in result
    assert result["2024-01-01"]["4. close"] == "100"


def test_bad_ticker_raises_extracterror():
    """A payload with 'Error Message' raises ExtractError."""
    payload = {"Error Message": "Invalid API call."}
    with patch("src.extract.requests.get", return_value=make_fake_response(payload)):
        with pytest.raises(ExtractError):
            fetch_daily_prices("NOTAREAL")


def test_rate_limit_raises_extracterror():
    """A payload with 'Information' (rate limit notice) raises ExtractError."""
    payload = {"Information": "Thank you for using Alpha Vantage! ... 25 requests per day ..."}
    with patch("src.extract.requests.get", return_value=make_fake_response(payload)):
        with pytest.raises(ExtractError):
            fetch_daily_prices("IBM")


def test_unexpected_shape_raises_extracterror():
    """A payload missing the time-series key raises ExtractError."""
    payload = {"Something Unexpected": {}}
    with patch("src.extract.requests.get", return_value=make_fake_response(payload)):
        with pytest.raises(ExtractError):
            fetch_daily_prices("IBM")