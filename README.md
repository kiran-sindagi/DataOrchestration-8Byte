Stock Data Pipeline 📈
This project sets up a minimal, production-ready, and dockerized data pipeline to fetch daily adjusted stock data from Alpha Vantage and store it in PostgreSQL, orchestrated by Apache Airflow.

🚀 Quickstart
Copy the example environment file:

cp .env.example .env

Set your Alpha Vantage API Key:
Edit the newly created .env file and replace YOUR_ALPHA_VANTAGE_API_KEY with your actual API key from Alpha Vantage. This key is required for the pipeline to function.

Bring up the services:

docker compose up --build -d

This command will:

Build the Airflow image (if necessary) and start all services in detached mode.

Initialize the PostgreSQL databases for both Airflow and your stock data.

Create the Airflow admin user.

Access Airflow UI:
Open your web browser and navigate to http://localhost:8080.
Log in using the credentials defined in your .env file (default: airflow/airflow).

Enable the DAG:
In the Airflow UI, find the stock_pipeline_dag and toggle it to ON. The DAG will run according to its schedule (default: @daily, around midnight UTC). You can also trigger it manually.

Verify data in PostgreSQL:
Once the DAG has run successfully, you can verify the data in the stocks database:

docker exec -it stock_pipeline_postgres_1 psql -U ${STOCKS_DB_USER:-stocks_user} -d ${STOCKS_DB_NAME:-stocks} -c \
  "select symbol, ts, close, volume, ingested_at from market.stock_prices order by ts desc limit 10;"

(Note: stock_pipeline_postgres_1 might vary slightly; use docker ps to get the exact container name if needed.)

📝 Notes
Alpha Vantage Rate Limits
Alpha Vantage has strict rate limits: typically 5 requests per minute and 500 requests per day for free API keys.
This pipeline's stock_retriever.py is designed to handle this by:

Implementing exponential backoff and retries for network requests.

Raising a RuntimeError if the API response contains "Note" (indicating a rate limit hit) or "Information" (indicating a demo key limitation). Airflow will then retry the task based on its configuration.

Customizing Schedule and Symbols
Schedule: To change the DAG's schedule, modify the DAG_SCHEDULE variable in your .env file (e.g., DAG_SCHEDULE=0 * * * * for hourly runs). Remember to restart your Airflow scheduler and webserver for changes to take effect:

docker compose restart airflow-webserver airflow-scheduler

Symbols: To add or remove stock symbols, modify the STOCK_SYMBOLS variable in your .env file (e.g., STOCK_SYMBOLS=AAPL,MSFT,GOOG,AMZN,NVDA). The pipeline will automatically pick up these changes on the next DAG run.

Idempotent Upserts
The upsert_postgres.py script uses ON CONFLICT (symbol, ts) DO UPDATE SET .... This ensures that if the DAG runs multiple times for the same data, existing records are updated, preventing duplicate entries and maintaining data integrity.

🛠️ Troubleshooting
ALPHA_VANTAGE_KEY Missing: If you forget to set ALPHA_VANTAGE_KEY in .env, the stock_retriever.py script will fail with an error indicating the key is missing or invalid.

Alpha Vantage "Note" / "Information": These messages often signify rate limit issues or using a demo API key which has very limited functionality. The stock_retriever script specifically checks for these and raises an error, triggering Airflow retries. Wait some time and the DAG should succeed once the rate limit resets.

DB Connection Issues: Ensure the postgres service is running and healthy. Check the logs of airflow-webserver and airflow-scheduler for database connection errors.

Resetting Volumes: If you want to clear all Airflow and PostgreSQL data (e.g., for a clean start), run:

docker compose down -v

This will remove the named volumes (pgdata and Airflow's internal volumes), effectively wiping the database and Airflow metadata. Then, run docker compose up --build -d again.

License
This project is open-source and available under the MIT License.