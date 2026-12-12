# Complete Technical Audit & Project Reconstruction (`summary.md`)

**Project:** E-Commerce Data Integration & Analytics Pipeline  
**Initiative:** Digital Egypt Pioneers Initiative (DEPI) — Data Engineering Track  
**Sponsoring Body / Partner:** Ministry of Communications and Information Technology (MCIT), Egypt • EYouth Learning Platform  
**Authors / Team:** Bola Gehad Sarofim & Mohammed Ali Abubaker  
**Repository:** `https://github.com/BolaGehad/Depi-Graduation-Project` (branch `main`, HEAD `5b0a04b`)  
**Audit Date:** 2026-12-12  

---

## Table of Contents

1. [Project Overview](#1-project-overview)
2. [Executive Technical Summary](#2-executive-technical-summary)
3. [Project Goals and Scope](#3-project-goals-and-scope)
4. [Technology Stack](#4-technology-stack)
5. [Complete Repository Structure](#5-complete-repository-structure)
6. [File-by-File Technical Inventory](#6-file-by-file-technical-inventory)
7. [Overall Architecture](#7-overall-architecture)
8. [Component Architecture](#8-component-architecture)
9. [End-to-End Data Flow](#9-end-to-end-data-flow)
10. [Data Sources and Ingestion](#10-data-sources-and-ingestion)
11. [Data Processing and Transformation](#11-data-processing-and-transformation)
12. [Database Architecture](#12-database-architecture)
13. [Data Warehouse Design](#13-data-warehouse-design)
14. [ETL/ELT Implementation](#14-etlelt-implementation)
15. [Streaming Architecture](#15-streaming-architecture)
16. [Kafka Implementation](#16-kafka-implementation)
17. [Spark Implementation](#17-spark-implementation)
18. [Airflow Orchestration](#18-airflow-orchestration)
19. [APIs and External Integrations](#19-apis-and-external-integrations)
20. [Docker and Infrastructure](#20-docker-and-infrastructure)
21. [Configuration and Environment](#21-configuration-and-environment)
22. [Detailed Implementation Logic](#22-detailed-implementation-logic)
23. [Development Timeline](#23-development-timeline)
24. [Git History and Changes](#24-git-history-and-changes)
25. [Commands and Execution Procedures](#25-commands-and-execution-procedures)
26. [Testing and Validation](#26-testing-and-validation)
27. [Verified Results and Metrics](#27-verified-results-and-metrics)
28. [Errors and Known Issues](#28-errors-and-known-issues)
29. [Security and Data Protection](#29-security-and-data-protection)
30. [Engineering Decisions and Rationale](#30-engineering-decisions-and-rationale)
31. [Current Implementation Status](#31-current-implementation-status)
32. [Incomplete and Future Work](#32-incomplete-and-future-work)
33. [Troubleshooting Guide](#33-troubleshooting-guide)
34. [Glossary of Project-Specific Terminology](#34-glossary-of-project-specific-terminology)
35. [Critical Technical Details for Project Discussion](#35-critical-technical-details-for-project-discussion)
36. [Evidence and Verification References](#36-evidence-and-verification-references)

---

## 1. Project Overview

The **E-Commerce Data Integration & Analytics Pipeline** is a containerized, batch/micro-batch data engineering platform built for the Digital Egypt Pioneers Initiative (DEPI) Data Engineering Capstone. It integrates multi-source e-commerce data—external REST API product catalogs, scraped competitor book pricing, and flat-file customer/order CSV exports—into a **Medallion Architecture** (`bronze` $\to$ `silver` $\to$ `gold`) hosted on **PostgreSQL 16**, orchestrated by **Apache Airflow 2.9.2** (`LocalExecutor`), and served through pre-computed SQL views and an interactive **Streamlit & Plotly** Business Intelligence (BI) portal.

---

## 2. Executive Technical Summary

- **Architecture Style:** Containerized 3-tier Medallion Data Warehouse (`bronze`, `silver`, `gold` schemas) with a Ralph Kimball Dimensional Star Schema in `gold`.
- **Orchestration:** Single Airflow DAG (`ecommerce_etl_dag` in `dags/ecommerce_etl_dag.py`) with 7 PythonOperator tasks (`health_check`, 3 parallel Bronze extractors, `validate_quality_gate`, `transform_and_load_gold`, `audit_and_log_sla` with `TriggerRule.ALL_DONE`).
- **Quality Governance:** Pydantic v2 boundary contracts (`RawCustomerContract`, `RawOrderContract`, `CleansedOrderContract`, `RawProductContract`) isolate invalid rows into `silver.stg_quarantine_records` (Dead-Letter Queue) and enforce a hard `< 90%` circuit breaker.
- **Serving & BI:** 4 Gold analytical SQL views (`gold.view_daily_sales_revenue`, `gold.view_customer_cohort_retention`, `gold.view_product_category_performance`, `gold.view_scraped_price_variance`) consumed by a 4-screen dark-theme Streamlit application (`src/dashboard/app.py`).
- **Verification Status:**
  - **GitHub Actions CI (`.github/workflows/ci-cd.yml`):** Verified `62 passed, 0 failed, 0 skipped` (`90%` coverage across `src/`, `0` `flake8` errors, live `postgres:16-alpine` service) on commit `5b0a04b`.
  - **Local Host Pytest:** Verified `61 passed, 1 skipped` (`94%` coverage across core ETL/utils modules; `test_airflow_dagbag_import_if_available` skips on host because `apache-airflow` is installed inside Docker, where `DagBag` passes).
  - **Live Runtime Note (2026-12-12):** After host reboot, Docker Desktop (`docker.sock`) and Streamlit (`8501`) are currently stopped and require `make up` and `make dashboard` to resume live services.

---

## 3. Project Goals and Scope

### Implemented Scope
1. Automated multi-source ingestion (REST API, BeautifulSoup web scraping, chunked CSV streaming).
2. Immutable Bronze raw landing (`bronze.stg_api_products_raw`, `bronze.stg_customer_orders_raw`, `bronze.stg_scraped_prices_raw`).
3. Pydantic contract validation and Silver Dead-Letter Queue (`silver.stg_quarantine_records`) with diagnostic error codes.
4. Bilingual (Arabic/English) text sanitization, Eastern Arabic numeral conversion (`٠١٢٣` $\to$ `0123`), PII masking (email/phone), and 14% Egyptian VAT calculation.
5. Kimball Star Schema (`gold.dim_customer`, `gold.dim_product`, `gold.dim_date`, `gold.fact_sales`) with idempotent `ON CONFLICT DO UPDATE` upserts.
6. Execution SLA auditing (`gold.pipeline_execution_audit`), 4 analytical SQL views, 4-screen Streamlit BI dashboard, CI/CD, 14 technical diagrams, 30-page/28-page academic SRS PDF, and 15-slide animated PowerPoint deck.

### Out of Scope / Not Implemented
- Real-time event streaming (Apache Kafka, Spark Structured Streaming).
- Cloud-managed deployment (AWS/GCP/Azure); the system targets 100% local Docker Compose reproducibility.

---

## 4. Technology Stack

| Layer | Technology | Version / Spec | Role in Project |
| :--- | :--- | :--- | :--- |
| Language | Python | `3.11` (Docker/CI), `3.12.4` (Host) | ETL modules, Airflow tasks, dashboard, tests, doc generators |
| Database / DW | PostgreSQL | `16-alpine` | Medallion schemas (`bronze`, `silver`, `gold`) + Airflow metadata DB |
| Orchestration | Apache Airflow | `2.9.2` (`LocalExecutor`) | DAG scheduling, retries, XComs, task logging |
| Validation | Pydantic / Pydantic-Settings | `2.7.4` / `2.2.1` | Row-level schema contracts and `.env` configuration |
| Data Processing | Pandas | `2.1.4` (Docker) / `2.2.2` (Local) | Chunked CSV reading, cleansing, star-schema transformation |
| DB Drivers | `psycopg2-binary`, SQLAlchemy | `2.9.9`, `>=1.4.36,<2.0.0` | `ThreadedConnectionPool`, bulk `execute_values`, dashboard queries |
| Ingestion | `requests`, `beautifulsoup4` | `2.31.0`/`2.32.3`, `4.12.3` | REST API client with backoff + HTML scraping |
| BI Dashboard | Streamlit, Plotly | `1.35.0` (CI) / `1.32.0` (Host), `5.22.0`+ | 4-screen interactive dark-mode analytics portal |
| Containerization | Docker & Docker Compose v2 | `postgres:16-alpine`, `apache/airflow:2.9.2-python3.11`, `dpage/pgadmin4:latest` | Multi-service local orchestration |
| Testing & Lint | `pytest`, `pytest-cov`, `flake8` | `8.2.2`/`7.4.4`, `5.0.0`/`7.1.0`, `>=7.0.0` | Automated unit/integration tests and PEP 8 checks |
| Docs & Deck | Pandoc, Puppeteer, `python-pptx`, `lxml` | `python-pptx 1.0.2` | Academic PDF compilation and animated `.pptx` generation |

---

## 5. Complete Repository Structure

Total observed at audit time: **270 directories** (including `logs/dag_id=ecommerce_etl_dag/...` and `logs/scheduler/...` runtime folders) and **377 files**.

```text
Depi Project/
├── .env / .env.example                 # Runtime environment variables (`.env` ignored in Git)
├── .dockerignore / .gitignore          # Container build & Git exclusion rules (`data/raw/*.csv` ignored)
├── .github/workflows/ci-cd.yml         # GitHub Actions CI (`flake8`, `compileall`, Postgres 16, `pytest`)
├── .streamlit/config.toml              # Streamlit dark theme configuration
├── AGENTS.md                           # Virtual 5-role team charter & operational standards
├── Dockerfile                          # Custom `apache/airflow:2.9.2-python3.11` non-root (`UID 50000`) image
├── Makefile                            # CLI shortcuts (`build`, `up`, `down`, `test`, `lint`, `dashboard`, `trigger-dag`)
├── PROJECT_STATE.md                    # Verified project state & scale notes
├── README.md                           # Formal repository overview, badges, runbook, screenshots
├── docker-compose.yml                  # 5-service stack (`postgres-warehouse`, `airflow-init`, `webserver`, `scheduler`, `pgadmin-ui`)
├── requirements.txt                    # Full host/dev Python dependencies
├── requirements-airflow.txt            # Pinned Airflow container runtime dependencies
├── dags/
│   └── ecommerce_etl_dag.py            # Production Airflow DAG (`ecommerce_etl_dag`, 7 tasks)
├── data/
│   ├── raw/                            # Local large synthetic CSVs (`customers.csv` 33M, `orders.csv` 435M; Git-ignored)
│   └── test/orders_small.csv           # 1,000-row tracked test/demo order dataset (90 KB)
├── docs/
│   ├── 01_planning/                    # Phase 1 deliverables (Proposal, Plan, Risks, KPIs, Literature, Requirements)
│   ├── 02_analysis_and_design/         # Phase 2 architecture, DB design, data flow, UI/UX, app integration, `chen_erd.dot`
│   ├── 03_testing_qa/                  # Phase 4 `TEST_PLAN.md` and `BUG_REPORTS.md`
│   ├── 04_final_reports/               # `TECHNICAL_REPORT.md`, `USER_MANUAL.md`, `PRESENTATION_SLIDES.md`, `VIDEO_DEMO_SCRIPT.md`, `DEPI_Capstone_Presentation.pptx`
│   ├── agent/                          # Audit logs (`REPORT.md`, `findings.md`, `understanding.md`, `open_questions.md`, `verification/`)
│   ├── assets/
│   │   ├── diagrams/                   # 14 rendered PNG architecture/UML/ERD/DFD/Gantt diagrams
│   │   ├── logos/                      # Official `depi_logo.png`, `eyouth_logo.svg`, `mcit_logo.png`
│   │   └── screenshots/                # 7 live Airflow & Streamlit PNG screenshots
│   ├── OFFICIAL_CAPSTONE_SRS_AND_ARCHITECTURE_DOCUMENT.md
│   └── DEPI_Capstone_System_Design_Specification.pdf
├── logs/                               # Airflow runtime task & scheduler logs (Git-ignored)
├── scripts/
│   ├── build_defense_presentation.py   # 15-slide animated `.pptx` generator (284 OOXML entrance animations)
│   ├── compile_academic_pdf.js         # Pandoc + Puppeteer formal PDF compiler
│   ├── generate_sample_data.py         # Streaming synthetic CSV/JSON generator (supports 5M orders / 250k customers)
│   └── render_local_diagrams.py        # Offline PlantUML/Mermaid diagram renderer
├── sql/
│   ├── ddl/                            # `01_bronze_staging.sql` .. `06_analytical_views.sql`
│   ├── queries/01_verification_queries.sql
│   └── views/01_analytical_views.sql
├── src/
│   ├── dashboard/app.py                # 4-screen Streamlit & Plotly BI application
│   ├── extraction/                     # `base.py`, `api_extractor.py`, `csv_extractor.py`, `scraper_extractor.py`
│   ├── loading/postgres_loader.py      # Bronze staging, Silver DLQ routing, Gold UPSERTs, SLA audit logging
│   ├── quality/                        # `contracts.py` (Pydantic) and `quality_gate.py`
│   ├── transformation/                 # `cleaner.py` and `star_transformer.py`
│   └── utils/                          # `config.py`, `db.py`, `logger.py`
└── tests/                              # 9 pytest modules + `conftest.py` + `fixtures/`
```

---

## 6. File-by-File Technical Inventory

| Path | Responsibility | Key Symbols | Status |
| :--- | :--- | :--- | :--- |
| `dags/ecommerce_etl_dag.py` | Orchestrates 7-task Medallion ETL DAG | `task_health_check`, `task_extract_api`, `task_extract_csv`, `task_extract_scraper`, `task_validate_quality_gate`, `task_transform_and_load_gold`, `task_audit_and_log_sla` | Implemented & Verified in Docker + CI |
| `src/utils/config.py` | Typed `.env` settings & effective DB URI | `Settings`, `get_settings()` | Implemented & Tested |
| `src/utils/db.py` | Thread-safe `ThreadedConnectionPool` manager | `DatabasePoolManager`, `get_db_connection()`, `get_db_cursor()` | Implemented & Tested |
| `src/utils/logger.py` | Colorized stdout logger compatible with Airflow | `_DynamicStdoutHandler`, `get_logger()` | Implemented & Tested |
| `src/extraction/base.py` | Abstract extractor interface & metrics | `BaseExtractor` | Implemented & Tested |
| `src/extraction/api_extractor.py` | REST API client + jittered backoff + fixture fallback | `RestApiExtractor` | Implemented & Tested (`94%` cov) |
| `src/extraction/csv_extractor.py` | Chunked CSV streaming generator | `CsvExtractor` | Implemented & Tested (`97%` cov) |
| `src/extraction/scraper_extractor.py` | BeautifulSoup scraper + rate limit + fallback | `WebScraperExtractor` | Implemented & Tested (`94%` cov) |
| `src/quality/contracts.py` | Pydantic validation models & error tagging | `RawCustomerContract`, `RawOrderContract`, `CleansedOrderContract`, `RawProductContract` | Implemented & Tested (`92%` cov) |
| `src/quality/quality_gate.py` | Row-level validation & FK referential check | `DataQualityGate` | Implemented & Tested (`96%` cov) |
| `src/transformation/cleaner.py` | Bilingual text/numeral normalization & PII masking | `DataCleaner` | Implemented & Tested (`96%` cov) |
| `src/transformation/star_transformer.py` | Builds `dim_date`, `dim_customer`, `dim_product`, `fact_sales` | `StarSchemaTransformer` | Implemented & Tested (`99%` cov) |
| `src/loading/postgres_loader.py` | Bronze stage, Silver DLQ, Gold `execute_values` UPSERT, SLA audit | `PostgresDataLoader` | Implemented & Tested (`95%` cov) |
| `src/dashboard/app.py` | 4-screen dark-theme Streamlit & Plotly BI portal | `get_db_engine()`, `load_*()`, `format_audit_summary()` | Implemented & Live-Verified (`74%` cov) |
| `scripts/build_defense_presentation.py` | Generates 15-slide `.pptx` with OOXML animations | `apply_transition()`, `apply_animations()`, `build_presentation()` | Implemented & Verified |
| `scripts/compile_academic_pdf.js` | Compiles SRS Markdown + logos + diagrams to PDF | Pandoc + Puppeteer script | Implemented & Verified (`28` pages) |
| `scripts/generate_sample_data.py` | Generates synthetic CSV/JSON datasets (up to 5M orders) | `generate_customers_streaming()`, `generate_orders_streaming()` | Implemented & Executed |
| `scripts/render_local_diagrams.py` | Renders PlantUML/Mermaid diagrams to PNG | `render_plantuml()`, `render_mermaid()`, `main()` | Implemented & Executed |

---

## 7. Overall Architecture

```mermaid
flowchart LR
    subgraph Sources ["Ingestion Sources"]
        API["FakeStore REST API<br/>(or mock_api_products.json)"]
        SCR["books.toscrape.com<br/>(BeautifulSoup)"]
        CSV["CSV Flat Files<br/>(customers.csv, orders_small.csv)"]
    end

    subgraph Bronze ["Bronze Schema (PostgreSQL 16)"]
        B1["bronze.stg_api_products_raw"]
        B2["bronze.stg_scraped_prices_raw"]
        B3["bronze.stg_customer_orders_raw"]
    end

    subgraph Silver ["Silver Quality & Quarantine"]
        QG["DataQualityGate<br/>(Pydantic Contracts)"]
        DLQ["silver.stg_quarantine_records<br/>(JSONB + Error Codes)"]
    end

    subgraph Gold ["Gold Star Schema & Audit"]
        DC["gold.dim_customer (250k)"]
        DP["gold.dim_product (50)"]
        DD["gold.dim_date (1,461)"]
        FS["gold.fact_sales"]
        AU["gold.pipeline_execution_audit"]
    end

    subgraph Serving ["Analytics & BI"]
        VW["4 Gold Analytical Views"]
        ST["Streamlit + Plotly Portal (:8501)"]
    end

    API --> B1
    SCR --> B2
    CSV --> B3
    B1 & B2 & B3 --> QG
    QG -- "Invalid Rows" --> DLQ
    QG -- "Valid Rows (>=90%)" --> DC & DP & DD
    DC & DP & DD --> FS
    FS --> AU
    FS --> VW --> ST
```

---

## 8. Component Architecture

- **Configuration & DB Pool (`src/utils/`):** `Settings` loads `.env` via `pydantic-settings` and resolves `effective_db_uri` (`POSTGRES_URI` in Docker vs `POSTGRES_LOCAL_URI` on host). `DatabasePoolManager` manages a thread-safe `psycopg2.pool.ThreadedConnectionPool`.
- **Extractors (`src/extraction/`):** All extractors inherit `BaseExtractor`, stamp `_batch_id` and `_ingested_at`, and log extraction counts.
- **Quality Gate (`src/quality/`):** `DataQualityGate.evaluate()` validates DataFrames row-by-row against Pydantic contracts, separating `(valid_df, quarantine_df)`.
- **Transformers (`src/transformation/`):** `DataCleaner` normalizes text/numerals and masks PII; `StarSchemaTransformer` builds dimension/fact DataFrames and computes `gross_revenue`, `discount_amount`, `tax_amount` (14% VAT), and `net_revenue`.
- **Loader (`src/loading/postgres_loader.py`):** `PostgresDataLoader` handles Bronze staging, Silver quarantine writes (with `replace_batch` flag to preserve multi-chunk batches), Gold `ON CONFLICT DO UPDATE` upserts, and SLA audit inserts.

---

## 9. End-to-End Data Flow

1. **Trigger:** Airflow triggers `ecommerce_etl_dag` (`@daily`, `catchup=False`, `max_active_runs=1`).
2. **Health Check:** `task_health_check` executes `SELECT 1;` and ensures `bronze`, `silver`, `gold` schemas exist.
3. **Parallel Bronze Extraction:**
   - `task_extract_api` $\to$ `bronze.stg_api_products_raw`
   - `task_extract_scraper` $\to$ `bronze.stg_scraped_prices_raw`
   - `task_extract_csv` streams customers & orders in `10,000`-row chunks $\to$ `bronze.stg_customer_orders_raw` (using `replace_batch=(chunk_idx == 0)`).
4. **Quality Gate:** `task_validate_quality_gate` validates `RawCustomerContract` and `RawOrderContract` across chunks, routing failures to `silver.stg_quarantine_records`. If overall pass rate `< 0.90`, raises `RuntimeError` (circuit breaker).
5. **Transform & Gold Load:** `task_transform_and_load_gold` builds `dim_date` (2024–2027), `dim_customer`, `dim_product`, resolves surrogate keys via `get_dimension_lookup()`, builds `fact_sales`, and upserts atomically.
6. **SLA Audit:** `task_audit_and_log_sla` (`TriggerRule.ALL_DONE`) writes metrics and `SUCCESS`/`FAILED` status to `gold.pipeline_execution_audit`.

---

## 10. Data Sources and Ingestion

- **FakeStore REST API (`API_BASE_URL=https://fakestoreapi.com`):** Extracted via `RestApiExtractor` with jittered exponential backoff (`API_MAX_RETRIES=5`, `API_TIMEOUT_SECONDS=15`) and offline fallback to `tests/fixtures/mock_api_products.json` (50 products).
- **Competitor Web Scraper (`SCRAPER_TARGET_URL=https://books.toscrape.com`):** Extracted via `WebScraperExtractor` using `BeautifulSoup` with `SCRAPER_RATE_LIMIT_DELAY=1.0`s and offline HTML fallback.
- **CSV Flat Files:**
  - `CSV_CUSTOMERS_PATH=data/raw/customers.csv` (`250,001` lines including header, `33M`).
  - `CSV_ORDERS_PATH=data/test/orders_small.csv` in `.env` (`1,001` lines including header, `90 KB`) for fast verification runs; `data/raw/orders.csv` (`5,000,001` lines, `435M`) exists locally on disk and is excluded from Git via `.gitignore`.

---

## 11. Data Processing and Transformation

- **Text & Numeral Normalization (`DataCleaner`):** Strips whitespace, normalizes Unicode, and maps Eastern Arabic digits (`٠١٢٣٤٥٦٧٨٩`) to ASCII (`0123456789`).
- **PII Masking (`DataCleaner.mask_pii`):** Masks customer email addresses and phone numbers before loading `gold.dim_customer`.
- **Financial Formulas (`StarSchemaTransformer.build_fact_sales`):**
  - `gross_revenue = quantity * unit_price`
  - `discount_amount = gross_revenue * discount_rate`
  - `taxable_amount = gross_revenue - discount_amount`
  - `tax_amount = taxable_amount * 0.14` (14% Egyptian VAT)
  - `net_revenue = taxable_amount + tax_amount`
- **Referential Integrity:** Rows with missing surrogate keys or negative `net_revenue` are rejected prior to Gold insertion.

---

## 12. Database Architecture

- **Engine:** PostgreSQL 16 (`postgres:16-alpine`), exposed on host port `5433` (`5433:5432` in `docker-compose.yml`).
- **Database Name:** `ecommerce_dw` (also hosts Airflow metadata tables).
- **Schemas & Tables:**
  - `bronze`: `stg_api_products_raw`, `stg_customer_orders_raw`, `stg_scraped_prices_raw`
  - `silver`: `stg_quarantine_records`
  - `gold`: `dim_date`, `dim_customer`, `dim_product`, `fact_sales`, `pipeline_execution_audit`
- **Indexes (`sql/ddl/04_indexes_and_optimizations.sql`):**
  - Fact FK B-Tree indexes: `idx_fact_sales_customer_key`, `idx_fact_sales_product_key`, `idx_fact_sales_date_key`
  - Composite covering indexes: `idx_fact_sales_date_product INCLUDE (net_revenue, quantity)`, `idx_fact_sales_date_customer INCLUDE (net_revenue)`
  - Partial indexes: `idx_dim_customer_active WHERE is_active = TRUE`, `idx_dim_product_available WHERE is_available = TRUE`

---

## 13. Data Warehouse Design

- **Model:** Ralph Kimball Star Schema.2
- **Fact Grain:** One row per order line item (`(order_id, order_item_id)` natural unique key in `gold.fact_sales`).
- **Surrogate Keys:** `sales_key` (`BIGSERIAL`), `customer_key`, `product_key`, `date_key` (`YYYYMMDD` integer).
- **Analytical Views (`sql/views/01_analytical_views.sql` & `sql/ddl/06_analytical_views.sql`):**
  1. `gold.view_daily_sales_revenue`
  2. `gold.view_customer_cohort_retention` (Window Functions for 30/60/90-day retention)
  3. `gold.view_product_category_performance`
  4. `gold.view_scraped_price_variance` (`CROSS JOIN LATERAL` latest scraped benchmark)

---

## 14. ETL/ELT Implementation

Implemented as a Python modular ETL (`src/extraction/`, `src/quality/`, `src/transformation/`, `src/loading/`) orchestrated by Airflow (`dags/ecommerce_etl_dag.py`). Multi-chunk CSV ingestion uses `replace_batch=True` on chunk `0` and `replace_batch=False` on subsequent chunks so prior chunks sharing the same `_batch_id` are preserved in Bronze and Silver DLQ.

---

## 15. Streaming Architecture

**NOT IMPLEMENTED / NOT APPLICABLE.**  
This project uses scheduled micro-batch/chunked ETL via Apache Airflow (`@daily`) and Pandas chunk generators (`chunksize=10000`). No real-time streaming engine exists in the codebase.

---

## 16. Kafka Implementation

**NOT IMPLEMENTED / NOT APPLICABLE.**  
No Apache Kafka, KRaft, brokers, topics, producers, or consumers exist in this repository.

---

## 17. Spark Implementation

**NOT IMPLEMENTED / NOT APPLICABLE.**  
No Apache Spark, PySpark, or Spark Structured Streaming jobs exist in this repository. All transformations execute in Python/Pandas and PostgreSQL SQL.

---

## 18. Airflow Orchestration

- **DAG ID:** `ecommerce_etl_dag` (`dags/ecommerce_etl_dag.py`)
- **Schedule:** `@daily`, `start_date=datetime(2026, 10, 1, tzinfo=timezone.utc)`, `catchup=False`, `max_active_runs=1`.
- **Default Args:** `retries=2`, `retry_delay=timedelta(minutes=1)`, `depends_on_past=False`.

```mermaid
flowchart LR
    HC["health_check"] --> API["extract_bronze_api"]
    HC --> CSV["extract_bronze_csv"]
    HC --> SCR["extract_bronze_scraper"]
    API & CSV & SCR --> QG["validate_quality_gate"]
    QG --> GOLD["transform_and_load_gold"]
    GOLD --> SLA["audit_and_log_sla (ALL_DONE)"]
```

---

## 19. APIs and External Integrations

- **FakeStore API (`https://fakestoreapi.com`):** Product catalog JSON feed; falls back to `tests/fixtures/mock_api_products.json` if unreachable.
- **Books to Scrape (`https://books.toscrape.com`):** Scraped product titles/prices; falls back to embedded HTML sample if unreachable.
- **GitHub Actions & `gh` CLI:** Automated CI/CD on `BolaGehad/Depi-Graduation-Project`.

---

## 20. Docker and Infrastructure

Defined in `docker-compose.yml` and `Dockerfile` (`apache/airflow:2.9.2-python3.11`, non-root `UID 50000`):
- `postgres-warehouse` (`postgres:16-alpine`, port `5433:5432`, volume `docker_postgres_data`, mounts `./sql/ddl` to `/docker-entrypoint-initdb.d`)
- `airflow-init` (runs `airflow db migrate` and creates admin user)
- `airflow-webserver` (port `8080:8080`, clears stale `/opt/airflow/airflow-webserver.pid` before startup)
- `airflow-scheduler` (runs `airflow scheduler`)
- `pgadmin-ui` (`dpage/pgadmin4:latest`, port `5050:80`)
- Network: `ecommerce_network` (`bridge`).

---

## 21. Configuration and Environment

Environment variables are defined in `.env.example` (template) and `.env` (local, Git-ignored).  
Key variables (all secret values redacted):
- Airflow: `AIRFLOW_UID`, `AIRFLOW_GID`, `AIRFLOW__CORE__FERNET_KEY=<REDACTED>`, `AIRFLOW__WEBSERVER__SECRET_KEY=<REDACTED>`, `AIRFLOW__DATABASE__SQL_ALCHEMY_CONN=<REDACTED>`
- PostgreSQL: `POSTGRES_HOST`, `POSTGRES_PORT` (`5433`), `POSTGRES_DB` (`ecommerce_dw`), `POSTGRES_USER=<REDACTED>`, `POSTGRES_PASSWORD=<REDACTED>`, `POSTGRES_URI=<REDACTED>`, `POSTGRES_LOCAL_URI=<REDACTED>`
- Ingestion: `API_BASE_URL`, `API_TIMEOUT_SECONDS`, `API_MAX_RETRIES`, `SCRAPER_TARGET_URL`, `SCRAPER_RATE_LIMIT_DELAY`, `CSV_CHUNK_SIZE` (`10000`), `CSV_CUSTOMERS_PATH`, `CSV_ORDERS_PATH`
- pgAdmin: `PGADMIN_DEFAULT_EMAIL=<REDACTED>`, `PGADMIN_DEFAULT_PASSWORD=<REDACTED>`, `PGADMIN_PORT` (`5050`).

---

## 22. Detailed Implementation Logic

- **Multi-Chunk DLQ Preservation (`src/loading/postgres_loader.py`):** `stage_raw_data(..., replace_batch: bool = True)` and `route_to_quarantine(..., replace_batch: bool = True)` delete existing rows for `_batch_id` only when `replace_batch=True` (chunk `0`), preventing subsequent chunks in the same DAG run from erasing earlier chunks.
- **Airflow Task Log Visibility (`src/utils/logger.py`):** `_DynamicStdoutHandler` resolves `sys.stdout` dynamically at emit time so module-level loggers write into Airflow's redirected task logs.
- **Dashboard Live Query Error Handling (`src/dashboard/app.py`):** Live SQL loaders wrap `pd.read_sql` in `try/except Exception as exc: raise RuntimeError(...) from exc`, and `format_audit_summary` safely handles empty audit DataFrames.

---

## 23. Development Timeline

Reconstructed from verified Git commit history (`git log --date=short`):
- **2026-10-09 (Phases 1–4 Initial Delivery):** `1ea1961` $\to$ `93e7229` — Planning docs, Phase 2 analysis/DDL/diagrams, Phase 3 ETL + Airflow + Docker, Phase 4 initial tests, dashboard, and reports.
- **2026-12-06 (Hardening, Live Verification & CI/CD):** `6aa845e` $\to$ `45c49eb` — Contract hardening, multi-chunk DLQ fix, logger fix, Dashboard Screen 4 fix & dark theme, test suite expansion (`62` tests), live Airflow/PostgreSQL/Streamlit verification, screenshots, GitHub Actions CI setup (`postgres:16-alpine` + `pyarrow==16.1.0`).
- **2026-12-08 (Formal Branding & Print-Grade PDF):** `95f0e7f` $\to$ `c482376` — Official DEPI/eYouth/MCIT logos, formal `README.md` badges, print-grade SRS PDF with each `SECTION` starting on a new page.
- **2026-12-09 (Animated Defense Deck):** `5b0a04b` — Added 15-slide animated `DEPI_Capstone_Presentation.pptx` and co-author attribution (`Mohammed Ali Abubaker`).

---

## 24. Git History and Changes

- **Total Commits on `main`:** `17` (`1ea1961` .. `5b0a04b`), synced with `origin/main`.
- **Large Blob Cleanup:** `data/raw/*.csv` (`33M` & `435M`) are ignored in `.gitignore` and excluded from Git history (largest blob in Git history is `3.95 MB`).
- **Untracked Local Files (`git status --short`):**
  - `docs/DEPI_Capstone_Full_Formal_Specification.pdf` (legacy Nov 13 draft)
  - `docs/DEPI_Capstone_Graduation_Dossier_Formal.pdf` (legacy Nov 13 draft)
  - `docs/04_final_reports/.~lock.DEPI_Capstone_Presentation.pptx#` (LibreOffice lock file)

---

## 25. Commands and Execution Procedures

All commands execute from repository root (`/home/panpo/Projects/Depi Project`):

| Action | Command | Prerequisites | Verified |
| :--- | :--- | :--- | :--- |
| Build Docker image | `make build` (`docker compose build`) | Docker Engine | Verified |
| Start stack | `make up` (`docker compose up -d`) | `.env`, Docker | Verified |
| Check containers | `make ps` (`docker compose ps`) | Docker running | Verified |
| Trigger DAG | `make trigger-dag` | Healthy Airflow + Postgres | Verified |
| Launch BI Dashboard | `make dashboard` | Python env + Postgres `:5433` | Verified |
| Run unit/integration tests | `PYTHONPATH=. pytest -v --cov=src/extraction --cov=src/transformation --cov=src/quality --cov=src/loading --cov=src/utils --cov-report=term-missing tests/ --disable-warnings` | Python 3.11+ | Verified (`61 passed, 1 skipped`) |
| Run linter | `flake8 src/ tests/ dags/ scripts/ --max-line-length=100 --ignore=E203,W503` | `flake8` | Verified (`0` errors) |
| Verify DW SQL | `docker exec -i postgres-warehouse psql -U airflow -d ecommerce_dw < sql/queries/01_verification_queries.sql` | Healthy Postgres | Verified |
| Rebuild PDF | `node scripts/compile_academic_pdf.js` | Pandoc, Puppeteer, Chrome | Verified |
| Rebuild PPTX | `python3 scripts/build_defense_presentation.py` | `python-pptx`, `lxml`, `Pillow` | Verified |

---

## 26. Testing and Validation

| Test Module | Scope | Latest Local Status | Latest CI Status (`5b0a04b`) | Evidence |
| :--- | :--- | :--- | :--- | :--- |
| `tests/test_dag.py` | DAG syntax, `DagBag`, 7 task callables | `6 PASSED, 1 SKIPPED` (`DagBag` skipped on host) | `7 PASSED` (`0` skipped) | Verified via `pytest` & CI |
| `tests/test_dashboard.py` | Offline/live loaders, error handling, `format_audit_summary` | `4 PASSED` | `4 PASSED` | Verified via `pytest` & CI |
| `tests/test_edge_cases_and_contracts.py` | Exhaustive contracts, DB pool lifecycle, multi-chunk SLA | `7 PASSED` | `7 PASSED` | Verified via `pytest` & CI |
| `tests/test_extraction.py` | API backoff/fallback, CSV chunks, BeautifulSoup scraper | `8 PASSED` | `8 PASSED` | Verified via `pytest` & CI |
| `tests/test_integration_postgres.py` | E2E pipeline & idempotency on `ecommerce_dw_test` | `1 PASSED` | `1 PASSED` | Verified via `pytest` & CI |
| `tests/test_loading.py` | Bronze staging, DLQ `replace_batch`, Gold UPSERTs, audit | `9 PASSED` | `9 PASSED` | Verified via `pytest` & CI |
| `tests/test_quality.py` | Pydantic contracts, bilingual data, referential checks | `9 PASSED` | `9 PASSED` | Verified via `pytest` & CI |
| `tests/test_transformation.py` | PII masking, Eastern numerals, VAT math, orphan rejection | `13 PASSED` | `13 PASSED` | Verified via `pytest` & CI |
| `tests/test_utils.py` | Settings, logger idempotency, DB pool URI switching | `4 PASSED` | `4 PASSED` | Verified via `pytest` & CI |

---

## 27. Verified Results and Metrics

- **GitHub Actions CI (Run `48308948004`, commit `5b0a04b`):** `62 passed, 0 failed, 0 skipped`, `90%` statement coverage across all of `src/` (`1124` statements), `0` `flake8` errors.
- **Local Pytest (after `tests/test_dag.py` / `app.py` updates):** `61 passed, 1 skipped`, `94%` coverage across core ETL/utils modules (`925` statements).
- **Live Airflow Execution (`manual__2026-12-06T18:32:43.369266+00:00`):** `7/7` tasks `success` in `00:02:43` (`161.91s`), `97.44%` pass rate, `6,429` quarantined rows (`6,392` customer + `37` order), `963` rows loaded to `gold.fact_sales`, `audit_id=4` (`SUCCESS`).
- **PostgreSQL DW Integrity (`sql/queries/01_verification_queries.sql`):** `gold.dim_customer = 250,000`, `gold.dim_product = 50`, `gold.dim_date = 1,461`, `gold.fact_sales = 963`, `silver.stg_quarantine_records = 13,080` (across multiple runs), `0` negative/zero violations, `0` orphan keys, `0` duplicates, `0` VAT mismatches.

---

## 28. Errors and Known Issues

1. **Row-by-Row Validation Bottleneck:** `DataQualityGate.evaluate()` and `PostgresDataLoader` iterate chunks using `iterrows()`. On the full 5M-row `data/raw/orders.csv`, execution is significantly slower than vectorized validation or PostgreSQL `COPY`. *(Documented in `docs/agent/REPORT.md` and `PROJECT_STATE.md`.)*
2. **Legacy Untracked Draft PDFs:** `docs/DEPI_Capstone_Full_Formal_Specification.pdf` and `docs/DEPI_Capstone_Graduation_Dossier_Formal.pdf` (from Nov 13) remain untracked on local disk.
3. **Host Reboot State (2026-12-12):** Docker Desktop and Streamlit (`8501`) are currently stopped following system restarts and must be started before live demos.
4. **Live API vs Fixture Count:** `fakestoreapi.com` returns 20 live items vs 50 items in `tests/fixtures/mock_api_products.json`.

---

## 29. Security and Data Protection

- **Secrets Isolation:** `.env`, `logs/`, and `data/raw/*.csv` are excluded in `.gitignore`. Only `.env.example` with local development placeholders is tracked.
- **Container Hardening:** Airflow containers run as non-root `UID 50000` (`user: "${AIRFLOW_UID:-50000}:0"`).
- **PII Protection:** `DataCleaner.mask_pii()` masks customer emails and phone numbers before persistence into `gold.dim_customer`.

---

## 30. Engineering Decisions and Rationale

| Decision | Rationale | Evidence Classification |
| :--- | :--- | :--- |
| Medallion (`bronze` $\to$ `silver` $\to$ `gold`) + Kimball Star Schema | Isolates raw payloads, quarantines dirty rows without data loss, and accelerates BI queries via conformed dimensions | Explicitly documented (`SYSTEM_ARCHITECTURE.md`, `DATABASE_DESIGN.md`) |
| PostgreSQL port `5433` on host | Avoids conflict with pre-existing local PostgreSQL listeners on `5432` | Explicitly documented (`PROJECT_STATE.md`) |
| `orders_small.csv` (`1,000` rows) default in `.env` | Keeps live Airflow verification runs under 3 minutes while preserving 5M-row capability on disk | Explicitly documented (`docs/agent/REPORT.md`, `.env`) |
| Separate `requirements-airflow.txt` | Prevents `pandas`/`numpy`/`pyarrow` dependency conflicts inside `apache/airflow:2.9.2` | Strongly supported by `Dockerfile` & `.github/workflows/ci-cd.yml` |

---

## 31. Current Implementation Status

- **Implemented & Verified:** Core ETL (`src/extraction`, `src/quality`, `src/transformation`, `src/loading`, `src/utils`), Airflow DAG (`dags/ecommerce_etl_dag.py`), PostgreSQL DDLs & 4 views (`sql/`), Streamlit BI Dashboard (`src/dashboard/app.py`), GitHub Actions CI/CD, 14 diagrams, 7 screenshots, formal SRS PDF (`28` pages), and animated 15-slide PPTX (`284` animations).
- **Not Implemented:** Kafka, Spark, real-time streaming, cloud deployment.
- **Runtime Dependency:** Live UI/DB endpoints (`8080`, `8501`, `5050`, `5433`) require Docker Desktop + `make up` + `make dashboard` after system reboot.

---

## 32. Incomplete and Future Work

1. Replace `iterrows()` in `DataQualityGate` and `PostgresDataLoader` with vectorized Pydantic/Pandas validation and PostgreSQL `COPY` for high-throughput 5M-row runs.
2. Add optional automated email/Slack alerting hooks on `FAILED`/`WARNING` SLA status in `task_audit_and_log_sla`.
3. Remove local legacy draft PDFs (`docs/DEPI_Capstone_Full_Formal_Specification.pdf`, `docs/DEPI_Capstone_Graduation_Dossier_Formal.pdf`) and `.~lock.DEPI_Capstone_Presentation.pptx#` if no longer needed.

---

## 33. Troubleshooting Guide

- **Docker API connection refused (`docker.sock`):** Start Docker Desktop, then run `make up`.
- **Streamlit `8501` unreachable:** Run `make dashboard` from project root after `postgres-warehouse` is healthy.
- **Airflow webserver PID lock:** Handled automatically in `docker-compose.yml` (`rm -f /opt/airflow/airflow-webserver.pid && exec /entrypoint airflow webserver`).
- **Port `5433` connection error on host:** Ensure `POSTGRES_LOCAL_URI` in `.env` targets `localhost:5433` and `postgres-warehouse` is `healthy`.

---

## 34. Glossary of Project-Specific Terminology

- **Medallion Architecture:** Progressive data refinement across `bronze` (raw), `silver` (validated/quarantined), and `gold` (analytical star schema).
- **DLQ (Dead-Letter Queue):** `silver.stg_quarantine_records`, storing malformed records with raw `JSONB` payloads and diagnostic error codes.
- **Circuit Breaker:** Quality gate rule aborting Gold load when batch pass rate drops below `90.0%`.
- **Idempotent UPSERT:** `INSERT ... ON CONFLICT DO UPDATE` preventing duplicate records on DAG retries or re-runs.

---

## 35. Critical Technical Details for Project Discussion

- **5M-Row Dataset:** `data/raw/orders.csv` (`5,000,001` lines, `435M`) and `data/raw/customers.csv` (`250,001` lines, `33M`) exist locally; `.env` uses `orders_small.csv` (`1,000` rows) + full `customers.csv` (`250,000` rows) for fast ~2m 43s demos.
- **Test Counts:** Always distinguish local (`61 passed, 1 skipped` because Airflow is inside Docker) from GitHub Actions CI (`62 passed, 0 skipped` with live `postgres:16-alpine` + Airflow `DagBag`).
- **Team Attribution:** `Bola Gehad Sarofim` & `Mohammed Ali Abubaker`.

---

## 36. Evidence and Verification References

- Repository & CI: `https://github.com/BolaGehad/Depi-Graduation-Project` (run `48308948004`, commit `5b0a04b`)
- Audit & State Docs: `PROJECT_STATE.md`, `docs/agent/REPORT.md`, `docs/agent/findings.md`
- Formal Deliverables: `docs/DEPI_Capstone_System_Design_Specification.pdf`, `docs/04_final_reports/DEPI_Capstone_Presentation.pptx`
- Live Evidence Assets: `docs/assets/screenshots/01_*.png` .. `07_*.png`
