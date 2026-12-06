# Project Understanding — E-Commerce Data Integration & Analytics Pipeline

## 1. Overview
This is a DEPI Data Engineering Capstone project implementing an end-to-end **Medallion Architecture** (Bronze -> Silver DLQ -> Gold Star Schema) e-commerce data integration and analytics pipeline.
- **Orchestrator**: Apache Airflow 2.9.2 (`LocalExecutor`)
- **Warehouse**: PostgreSQL 16 (`ecommerce_dw`)
- **Validation & Contracts**: Pydantic v2 (`RawCustomerContract`, `RawOrderContract`, `CleansedOrderContract`, `RawProductContract`)
- **BI & Serving**: 4 PostgreSQL Analytical Views (`gold.view_*`) + Streamlit / Plotly Dashboard (`src/dashboard/app.py`)
- **Infrastructure**: Docker Compose (`postgres-warehouse`, `airflow-init`, `airflow-webserver`, `airflow-scheduler`, `pgadmin-ui`)

---

## 2. Architecture Diagram (Text)

```text
+-----------------------+     +------------------------+     +---------------------------+
|   FakeStore REST API  |     |  CSV Flat Files (raw)  |     |  BooksToScrape Web Page   |
|  (or mock JSON fallback)    | customers.csv (250k)   |     | (or synthetic fallback)   |
+-----------+-----------+     | orders.csv (5M)        |     +-------------+-------------+
            |                 +-----------+------------+                   |
            v                             v                                v
+-----------------------+     +------------------------+     +---------------------------+
|  extract_bronze_api   |     |   extract_bronze_csv   |     |   extract_bronze_scraper  |
|  (RestApiExtractor)   |     |    (CsvExtractor)      |     |   (WebScraperExtractor)   |
+-----------+-----------+     +-----------+------------+     +-------------+-------------+
            |                             |                                |
            v                             v                                v
+-----------------------+     +------------------------+     +---------------------------+
| bronze.               |     | bronze.                |     | bronze.                   |
| stg_api_products_raw  |     | stg_customer_orders_raw|     | stg_scraped_prices_raw    |
+-----------------------+     +-----------+------------+     +---------------------------+
                                          |
                                          v (NOTE: currently re-reads CSV from disk)
                              +------------------------+
                              | validate_quality_gate  |
                              | (DataQualityGate +     |
                              |  RawOrderContract)     |
                              +-----+------------+-----+
                                    |            |
                     Invalid rows   |            | Valid rows (pass_rate >= 0.90)
                                    v            v
                    +-------------------+    +---------------------------------------+
                    | silver.           |    | transform_and_load_gold               |
                    | stg_quarantine_   |    | - build_dim_date (2024-2027)          |
                    | records (DLQ)     |    | - build_dim_customer (from CSV)       |
                    +-------------------+    | - build_dim_product (re-calls API)    |
                                             | - build_fact_sales (from CSV + lookup)|
                                             +-------------------+-------------------+
                                                                 |
                                                                 v
                                             +---------------------------------------+
                                             | gold.dim_date, gold.dim_customer,     |
                                             | gold.dim_product, gold.fact_sales     |
                                             +-------------------+-------------------+
                                                                 |
                                                                 v
                                             +---------------------------------------+
                                             | audit_and_log_sla                     |
                                             | -> gold.pipeline_execution_audit      |
                                             +-------------------+-------------------+
                                                                 |
                                                                 v
                                             +---------------------------------------+
                                             | Serving Layer:                        |
                                             | - sql/views/01_analytical_views.sql   |
                                             | - src/dashboard/app.py (Streamlit)    |
                                             +---------------------------------------+
```

---

## 3. Components Inventory

### 3.1 Configuration & Utilities (`src/utils/`)
- **`src/utils/config.py`**: `Settings` (Pydantic `BaseSettings` reading `.env`) and `get_settings()` (`@lru_cache`). Exposes `effective_db_uri`, `POSTGRES_LOCAL_URI`, API/scraper/CSV paths, `QUALITY_MIN_PASS_RATE` (default `0.95`).
  - *Inputs*: Environment variables / `.env`.
  - *Outputs*: `Settings` singleton.
  - *Failure modes*: Falls back to `pydantic.BaseModel` if `pydantic_settings` is missing (which would ignore `.env`!).
- **`src/utils/db.py`**: `DatabasePoolManager` singleton wrapping `psycopg2.pool.ThreadedConnectionPool` (min=2, max=20) and SQLAlchemy `create_engine`. Provides `get_db_connection()` and `get_db_cursor()` context managers with commit/rollback.
  - *Failure modes*: Unreachable database initialization leaves the pool unavailable; a direct connection attempt then fails until the database is reachable.
- **`src/utils/logger.py`**: `get_logger(name, log_level)` using `colorlog` for TTYs and `logging.Formatter` otherwise.

### 3.2 Extraction (`src/extraction/`)
- **`src/extraction/base.py`**: Abstract `BaseExtractor` with `source_name`, `batch_id`, `extract()`, `log_extraction_metrics()`.
- **`src/extraction/api_extractor.py`**: `RestApiExtractor(base_url, batch_id, timeout_seconds=15, max_retries=5)`.
  - *Inputs*: HTTP GET `{base_url}/products`.
  - *Outputs*: `pd.DataFrame` with `id`, `title`, `price`, `category`, `description`, `rating_rate`, `rating_count`, `_batch_id`, `extracted_at`.
  - *Failure modes*: Exponential backoff `(2**attempt) + random.uniform(0.1, 1.0)` on 429/5xx/exceptions; falls back to `tests/fixtures/mock_api_products.json`, mounted read-only in Airflow. The live API may have fewer products than the local fixture.
- **`src/extraction/csv_extractor.py`**: `CsvExtractor(file_path, chunk_size=10000, batch_id="")`.
  - *Inputs*: Local CSV file path.
  - *Outputs*: `pd.DataFrame` (via `extract()`) or generator of `pd.DataFrame` chunks (via `extract_chunks()`), all columns read as `str` with `keep_default_na=False`, plus `source_filename`, `_batch_id`, `extracted_at`.
  - *Failure modes*: `FileNotFoundError` if path does not exist.
- **`src/extraction/scraper_extractor.py`**: `WebScraperExtractor(target_url, batch_id, rate_limit_delay=1.0)`.
  - *Inputs*: HTML page at `target_url`.
  - *Outputs*: `pd.DataFrame` with `scraped_url`, `raw_title`, `raw_price_text`, `raw_availability`, `_batch_id`, `scraped_at`.
  - *Failure modes*: On any HTTP/parse exception, falls back to 20 synthetic records (`£25.49` .. `£129.99`). Note: if HTTP succeeds with 200 OK but HTML has 0 matching cards, `records` is `[]` (empty DataFrame without columns, which breaks `df["_batch_id"]`? Actually `pd.DataFrame([])` allows column assignment, creating 0 rows).

### 3.3 Data Quality (`src/quality/`)
- **`src/quality/contracts.py`**: Pydantic v2 models:
  - `RawCustomerContract`: validates `customer_id`, bilingual `first_name`/`last_name`/`city` (rejects digits and special symbols), `email` (must have `@` and `.` in domain), `phone` (normalizes Eastern Arabic numerals, rejects `FAKE`), `age` (1-120).
  - `RawOrderContract`: validates `order_id`, `order_item_id >= 1`, `customer_id`, `product_id` (checks for SQLi keywords `OR 1=1`, `DROP TABLE`, `--`), `order_date` (ISO or `%Y-%m-%d %H:%M:%S`, year 2000-2050), `quantity > 0`, `0 <= unit_price <= 10,000,000`, `0 <= discount <= 1000`, and discount not exceeding gross line revenue.
  - `CleansedOrderContract`, `RawProductContract`.
- **`src/quality/quality_gate.py`**: `DataQualityGate`.
  - `evaluate(df, schema_model)` -> `(valid_df, quarantine_df)`. Iterates row-by-row via `df.iterrows()`, classifies errors into `ERR_NEGATIVE_PRICE`, `ERR_INVALID_QUANTITY`, `ERR_DISCOUNT_OUT_OF_BOUNDS`, `ERR_INVALID_DATE`, `ERR_NULL_PK`, `ERR_SCHEMA_CONTRACT`. Sets `self.pass_rate`.
  - `check_referential_integrity(fact_df, dim_keys)` -> `bool`.

### 3.4 Transformation (`src/transformation/`)
- **`src/transformation/cleaner.py`**: `DataCleaner`.
  - `normalize_numerals()`, `sanitize_bilingual_text()`, `mask_pii()` (`email`, `phone`, `hash`), `normalize_to_utc()`, `clean_customer_data()` (dedupes on `customer_id`), `clean_order_data()` (coerces numeric types, parses UTC dates, dedupes on `["order_id", "order_item_id"]`).
- **`src/transformation/star_transformer.py`**: `StarSchemaTransformer`.
  - `build_dim_date(start_year=2024, end_year=2027)`: generates calendar + Egyptian fiscal year (July-June) rows.
  - `build_dim_customer(raw_customers)`: cleans + maps to `gold.dim_customer` schema.
  - `build_dim_product(raw_products)`: formats `PROD-XXX` IDs, clips `rating_rate` `[0, 5]`, dedupes on `["product_id", "source_system"]`.
  - `build_fact_sales(orders, dim_lookup)`: resolves date/customer/product keys, raises on missing customer/product IDs, rejects discounts above gross revenue, and computes 14% tax on the discounted amount.

### 3.5 Loading (`src/loading/`)
- **`src/loading/postgres_loader.py`**: `PostgresDataLoader`.
  - `stage_raw_data(table_name, df)`: bulk `INSERT` via `execute_values` in 10k chunks into supported Bronze tables; replaces prior rows for a known `_batch_id` before insertion.
  - `route_to_quarantine(quarantine_df)`: persists Silver DLQ rows and replaces prior rows for a known `_batch_id`.
  - `upsert_dimension(table_name, df, conflict_key)`: `ON CONFLICT DO NOTHING` for `dim_date`, `ON CONFLICT DO UPDATE` for `dim_customer` and `dim_product`.
  - `upsert_fact(df)`: `ON CONFLICT (order_id, order_item_id) DO UPDATE` into `gold.fact_sales`.
  - `get_dimension_lookup()`: queries `dim_customer` and `dim_product` for natural->surrogate key dicts.
  - `log_audit_run(audit_payload)`: inserts into `gold.pipeline_execution_audit`.

### 3.6 Orchestration (`dags/ecommerce_etl_dag.py`)
- DAG `ecommerce_etl_dag`: `@daily`, `start_date=datetime(2026, 1, 1)`, `catchup=False`, `max_active_runs=1`, `retries=2`, `retry_delay=1m`.
- Dependency graph: `health_check >> [extract_bronze_api, extract_bronze_csv, extract_bronze_scraper] >> validate_quality_gate >> transform_and_load_gold >> audit_and_log_sla`.

### 3.7 Dashboard (`src/dashboard/app.py`)
- Four-screen Streamlit + Plotly app. Live mode queries Gold views, fact/dimension tables, Silver quarantine, and audit data. Offline mode retains demo fixtures. Live SQL errors surface instead of silently reverting to demo values.

---

## 4. Database Schema Summary (`sql/ddl/` & `sql/views/`)
- **Bronze**: `bronze.stg_api_products_raw`, `bronze.stg_customer_orders_raw`, `bronze.stg_scraped_prices_raw` (all `BIGSERIAL` PKs); known batch retries replace only that batch's rows.
- **Silver**: `silver.stg_quarantine_records` (`BIGSERIAL` PK, `raw_record_payload JSONB`).
- **Gold**:
  - `gold.dim_date` (`date_key INT PK`, `full_date DATE UNIQUE`)
  - `gold.dim_customer` (`customer_key SERIAL PK`, `customer_id VARCHAR(100) UNIQUE`)
  - `gold.dim_product` (`product_key SERIAL PK`, `UNIQUE (product_id, source_system)`)
  - `gold.fact_sales` (`sales_key BIGSERIAL PK`, FKs to `dim_customer`, `dim_product`, `dim_date` with `ON DELETE RESTRICT`, `UNIQUE (order_id, order_item_id)`, `CHECK (quantity > 0)`, `CHECK (unit_price >= 0)`, `CHECK (discount_amount >= 0)`, `CHECK (tax_amount >= 0)`, `CHECK (gross_revenue >= 0)`, `CHECK (net_revenue >= 0)`).
  - `gold.pipeline_execution_audit` (`audit_id SERIAL PK`, `status IN ('SUCCESS', 'FAILED', 'PARTIAL')`).
- **Views (`sql/views/01_analytical_views.sql`)**:
  - `gold.view_daily_sales_revenue`
  - `gold.view_customer_cohort_retention`
  - `gold.view_product_category_performance`
  - `gold.view_scraped_price_variance`

---

## 5. Current Inconsistencies and Verification Limits (2026-12-04)
1. **Large CSV processing remains critical**: the DAG re-reads the 5-million-row/435 MB orders file in multiple tasks and validates row-by-row. CSV extraction loads full files in memory and omits customer staging. F-04/F-11 remain open.
2. **View initialization is configured for fresh databases**: Compose mounts view SQL after DDL for new volume initialization. An existing database requires a non-destructive migration; no DB was available for verification.
3. **Dashboard schema/live-source defects have code fixes**: plots use `revenue_share_pct`; live KPIs query the warehouse. Churn is omitted because its definition is undocumented. Dashboard UI remains unverified.
4. **Known batch retries replace only matching `_batch_id` rows**: loader tests cover the delete/insert calls, but no PostgreSQL integration run was possible.
5. **The live API catalog may have fewer products than the 50-product fixture**; resolving those unmatched IDs remains open.
6. **Local Docker startup is blocked by host port 5432**: exact error is in `verification/startup-error.txt`. No Airflow UI, warehouse query, or browser screenshot was obtained.
7. **Airflow metadata and DW share one PostgreSQL database** in Compose; separation remains a design consideration.
8. **Flake8 style findings remain**; no broad reformat was applied.
