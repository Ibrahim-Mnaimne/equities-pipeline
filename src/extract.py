"""Extract stage: pull raw daily price data from the Alpha Vantage API."""
import requests
import logging


from config import ALPHAVANTAGE_BASE_URL, ALPHAVANTAGE_API_KEY, OUTPUT_SIZE

logger = logging.getLogger(__name__)

class ExtractError(Exception):
    """Raised when extraction fails for a reason the caller should handle."""
    pass


def fetch_daily_prices(ticker: str) -> dict:
    """
    Fetch daily price data for one ticker from Alpha Vantage.

    Returns the raw "Time Series (Daily)" dict: date string -> OHLCV dict.
    Raises ExtractError on network failure, bad ticker, or rate limit.
    """
    logger.debug("Fetching daily prices for %s", ticker)
    
    params = {
        "function": "TIME_SERIES_DAILY",
        "symbol": ticker,
        "outputsize": OUTPUT_SIZE,
        "apikey": ALPHAVANTAGE_API_KEY,
    }

    # --- network call: only this is wrapped in try/except ---
    try:
        response = requests.get(ALPHAVANTAGE_BASE_URL, params=params, timeout=15)
        response.raise_for_status()
    except requests.RequestException as e:
        raise ExtractError(f"Network error fetching {ticker}: {e}") from e

    payload = response.json()

    # --- payload checks: HTTP 200 does not mean the data is good ---
    if "Error Message" in payload:
        raise ExtractError(f"Invalid ticker {ticker!r}: {payload['Error Message']}")

    if "Information" in payload or "Note" in payload:
        msg = payload.get("Information") or payload.get("Note")
        raise ExtractError(f"Rate limit or API notice for {ticker}: {msg}")

    if "Time Series (Daily)" not in payload:
        raise ExtractError(f"Unexpected response shape for {ticker}: keys={list(payload.keys())}")
    
    logger.debug("Received %d days of data for %s", len(payload["Time Series (Daily)"]), ticker)

    return payload["Time Series (Daily)"]

