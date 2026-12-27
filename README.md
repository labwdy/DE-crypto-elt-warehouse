# Multi-Container Crypto Market Telemetry Warehouse (ELT)
https://de-crypto-elt-warehouse-29cbpfbrv7t9rmueyjacyn.streamlit.app/

Automated Incremental ELT Pipeline menggunakan GitHub Actions Cron, Python, Neon PostgreSQL, dan Streamlit Cloud (dengan idempotency & data quality checks). An end-to-end, containerized **Extract, Load, Transform (ELT)** data engineering pipeline that ingests live cryptocurrency market data from the CoinGecko REST API, archives raw snapshots in compressed **Apache Parquet** format, transforms data into a **Star Schema** inside **PostgreSQL**, and serves live analytics via an interactive **Streamlit** dashboard.

![Dashboard Preview](assets/dashboard_preview.png)

## Architecture Overview

```text
[CoinGecko Public API]
         │
         ▼  (Container 1: crypto_elt_worker - Python 3.12)
[Local Data Lake: .parquet] + [PostgreSQL Staging: raw_market_snapshots]
         │
         ▼  (Container 2: crypto_warehouse_db - In-Warehouse SQL ELT)
[Star Schema Warehouse: dim_assets & fact_market_metrics]
         │
         ▼  (Container 3: crypto_analytics_ui - Streamlit)
[Interactive BI & Analytics Dashboard (localhost:8501)]
