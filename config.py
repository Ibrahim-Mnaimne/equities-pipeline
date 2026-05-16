"""Central configuration for the equities pipeline."""
import os
from dotenv import load_dotenv

load_dotenv()

# --- Tickers to track ---
TICKERS: list[str] = ["NVDA", "JNJ", "TSM"]

# --- Alpha Vantage API ---
ALPHAVANTAGE_BASE_URL: str = "https://www.alphavantage.co/query"
ALPHAVANTAGE_API_KEY: str = os.getenv("ALPHAVANTAGE_API_KEY", "")
OUTPUT_SIZE: str = "compact"  # "compact" = last 100 days, "full" = 20+ years

# --- Database connection ---
DB_CONFIG: dict[str, str] = {
    "host": os.getenv("DB_HOST", "localhost"),
    "port": os.getenv("DB_PORT", "5432"),
    "dbname": os.getenv("DB_NAME", "postgres"),
    "user": os.getenv("DB_USER", "postgres"),
    "password": os.getenv("DB_PASSWORD", ""),
}
