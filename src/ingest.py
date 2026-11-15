import os
from datetime import datetime
import requests
import pandas as pd
import psycopg2
from psycopg2.extras import execute_values

def run_elt():
    print("[1/4] Fetching live market data from CoinGecko API...")
    url = "https://api.coingecko.com/api/v3/coins/markets"
    params = {"vs_currency": "usd", "order": "market_cap_desc", "per_page": 25, "page": 1}
    resp = requests.get(url, params=params, timeout=15)
    resp.raise_for_status()
    data = resp.json()

    df = pd.DataFrame(data)[[
        "id", "symbol", "name", "current_price", "market_cap", "total_volume", "price_change_percentage_24h"
    ]].rename(columns={"id": "coin_id", "price_change_percentage_24h": "price_change_pct_24h"})
    
    now = datetime.utcnow()
    df["ingested_at"] = now

    # Simpan arsip terkompresi dalam format Parquet (Data Lake lokal)
    os.makedirs("data/raw_parquet", exist_ok=True)
    parquet_path = f"data/raw_parquet/market_{now.strftime('%Y%m%d_%H%M%S')}.parquet"
    df.to_parquet(parquet_path, index=False)
    print(f"[2/4] Saved raw backup to {parquet_path}")

    # Koneksi ke PostgreSQL Warehouse
    conn = psycopg2.connect(
        host=os.getenv("DB_HOST", "localhost"),
        port=os.getenv("DB_PORT", "5433"),
        dbname=os.getenv("DB_NAME", "market_dw"),
        user=os.getenv("DB_USER", "de_admin"),
        password=os.getenv("DB_PASSWORD", "secret123")
    )

    with conn.cursor() as cur:
        # Load ke tabel staging
        rows = [tuple(x) for x in df.to_numpy()]
        execute_values(
            cur,
            """INSERT INTO raw_market_snapshots 
               (coin_id, symbol, name, current_price, market_cap, total_volume, price_change_pct_24h, ingested_at) 
               VALUES %s""",
            rows
        )
        print(f"[3/4] Loaded {len(rows)} raw records into staging table.")

        # Jalankan transformasi SQL ELT
        with open("sql/02_transform_elt.sql", "r") as f:
            cur.execute(f.read())
        print("[4/4] Executed in-warehouse SQL transformation (Star Schema updated).")

    conn.commit()
    conn.close()

if __name__ == "__main__":
    run_elt()