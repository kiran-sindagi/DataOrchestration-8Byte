# dags/stock_pipeline_dag.py
import os
import json
import logging
from datetime import timedelta
import sys
from airflow import DAG
from airflow.operators.python import PythonOperator
import pendulum

DAGS_FOLDER = os.path.dirname(os.path.realpath(__file__))

if DAGS_FOLDER not in sys.path:
    sys.path.insert(0, DAGS_FOLDER)

# Load .env for local/dev
from dotenv import load_dotenv
load_dotenv()


# --- Configuration Variables ---
ALPHA_VANTAGE_KEY = os.getenv("ALPHA_VANTAGE_KEY")
STOCK_SYMBOLS_STR = os.getenv("STOCK_SYMBOLS", "AAPL,MSFT,GOOGL")
DAG_SCHEDULE = os.getenv("DAG_SCHEDULE", "@daily")

DB_CONFIG = {
    "STOCKS_DB_HOST": os.getenv("STOCKS_DB_HOST"),
    "STOCKS_DB_PORT": os.getenv("STOCKS_DB_PORT"),
    "STOCKS_DB_NAME": os.getenv("STOCKS_DB_NAME"),
    "STOCKS_DB_USER": os.getenv("STOCKS_DB_USER"),
    "STOCKS_DB_PASSWORD": os.getenv("STOCKS_DB_PASSWORD"),
}

# Convert comma-separated string to list
STOCK_SYMBOLS = [s.strip() for s in STOCK_SYMBOLS_STR.split(",") if s.strip()]

# Ensure API key is set
if not ALPHA_VANTAGE_KEY:
    raise ValueError(
        "ALPHA_VANTAGE_KEY is not set. Please define it in your .env or docker-compose.yml"
    )

# --- Task Definition ---
def fetch_parse_store_stock_data(**kwargs):
    # These imports should be correct from the last step
    from scripts.stock_retriever import fetch_with_retry
    from scripts.exceptions import ApiLimitError
    from scripts.upsert_postgres import upsert_stock_prices

    log = logging.getLogger(__name__)
    failures = {}
    limit_reached_symbols = set()

    log.info(f"Starting data pipeline for symbols: {STOCK_SYMBOLS}")
    log.info(
        f"Database config: {DB_CONFIG['STOCKS_DB_HOST']}:{DB_CONFIG['STOCKS_DB_PORT']}/{DB_CONFIG['STOCKS_DB_NAME']}"
    )

    for symbol in STOCK_SYMBOLS:
        try:
            log.info(f"Processing {symbol}")
            records = fetch_with_retry(
                symbol=symbol, api_key=ALPHA_VANTAGE_KEY, outputsize="compact"
            )

            if records:
                log.info(f"Fetched {len(records)} records for {symbol}. Upserting...")
                rows_upserted = upsert_stock_prices(rows=records, db_cfg=DB_CONFIG)
                log.info(f"Upserted {rows_upserted} rows for {symbol}.")
            else:
                log.warning(f"No records returned for {symbol}, skipping.")

        # This block will now correctly catch the specific API limit error
        except ApiLimitError as e:
            log.warning(f"NOTIFICATION: You have reached your daily API limit for {symbol}. Skipping. Message: {e}")
            limit_reached_symbols.add(symbol)
            continue # This is crucial - it skips adding to failures and moves to the next symbol

        # This block will catch any other unexpected errors
        except Exception as e:
            log.error(f"Failed {symbol}: {e}", exc_info=True)
            failures[symbol] = str(e)

    # This final logic reports the outcome without failing the task for API limits
    if limit_reached_symbols:
        log.warning(f"Pipeline finished, but API limits were reached for symbols: {list(limit_reached_symbols)}")

    if failures:
        raise RuntimeError(f"Pipeline failed for other reasons on symbols: {json.dumps(failures)}")
    else:
        log.info("All symbols processed successfully!")

# --- DAG Definition ---
local_tz = pendulum.timezone("Asia/Kolkata")

with DAG(
    dag_id="stock_pipeline_dag",
    start_date=pendulum.datetime(2025, 8, 20, tz=local_tz),  # fixed start_date
    schedule_interval=DAG_SCHEDULE,  # use "schedule" in Airflow >=2.4
    catchup=False,
    default_args={
        "owner": "airflow",
        "depends_on_past": False,
        "email_on_failure": False,
        "email_on_retry": False,
        "retries": 2,
        "retry_delay": timedelta(minutes=5),
    },
    tags=["stocks", "alpha_vantage", "postgres"],
    doc_md="""Stock Data Pipeline DAG...""",
) as dag:

    fetch_parse_store = PythonOperator(
        task_id="fetch_parse_store_stock_data",
        python_callable=fetch_parse_store_stock_data,
    )
