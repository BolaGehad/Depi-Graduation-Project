# DEPI Capstone Project State

**Last reviewed:** 2026-12-06  
**Project:** E-Commerce Data Integration & Analytics Pipeline  
**Overall status:** End-to-end implemented, containerized, tested, and verified live across Docker, Apache Airflow 2.9.2, PostgreSQL 16, and Streamlit BI Dashboard.

## Current Verification Summary

- **Automated Test Suite**: **61 passed, 1 skipped, 0 failed** via `PYTHONPATH=. pytest -v --cov=src/extraction --cov=src/transformation --cov=src/quality --cov=src/loading --cov=src/utils --cov-report=term-missing tests/ --disable-warnings` (including live PostgreSQL integration tests on port `5433`).
- **Statement Coverage**: **94%** across selected extraction, transformation, quality, loading, and utility modules.
- **Linter & Compilation**: `flake8 src/ tests/ dags/ scripts/ --max-line-length=100 --ignore=E203,W503` (**0 errors**), `python3 -m compileall -q src dags tests scripts` (**passed**), `docker compose config -q` (**passed**).
- **Docker & Airflow Runtime**: Rebuilt with `requirements-airflow.txt`; `python -m pip check` reports **No broken requirements found**; `DagBag` verified inside `airflow-scheduler`; `postgres-warehouse` (`5433:5432`), `airflow-webserver` (`8080`), `airflow-scheduler`, and `pgadmin-ui` (`5050`) all healthy/running.
- **Live Airflow Execution (`http://localhost:8080`)**: Run `manual__2026-12-06T18:32:43.369266+00:00` completed **7/7 tasks `success`** (`00:02:43`), loading `963` fact rows into `gold.fact_sales`, isolating `6,429` invalid rows (`6,392` customer + `37` order records) to `silver.stg_quarantine_records`, and logging `audit_id = 4` (`status = SUCCESS`, `97.44%`) to `gold.pipeline_execution_audit`.
- **Live Warehouse Integrity**: Zero orphan keys, zero duplicates, zero negative revenue/quantity, zero VAT math mismatches across `gold.fact_sales`, and all 4 analytical views verified.
- **Streamlit BI Dashboard (`http://localhost:8501`)**: Verified live PostgreSQL connection, dynamic KPI refresh (`ORD-LIVE-VERIFY` insert/delete reflection test), and zero errors across all 4 screens. Screenshots saved in [`docs/assets/screenshots/`](docs/assets/screenshots/).

## Scale & Architectural Notes

1. Local/Docker `.env` defaults `CSV_ORDERS_PATH=data/test/orders_small.csv` (1,000 rows) for sub-3-minute runs; full 5M-row `data/raw/orders.csv` processing uses `iterrows()` in `DataQualityGate` and `PostgresDataLoader` and is excluded from Git tracking (>100 MB GitHub limit), generated on demand via `scripts/generate_sample_data.py`.
2. Host PostgreSQL maps to port `5433` (`5433:5432`) to avoid conflict with any pre-existing local listener on `5432`.

## References

- Audit findings and evidence: [`docs/agent/REPORT.md`](docs/agent/REPORT.md)
- Architecture and component map: [`docs/agent/understanding.md`](docs/agent/understanding.md)
- Live execution screenshots: [`docs/assets/screenshots/`](docs/assets/screenshots/)
