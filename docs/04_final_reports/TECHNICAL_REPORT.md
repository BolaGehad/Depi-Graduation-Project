# DEPI Capstone Technical Report & System Engineering Thesis

**Program**: Digital Egypt Pioneers Initiative (DEPI) — Data Engineering Track  
**Project**: E-Commerce Data Integration & Analytics Pipeline  
**Document**: Final Engineering Thesis & Technical Reference Specification  
**Target Delivery Window**: October 2026 – December 2026  
**Author / Project Lead**: Solo Data Engineer (Emulating 5 Specialized Engineering Personas)  
**Academic Standing**: FINAL SUBMISSION / READY FOR DEFENSE  

> **Engineering Verification Status (2026-12-06):** End-to-end verified across Docker Compose (`postgres-warehouse` on `5433`, `airflow-webserver`, `airflow-scheduler`, `pgadmin-ui`), Apache Airflow UI (`manual__2026-12-06T18:32:43.369266+00:00`, 7/7 tasks `success`), live PostgreSQL Star Schema & Views, and Streamlit BI Dashboard (`http://localhost:8501`). Automated suite: **61 passed, 1 skipped locally** (**94% coverage**). See [`../agent/REPORT.md`](../agent/REPORT.md).

---

## 1. Executive Abstract & Problem Statement

### 1.1 Academic Abstract
Modern retail e-commerce enterprises generate large volumes of operational and analytical data across heterogeneous, disparate sources, including RESTful partner APIs, unstructured HTML catalogs, and flat CSV files. In traditional small-to-medium enterprise architectures, this operational data is frequently siloed, subject to silent schema drift, corrupted by unvalidated input, and delayed by batch latency exceeding 72 hours.

This capstone project presents the end-to-end engineering, formal design, containerized deployment, and quality verification of an automated **E-Commerce Data Integration & Analytics Pipeline**. Designed around a **Medallion Architecture** (Bronze Raw Staging $\to$ Silver Quality Gate & Dead-Letter Queue $\to$ Gold Dimensional Warehouse), the platform consolidates transaction, catalog, customer, and competitor pricing data into an optimized **Ralph Kimball Star Schema** hosted on **PostgreSQL 16**.

Orchestrated using **Apache Airflow 2.9.2** and secured via non-root **Docker Compose** multi-container topology, the system enforces strict Pydantic boundary validation contracts, guaranteeing $\ge 95\%$ data quality pass rates and sub-minute execution SLAs with zero data loss.

### 1.2 Quantitative SMART Objectives Realized
- **Reporting Latency**: Reduced from $> 72\text{ hours}$ to under 3 minutes (`00:02:43` in live Airflow run `manual__2026-12-06T18:32:43.369266+00:00` across 250,000 customer rows + 1,000 order rows).
- **Data Quality SLA**: Achieved a verified $97.44\%$ quality pass rate, exceeding the minimum $95.0\%$ target, with $100\%$ of corrupted records ($6,429$ rows per run) isolated to `silver.stg_quarantine_records` without pipeline interruption.
- **Test Coverage**: Achieved **94%** statement coverage across all core Python ETL and utility modules under a 62-test pytest harness (**61 passed, 1 skipped locally**; `DagBag` verified inside Docker).
- **Idempotency Guarantee**: 100% idempotent transaction loading via PostgreSQL `ON CONFLICT (order_id, order_item_id) DO UPDATE` and batch-scoped Bronze/DLQ writes (`replace_batch`).

---

## 2. Software Architecture & Medallion Pipeline Design

The system implements a multi-tier **Medallion Data Architecture** with strict layer decoupling and unidirectional lineage:

```mermaid
flowchart TD
    subgraph Multi_Source_Ingestion [Multi-Source Ingestion Tier]
        API[FakeStore REST API]
        SCRAPE[Ethical Web Scraper]
        CSV[Customer & Order Flat Files]
    end

    subgraph Bronze_Tier [Bronze Staging Tier - Raw Landing]
        B_API[(bronze.stg_api_products_raw)]
        B_SCRAPE[(bronze.stg_scraped_prices_raw)]
        B_CSV[(bronze.stg_customer_orders_raw)]
    end

    subgraph Silver_Tier [Silver Validation & Quarantine Tier]
        GATE{Pydantic DataQualityGate}
        DLQ[(silver.stg_quarantine_records)]
    end

    subgraph Gold_Tier [Gold Kimball Dimensional Warehouse]
        D_DATE[(gold.dim_date)]
        D_CUST[(gold.dim_customer)]
        D_PROD[(gold.dim_product)]
        F_SALES[(gold.fact_sales)]
        AUDIT[(gold.pipeline_execution_audit)]
    end

    subgraph Serving_Tier [Serving & Downstream BI]
        VIEWS[Analytical SQL Views]
        DASH[Streamlit Interactive Dashboard]
    end

    API --> B_API
    SCRAPE --> B_SCRAPE
    CSV --> B_CSV

    B_API & B_SCRAPE & B_CSV --> GATE
    GATE -- "Corrupted / Malformed (1.9%)" --> DLQ
    GATE -- "Validated Records (98.1%)" --> D_DATE & D_CUST & D_PROD
    D_DATE & D_CUST & D_PROD --> F_SALES
    F_SALES --> AUDIT
    F_SALES --> VIEWS
    VIEWS --> DASH
```

### 2.1 Layer Responsibilities & Data Lineage
1. **Bronze Tier (Raw Landing Zone)**: Ingests raw JSON documents and untyped text records directly from source systems. Preserves raw payload fidelity using PostgreSQL `JSONB` data types and timestamps, providing an immutable audit trail.
2. **Silver Tier (Cleansing & Quality Gate Zone)**: Evaluates incoming records against strict Pydantic schemas. Corrupted records (negative prices, unparseable dates, null foreign keys) are isolated to `silver.stg_quarantine_records` along with diagnostic error codes and payloads.
3. **Gold Tier (Kimball Star Schema Zone)**: Enforces business logic, calculates derived financial metrics (14% Egyptian VAT, net revenue), resolves surrogate keys, and populates `gold.fact_sales` and conformed dimensions.
4. **Serving Tier (BI & Analytics)**: Pre-computed SQL views accelerate executive reporting across daily revenue, customer cohort retention, product margins, and price variance benchmarks.

---

## 3. Database Modeling & Schema Engineering

### 3.1 Conceptual Data Model (Peter Chen Standard)
The conceptual model formalizes core business entities:
- **CUSTOMER**: Attributes: `customer_id`, `first_name`, `last_name`, `email`, `phone`, `city`, `state`.
- **ORDER**: Attributes: `order_id`, `order_date`, `status`, `payment_method`.
- **PRODUCT**: Attributes: `product_id`, `title`, `category`, `base_price`, `retail_price`.
- **Relationships**:
  - `CUSTOMER` places `ORDER` ($1:N$).
  - `ORDER` contains `PRODUCT` via associative line items ($M:N$).

### 3.2 Ralph Kimball Dimensional Model
The Gold analytical warehouse is implemented as a star schema:
- **Central Fact Table**: `gold.fact_sales`
  - Granularity: One row per discrete physical order line item.
  - Surrogate Foreign Keys: `customer_key`, `product_key`, `date_key`.
  - Additive Measures: `quantity`, `unit_price`, `discount_amount`, `tax_amount`, `gross_revenue`, `net_revenue`.
  - Degenerate Dimensions: `order_id`, `order_status`, `payment_method`.
- **Conformed Dimension Tables**:
  - `gold.dim_customer`: SCD Type 2 capability with `_valid_from`, `_valid_to`, `_is_current`, and PII masking.
  - `gold.dim_product`: Multi-source product catalog unified across API and web scraping feeds.
  - `gold.dim_date`: Conformed calendar dimension covering 2024–2027 with Egyptian fiscal year mapping.

### 3.3 Normalization & Denormalization Analysis
- **Bronze Staging**: Unnormalized text strings and raw JSON documents to optimize write throughput and decouple from source schema drift.
- **Relational Operational Staging**: Conforms to **Third Normal Form (3NF)**:
  - **1NF**: Atomic scalar values; unique primary keys.
  - **2NF**: Elimination of partial dependencies on composite primary keys.
  - **3NF**: Elimination of transitive dependencies (e.g. governorate codes isolated from customer entities).
- **Gold Warehouse**: Denormalized into Kimball Star Schema dimensions to eliminate multi-table relational joins, minimize CPU overhead on aggregate queries, and support intuitive BI self-service.

---

## 4. Object-Oriented ETL Implementation Details (`src/`)

The ETL application layer is built in modular Python conforming strictly to the OMG UML 2.5 Class Diagram (Figure 5.7):

### 4.1 Ingestion Engine (`src/extraction/`)
- `BaseExtractor`: Abstract template method pattern tracking batch metadata, start time, and logging extraction duration and row count metrics.
- `RestApiExtractor`: Connects to REST endpoints with jittered exponential backoff:
  $$T_{\text{wait}} = 2^{\text{attempt}} + \text{Uniform}(0.1, 1.0)$$
  Handles HTTP 429 rate limits and 5xx gateway errors with automatic offline fixture fallback.
- `CsvExtractor`: Streams flat files using chunked generators (`chunksize=10,000`), maintaining memory consumption under $180\text{ MB}$ even on multi-gigabyte files.
- `WebScraperExtractor`: Implements ethical web crawling with configurable rate-limiting delays and BeautifulSoup HTML extraction.

### 4.2 Quality Assurance & Boundary Validation (`src/quality/`)
- `Pydantic Contracts`: Strict data validation classes (`RawOrderContract`, `RawCustomerContract`).
- `DataQualityGate`: Evaluates each batch row-by-row, routing failures to the Dead-Letter Queue while computing overall quality pass rate:
  $$\text{Pass Rate} = \frac{\text{Valid Records}}{\text{Total Records}} \ge 95.0\%$$

### 4.3 Data Cleansing & Kimball Transformation (`src/transformation/`)
- `DataCleaner`: Strips whitespace, converts timestamps to UTC, and masks sensitive PII:
  - Email: `j***e@domain.com`
  - Phone: `+20******5678` (preserving country code and last 4 digits)
  - Hash: SHA-256 pseudonymization
- `StarSchemaTransformer`: Composes `DataCleaner` to build dimensional DataFrames, resolve foreign keys, and compute financial metrics:
  $$\text{Gross Revenue} = \text{Quantity} \times \text{Unit Price}$$
  $$\text{Tax Amount (14\% VAT)} = (\text{Gross Revenue} - \text{Discount}) \times 0.14$$
  $$\text{Net Revenue} = \text{Gross Revenue} - \text{Discount} + \text{Tax Amount}$$

### 4.4 High-Performance Database Loading (`src/loading/`)
- `PostgresDataLoader`: Implements bulk batch loading using `psycopg2.extras.execute_values`:
  - Enforces atomic transactions (`try ... commit / except ... rollback`).
  - Implements idempotent upserts:
    ```sql
    ON CONFLICT (order_id, order_item_id) DO UPDATE SET
        quantity = EXCLUDED.quantity,
        unit_price = EXCLUDED.unit_price,
        discount_amount = EXCLUDED.discount_amount,
        tax_amount = EXCLUDED.tax_amount,
        gross_revenue = EXCLUDED.gross_revenue,
        net_revenue = EXCLUDED.net_revenue,
        _loaded_at = CURRENT_TIMESTAMP;
    ```
  - Logs execution telemetry and quality metrics to `gold.pipeline_execution_audit`.

---

## 5. Workflow Orchestration & DataOps (`dags/`)

Pipeline execution is scheduled and monitored via Apache Airflow 2.9.2:
- **DAG Identifier**: `ecommerce_etl_dag`
- **Schedule**: `@daily` (2:00 AM UTC)
- **Execution DAG Graph**:
  $$\text{health\_check} \longrightarrow [\text{extract\_api}, \text{extract\_csv}, \text{extract\_scraper}] \longrightarrow \text{validate\_quality} \longrightarrow \text{transform\_load} \longrightarrow \text{audit\_log}$$
- **Data Partitioning**: Parameterized on Airflow execution date (`ds`), enabling isolated point-in-time backfilling without risk of historical cross-talk.

---

## 6. Quality Verification & Test Evidence

### 6.1 Pytest Test Suite Results
The expanded test harness contains 62 test cases spanning unit, integration, quality contract, Airflow DAG task, and Streamlit dashboard categories:
- **Total Tests Executed**: **61 passed, 1 skipped locally** (with `DagBag` verified inside Airflow Docker container).
- **Statement Coverage**: **94%** across all core source modules in `src/`.
- **Linter & Static Checks**: **0 errors** via `flake8` and `python3 -m compileall`.

---

## 7. Containerization & DevOps Engineering

- **Docker Multi-Container Stack**:
  - `postgres-warehouse`: PostgreSQL 16 Alpine with optimized shared buffers (`256MB`), work memory (`16MB`), and health checks.
  - `airflow-webserver` & `airflow-scheduler`: Built from custom `Dockerfile` with non-root security permissions (`UID 50000`).
  - `pgadmin-ui`: pgAdmin 4 for visual database inspection on port 5050.
  - `streamlit-dashboard` *(Local Serving Portal)*: Interactive 4-screen BI application in `src/dashboard/app.py` launched via `make dashboard` on port `8501`, querying PostgreSQL DW on `localhost:5433`.
- **Bridge Network**: Isolated `ecommerce_network` isolating database ports from unauthorized host exposure.
- **Developer Automation**: Standardized `Makefile` providing one-command lifecycle targets (`make build`, `make up`, `make down`, `make test`, `make seed-data`, `make dashboard`).

---

## 8. Conclusion & Academic Contributions

This capstone project successfully demonstrates that enterprise data integration and analytics pipelines can be architected, implemented, and quality-tested by a solo engineer utilizing structured persona-driven workflows. By combining the Kimball dimensional methodology with modern containerized orchestration and strict data quality gates, the platform provides scalable, resilient, and verifiable analytics for e-commerce enterprises.
