import os
import requests
import pandas as pd
import psycopg2
from psycopg2.extras import execute_values
from datetime import datetime, timezone

# Ambil URL database dari Environment Variable (aman untuk GitHub)
DATABASE_URL = os.environ.get("DATABASE_URL")

def extract_coingecko():
    url = "https://api.coingecko.com/api/v3/coins/markets"
    params = {
        "vs_currency": "usd",
        "order": "market_cap_desc",
        "per_page": 25,
        "page": 1,
        "sparkline": False
    }
    response = requests.get(url, params=params, timeout=15)
    response.raise_for_status()
    return response.json()

def transform_and_check_quality(raw_data):
    # Bulatkan timestamp ke jam terdekat agar idempotent (tidak duplikat dalam jam yg sama)
    now_hour = datetime.now(timezone.utc).replace(minute=0, second=0, microsecond=0)

    records = []
    for item in raw_data:
        records.append({
            "coin_id": item.get("id"),
            "symbol": item.get("symbol", "").upper(),
            "name": item.get("name"),
            "current_price": item.get("current_price"),
            "market_cap": item.get("market_cap"),
            "total_volume": item.get("total_volume"),
            "price_change_24h_pct": item.get("price_change_percentage_24h"),
            "snapshot_time": now_hour
        })

    df = pd.DataFrame(records)

    # --- DATA QUALITY CHECKS ---
    assert not df.empty, "DQ FAILED: Dataset kosong!"
    assert df["coin_id"].notnull().all(), "DQ FAILED: Ada coin_id yang NULL!"
    assert (df["current_price"] > 0).all(), "DQ FAILED: Ditemukan harga <= 0 atau NULL!"
    assert df["coin_id"].is_unique, "DQ FAILED: Ada duplikat coin_id dalam batch!"

    print(f"[DQ PASSED] {len(df)} baris valid untuk timestamp {now_hour.isoformat()}")
    return df

def load_incremental(df):
    conn = psycopg2.connect(DATABASE_URL)
    cur = conn.cursor()

    # Buat tabel historis jika belum ada (Composite Primary Key mencegah duplikat)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS fact_crypto_hourly (
            coin_id VARCHAR(100) NOT NULL,
            symbol VARCHAR(20),
            name VARCHAR(100),
            current_price DOUBLE PRECISION,
            market_cap DOUBLE PRECISION,
            total_volume DOUBLE PRECISION,
            price_change_24h_pct DOUBLE PRECISION,
            snapshot_time TIMESTAMPTZ NOT NULL,
            PRIMARY KEY (coin_id, snapshot_time)
        );
    """)

    rows = list(df.itertuples(index=False, name=None))
    insert_query = """
        INSERT INTO fact_crypto_hourly (
            coin_id, symbol, name, current_price, market_cap,
            total_volume, price_change_24h_pct, snapshot_time
        ) VALUES %s
        ON CONFLICT (coin_id, snapshot_time) DO NOTHING;
    """
    execute_values(cur, insert_query, rows)
    conn.commit()
    cur.close()
    conn.close()
    print("[LOAD SUCCESS] Data historis berhasil disimpan secara incremental.")

if __name__ == "__main__":
    raw = extract_coingecko()
    clean_df = transform_and_check_quality(raw)
    load_incremental(clean_df)