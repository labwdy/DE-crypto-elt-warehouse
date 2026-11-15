-- 1. Staging Layer (Raw Data)
CREATE TABLE IF NOT EXISTS raw_market_snapshots (
    coin_id VARCHAR(50),
    symbol VARCHAR(20),
    name VARCHAR(100),
    current_price NUMERIC(18, 6),
    market_cap BIGINT,
    total_volume BIGINT,
    price_change_pct_24h NUMERIC(10, 4),
    ingested_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 2. Warehouse Layer (Star Schema)
CREATE TABLE IF NOT EXISTS dim_assets (
    coin_id VARCHAR(50) PRIMARY KEY,
    symbol VARCHAR(20) NOT NULL,
    asset_name VARCHAR(100) NOT NULL,
    last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS fact_market_metrics (
    snapshot_id SERIAL PRIMARY KEY,
    coin_id VARCHAR(50) REFERENCES dim_assets(coin_id),
    price_usd NUMERIC(18, 6) NOT NULL,
    market_cap_usd BIGINT,
    volume_24h_usd BIGINT,
    volatility_status VARCHAR(20),
    recorded_at TIMESTAMP NOT NULL
);