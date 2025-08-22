-- 01_init.sql - PostgreSQL initialization script

-- Create databases for Airflow and our stock data
DO
$$
BEGIN
   IF NOT EXISTS (SELECT FROM pg_database WHERE datname = 'airflow') THEN
      CREATE DATABASE airflow;
   END IF;
END
$$;
CREATE DATABASE stocks;

-- Connect to the 'stocks' database to create schema and table
\c stocks;

-- Create a dedicated user for the stock data, with a restricted password
CREATE USER stocks_user WITH ENCRYPTED PASSWORD 'stocks_pass';

-- Create the 'market' schema
CREATE SCHEMA IF NOT EXISTS market;

-- Create the 'stock_prices' table within the 'market' schema
CREATE TABLE IF NOT EXISTS market.stock_prices (
    symbol TEXT NOT NULL,
    ts TIMESTAMPTZ NOT NULL,
    open NUMERIC,
    high NUMERIC,
    low NUMERIC,
    close NUMERIC,
    raw_json JSONB NOT NULL,
    ingested_at TIMESTAMPTZ DEFAULT NOW(),
    PRIMARY KEY (symbol, ts)
);

-- Grant minimal privileges to 'stocks_user' on the 'market' schema and 'stock_prices' table
GRANT USAGE ON SCHEMA market TO stocks_user;
GRANT SELECT, INSERT, UPDATE, DELETE ON TABLE market.stock_prices TO stocks_user;

-- Grant future privileges on tables in the market schema (for new tables)
ALTER DEFAULT PRIVILEGES FOR USER postgres IN SCHEMA market
GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO stocks_user;

-- Optionally, grant select on sequences if you use serial primary keys (not strictly needed here)
ALTER DEFAULT PRIVILEGES FOR USER postgres IN SCHEMA market
GRANT USAGE ON SEQUENCES TO stocks_user;

-- Connect to the 'airflow' database (optional, but good practice if more setup is needed)
-- \c airflow;
-- GRANT ALL PRIVILEGES ON DATABASE airflow TO airflow_user; -- Assuming Airflow user is managed by Airflow itself later
