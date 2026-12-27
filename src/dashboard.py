import os
import pandas as pd
import psycopg2
import streamlit as st

st.set_page_config(page_title="Market Data Warehouse", layout="wide")
st.title("Crypto Market Telemetry — Data Warehouse View")

database_url = st.secrets.get("DATABASE_URL", os.getenv("DATABASE_URL"))

if database_url:
    conn = psycopg2.connect(database_url)
else:
    conn = psycopg2.connect(
        host=os.getenv("DB_HOST", "localhost"),
        port=os.getenv("DB_PORT", "5433"),
        dbname=os.getenv("DB_NAME", "market_dw"),
        user=os.getenv("DB_USER", "de_admin"),
        password=os.getenv("DB_PASSWORD", "secret123")
)

query = """
SELECT
    symbol,
    name AS asset_name,
    current_price AS price_usd,
    market_cap AS market_cap_usd,
    total_volume AS volume_24h_usd,
    price_change_24h_pct AS volatility_status,
    snapshot_time AS recorded_at
FROM fact_crypto_hourly
WHERE snapshot_time = (SELECT MAX(snapshot_time) FROM fact_crypto_hourly)
ORDER BY market_cap DESC;
"""

df = pd.read_sql(query, conn)
conn.close()

col1, col2, col3 = st.columns(3)
col1.metric("Total Tracked Assets", len(df))
col2.metric("Highest Market Cap", f"${df['market_cap_usd'].max():,.0f}")
col3.metric("High Volatility Assets", len(df[df["volatility_status"] == "High Volatility"]))

st.subheader("Top Market Cap Assets (Bar Chart)")
st.bar_chart(df.set_index("symbol")["market_cap_usd"].head(10))

st.subheader("Warehouse Table Output (Ready for BI / Analysts)")
st.dataframe(df, use_container_width=True)