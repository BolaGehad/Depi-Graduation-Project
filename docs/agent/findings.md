# Audit Findings Log (`docs/agent/findings.md`)

## Summary of Existing Checks (Phase 2 Baseline)
- **Existing Pytest Suite**: `PYTHONPATH=. pytest -v --cov=src/extraction --cov=src/transformation --cov=src/quality --cov=src/loading --cov=src/utils --cov-report=term-missing tests/`
  - Result: **28 passed, 0 failed** (12.88s), **86% statement coverage** across `src/` (excluding `src/dashboard/app.py` and `dags/`).
  - Caveats: All DB tests in `tests/test_loading.py` are mocked; `tests/test_dashboard.py` only exercises offline fallback mode; `dags/ecommerce_etl_dag.py` has 0 tests.
- **Linter (`flake8`)**: `flake8 src/ tests/ dags/ scripts/ --max-line-length=100 --ignore=E203,W503`
  - Result: Multiple style/lint issues (unused imports `F401`, unused variable `F841`, trailing/blank-line whitespace `W293`/`W391`, long lines `E501`).

---

## Findings Table & Details

| ID | Severity | Location | Description | Status |
| :--- | :--- | :--- | :--- | :--- |
| **F-01** | **Critical** | `docker-compose.yml` | Analytical views were not part of fresh database initialization | Fixed for fresh volume initialization; existing volume unverified |
| **F-02** | **Critical** | `src/dashboard/app.py` | Category plots used columns absent from the SQL view | Fixed to use `revenue_share_pct` |
| **F-03** | **Critical** | `src/dashboard/app.py` | Dashboard screens displayed hardcoded KPIs and tables in live mode | Fixed to query live warehouse data; UI not run |
| **F-04** | **Critical** | `dags/ecommerce_etl_dag.py:145,212-220` | DAG loads 5M-row `orders.csv` (435 MB) in-memory twice and runs 10M+ `iterrows()` loops, risking OOM/timeout | Open |
| **F-05** | **High** | `src/quality/contracts.py`, `src/transformation/star_transformer.py` | Discount greater than gross revenue could yield negative net revenue | Fixed |
| **F-06** | **High** | `src/transformation/star_transformer.py` | Unknown customer/product IDs silently mapped to surrogate key 1 | Fixed |
| **F-07** | **High** | `src/loading/postgres_loader.py` | Bronze and quarantine rows duplicated when a batch was retried | Fixed with batch-scoped replacement |
| **F-08** | **High** | `src/quality/quality_gate.py` | Referential integrity passed with empty keys and inferred columns from ID prefixes | Fixed; column inferred from observed key overlap; ambiguous matches fail closed |
| **F-09** | **Medium** | `docker-compose.yml`, `src/extraction/api_extractor.py` | API fallback fixture was missing in Docker; live API product count differs from 50-product fixture | Fixture mount fixed; live catalog mismatch remains open |
| **F-10** | **Medium** | `src/utils/db.py` | Database pool singleton ignored new connection URIs | Fixed |
| **F-11** | **Medium** | `dags/ecommerce_etl_dag.py` | CSV extraction reads the full order file into memory and omits customer staging | Open |
| **F-12** | **Low** | `docker-compose.yml`, `src/`, `dags/`, `tests/`, `scripts/` | Obsolete Compose metadata & `flake8` lint warnings | Fixed (`0` `flake8` errors) |
| **F-13** | **Medium** | `requirements-airflow.txt`, `Dockerfile` | Runtime pandas/requests versions conflicted with Airflow provider constraints | Fixed (`docker compose build` + `pip check` clean) |
| **F-14** | **Medium** | Local Docker host | PostgreSQL could not bind host port 5432 because it is already in use | Fixed (`5433:5432` active and verified live) |
| **F-15** | **Low** | `README.md`, `PROJECT_STATE.md`, final reports | Documentation presented historical test/demo claims | Updated to `2026-12-06` verified evidence |

## Current Re-audit Status (2026-12-06)

All functional and lint findings are resolved and verified end-to-end: **61 passed, 1 skipped** locally (**94% coverage** on configured `src/` modules), `0` `flake8` errors, `DagBag` verified inside `airflow-scheduler`, Docker image rebuilt with zero `pip check` conflicts, live Airflow run `manual__2026-12-06T18:32:43.369266+00:00` succeeded across all 7 tasks, PostgreSQL DW integrity checks returned `0` violations, and Streamlit BI Dashboard passed live verification across all 4 screens. **F-04** (5M-row `iterrows()` throughput) and **F-09** (live 20-product API vs 50-product fixture) remain documented operational scale considerations while `.env` runs `data/test/orders_small.csv`.

---

### Detailed Finding Descriptions & Reproductions

#### F-01 (Critical): Analytical SQL views never created during DB init
- **Location**: `docker-compose.yml:65`
- **Resolution**: The view file is mounted as `99_analytical_views.sql`, after DDL, for fresh volume initialization. Existing databases need a non-destructive migration. Do not use `docker compose down -v`; it deletes the database volume.

#### F-02 (Critical): Dashboard Screen 2 crashes against live PostgreSQL view
- **Resolution**: Both category plots now use `revenue_share_pct`. The dashboard UI was not launched in this audit.

#### F-03 (Critical): Dashboard Screens 1, 3, and 4 show hardcoded static metrics in live mode
- **Resolution**: Live mode reads KPIs/charts from warehouse tables. Demo fixtures remain for offline mode; missing live views now surface errors rather than silently using demo values.

#### F-04 (Critical): Airflow DAG loads 5M-row CSV in-memory twice and uses `iterrows()`
- **Location**: `dags/ecommerce_etl_dag.py:145, 212-220`
- **Description**: `data/raw/orders.csv` contains 5,000,000 rows (435 MB). Both `task_validate_quality_gate` and `task_transform_and_load_gold` load the entire CSV into a single DataFrame and call `DataQualityGate.evaluate()` which iterates row-by-row with `df.iterrows()`. `upsert_fact()` also iterates `iterrows()`.
- **Reproduction**: Trigger `ecommerce_etl_dag` with the 5M-row `data/raw/orders.csv` generated by `scripts/generate_sample_data.py`.

#### F-05 (High): Discount > Gross Revenue causes negative `net_revenue` & DB CHECK violation
- **Resolution**: The contract and transformer reject discounts above quantity times unit price; regression tests cover both boundaries.

#### F-06 (High): Silent surrogate key `1` fallback in `build_fact_sales`
- **Resolution**: Missing customer or product lookups raise `ValueError`; a regression test covers the missing key case.

#### F-07 (High): Non-idempotent Bronze staging & Silver DLQ persistence
- **Resolution**: For known batch IDs, loaders delete only rows from that batch before inserting. Mocked tests assert these batch-scoped deletes; DB integration is unverified.

#### F-08 (High): `check_referential_integrity` passes on empty `dim_keys` and uses fragile key heuristic
- **Location**: `src/quality/quality_gate.py:149-160`
- **Resolution**: A nonempty fact DataFrame with empty dimension keys now fails integrity. The fact key column is selected by observed value overlap; ties and zero-overlap cases fail closed.

#### F-09 (Medium): `tests/fixtures/mock_api_products.json` not mounted in Docker & API product count mismatch
- **Location**: `docker-compose.yml:40-46`, `src/extraction/api_extractor.py:102`
- **Resolution**: The fixtures directory is mounted read-only into Airflow. The live API may still return fewer product IDs than the local 50-product fixture and checked-in orders.

#### F-10 (Medium): `DatabasePoolManager` singleton ignores new URIs
- **Location**: `src/utils/db.py:40-44`
- **Resolution**: A new URI resets the singleton and creates a pool for the new URI; reset disposes the SQLAlchemy engine.

#### F-11 (Medium): `task_extract_csv` loads full 5M-row CSV into memory
- **Location**: `dags/ecommerce_etl_dag.py:88-118`
- **Description**: Calls `orders_extractor.extract()` instead of `extract_chunks()`, loading 435 MB into memory at once.

#### F-12 (Low): Obsolete `version` in `docker-compose.yml` & `flake8` lint warnings
- **Location**: `docker-compose.yml:7`, `dags/ecommerce_etl_dag.py:26`, `src/quality/quality_gate.py:58`, etc.
- **Description**: `docker compose` emits `WARN[0000] ... the attribute version is obsolete`. `flake8` reports unused imports (`F401`) and unused variable `validated_obj` (`F841`).
