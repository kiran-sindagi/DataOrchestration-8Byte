# scripts/upsert_postgres.py
import psycopg2
from psycopg2.extras import execute_values
import os
from dotenv import load_dotenv

def upsert_stock_prices(rows: list[dict], db_cfg: dict) -> int:
    """
    Connects to PostgreSQL and bulk upserts stock price data using execute_values.

    Args:
        rows (list[dict]): A list of dictionaries, each representing a row to upsert.
                          Expected keys: symbol, ts, open, high, low, close,
                          adjusted_close, volume, dividend_amt, split_coeff, raw_json.
        db_cfg (dict): Dictionary containing database connection parameters
                       (host, port, dbname, user, password).

    Returns:
        int: The number of rows successfully upserted.

    Raises:
        Exception: If any database operation fails.
    """
    if not rows:
        print("No rows to upsert. Skipping database operation.")
        return 0

    conn = None
    cur = None
    rows_written = 0
    try:
        conn = psycopg2.connect(
            host=db_cfg["STOCKS_DB_HOST"],
            port=db_cfg["STOCKS_DB_PORT"],
            dbname=db_cfg["STOCKS_DB_NAME"],
            user=db_cfg["STOCKS_DB_USER"],
            password=db_cfg["STOCKS_DB_PASSWORD"]
        )
        cur = conn.cursor()

        # Define the columns in the order they appear in the INSERT statement
        columns = [
            "symbol", "ts", "open", "high", "low", "close", "raw_json"
        ]

        # Prepare data for execute_values: list of tuples
        # Ensure values match the column order and types
        values = [
            (
                row.get("symbol"),
                row.get("ts"),
                row.get("open"),
                row.get("high"),
                row.get("low"),
                row.get("close"),
                row.get("raw_json") # raw_json is already a JSON string from stock_retriever
            )
            for row in rows
        ]

        upsert_sql = """
        INSERT INTO market.stock_prices
            (symbol, ts, open, high, low, close, raw_json)
        VALUES %s
        ON CONFLICT (symbol, ts) DO UPDATE SET
            open=EXCLUDED.open,
            high=EXCLUDED.high,
            low=EXCLUDED.low,
            close=EXCLUDED.close,
            raw_json=EXCLUDED.raw_json,
            ingested_at=now();
        """

        # Execute the bulk upsert
        execute_values(cur, upsert_sql, values, page_size=1000) # page_size for efficiency
        conn.commit()
        rows_written = cur.rowcount # Returns the number of rows affected by the last command
        print(f"Successfully upserted {rows_written} rows into market.stock_prices.")
        return rows_written

    except psycopg2.Error as e:
        if conn:
            conn.rollback() # Rollback in case of error
        print(f"Database error during upsert: {e}")
        raise # Re-raise the exception to propagate to Airflow
    except Exception as e:
        if conn:
            conn.rollback()
        print(f"An unexpected error occurred during upsert: {e}")
        raise
    finally:
        if cur:
            cur.close()
        if conn:
            conn.close()
