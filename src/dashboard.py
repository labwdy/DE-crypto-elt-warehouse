import os
import pandas as pd
import psycopg2
import streamlit as st

st.set_page_config(page_title="Market Data Warehouse", layout="wide")
st.title("Crypto Market Telemetry — Data Warehouse View")

conn = psycopg2.connect(
    host=os.getenv("DB_HOST", "localhost"),
    port=os.getenv("DB_PORT", "5433"),
    dbname=os.getenv("DB_NAME", "market_dw"),
    user=os.getenv("DB_USER", "de_admin"),
    password=os.getenv("DB_PASSWORD", "secret123")
)

query = """
SELECT 
    d.symbol,
    d.asset_name,
    f.price_usd,
    f.market_cap_usd,
    f.volume_24h_usd,
    f.volatility_status,
    f.recorded_at
FROM fact_market_metrics f
JOIN dim_assets d ON f.coin_id = d.coin_id
WHERE f.recorded_at = (SELECT MAX(recorded_at) FROM fact_market_metrics)
ORDER BY f.market_cap_usd DESC;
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