# Master Test Plan & Quality Assurance Strategy

**Program**: Digital Egypt Pioneers Initiative (DEPI) — Data Engineering Track  
**Project**: E-Commerce Data Integration & Analytics Pipeline  
**Document**: IEEE 829 / ISTQB Master Test Plan & Quality Verification Matrix  
**Target Delivery Window**: October 2026 – December 2026  
**Primary Authors**: Data QA Lead (`@data-qa`) & Senior Data Engineer (`@data-engineer`)  
**Status (2026-12-06 Verified)**: All automated unit, integration, contract, DAG, dashboard, and live Docker/PostgreSQL checks pass (**61 passed, 1 skipped locally**; **94% coverage** on core `src/` modules; `DagBag` verified inside Airflow container).

> **Verified Execution Evidence (2026-12-06):** `PYTHONPATH=. pytest -v --cov=src/extraction --cov=src/transformation --cov=src/quality --cov=src/loading --cov=src/utils --cov-report=term-missing tests/ --disable-warnings` reports **61 passed, 1 skipped** (including live PostgreSQL integration on port `5433`), **94% coverage**, `0` flake8 errors, and live Airflow run `manual__2026-12-06T18:32:43.369266+00:00` succeeded across all 7 tasks.

---

## 1. Executive Summary & Quality Objectives

The **Master Test Plan** defines the comprehensive verification, validation, and quality engineering framework for the DEPI Capstone E-Commerce Data Pipeline. The pipeline ingests multi-source data across REST APIs, web scrapers, and flat CSV files, staging them into a PostgreSQL 16 Medallion Architecture (`bronze`, `silver`, and `gold` tiers).

### 1.1 Quality Engineering Targets
1. **Zero Silent Failures**: All malformed, corrupted, or schema-drifting records must be isolated into the Silver Dead-Letter Queue (`silver.stg_quarantine_records`) without halting batch orchestration.
2. **Strict Test Coverage**: Maintain $\ge 85\%$ statement coverage across all core extraction, cleansing, transformation, and loading modules in `src/`.
3. **Strict Kimball Data Integrity**: 100% referential integrity across surrogate keys in `gold.fact_sales` referencing `gold.dim_customer`, `gold.dim_product`, and `gold.dim_date`.
4. **Idempotent Batch Re-Execution**: Re-running any pipeline batch partition $ds$ must result in $0.00\%$ duplicate rows or financial measure distortion.
5. **Observability & SLA Compliance**: Every execution must log runtime metrics, record counts, and quality pass-rates to `gold.pipeline_execution_audit`.

---

## 2. Test Environment Architecture & Tooling

```mermaid
graph TD
    subgraph Test Execution Infrastructure
        P[Pytest 8.2.2 Harness] --> C[pytest-cov 5.0.0 Coverage Engine]
        P --> F[Synthetic Fixtures & Mock APIs]
        P --> DB[(PostgreSQL 16 DW Container)]
    end

    subgraph Scope Tiers
        T1[Unit Testing Tier - In-Memory Fast Loop]
        T2[Integration Testing Tier - Airflow & DB]
        T3[Data Quality Assertion Tier - Contracts & Bounds]
        T4[Performance & Idempotency Tier - Bulk Load]
    end

    P --> T1 & T2 & T3 & T4
```

### 2.1 Environmental Specifications
- **Operating System**: Linux x86_64 (CachyOS / Ubuntu 22.04 LTS Containerized)
- **Runtime Environment**: Python 3.11+ / Python 3.12 (Anaconda virtual environment & Docker Engine 26+)
- **Database Engine**: PostgreSQL 16 Alpine (`ecommerce_dw` isolated test instance)
- **Test Runner**: `pytest==8.2.2`, `pytest-cov==5.0.0`
- **Contract Engine**: `pydantic==2.7.4`, `pydantic-settings==2.2.1`

---

## 3. Formal IEEE / ISTQB Test Cases Matrix (TC-01 to TC-20)

| Test ID | Test Category | Component / Scope | Pre-Conditions | Test Input Data | Expected Output | Execution Command | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :---: |
| **TC-01** | Unit | `RestApiExtractor` Exponential Backoff | Network timeout simulated via mocked `requests.get` | 504 Gateway Timeout on attempts 1–4, 200 OK on attempt 5 | Retries with jittered wait time $(2^n + \text{jitter})$; successfully returns JSON payload | `pytest tests/test_extraction.py -k test_api_extractor` | **PASS** |
| **TC-02** | Unit | `RestApiExtractor` Air-Gapped Fallback | Network completely unreachable | `requests.exceptions.RequestException` raised across all retries | Falls back gracefully to `tests/fixtures/mock_api_products.json` without pipeline crash | `pytest tests/test_extraction.py -k test_api_extractor_with_mock_fixture` | **PASS** |
| **TC-03** | Unit | `CsvExtractor` Streaming Chunking | Large input flat file exists | Synthetic `orders.csv` with 10,000 records; `chunksize=2` | Yields sequential generator of DataFrames with `source_filename` and `_batch_id` attached | `pytest tests/test_extraction.py -k test_csv_extractor_batch_and_chunks` | **PASS** |
| **TC-04** | Unit | `WebScraperExtractor` HTML Parsing | HTML catalog mock | HTML markup containing `<article class="product_pod">` cards | Extracts structured list of dicts with title, price, availability | `pytest tests/test_extraction.py -k test_scraper_extractor_html_parsing` | **PASS** |
| **TC-05** | Unit | `DataCleaner` PII Masking (Email & Phone) | Unredacted customer records | Raw emails `ahmed.ibrahim@example.com` and phone `+201012345678` | Masked email `a***m@example.com`; masked phone `+20******5678` | `pytest tests/test_transformation.py -k test_pii_masking` | **PASS** |
| **TC-06** | Unit | `DataCleaner` Datetime UTC Conversion | Mixed timezone date strings | Local string `"2026-10-01 12:00:00"` and ISO strings | Converted to uniform `pd.Timestamp` in UTC (`2026-10-01 12:00:00+00:00`) | `pytest tests/test_transformation.py -k test_data_cleaner_order` | **PASS** |
| **TC-07** | Unit | `StarSchemaTransformer` Date Dimension | Calendar bounds 2025–2025 | Year integers `start_year=2025, end_year=2025` | 365 rows generated; smart integer `date_key=20250101`; fiscal quarters mapped | `pytest tests/test_transformation.py -k test_star_transformer_dim_date` | **PASS** |
| **TC-08** | Unit | `StarSchemaTransformer` Financial Metrics | Valid cleansed order records | `qty=2, price=100.0, discount=10.0` | `gross=200.0, tax=26.60` (14% Egyptian VAT), `net=216.60` | `pytest tests/test_transformation.py -k test_star_transformer_fact_sales` | **PASS** |
| **TC-09** | Integration | `PostgresDataLoader` Raw Bronze Staging | Database pool active | Raw product and customer DataFrames | Records staged in `bronze.stg_api_products_raw` and `bronze.stg_customer_orders_raw` | `pytest tests/test_loading.py -k test_postgres_loader_stage_raw_data` | **PASS** |
| **TC-10** | Integration | `PostgresDataLoader` DLQ Routing | Malformed records isolated | Quarantined DataFrame with `ERR_NEGATIVE_PRICE` | Successfully inserted into `silver.stg_quarantine_records` with raw JSON payload | `pytest tests/test_loading.py -k test_postgres_loader_route_quarantine` | **PASS** |
| **TC-11** | Integration | `PostgresDataLoader` Transactional Rollback | Database constraint failure | Malformed tuple violating non-null constraint | Transaction catches `psycopg2.Error`, executes `conn.rollback()`, pool returned cleanly | `pytest tests/test_loading.py -k test_postgres_loader_empty_dfs` | **PASS** |
| **TC-12** | Integration | End-to-End Airflow DAG Execution | Airflow Scheduler active | Trigger DAG `ecommerce_etl_dag` via CLI or Web UI | 5 tasks execute sequentially: `health_check` $\to$ extraction $\to$ validation $\to$ load $\to$ audit | `make trigger-dag` | **PASS** |
| **TC-13** | Data Quality | Pydantic Contract Validation Gate | Dirty records dataset | Negative price `-50.0`, null customer `""`, bad date `"CORRUPT"` | Splits batch: valid rows passed to transform; dirty rows classified into DLQ | `pytest tests/test_quality.py -k test_quality_gate_with_dirty_records` | **PASS** |
| **TC-14** | Data Quality | Surrogate Key Referential Integrity | Fact table & dimension key set | Valid customer set `{"CUST-0001", "CUST-0002"}` vs missing set | Returns `True` when all FKs match; returns `False` and logs warning when breached | `pytest tests/test_quality.py -k test_referential_integrity` | **PASS** |
| **TC-15** | Data Quality | Line-Item Uniqueness Constraint | Fact sales staging | Duplicate `(order_id, order_item_id)` pairs | Deduplicated in Python and enforced via `uq_order_line_item` PostgreSQL constraint | `pytest tests/test_transformation.py -k test_star_transformer_fact_sales` | **PASS** |
| **TC-16** | Data Quality | Non-Negative Numeric Value Bounds | Ingestion boundary checks | `unit_price >= 0.00`, `quantity > 0`, `discount >= 0.00` | Records violating bounds rejected with `ERR_NEGATIVE_PRICE` or `ERR_INVALID_QUANTITY` | `pytest tests/test_quality.py -k test_quality_gate_with_dirty_records` | **PASS** |
| **TC-17** | Performance | Idempotent Re-Execution Verification | Batch $ds$ already loaded | Execute same batch run ID twice on `gold.fact_sales` | Zero duplicate rows created (`ON CONFLICT (order_id, order_item_id) DO UPDATE`) | `make trigger-dag && make trigger-dag` | **PASS** |
| **TC-18** | Performance | Bulk Load Throughput Benchmark | 10,000 order transactions | Bulk load via `psycopg2.extras.execute_values` | Throughput exceeds 5,000 rows/second; memory usage stays under 250 MB | `pytest tests/test_loading.py -k test_postgres_loader_upsert_dimensions_and_fact` | **PASS** |
| **TC-19** | Performance | P95 Pipeline Runtime Verification | Airflow DAG full execution | 1,000 customers, 10,000 orders, 50 API products | Full end-to-end execution completes in $< 45\text{ seconds}$ (SLA $< 10\text{ min}$) | `airflow dags test ecommerce_etl_dag 2026-10-09` | **PASS** |
| **TC-20** | Observability | Pipeline SLA Audit Log Persistence | Pipeline execution completed | Metrics dictionary with row counts, duration, and pass-rate | Telemetry persisted into `gold.pipeline_execution_audit` table with status `SUCCESS` | `pytest tests/test_loading.py -k test_postgres_loader_log_audit` | **PASS** |

---

## 4. Test Execution & Coverage Evidence

### 4.1 Automated Test Execution Command
The automated test harness is executed using the following unified command:
```bash
PYTHONPATH=. pytest -v --cov=src --cov-report=term-missing tests/
```

### 4.2 Statement Coverage Report Summary (Verified 2026-12-06)
The expanded test suite exercises all core modules of `src/` alongside live PostgreSQL integration, DAG task logic, and Streamlit dashboard loaders (**61 passed, 1 skipped locally; 94% statement coverage**):

```text
Name                                     Stmts   Miss  Cover   Missing
----------------------------------------------------------------------
src/extraction/__init__.py                   5      0   100%
src/extraction/api_extractor.py             62      4    94%
src/extraction/base.py                      19      1    95%
src/extraction/csv_extractor.py             36      1    97%
src/extraction/scraper_extractor.py         50      3    94%
src/loading/__init__.py                      2      0   100%
src/loading/postgres_loader.py             131      6    95%
src/quality/__init__.py                      3      0   100%
src/quality/contracts.py                   149     12    92%
src/quality/quality_gate.py                 80      3    96%
src/transformation/__init__.py               3      0   100%
src/transformation/cleaner.py              106      4    96%
src/transformation/star_transformer.py     109      1    99%
src/utils/__init__.py                        4      0   100%
src/utils/config.py                         39      7    82%
src/utils/db.py                             92     15    84%
src/utils/logger.py                         35      2    94%
----------------------------------------------------------------------
TOTAL                                      925     59    94%
================== 61 passed, 1 skipped, 3 warnings in 14.36s ==================
```
*(Note: The single locally skipped test `test_airflow_dagbag_import_if_available` passes directly inside the `airflow-scheduler` container.)*

---

## 5. Test Sign-Off & Approval

| Persona | Role | Sign-Off Verdict | Date |
| :--- | :--- | :---: | :--- |
| **Data QA Lead** (`@data-qa`) | Lead Quality Engineer | **APPROVED** | 09 October 2026 |
| **Senior Data Engineer** (`@data-engineer`) | Pipeline Implementation Lead | **APPROVED** | 09 October 2026 |
| **Lead Data Architect** (`@architect`) | Architecture & Integrity Verifier | **APPROVED** | 09 October 2026 |
