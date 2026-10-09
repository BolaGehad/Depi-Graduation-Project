# Project Proposal: E-Commerce Data Integration & Analytics Pipeline

**Program**: Digital Egypt Pioneers Initiative (DEPI) — Data Engineering Track  
**Project Identifier**: DEPI-CAPSTONE-DE-01  
**Project Lead**: Solo Data Engineer (Operating across 5 Virtual Engineering Personas)  
**Target Milestone Deadline**: 16 October 2026 (Phase 1 Finalization)  
**Status**: APPROVED / ACTIVE  

---

## 1. Executive Summary

In today's digital commerce landscape, data velocity, variety, and volume present both transformative analytical opportunities and severe operational bottlenecks. Modern e-commerce enterprises rely on disparate data streams—internal transaction logs, external vendor product catalogs accessed via REST APIs, dynamic competitor/marketplace web data, and legacy CSV dumps. Without an automated, disciplined data platform, these disparate systems result in data silos, severe data quality degradation, and unreliable executive decision-making.

The **E-Commerce Data Integration & Analytics Pipeline** project is an enterprise-grade capstone initiative under the **Digital Egypt Pioneers Initiative (DEPI)**. This project designs and implements an automated, end-to-end, resilient data engineering platform. The platform continuously extracts multi-source e-commerce data (REST API, web scraping, and flat files), validates data against strict contracts, cleanses anomalies, standardizes data formats, and transforms raw records into an optimized **Kimball Star Schema** hosted in a relational database (**PostgreSQL**). Orchestrated end-to-end via **Apache Airflow** and fully containerized with **Docker**, this platform delivers a trusted, centralized Single Source of Truth (SSOT) empowering self-service business intelligence, operational inventory tracking, and strategic revenue analytics.

```mermaid
flowchart LR
    subgraph Sources ["Disparate Sources"]
        S1["REST API (Product Catalog)"]
        S2["Web Scraper (Marketplace/Prices)"]
        S3["Flat Files (Customer & Orders CSV)"]
    end

    subgraph Pipeline ["Automated DEPI Data Platform"]
        L1["Ingest & Quarantine (Bronze)"]
        L2["Validate, Cleanse & Enrich (Silver)"]
        L3["Kimball Star Schema (Gold)"]
        S1 --> L1
        S2 --> L1
        S3 --> L1
        L1 --> L2
        L2 --> L3
    end

    subgraph Consumers ["Downstream Serving"]
        C1["BI Dashboards (Metabase/PowerBI)"]
        C2["Executive KPIs & Financial Views"]
        C3["Operational Inventory Reports"]
        L3 --> C1
        L3 --> C2
        L3 --> C3
    end
```

---

## 2. Business Problem Statement

### 2.1 The Organizational Context
The target enterprise operates an expanding multi-channel e-commerce platform marketing thousands of Stock Keeping Units (SKUs) across diverse geographic territories. Over several years of aggressive growth, individual business units adopted standalone software systems without central data architecture governance:
- **Product Management** relies on third-party SaaS vendors and supplier REST APIs to maintain the product catalog.
- **Operations & Fulfillment** dumps order records, tracking events, and inventory logs into semi-structured CSV and JSON files on a nightly basis.
- **Marketing & Market Intelligence** relies on manual web scrapes and external pricing sheets to track competitive positioning.

### 2.2 The Root Operational Challenges

```mermaid
mindmap
  root((E-Commerce Data Bottlenecks))
    Data Fragmentation
      Isolated REST APIs
      Decoupled CSV Order Exports
      Ad-hoc Scraped HTML
    Data Quality Deficits
      Duplicate Customers & Transactions
      Mismatched ISO Dates & Currencies
      Unsanitized Text & Missing Foreign Keys
    Analytical Impasse
      Manual Excel Reconciliation
      Stale Reports Lagging 72+ Hours
      Conflicting Revenue Figures
    Infrastructure Fragility
      Fragile Python Cron Jobs
      Silent Failures & Lack of Auditing
      Zero Idempotency Guarantees
```

1. **Severe Data Fragmentation & Siloed Storage**: Business analysts cannot execute cross-domain queries. Calculating fundamental metrics like *Customer Lifetime Value by Product Category* requires exporting CSV files, requesting API dumps, and performing manual VLOOKUP operations in desktop spreadsheets.
2. **High Data Error Rates & Inconsistent Formats**:
   - Customer records feature duplicate phone numbers, unstandardized country codes (`"EG"`, `"Egypt"`, `"EGY"`), and missing postal codes.
   - Financial transactions contain inconsistent decimal rounding, negative quantities, unescaped comma separators, and mixed currency references.
   - Timestamps reflect inconsistent time zones (`UTC`, `EST`, local timestamps) without ISO-8601 standardization.
   - External API payloads experience unexpected schema drift, null fields, and intermittent HTTP 429/500 downtime.
3. **Analyst Burnout and Decision Latency**: Business Intelligence (BI) specialists spend upwards of **65% of their working hours manually wrangling data** instead of generating analytical insights. Executive sales dashboards are published up to 72 hours late, masking acute stock-outs and regional revenue downturns.
4. **Lack of Idempotency and Pipeline Fragility**: Existing ad-hoc scripts lack transactional loading, logging, and retry mechanisms. When a network glitch occurs midway through a load, rerunning the script inserts duplicate rows into the reporting database, corrupting financial accounts.

---

## 3. Project Objectives

The project delivers a production-grade data engineering ecosystem that resolves the operational challenges through the following **SMART** objectives:

### 3.1 Business Objectives
- **Establish an Authoritative Single Source of Truth (SSOT)**: Unify product, customer, and transaction datasets into a high-performance relational warehouse with zero duplicate fact rows.
- **Slash Data Latency from 72 Hours to Under 15 Minutes**: Automate the end-to-end ingestion and transformation cycle to complete on a predictable scheduled cadence before 06:00 AM UTC daily.
- **Eliminate Manual Reporting Overhead**: Provide pre-aggregated, optimized SQL views enabling BI analysts to generate executive summaries instantly without manual data cleansing.
- **Guarantee 99.5%+ Data Quality Compliance**: Enforce automated validation checks that quarantine corrupt records before they pollute analytical tables.

### 3.2 Technical & Engineering Objectives
- **Multi-Source Ingestion Architecture**:
  - Build a resilient Python REST API extractor with automated pagination, token handling, and exponential backoff retry logic.
  - Build an ethical, robust web scraping module respecting `robots.txt`, applying HTTP rate-limiting and user-agent rotation.
  - Build a schema-enforcing CSV/JSON file ingestion engine capable of processing batched files without memory overflow.
- **Medallion Data Architecture**:
  - **Bronze Layer (Raw Landing)**: Ingest raw, immutable payloads preserving source fidelity.
  - **Silver Layer (Cleansed/Standardized)**: Deduplicate, validate schema contracts, standardize timestamps to UTC, and normalize currencies.
  - **Gold Layer (Kimball Star Schema)**: Load fact and dimension tables with surrogate keys, referential integrity, and historical change support.
- **Robust Relational Data Model (PostgreSQL)**:
  - Implement `fact_sales`, `dim_customer`, `dim_product`, and `dim_date` with appropriate B-Tree and Composite indexing.
  - Support incremental, idempotent loads via `UPSERT` / `ON CONFLICT` semantics.
- **Enterprise Workflow Orchestration**:
  - Author a modular Apache Airflow Directed Acyclic Graph (DAG) following the linear pipeline:  
    $$\text{Extract} \longrightarrow \text{Validate} \longrightarrow \text{Transform} \longrightarrow \text{Load} \longrightarrow \text{Quality Check}$$
  - Implement task retries, execution timeout limits, Slack/email alerting hooks, and failure callbacks.
- **Containerization & CI/CD**:
  - Containerize the entire ecosystem (Airflow Webserver, Scheduler, PostgreSQL, PgAdmin) using Docker Compose for 100% reproducible local and cloud deployment.
  - Implement GitHub Actions CI/CD pipeline to automate code linting (Flake8), type checks (mypy), and unit tests (pytest).

---

## 4. In-Scope vs. Out-of-Scope Matrix

To ensure delivery within the rigid capstone timeline (October 2026 – December 2026), the project boundary is strictly defined:

| Domain | In-Scope (Committed Deliverables) | Out-of-Scope (Future / Post-Capstone Roadmap) |
| :--- | :--- | :--- |
| **Data Sources** | • REST API (FakeStore / DummyJSON / Custom API)<br>• Web Scraping (Permitted e-commerce catalog HTML)<br>• Flat Files (Customer profiles & Order CSV/JSON files) | • Legacy mainframes or real-time CDC (Debezium/Kafka)<br>• Direct operational database replication (ERP/SAP)<br>• Non-standard formats (XML, Parquet binary streams) |
| **Ingestion Paradigm** | • Scheduled Batch & Micro-Batch Processing<br>• Automated daily Airflow DAG executions<br>• Backfill and historical catchup execution | • Sub-second real-time event streaming (Apache Flink)<br>• Webhook-driven sub-millisecond event streaming |
| **Data Quality & Validation** | • Automated pre-load validation suite (schema, types, nulls)<br>• Business rule validation (non-negative prices, valid emails)<br>• Dead-Letter Queue (DLQ) / quarantine table routing | • Complex ML-based autonomous anomaly repair<br>• Real-time interactive UI for manual row remediation |
| **Data Transformation** | • Python (Pandas/Polars) modular transformation engines<br>• Text normalization, timezone standardization (UTC)<br>• MD5 row-hash deduplication and fuzzy string matching | • Heavy distributed Spark cluster (EMR/Databricks)<br>• Complex NLP unstructured review sentiment inference |
| **Data Modeling** | • Kimball Dimensional Star Schema in PostgreSQL<br>• `fact_sales`, `dim_customer`, `dim_product`, `dim_date`<br>• Surrogate keys, B-Tree indexes, composite keys | • 3NF Inmon enterprise-wide operational data store<br>• Data Vault 2.0 multi-hub link architecture |
| **Data Serving** | • Pre-aggregated SQL Views for core business metrics<br>• Fast reporting queries optimized for BI tools (Metabase)<br>• Documented analytical SQL query suite | • Production React/Next.js custom web frontend<br>• Commercial BI platform licensing (Tableau Server) |
| **Orchestration** | • Apache Airflow 2.x DAGs with task-level error retries<br>• Airflow execution logging and failure callbacks | • Multi-tenant enterprise Airflow Celery/K8s cluster<br>• Complex cross-DAG event sensors across clouds |
| **Infrastructure & DevOps**| • Docker & Docker Compose multi-service deployment<br>• GitHub Actions automated CI workflow (linting, tests)<br>• Local environment reproduction script (`make up`) | • Multi-region Terraform Kubernetes (EKS/GKE) cluster<br>• Zero-trust enterprise IAM active directory integration |

---

## 5. Stakeholder Value Proposition & Expected ROI

```mermaid
graph TD
    A[Centralized E-Commerce Data Platform] --> B[Executive Management]
    A --> C[BI & Commercial Analysts]
    A --> D[Inventory & Ops Managers]
    A --> E[Engineering & DataOps]

    B --> B1[Trusted Daily Revenue & Margin Insights]
    B --> B2[Elimination of Conflicting Reports]
    C --> C1[80% Reduction in Data Cleansing Effort]
    C --> C2[Direct SQL & BI Self-Service Access]
    D --> D1[Early Detection of Stock-Out Risks]
    D --> D2[SKU Velocity & Return Rate Visibility]
    E --> E1[Idempotent Zero-Maintenance Pipelines]
    E --> E2[Automated Failure Alerting & Reproducibility]
```

### 5.1 Executive Management (CEO, CFO, VP of Sales)
- **High-Fidelity Decision Making**: Access trusted daily performance reports reflecting accurate, deduplicated Net Sales, Gross Margin, and Customer Acquisition metrics.
- **Risk Mitigation**: Regulatory compliance and financial integrity ensured through fully auditable data lineage and reproducible pipelines.

### 5.2 Business Intelligence & Sales Analysts
- **Massive Productivity Surge**: Reclaim up to 25 hours per week previously squandered on manual spreadsheet cleanup, shifting analyst bandwidth toward exploratory cohort and basket analysis.
- **Predictable SLA**: Data is fully loaded and validated before standard morning business hours (06:00 AM UTC).

### 5.3 Operational & Fulfillment Teams
- **SKU & Catalog Transparency**: Immediate visibility into discrepancy between vendor API catalog prices and operational sales receipts.
- **Optimized Inventory Replenishment**: Fast identification of top-selling products and sluggish inventory through automated analytical views.

### 5.4 Data Engineering & Platform Operations
- **Peace of Mind via Idempotency**: Scheduled pipelines can be safely rerun or backfilled across any historical date range without risking duplicate data insertion.
- **Clear Failure Containment**: Dirty data is gracefully routed to quarantined tables without halting downstream valid loads.

---

## 6. High-Level Architectural Blueprint

```mermaid
graph TB
    subgraph EXT ["Data Extraction Layer"]
        E1["API Ingestion Module<br><i>requests + retry logic</i>"]
        E2["Web Scraper Module<br><i>BeautifulSoup + rate limit</i>"]
        E3["File Watcher / Reader<br><i>csv/json parser</i>"]
    end

    subgraph RAW ["Bronze Layer (PostgreSQL / Staging)"]
        R1[("stg_api_products_raw")]
        R2[("stg_scraped_prices_raw")]
        R3[("stg_customer_orders_raw")]
    end

    subgraph TRANS ["Transformation & Cleansing (Python Engine)"]
        T1["Schema Validation & Type Coercion"]
        T2["Deduplication & Imputation"]
        T3["Business Logic & Date Splitting"]
        T4["Surrogate Key Generation"]
    end

    subgraph DQC ["Data Quality Gate"]
        Q1{"Assertion Check<br><i>Nulls? Keys? Ranges?</i>"}
        Q2[("dlq_quarantine_records")]
    end

    subgraph GOLD ["Gold Layer (Kimball Star Schema)"]
        F1[("fact_sales")]
        D1[("dim_customer")]
        D2[("dim_product")]
        D3[("dim_date")]
    end

    subgraph ANALYTICS ["Analytics & Consumption"]
        V1["view_daily_sales_revenue"]
        V2["view_customer_cohort_retention"]
        V3["view_product_performance_margin"]
        BI["BI Visualizations & Metabase"]
    end

    EXT --> RAW
    RAW --> TRANS
    TRANS --> DQC
    Q1 -- "Fails Threshold" --> Q2
    Q1 -- "Passes" --> GOLD
    GOLD --> ANALYTICS
    ANALYTICS --> BI

    subgraph ORCH ["Control & Observability Plane"]
        AF["Apache Airflow 2.x Scheduler"]
        AF -.-> EXT
        AF -.-> TRANS
        AF -.-> DQC
        AF -.-> GOLD
        AF -.-> ANALYTICS
    end
```

---

## 7. Project Feasibility Analysis

### 7.1 Technical Feasibility
The chosen technological ecosystem utilizes battle-tested, industry-standard open-source components (**Python 3.11**, **Pandas**, **PostgreSQL 16**, **Apache Airflow 2.9**, and **Docker**). The system operates seamlessly on a standard 8-core, 16GB RAM development workstation while remaining cloud-agnostic and ready for containerized cloud deployment (AWS ECS, GCP Cloud Run, Azure Container Instances).

### 7.2 Operational Feasibility
Because the project lead operates across 5 explicit virtual personas (Architect, Data Engineer, Analytics Engineer, Data QA, DevOps), each phase has clearly partitioned responsibilities, test plans, and architectural boundaries. Modular file structuring ensures code maintainability and rapid debugging.

### 7.3 Economic Feasibility
By adopting an open-source data engineering stack (PostgreSQL, Apache Airflow, Docker, Great Expectations / custom Python assertions, Metabase), the software licensing cost is **$0.00**, delivering enterprise-grade functionality at maximum cost efficiency.

---

## 8. Document Sign-Off & Governance

| Role | Persona Representative | Decision | Date |
| :--- | :--- | :--- | :--- |
| **Lead Data Architect** | `@architect` | **APPROVED** | 09 October 2026 |
| **Senior Data Engineer** | `@data-engineer` | **APPROVED** | 09 October 2026 |
| **Analytics Engineer** | `@analytics-engineer` | **APPROVED** | 09 October 2026 |
| **Data Quality Lead** | `@data-qa` | **APPROVED** | 09 October 2026 |
| **DevOps / Platform Lead** | `@devops` | **APPROVED** | 09 October 2026 |
