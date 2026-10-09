# E-Commerce Data Integration & Analytics Pipeline

> **Digital Egypt Pioneers Initiative (DEPI) — Data Engineering Capstone Project**  
> **Author & Lead**: Solo Data Engineer (Emulating a 5-Role Virtual Cross-Functional Team)  
> **Target Delivery**: October 2026 – December 2026  
> **Status**: **Phase 1 (100% Signed Off) | Phase 2 (100% Signed Off) | Phase 3 (100% Completed)**

---

## 📌 Executive Overview

An enterprise-grade, automated data engineering platform designed to ingest, cleanse, transform, and model multi-source e-commerce data (REST API, Web Scraping, and CSV flat files) into a conformed **Kimball Star Schema** on **PostgreSQL 16**. The entire pipeline is orchestrated via **Apache Airflow 2.9**, containerized with **Docker Compose**, guarded by **Pydantic Data Quality Gates** with automated **Dead-Letter Queue (DLQ)** isolation, and enriched with pre-computed analytical SQL views for executive business intelligence.

```mermaid
flowchart LR
    subgraph Sources [Multi-Source Ingestion Tier]
        S1[FakeStore REST API]
        S2[Competitor Web Scraper]
        S3[Customers & Orders CSVs]
    end

    subgraph Bronze [Bronze Staging Tier]
        B1[(stg_api_products_raw)]
        B2[(stg_scraped_prices_raw)]
        B3[(stg_customer_orders_raw)]
    end

    subgraph Silver [Silver Quality & DLQ Tier]
        QG{Data Quality Gate}
        DLQ[(stg_quarantine_records)]
    end

    subgraph Gold [Gold Dimensional Warehouse Tier]
        D_DATE[(dim_date)]
        D_CUST[(dim_customer)]
        D_PROD[(dim_product)]
        F_SALES[(fact_sales)]
        AUDIT[(pipeline_execution_audit)]
    end

    subgraph BI [Analytics & Serving Tier]
        V1[view_daily_sales_revenue]
        V2[view_customer_cohort_retention]
        V3[view_product_category_performance]
        V4[view_scraped_price_variance]
    end

    S1 --> B1
    S2 --> B2
    S3 --> B3
    B1 & B2 & B3 --> QG
    QG -- "Dirty Records (<5%)" --> DLQ
    QG -- "Validated Records" --> D_DATE & D_CUST & D_PROD
    D_DATE & D_CUST & D_PROD --> F_SALES
    F_SALES --> AUDIT
    F_SALES --> V1 & V2 & V3 & V4
```

---

## 📂 Deliverables & Governance Directory

| Phase | Milestone | Focus Area | Status | Deliverables Link |
| :--- | :--- | :--- | :---: | :--- |
| **Phase 1** | **M1** | Project Planning & Requirements Gathering | **100% CLOSED** | [`docs/01_planning/`](docs/01_planning/) |
| **Phase 2** | **M2** | System Analysis & Architecture Design | **100% CLOSED** | [`docs/02_analysis_and_design/`](docs/02_analysis_and_design/) |
| **Phase 2** | **SRS** | Master IEEE/ISO System Design Specification | **100% PUBLISHED** | [`docs/DEPI_Capstone_System_Design_Specification.pdf`](docs/DEPI_Capstone_System_Design_Specification.pdf) |
| **Phase 3** | **M3** | ETL Implementation & Airflow Orchestration | **100% COMPLETED** | [`src/`](src/), [`dags/`](dags/), [`sql/`](sql/) |
| **Phase 4** | **M4** | Testing, Presentation & Defense | Active Next Sprint | [`tests/`](tests/) |

---

## 🛠️ Technology Stack & Architecture

- **Runtime & Languages**: Python 3.11+, PostgreSQL 16 (Alpine), Bash
- **Orchestration**: Apache Airflow 2.9.2 (`LocalExecutor`)
- **Data Manipulation & Contracts**: Pandas 2.2.2, Pydantic 2.7.4, Pydantic-Settings 2.2.1
- **Database Connectivity**: psycopg2-binary 2.9.9 (`ThreadedConnectionPool`), SQLAlchemy 2.0.30
- **Web Extraction**: Requests 2.32.3 (Exponential Backoff with Jitter), BeautifulSoup4 4.12.3
- **Container Infrastructure**: Docker Engine 26+, Docker Compose 3.8+
- **Test Automation & Quality**: pytest 8.2.2, pytest-cov (85% code coverage)

---

## 🚀 Execution & Deployment Runbook

Follow these step-by-step instructions to deploy, run, and verify the pipeline locally.

### 1. Prerequisites
Ensure the host system has installed:
- [Docker](https://docs.docker.com/engine/install/) & [Docker Compose v2+](https://docs.docker.com/compose/)
- Python 3.11+ (for local test runner)
- Make (optional, for automation shortcuts)

### 2. Environment Configuration
Clone the repository and copy the environment configuration template:
```bash
cp .env.example .env
```
*(The default `.env` is pre-configured with local credentials and ready to run immediately).*

### 3. Generate Synthetic Seed Data
Generate 1,000 realistic Egyptian customer profiles, 10,000 order transactions (with ~2% deliberate dirty records for DLQ validation), and mock catalog fixtures:
```bash
make seed-data
# Alternatively:
python3 scripts/generate_sample_data.py
```
**Artifacts Generated**:
- `data/raw/customers.csv` (1,000 rows)
- `data/raw/orders.csv` (10,000 rows)
- `tests/fixtures/mock_api_products.json` (50 products)

### 4. Build & Launch Container Stack
Build the custom ETL Airflow container and launch all services in detached mode:
```bash
make build
make up
```
This deploys the 4-tier container topology defined in `docker-compose.yml`:
- `postgres-warehouse`: PostgreSQL 16 engine hosting `ecommerce_dw` with pre-initialized DDLs.
- `airflow-init`: Runs migrations and creates the default admin user.
- `airflow-webserver`: Airflow Web Console exposed on port `8080`.
- `airflow-scheduler`: Airflow Daemon orchestrating DAG execution and task queues.
- `pgadmin-ui`: pgAdmin 4 Administration Console on port `5050`.

Verify container health:
```bash
make ps
# or: docker compose ps
```

### 5. Access Web Management Consoles
Once the containers are healthy:
- **Airflow Web UI**: [http://localhost:8080](http://localhost:8080)  
  *Username*: `admin` | *Password*: `admin`
- **pgAdmin Console**: [http://localhost:5050](http://localhost:5050)  
  *Username*: `admin@ecommerce.local` | *Password*: `admin`
- **PostgreSQL Data Warehouse**: `localhost:5432`  
  *Database*: `ecommerce_dw` | *User*: `airflow` | *Password*: `airflow`

### 6. Trigger & Monitor the Airflow DAG
Unpause and trigger the automated pipeline run:
```bash
make trigger-dag
```
Alternatively, open [http://localhost:8080](http://localhost:8080), navigate to `ecommerce_etl_dag`, unpause the toggle, and click **Trigger DAG**.

**Execution Flow**:
1. `health_check`: Probes PostgreSQL connectivity and schema readiness.
2. `extract_bronze_api` // `extract_bronze_csv` // `extract_bronze_scraper`: Parallel ingestion into Bronze landing tables.
3. `validate_quality_gate`: Evaluates Pydantic contracts and isolates corrupt rows to Silver DLQ (`stg_quarantine_records`).
4. `transform_and_load_gold`: Computes dimensional surrogate keys, generates `dim_date`, and bulk upserts transactions into `fact_sales`.
5. `audit_and_log_sla`: Persists SLA metrics and pass rate to `gold.pipeline_execution_audit`.

### 7. Database Verification & Querying
Connect to the PostgreSQL Data Warehouse via CLI:
```bash
make psql
```
Execute SQL verification checks:
```sql
-- Check total records in Gold Star Schema
SELECT COUNT(*) AS total_sales FROM gold.fact_sales;
SELECT COUNT(*) AS total_customers FROM gold.dim_customer;
SELECT COUNT(*) AS total_products FROM gold.dim_product;
SELECT COUNT(*) AS total_dates FROM gold.dim_date;

-- Check quarantined dirty records in Silver DLQ
SELECT error_code, COUNT(*) AS rejected_count
FROM silver.stg_quarantine_records
GROUP BY error_code;

-- Query Pre-computed Analytical BI Views
SELECT * FROM gold.view_daily_sales_revenue LIMIT 5;
SELECT * FROM gold.view_customer_cohort_retention LIMIT 5;
SELECT * FROM gold.view_product_category_performance LIMIT 5;
SELECT * FROM gold.view_scraped_price_variance LIMIT 5;

-- Check pipeline audit telemetry log
SELECT * FROM gold.pipeline_execution_audit ORDER BY created_at DESC LIMIT 1;
```

### 8. Run Automated Test Suite
Run unit tests with test coverage reporting:
```bash
make test
# Alternatively:
PYTHONPATH=. pytest -v --cov=src --cov-report=term-missing tests/
```
All 25 unit tests execute with $\ge 85\%$ test coverage across all `src/` modules.

### 9. Teardown
To terminate and clean up containers:
```bash
make down
```

---

## 🏛️ Project Governance & Team Roles

This capstone is authored under the **5-Role Virtual Engineering Framework** documented in [`AGENTS.md`](AGENTS.md):
- `@architect` (Lead Data Architect): Medallion architecture, DDLs, and dimensional models.
- `@data-engineer` (Senior Data Engineer): Multi-source extractors, transforms, and Airflow DAG.
- `@analytics-engineer` (Analytics & BI Engineer): Analytical SQL views and metric definitions.
- `@data-qa` (Data Quality & Observability Engineer): Pydantic contracts, DLQ isolation, and pytest coverage.
- `@devops` (DevOps & DataOps Engineer): Docker orchestration, CI/CD, non-root security, and Makefile.
