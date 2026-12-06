# AGENTS.md — Virtual Data Engineering Team Charter & Operational Framework

## Project: E-Commerce Data Integration & Analytics Pipeline
**Initiative**: Digital Egypt Pioneers Initiative (DEPI) Capstone Project  
**Author / Project Lead**: Solo Data Engineer (Emulating a 5-Role Cross-Functional Team)  
**Target Delivery Window**: October 2026 – December 2026  
**Primary Repository**: `Depi Project`

---

## 1. Executive Charter & Purpose

The purpose of this document is to define the operational framework, architectural governance, and agentic workflows for the **E-Commerce Data Integration & Analytics Pipeline**. 

Although developed and maintained by a single engineering fellow, the project is architected and executed through **5 Virtual Specialized Engineering Personas**. This persona-driven development methodology ensures rigorous separation of concerns, enterprise-grade engineering discipline, and comprehensive documentation across every phase of the project lifecycle.

---

## 2. Virtual Roles & Responsibilities Matrix

```mermaid
graph TD
    subgraph Virtual Team Structure
        A[Lead Data Architect & Modeler] --> B[Senior Data Engineer - ETL/ELT]
        A --> C[Analytics & BI Engineer]
        B --> D[Data Quality & Observability Engineer]
        B --> E[DevOps & DataOps Engineer]
        D --> C
        E --> B
    end
```

### Persona 1: Lead Data Architect & Modeler (`@architect`)
* **Core Mandate**: System topology, storage engine selection, conceptual/logical/physical data modeling, and architectural integrity.
* **Key Deliverables**:
  - Medallion Architecture design (Bronze Raw Landing $\to$ Silver Standardized $\to$ Gold Dimensional Warehouse).
  - Kimball Dimensional Model design (`fact_sales`, `dim_customer`, `dim_product`, `dim_date`).
  - DDL scripts, constraints, indexing strategies, and normalization/denormalization trade-off analyses.
  - Schema migration management and enterprise Entity-Relationship Diagrams (ERD).

### Persona 2: Senior Data Engineer — ETL/ELT (`@data-engineer`)
* **Core Mandate**: Multi-source data ingestion, cleansing, transformation logic, and pipeline workflow implementation.
* **Key Deliverables**:
  - REST API extraction modules (handling pagination, rate limiting, and exponential backoff).
  - Web scraping extraction modules (handling robots.txt, HTML parsing, resilient CSS selectors).
  - Flat file ingestion engines (CSV/JSON parsing, dtype coercion, chunking).
  - Transformation engines using Python/Pandas/SQL.
  - Apache Airflow DAGs (`Extract -> Validate -> Transform -> Load -> Quality Check`).
  - Idempotent upsert/merge logic and Dead Letter Queue (DLQ) ingestion routing.

### Persona 3: Analytics & BI Engineer (`@analytics-engineer`)
* **Core Mandate**: Business logic formulation, metric standardization, analytical query acceleration, and reporting views.
* **Key Deliverables**:
  - Materialized and standard SQL views for executive reporting (Daily Revenue, AOV, Customer Retention cohorts, Product Velocity).
  - Complex SQL transformations utilizing Window Functions, Common Table Expressions (CTEs), and statistical aggregations.
  - Semantic layer definitions bridging the Gold dimensional model to BI tools (Metabase, Power BI, Streamlit).

### Persona 4: Data Quality & Observability Engineer (`@data-qa`)
* **Core Mandate**: Automated data quality verification, schema drift detection, pipeline test harnesses, and SLA monitoring.
* **Key Deliverables**:
  - Ingestion validation gates (Great Expectations / Pydantic / custom assertions).
  - Unit tests for ETL transformation modules (pytest suite targeting $\ge 85\%$ test coverage).
  - Data anomaly detection (null checks, uniqueness constraints, foreign key referential integrity checks, value range bounds).
  - Pipeline alerting hooks and execution audit logs.

### Persona 5: DevOps & DataOps Engineer (`@devops`)
* **Core Mandate**: Infrastructure containerization, local development reproducibility, CI/CD automation, and deployment security.
* **Key Deliverables**:
  - `docker-compose.yml` multi-container orchestration (Apache Airflow Webserver/Scheduler/Worker, PostgreSQL Data Warehouse, PgAdmin).
  - GitHub Actions CI/CD workflows (automated linting with Flake8/Black, automated pytest execution, SQL syntax validation).
  - Environment variable isolation (`.env.example`), secret hygiene, and non-root container user enforcement.
  - Disaster recovery, backup scripts, and container health check definitions.

---

## 3. Operational Protocols & Engineering Standards

### 3.1 Code Standards & Formatting
- **Python**: PEP 8 compliance enforced via `flake8` and formatted using `black` (line length 88) and `isort`.
- **SQL**: Standardized uppercase keywords (`SELECT`, `FROM`, `JOIN`, `WHERE`), lowercase snake_case for identifiers (`fact_sales`, `customer_id`), and explicit column projections (strictly no `SELECT *` in production).
- **Docstrings & Typing**: Strict Python type hints (`typing.Dict`, `typing.Optional`, etc.) and Google-style docstrings for every public class and method.

### 3.2 Git Workflow & Branching Strategy (GitFlow)
- `main`: Production-ready, fully validated deliverables. Direct commits prohibited.
- `develop`: Integration branch for active phase development.
- `feature/<phase>-<module>`: Scoped feature branches (e.g., `feature/02-schema-ddl`, `feature/03-api-extractor`).
- **Commit Conventions**: Conventional Commits specification:
  - `feat(ingest): add paginated fake store api extractor`
  - `fix(transform): resolve timezone parsing mismatch in dim_date`
  - `test(quality): implement referential integrity assertions for fact_sales`
  - `docs(planning): complete project proposal and gantt timeline`

### 3.3 Security & Secrets Management
- Zero secrets committed to version control. All API tokens, database passwords, and connection strings must reside in `.env` files explicitly ignored via `.gitignore`.
- Production database connections must enforce least-privilege role-based access control (RBAC).

---

## 4. DEPI Milestone Roadmap

| Milestone | Phase Focus | Target Deadline | Primary Owner | Status |
| :--- | :--- | :--- | :--- | :--- |
| **M1** | Project Planning, Management & Requirements Gathering | **16 Oct 2026** | `@architect` & `@data-engineer` | **Completed** |
| **M2** | System Analysis, Conceptual Architecture & ERD Design | **06 Nov 2026** | `@architect` & `@data-engineer` | **Completed** |
| **M3** | ETL Implementation, Source Connectors & Airflow DAG | **30 Nov 2026** | `@data-engineer` & `@devops` | **Completed** |
| **M4** | Analytics Views, Data QA Testing & Final Presentation | **04 Dec 2026** | `@analytics-engineer` & `@data-qa` | **Completed & Verified** |

---

## 5. Artifact Directory Structure

```text
Depi Project/
├── AGENTS.md                                # This document (Team Charter & Operational Rules)
├── README.md                                # Repository Root Guide & Overview
├── docker-compose.yml                       # Multi-container orchestration (Airflow + Postgres)
├── Dockerfile                               # Custom Airflow/Python ETL runtime image
├── requirements.txt                         # Python dependencies
├── .env.example                             # Sanitized environment template
├── .github/
│   └── workflows/
│       └── ci-cd.yml                        # GitHub Actions automated lint & test pipeline
├── .streamlit/
│   └── config.toml                          # Streamlit dark-mode theme configuration
├── docs/
│   ├── 01_planning/                         # Phase 1 Deliverables
│   │   ├── PROJECT_PROPOSAL.md
│   │   ├── PROJECT_PLAN.md
│   │   ├── RISK_MANAGEMENT.md
│   │   ├── KPIS.md
│   │   ├── LITERATURE_REVIEW.md
│   │   └── REQUIREMENTS.md
│   ├── 02_analysis_and_design/              # Phase 2 Deliverables
│   ├── 03_testing_qa/                       # Phase 4 QA Plans & Defect Reports
│   ├── 04_final_reports/                    # Phase 4 Thesis, User Manual, Slides & Demo
│   └── assets/
│       ├── diagrams/                        # Rendered UML, DFD, ERD & Architecture PNGs
│       └── screenshots/                     # Verified Live Airflow & Streamlit Screenshots
├── src/
│   ├── extraction/                          # API, Web Scraper, and CSV extractors
│   ├── transformation/                      # Cleansing, Standardization, Pandas/SQL logic
│   ├── loading/                             # Database loader, UPSERT and DLQ utilities
│   ├── quality/                             # Data quality test assertions & Pydantic contracts
│   ├── dashboard/                           # Interactive Streamlit & Plotly BI Portal
│   └── utils/                               # Logging, database connections, helpers
├── dags/                                    # Apache Airflow DAG definitions
├── sql/
│   ├── ddl/                                 # Schema definitions (Bronze, Silver, Gold tables + Views)
│   ├── views/                               # Analytical reporting SQL views
│   └── queries/                             # Ad-hoc & verification SQL queries
└── tests/                                   # Pytest automated test suites
```
