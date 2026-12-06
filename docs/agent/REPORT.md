# Data Engineering and QA Audit Report

**Audit date:** 2026-12-06 (Final End-to-End Verification)  
**Scope:** Source review, bug fixes, expanded test suite, Docker image rebuild, live Airflow UI run, PostgreSQL warehouse verification, Streamlit BI Dashboard live check, and diagram/document alignment.

## Project Understanding

This is a containerized e-commerce data platform ingesting FakeStore REST API products (with local fixture fallback), `books.toscrape.com` competitor pricing via BeautifulSoup, and customer/order CSV files. Apache Airflow 2.9.2 orchestrates landing to PostgreSQL Bronze, Pydantic validation and Silver Dead-Letter Queue (`silver.stg_quarantine_records`), Gold Kimball Star Schema dimension/fact loading (`gold.dim_*`, `gold.fact_sales`), and execution audit logging (`gold.pipeline_execution_audit`). Four analytical SQL views and an interactive 4-screen Streamlit/Plotly BI portal (`src/dashboard/app.py`) form the serving layer.

## Fixes & Verification Completed (2026-12-06)

- **Docker & Runtime Parity (`F-13`, `F-14` resolved):** Rebuilt Docker images with pinned `requirements-airflow.txt`; `docker exec airflow-scheduler python -m pip check` reports `No broken requirements found.` Host PostgreSQL maps cleanly to port `5433` (`5433:5432`).
- **Airflow Webserver Startup Lock Resolved:** Updated `docker-compose.yml` `airflow-webserver` entrypoint/command to purge stale `/opt/airflow/airflow-webserver.pid` before starting Gunicorn; all 4 containers (`postgres-warehouse`, `airflow-webserver`, `airflow-scheduler`, `pgadmin-ui`) run healthy.
- **Logger & Audit Observability Fixed:** Updated `src/utils/logger.py` (`_DynamicStdoutHandler`) so module-level loggers write to Airflow's redirected stdout task logs, and updated `PostgresDataLoader.log_audit_run` to re-raise on failure rather than swallowing errors silently.
- **Multi-Chunk Batch Overwrite Bug Fixed:** Added `replace_batch: bool = True` to `stage_raw_data` and `route_to_quarantine` so multi-chunk DAG loops clear the target `_batch_id` once and preserve all subsequent chunks (`6,392` customer + `37` order = `6,429` quarantined rows preserved in PostgreSQL).
- **Dashboard Screen 4 `ValueError` & Live Refresh Fixed:** Fixed `latest_audit.iloc[0]` `pandas.Series` truthiness crash via `format_audit_summary`, added `audit_id DESC` tie-breaker, configured `.streamlit/config.toml` dark theme, and added `🔄 Refresh Live Metrics` button.
- **Transformation Missing-Column Guards:** Fixed `AttributeError` in `StarSchemaTransformer` and `DataCleaner` when optional columns (`registration_date`, `rating_rate`, `rating_count`, `discount`) are omitted.
- **CI/CD & SQL Queries Added:** Created `.github/workflows/ci-cd.yml` and `sql/queries/01_verification_queries.sql`.
- **Diagrams & Docs Aligned:** Updated Mermaid/PlantUML diagram sources and re-rendered `er_star_schema.png`, `deployment_diagram.png`, `component_diagram.png`, `high_level_architecture.png`, `sequence_diagram.png`, `state_machine.png`, and `class_diagram.png`; saved 7 live execution screenshots in `docs/assets/screenshots/`.

## Automated Checks & Coverage

- **`flake8 src/ tests/ dags/ scripts/ --max-line-length=100 --ignore=E203,W503`:** `0` errors.
- **`python3 -m compileall -q src dags tests scripts`:** Passed.
- **`docker compose config -q`:** Passed.
- **`PYTHONPATH=. pytest -v --cov=src/extraction --cov=src/transformation --cov=src/quality --cov=src/loading --cov=src/utils --cov-report=term-missing tests/ --disable-warnings`:** **61 passed, 1 skipped, 0 failed**, **94% statement coverage** across selected `src/` modules (including live PostgreSQL integration test on `localhost:5433`).
- **`DagBag` verification inside `airflow-scheduler`:** `DagBag OK: ['ecommerce_etl_dag']` (covering the locally skipped `test_airflow_dagbag_import_if_available`).

## Live End-to-End Verification (Chrome + Docker + Postgres + Streamlit)

| Step | Result | Evidence |
| :--- | :--- | :--- |
| Docker rebuild & `pip check` | **Passed** | `docker compose build && docker compose up -d`; `No broken requirements found.` |
| Airflow UI & DAG execution | **Passed (7/7 `success`)** | Run `manual__2026-12-06T18:32:43.369266+00:00` completed in `00:02:43`. |
| Warehouse counts & math integrity | **Passed (`0` errors)** | `dim_customer`: 250,000, `dim_product`: 50, `dim_date`: 1,461, `fact_sales`: 963, `audit`: `audit_id=4` (`97.44%`, `SUCCESS`), `0` orphans/duplicates/VAT mismatches. |
| Analytical SQL views | **Passed** | All 4 views return live aggregates (`view_product_category_performance` sums to `100.00%`). |
| Streamlit BI Dashboard (`8501`) | **Passed** | Live DB badge active, all 4 screens render with zero tracebacks, live `ORD-LIVE-VERIFY` insert (`+$11,400.00`, `+1` order) reflected immediately on refresh. |
| Screenshots captured | **Saved** | 7 verified PNGs in `docs/assets/screenshots/`. |

## Open Scale & Design Considerations

- `.env` sets `CSV_ORDERS_PATH=data/test/orders_small.csv` (1,000 rows) for fast verification runs; the 5M-row `data/raw/orders.csv` (435 MB) is generated locally via `scripts/generate_sample_data.py` and excluded from Git tracking (>100 MB GitHub file limit).
- `DataQualityGate.evaluate` and `PostgresDataLoader` still iterate chunks via `iterrows()`, which remains slower on multi-million-row runs than vectorized validation.
- `gold.view_scraped_price_variance` benchmarks products against the latest scraped price (`CROSS JOIN LATERAL ... LIMIT 1`), and `FakeStoreAPI` live catalog returns 20 items compared to the 50-item fixture.
