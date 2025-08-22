# scripts/stock_retriever.py
import requests
import time
import os
import json
from datetime import datetime

# --- Custom Exception ---
from .exceptions import ApiLimitError

# --- Main Fetch Function ---
def fetch_alpha_data(symbol: str, api_key: str, outputsize: str = "compact") -> list[dict]:
    base_url = "https://www.alphavantage.co/query"
    params = {
        "function": "TIME_SERIES_DAILY",
        "symbol": symbol,
        "apikey": api_key,
        "outputsize": outputsize,
        "datatype": "json",
    }

    try:
        response = requests.get(base_url, params=params, timeout=(15, 30))
        response.raise_for_status()
        data = response.json()

        if "Error Message" in data:
            raise RuntimeError(f"Alpha Vantage API Error for {symbol}: {data['Error Message']}")
        if "Note" in data:
            raise ApiLimitError(f"Alpha Vantage API Rate Limit/Notice for {symbol}: {data['Note']}")
        if "Information" in data:
            raise ApiLimitError(f"Alpha Vantage API Information/Demo Key Notice for {symbol}: {data['Information']}")

        time_series_key = next((key for key in data if "Time Series" in key), None)
        if not time_series_key or not data.get(time_series_key):
            raise RuntimeError(f"Could not find time series data for {symbol} in API response. Response keys: {data.keys()}")

        time_series_data = data[time_series_key]
        parsed_records = []

        for date_str, daily_data in time_series_data.items():
            # ... (parsing logic is unchanged)
            def to_numeric(val):
                try: return float(val)
                except (ValueError, TypeError): return None
            def to_int(val):
                try: return int(val)
                except (ValueError, TypeError): return None

            ts_utc = datetime.strptime(date_str, "%Y-%m-%d").isoformat() + "Z"
            record = {
                "symbol": symbol, "ts": ts_utc,
                "open": to_numeric(daily_data.get("1. open")),
                "high": to_numeric(daily_data.get("2. high")),
                "low": to_numeric(daily_data.get("3. low")),
                "close": to_numeric(daily_data.get("4. close")),
                "raw_json": json.dumps(daily_data),
            }
            parsed_records.append(record)
        return parsed_records

    except requests.exceptions.RequestException as e:
        # Re-raise network errors to be caught by the retry logic
        raise RuntimeError(f"Network error fetching data for {symbol}: {e}")
    except json.JSONDecodeError as e:
        # Re-raise JSON errors to be caught by the retry logic
        raise RuntimeError(f"Failed to decode JSON response for {symbol}: {e}. Response text: {response.text[:500]}...")
    # NOTE: We removed the generic "except Exception" that was causing the error masking.

# --- Retry Wrapper Function ---
def fetch_with_retry(
    symbol: str,
    api_key: str,
    outputsize: str = "compact",
    max_attempts: int = 3,
    initial_backoff_sec: int = 5
) -> list[dict]:
    for attempt in range(max_attempts):
        try:
            print(f"Fetching data for {symbol} (Attempt {attempt + 1}/{max_attempts})...")
            data = fetch_alpha_data(symbol, api_key, outputsize)
            print(f"Successfully fetched {len(data)} records for {symbol}.")
            return data
        # --- THIS IS THE KEY CHANGE ---
        except ApiLimitError:
            # If it's an API limit, don't retry.
            # Immediately raise it so the DAG can catch it.
            raise
        except RuntimeError as e:
            # For any other runtime error (like network issues), we retry.
            print(f"Error fetching data for {symbol}: {e}")
            if attempt < max_attempts - 1:
                sleep_time = initial_backoff_sec * (2 ** attempt)
                print(f"Retrying in {sleep_time} seconds...")
                time.sleep(sleep_time)
            else:
                # If all retries fail, then we raise the final error.
                raise RuntimeError(f"Failed to fetch data for {symbol} after {max_attempts} attempts: {e}")
    return []