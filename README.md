# 8Byte technical assessment

A repository to submit the assignment which is part of the hiring process of 8Byte. The assignment demanded to build an data orchestration pipeline which fetches data from and API endpoint and stores it in PostgresSQL Database. This process is orchestrated to repeat on daily basis using Airflow, a tool by Apache.

### Expected results:

1. Airflow logs:
	![Image](./airflow_dags.png "Airflow Logs")
	
2. Streamlit:
 	![Image](./streamlit.png "Airflow Logs")
 	
 	

## Steps to run this pipeline:

1. Clone the repository

	`git clone https://github.com/kiran-sindagi/DataOrchestration-8Byte.git .`
	
2. Add a .env file
```
ALPHA_VANTAGE_KEY=YOUR_ALPHA_VANTAGE_API_KEY

STOCK_SYMBOLS=SYMBOL_OF_A_COMPANY_STOCK #example AAPL for Apple

AIRFLOW_USER=YOUR_USERNAME #Set any username, you will have to use it in the airflow UI dashboard
AIRFLOW_PASSWORD=YOUR_PASSWORD
AIRFLOW_EMAIL=YOUR_MAIL

STOCKS_DB_HOST=postgres
STOCKS_DB_PORT=5432 #any port which is not in use
STOCKS_DB_NAME=YOUR_DB_NAME
STOCKS_DB_USER=YOUR_DB_USER
STOCKS_DB_PASSWORD=YOUR_DB_PASSWORD

AIRFLOW_DB_USER=YOUR_AIRFLOW_DB_USER
AIRFLOW_DB_PASSWORD=YOUR_AIRFLOW_DB_PASSWORD
AIRFLOW_DB_NAME=YOUR_AIRFLOW_DB_NAME
DAG_SCHEDULE=@daily #or @hourly
```

2. Build

	Make sure you have docker desktop open on your device.
	
	`docker-compose build`
3. Run

	`docker-compose up`
	
### Now the pipeline is up and running

- The airflow dashboard is running on port 8080
- The streamlit app is running on port 8501


## Thankyou
