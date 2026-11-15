-- Update tabel dimensi aset
INSERT INTO dim_assets (coin_id, symbol, asset_name, last_updated)
SELECT DISTINCT 
    coin_id, 
    UPPER(symbol), 
    name, 
    MAX(ingested_at)
FROM raw_market_snapshots
GROUP BY coin_id, symbol, name
ON CONFLICT (coin_id) DO UPDATE SET
    asset_name = EXCLUDED.asset_name,
    last_updated = EXCLUDED.last_updated;

-- Masukkan metrik terbaru ke tabel fakta dengan klasifikasi volatilitas
INSERT INTO fact_market_metrics (coin_id, price_usd, market_cap_usd, volume_24h_usd, volatility_status, recorded_at)
SELECT 
    coin_id,
    current_price,
    market_cap,
    total_volume,
    CASE 
        WHEN ABS(price_change_pct_24h) >= 5.0 THEN 'High Volatility'
        WHEN ABS(price_change_pct_24h) >= 2.0 THEN 'Moderate'
        ELSE 'Stable'
    END AS volatility_status,
    ingested_at
FROM raw_market_snapshots
WHERE ingested_at > COALESCE((SELECT MAX(recorded_at) FROM fact_market_metrics), '1970-01-01');