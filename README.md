# E-Commerce Data Integration & Analytics Pipeline

[![DEPI Capstone CI/CD](https://github.com/BolaGehad/Depi-Graduation-Project/actions/workflows/ci-cd.yml/badge.svg)](https://github.com/BolaGehad/Depi-Graduation-Project/actions/workflows/ci-cd.yml)
![Python](https://img.shields.io/badge/Python-3.11%2B-1d4ed8?logo=python&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-0f766e?logo=postgresql&logoColor=white)
![Apache Airflow](https://img.shields.io/badge/Apache%20Airflow-2.9.2-017cee?logo=apacheairflow&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-Compose%20v2-2496ed?logo=docker&logoColor=white)
![Coverage](https://img.shields.io/badge/Tests-62%20Passed%20(CI)-16a34a)

> **Initiative**: Digital Egypt Pioneers Initiative (DEPI) — Ministry of Communications and Information Technology (MCIT), Egypt  
> **Executing Partner**: EYouth Learning Platform | **Track**: Data Engineering  
> **Authors**: Bola Gehad Sarofim & Mohammed Ali Abubaker  
> **Status (Verified)**: **End-to-end verified across Docker Compose, Apache Airflow 2.9.2, PostgreSQL 16 (port 5433), and Streamlit BI Dashboard (port 8501); 62/62 automated tests pass in GitHub Actions CI (`90%` total coverage) + 61/61 non-skipped local tests (`94%` ETL coverage) + `0` flake8 errors.**

---

## 📌 Executive Overview

An enterprise-grade, automated data engineering platform designed to ingest, cleanse, transform, and model multi-source e-commerce data (REST API, Web Scraping, and CSV flat files) into a conformed **Ralph Kimball Star Schema** on **PostgreSQL 16**. The entire pipeline is orchestrated via **Apache Airflow 2.9**, containerized with **Docker Compose**, guarded by **Pydantic Data Quality Gates** with automated **Dead-Letter Queue (DLQ)** isolation, and served through pre-computed analytical SQL views and an interactive **Streamlit BI Dashboard**.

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
        V[Analytical SQL Views]
        DASH[Streamlit Interactive BI]
    end

    S1 --> B1
    S2 --> B2
    S3 --> B3
    B1 & B2 & B3 --> QG
    QG -- "Dirty Records (1.9%)" --> DLQ
    QG -- "Validated Records (98.1%)" --> D_DATE & D_CUST & D_PROD
    D_DATE & D_CUST & D_PROD --> F_SALES
    F_SALES --> AUDIT
    F_SALES --> V
    V --> DASH
```

---

## 📂 Deliverables & Governance Directory

| Phase | Milestone | Focus Area | Status | Deliverables Link |
| :--- | :--- | :--- | :---: | :--- |
| **Phase 1** | **M1** | Project Planning & Requirements Gathering | **100% CLOSED** | [`docs/01_planning/`](docs/01_planning/) |
| **Phase 2** | **M2** | System Analysis & Architecture Design | **100% CLOSED** | [`docs/02_analysis_and_design/`](docs/02_analysis_and_design/) |
| **Phase 2** | **SRS** | Master Academic System Design Specification | **100% PUBLISHED** | [`docs/DEPI_Capstone_System_Design_Specification.pdf`](docs/DEPI_Capstone_System_Design_Specification.pdf) |
| **Phase 3** | **M3** | ETL Implementation & Airflow Orchestration | **100% VERIFIED** | [`src/`](src/), [`dags/`](dags/), [`sql/`](sql/) |
| **Phase 4** | **M4** | Testing, Quality Assurance & Bug Reports | **61 Passed (94% Cover)** | [`docs/03_testing_qa/`](docs/03_testing_qa/) |
| **Phase 4** | **M4** | User Manual, Technical Thesis & Defense Deck | **100% READY** | [`docs/04_final_reports/`](docs/04_final_reports/), [`DEPI_Capstone_Presentation.pptx`](docs/04_final_reports/DEPI_Capstone_Presentation.pptx) |

---

## 🛠️ Technology Stack & Architecture

- **Runtime & Languages**: Python 3.11+, PostgreSQL 16 (Alpine), Bash
- **Orchestration**: Apache Airflow 2.9.2 (`LocalExecutor`)
- **Data Manipulation & Contracts**: Pandas 2.1.4 (Airflow) / 2.2.2 (Local), Pydantic 2.7.4, Pydantic-Settings 2.2.1
- **Database Connectivity**: psycopg2-binary 2.9.9 (`ThreadedConnectionPool`), SQLAlchemy 1.4.x (`>=1.4.36,<2.0.0`)
- **Web Extraction**: Requests 2.31.0 (Airflow) / 2.32.3 (Local) with Exponential Backoff & Jitter, BeautifulSoup4 4.12.3
- **Container Infrastructure**: Docker Engine 26+, Docker Compose v2
- **Business Intelligence**: Streamlit 1.35+, Plotly 5.22+
- **Test Automation & Quality**: pytest, pytest-cov (**61 passed, 1 skipped locally**; **94% coverage** on selected `src/` modules; `DagBag` verified inside Airflow; **0 flake8 errors**)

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

### 3. Input Datasets & Synthetic Seed Generator
For fast local & Airflow verification, `.env` defaults `CSV_ORDERS_PATH=data/test/orders_small.csv` (1,000 rows, including controlled malformed rows) alongside `data/raw/customers.csv` (250,000 rows) or test fixtures in `tests/fixtures/`. You can also generate full stress-test datasets locally using:
```bash
make seed-data
# Alternatively:
python3 scripts/generate_sample_data.py --orders 10000 --customers 1000
```
**Key Artifacts**:
- `data/test/orders_small.csv` (1,000 order transactions for fast end-to-end Airflow runs)
- `tests/fixtures/mock_api_products.json` (50 catalog products for offline/fallback mode)
- `scripts/generate_sample_data.py` (Streaming generator for up to 5,000,000 orders & 250,000 customers in `data/raw/`)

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
- **PostgreSQL Data Warehouse**: `localhost:5433`  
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

### 7. Launch Interactive Streamlit BI Dashboard
Launch the live analytical dashboard:
```bash
make dashboard
```
Open **[http://localhost:8501](http://localhost:8501)** to explore:
- **Screen 1**: Executive Sales & Net Revenue Overview (GMV, AOV, Orders).
- **Screen 2**: Product & Margin Analytics with Competitor Scraped Price Tracker.
- **Screen 3**: Customer Lifecycle & 90-Day Retention Cohort Matrix.
- **Screen 4**: Pipeline Quality & Dead-Letter Queue Observability.

### 8. Run Automated Test Suite
Run unit tests with test coverage reporting:
```bash
PYTHONPATH=. pytest -v --cov=src/extraction --cov=src/transformation --cov=src/quality --cov=src/loading --cov=src/utils --cov-report=term-missing tests/
```
Latest verified run reports **61 passed, 1 skipped, 0 failed** (including live PostgreSQL integration tests on `localhost:5433`) with **94% statement coverage** across the core `src/` modules. The only locally skipped test (`test_airflow_dagbag_import_if_available`) runs and passes directly inside the `airflow-scheduler` container (`DagBag OK: ['ecommerce_etl_dag']`), and `flake8` reports **0 errors**.

---

## 📸 Verified Live Execution Screenshots

### Apache Airflow (`http://localhost:8080`)
- **DAGs Overview**: ![Airflow DAGs Overview](docs/assets/screenshots/01_airflow_dags_overview.png)
- **All 7 Tasks `success` Graph View**: ![Airflow DAG Graph Success](docs/assets/screenshots/02_airflow_dag_graph_success.png)
- **Data Quality Gate Execution Logs (`97.44%` Pass Rate / `6,429` Quarantined)**: ![Airflow Task Logs](docs/assets/screenshots/03_airflow_task_logs.png)

### Interactive Streamlit BI Portal (`http://localhost:8501`)
- **Screen 1 — Executive Sales Overview**: ![Dashboard Screen 1](docs/assets/screenshots/04_dashboard_screen1_executive.png)
- **Screen 2 — Product Intelligence & Margin Analytics**: ![Dashboard Screen 2](docs/assets/screenshots/05_dashboard_screen2_products.png)
- **Screen 3 — Customer Lifecycle & Retention Cohorts**: ![Dashboard Screen 3](docs/assets/screenshots/06_dashboard_screen3_cohorts.png)
- **Screen 4 — Pipeline Quality & DLQ Observability**: ![Dashboard Screen 4](docs/assets/screenshots/07_dashboard_screen4_quality_dlq.png)

### 9. Teardown
To terminate and clean up containers:
```bash
make down
```

---

## 🏛️ Engineering Scope & Architectural Domains

| Domain | Core Deliverables |
| :--- | :--- |
| **Data Architecture & Modeling** | Medallion Architecture (`bronze` $\to$ `silver` $\to$ `gold`), PostgreSQL 16 DDLs, Kimball Star Schema (`fact_sales`, `dim_customer`, `dim_product`, `dim_date`) |
| **ETL/ELT & Orchestration** | Paginated REST API, BeautifulSoup web scraper, chunked CSV ingestion, PII masking, idempotent upserts, Apache Airflow 2.9.2 DAG (`ecommerce_etl_dag`) |
| **Analytics & BI Serving Layer** | Pre-computed SQL analytical views (`sql/views/`) and interactive 4-screen Streamlit & Plotly BI Portal |
| **Data Quality & Testing** | Pydantic schema contracts, Silver Dead-Letter Queue (`stg_quarantine_records`), automated `pytest` suite (`62/62` passing in CI) |
| **DevOps & CI/CD** | Multi-container Docker Compose stack (`postgres-warehouse`, `airflow-webserver`, `airflow-scheduler`, `pgadmin-ui`), GitHub Actions (`flake8`, `compileall`, `pytest`) |
