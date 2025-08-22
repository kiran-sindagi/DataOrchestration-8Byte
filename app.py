# app.py
import streamlit as st
import pandas as pd
import psycopg2
import plotly.graph_objects as go
import os
from dotenv import load_dotenv

# --- Configuration ---
# Load environment variables from a .env file for local development
load_dotenv()

# Database connection details from environment variables
DB_HOST = os.getenv("STOCKS_DB_HOST")
DB_PORT = os.getenv("STOCKS_DB_PORT")
DB_NAME = os.getenv("STOCKS_DB_NAME")
DB_USER = os.getenv("STOCKS_DB_USER")
DB_PASSWORD = os.getenv("STOCKS_DB_PASSWORD")

# --- Database Function ---

@st.cache_data(ttl=600) # Cache the data for 10 minutes
def fetch_stock_data():
    """
    Connects to the PostgreSQL database and fetches all stock price data.
    """
    try:
        conn = psycopg2.connect(
            host=DB_HOST,
            port=DB_PORT,
            dbname=DB_NAME,
            user=DB_USER,
            password=DB_PASSWORD
        )
        # SQL query to get the latest data, ordered by time
        query = "SELECT symbol, ts, close FROM market.stock_prices ORDER BY ts ASC;"
        df = pd.read_sql_query(query, conn)
        conn.close()
        # Convert timestamp column to datetime objects
        df['ts'] = pd.to_datetime(df['ts'])
        return df
    except psycopg2.OperationalError as e:
        st.error(f"🚨 Database Connection Error: Could not connect to the database. Please check your connection details and ensure the database is running.")
        st.error(e)
        return pd.DataFrame() # Return an empty dataframe on error
    except Exception as e:
        st.error(f"An unexpected error occurred: {e}")
        return pd.DataFrame()


# --- Streamlit App ---

# Set page configuration
st.set_page_config(
    page_title="Stock Price Dashboard",
    page_icon="📈",
    layout="wide"
)

# --- Main App ---
st.title("📈 Real-time Stock Price Dashboard")
st.markdown("This dashboard visualizes the closing prices of stocks collected by the Airflow data pipeline.")

# Fetch the data
stock_df = fetch_stock_data()

if not stock_df.empty:
    # --- Sidebar for User Input ---
    st.sidebar.header("Display Options")
    
    # Get the list of unique stock symbols from the dataframe
    all_symbols = sorted(stock_df['symbol'].unique().tolist())
    
    # Create the multi-selector in the sidebar
    selected_symbols = st.sidebar.multiselect(
        "Choose stocks to display:",
        options=all_symbols,
        default=all_symbols # Default to showing all stocks
    )

    # --- Data Filtering ---
    if not selected_symbols:
        st.warning("Please select at least one stock symbol from the sidebar to view the chart.")
    else:
        # Filter the dataframe based on the user's selection
        df_filtered = stock_df[stock_df['symbol'].isin(selected_symbols)]

        # --- Charting with Plotly ---
        st.header("Stock Closing Prices")

        # Create a Plotly figure
        fig = go.Figure()

        # Add a trace (line) for each selected symbol
        for symbol in selected_symbols:
            df_symbol = df_filtered[df_filtered['symbol'] == symbol]
            fig.add_trace(
                go.Scatter(
                    x=df_symbol['ts'],
                    y=df_symbol['close'],
                    mode='lines',
                    name=symbol,
                    # --- THIS IS THE CORRECTED LINE ---
                    hovertemplate=f'<b>{symbol}</b><br>Price: $%{{y:.2f}}<br>Date: %{{x|%Y-%m-%d}}<extra></extra>'
                )
            )

        # Update the layout of the chart for a professional look
        fig.update_layout(
            title="Closing Price Over Time",
            xaxis_title="Date",
            yaxis_title="Closing Price (USD)",
            legend_title="Stock Symbols",
            template="plotly_white", # Use a clean template
            height=600,
            xaxis=dict(
                rangeselector=dict(
                    buttons=list([
                        dict(count=1, label="1m", step="month", stepmode="backward"),
                        dict(count=6, label="6m", step="month", stepmode="backward"),
                        dict(count=1, label="YTD", step="year", stepmode="todate"),
                        dict(count=1, label="1y", step="year", stepmode="backward"),
                        dict(step="all")
                    ])
                ),
                rangeslider=dict(visible=True),
                type="date"
            )
        )

        # Display the chart in the Streamlit app
        st.plotly_chart(fig, use_container_width=True)

        # --- Display Raw Data (Optional) ---
        if st.checkbox("Show raw data table"):
            st.subheader("Raw Data")
            st.dataframe(df_filtered.sort_values(by='ts', ascending=False))

else:
    st.info("Waiting for data... Once the pipeline runs, the data will appear here.")

