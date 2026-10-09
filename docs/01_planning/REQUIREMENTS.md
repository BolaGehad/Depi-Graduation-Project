# System Requirements & Specification Document

**Program**: Digital Egypt Pioneers Initiative (DEPI) — Data Engineering Track  
**Project**: E-Commerce Data Integration & Analytics Pipeline  
**Document**: Stakeholder Analysis, User Stories (Gherkin Syntax) & System Requirements  
**Current Date**: 09 October 2026  
**Primary Overseer**: `@architect`, `@data-engineer`, & `@analytics-engineer`  
**Status**: APPROVED / ACTIVE  

---

## 1. Stakeholder Analysis

A mission-critical data engineering pipeline serves diverse organizational stakeholders with distinct analytical needs, latency expectations, and technical proficiencies. 

```mermaid
quadrantChart
    title Stakeholder Power vs. Interest Grid
    x-axis Low Interest --> High Interest
    y-axis Low Power/Influence --> High Power/Influence
    quadrant-1 Manage Closely
    quadrant-2 Keep Satisfied
    quadrant-3 Monitor
    quadrant-4 Keep Informed
    "Executive Management (C-Suite)": [0.65, 0.9]
    "BI & Sales Analysts": [0.9, 0.55]
    "Inventory & Operations Teams": [0.75, 0.45]
    "Data Platform & Ops Engineering": [0.85, 0.85]
    "External Data Providers / Vendors": [0.2, 0.3]
```

### 1.1 Detailed Stakeholder Profiles

| Stakeholder Group | Organizational Focus | Core Pain Points | Technical Needs & Interfaces | Success Criteria |
| :--- | :--- | :--- | :--- | :--- |
| **Executive Management**<br>*(CEO, CFO, VP Sales)* | High-level growth, revenue velocity, margin protection, strategic planning. | Stale numbers lagging 72 hours; conflicting revenue metrics between departments. | Pre-aggregated SQL views, executive summary dashboards, automated morning reports. | Trusted Daily Net Revenue, GMV, and AOV available daily before 06:00 AM UTC. |
| **BI & Commercial Analysts** | Cohort analysis, marketing attribution, customer retention, basket analytics. | Spending 65% of work hours manually wrangling dirty CSVs and VLOOKUPs in Excel. | Direct SQL access to Kimball Star Schema (`fact_sales`, dimensions); Metabase/Power BI. | Zero manual cleansing required; sub-2-second query performance on historical data. |
| **Operations & Inventory** | Stock replenishment, supplier pricing consistency, fulfillment speed. | Unnoticed supplier price discrepancies; sudden stock-outs from catalog lags. | Product catalog velocity views; scraped competitor price comparison reports. | Real-time visibility into supplier vs. marketplace price drift and SKU velocity. |
| **Data Platform & DevOps** | Pipeline reliability, infrastructure cost, code maintainability, data quality. | Fragile cron jobs; silent failures; non-idempotent scripts inserting duplicates. | Apache Airflow UI, Docker Compose orchestration, automated Pytest test suite, CI/CD. | 99.9% uptime, zero unhandled errors, 0.00% duplicate fact rows, P95 runtime $< 10$ min. |

---

## 2. User Personas & User Stories with Strict Gherkin Acceptance Criteria

Every core functionality is defined through formal agile user stories backed by strict **Gherkin (Given-When-Then)** acceptance criteria.

```mermaid
graph TD
    US1["US-01: BI Analyst<br>Daily Sales & AOV Analysis"]
    US2["US-02: Marketing Analyst<br>Customer Cohort Retention"]
    US3["US-03: Inventory Manager<br>Product Catalog Price Drift"]
    US4["US-04: Data Engineer<br>Automated Airflow Pipeline"]
    US5["US-05: Data QA Engineer<br>Quarantine of Malformed Data"]
    US6["US-06: DevOps Engineer<br>One-Command Containerized Deployment"]
```

---

### User Story 1: Executive & BI Sales Trend Analysis
**As a** Senior Business Intelligence Analyst,  
**I want** a unified, deduplicated `fact_sales` table linked to customer, product, and date dimensions,  
**So that** I can generate daily sales and Average Order Value (AOV) reports in Metabase without manual data munging.

#### Gherkin Acceptance Criteria:
```gherkin
Feature: Unified Sales Reporting and Aggregation

  Scenario: Successfully querying daily sales revenue and AOV
    Given the daily ETL pipeline has completed execution for date partition "2026-10-15"
    And "fact_sales" contains valid records linked to "dim_date", "dim_customer", and "dim_product"
    When an analyst executes the reporting query against "view_daily_sales_revenue"
    Then the query must return total Net Revenue, total Order Count, and AOV grouped by date
    And the query response execution time must be less than 2.0 seconds
    And there must be exactly 0 duplicate orders across the dataset

  Scenario: Handling zero sales on a quiet holiday
    Given a calendar date exists in "dim_date" where no sales occurred
    When the analyst queries sales performance for that specific date
    Then the query must return an order count of 0 and revenue of 0.00 rather than omitting the date or returning null
```

---

### User Story 2: Customer Cohort & Repeat Purchase Analysis
**As a** Growth Marketing Analyst,  
**I want** historical customer purchase frequencies and standardized registration dates in `dim_customer`,  
**So that** I can accurately identify customer retention rates and 90-day repeat purchase cohorts.

#### Gherkin Acceptance Criteria:
```gherkin
Feature: Customer Cohort Retention Modeling

  Scenario: Calculating repeat purchase rate for customer cohorts
    Given customer purchase transactions spanning multiple historical dates
    And each customer in "dim_customer" has a unique integer surrogate key "customer_key"
    When the marketing team queries "view_customer_cohort_retention"
    Then each customer must be classified as either "First-time Buyer" or "Repeat Customer"
    And customer phone numbers and email addresses must be stored in standardized or masked format
    And the calculated 90-day repeat purchase rate must mathematically match raw transaction logs with 100% precision
```

---

### User Story 3: Product Catalog & Price Discrepancy Tracking
**As an** Inventory & Pricing Specialist,  
**I want** external product catalog data from REST APIs combined with scraped marketplace pricing in `dim_product`,  
**So that** I can immediately spot price variances and margin degradation across active SKUs.

#### Gherkin Acceptance Criteria:
```gherkin
Feature: Product Catalog Synchronization and Price Tracking

  Scenario: Ingesting new products from the REST API
    Given the external REST API returns 20 product catalog items
    When the "extract_api_products" task executes
    Then all 20 products must be staged in the raw landing table "stg_api_products_raw"
    And transformed records must be merged into "dim_product" using surrogate keys
    And any product with negative price or empty title must be routed to "stg_quarantine_records"
```

---

### User Story 4: Automated Failure Recovery & Idempotent Backfilling
**As a** Senior Data Engineer,  
**I want** the pipeline to run idempotently and retry failed API requests with exponential backoff,  
**So that** transient network failures do not corrupt data or require manual weekend interventions.

#### Gherkin Acceptance Criteria:
```gherkin
Feature: Ingestion Fault Tolerance and Pipeline Idempotency

  Scenario: Handling intermittent REST API HTTP 503 errors
    Given the external REST API endpoint intermittently fails with HTTP 503
    When the extractor initiates an HTTP GET request
    Then the system must catch the error and retry up to 5 times using exponential backoff with jitter
    And if the 5th retry succeeds, the extraction task must complete successfully without crashing the DAG

  Scenario: Idempotent re-execution of historical batches
    Given a pipeline run for date partition "2026-10-10" completed previously
    When the operator triggers an Airflow manual backfill for partition "2026-10-10"
    Then the system must execute an atomic UPSERT merge on the database
    And the total row count in "fact_sales" for "2026-10-10" must remain completely unchanged
    And zero duplicate rows must be introduced into the table
```

---

### User Story 5: Quarantine Isolation of Corrupt CSV Records
**As a** Data Quality & Compliance Engineer,  
**I want** malformed, unparseable, and dirty CSV records diverted into a Dead-Letter Queue table,  
**So that** bad data does not halt the entire pipeline while leaving an auditable trail for root-cause analysis.

#### Gherkin Acceptance Criteria:
```gherkin
Feature: Data Quality Enforcement and Dead-Letter Queue Routing

  Scenario: Ingesting a CSV file with unescaped commas and negative amounts
    Given an incoming orders CSV contains 1,000 records
    And 10 records contain negative total amounts or corrupt non-numeric customer IDs
    When the transformation engine evaluates the pre-load data quality assertions
    Then exactly 990 valid records must proceed to the Silver and Gold loading steps
    And exactly 10 corrupt records must be written to "stg_quarantine_records"
    And each quarantined record must store the original raw payload, the validation failure code, and an ingestion timestamp
    And the pipeline must log a warning but continue processing the 990 valid rows to completion
```

---

### User Story 6: One-Command Reproducible Environment Deployment
**As a** DevOps & Platform Engineer,  
**I want** the entire pipeline architecture packaged into a cohesive Docker Compose configuration,  
**So that** any evaluator, fellow, or lecturer can boot the complete working stack with a single command.

#### Gherkin Acceptance Criteria:
```gherkin
Feature: Containerized Infrastructure and Reproducibility

  Scenario: Launching the complete data engineering stack
    Given a host system with Docker Engine and Docker Compose installed
    When the operator executes "docker compose up -d"
    Then the PostgreSQL warehouse, Airflow Webserver, and Airflow Scheduler containers must start successfully
    And container health checks must transition to "healthy" within 90 seconds
    And the Airflow web interface must be accessible at "http://localhost:8080"
    And the PostgreSQL database must have initialized all necessary schemas, tables, and views
```

---

## 3. Comprehensive Functional Requirements (FR)

The table below specifies all mandatory functional capabilities of the system:

| Req ID | Functional Category | Detailed Specification | Priority (MoSCoW) |
| :--- | :--- | :--- | :---: |
| **FR-01** | Multi-Source Ingestion | System must ingest product catalog data from an external REST API (e.g., FakeStore/DummyJSON) supporting pagination, query params, and JSON parsing. | **MUST** |
| **FR-02** | Multi-Source Ingestion | System must ingest customer and sales transaction data from batch CSV and JSON files across local/mounted file directories. | **MUST** |
| **FR-03** | Web Extraction | System must scrape permitted public e-commerce web pages using BeautifulSoup, extracting product title, category, price, and availability. | **SHOULD** |
| **FR-04** | Data Validation | System must validate schema contracts (column presence, strict datatypes, null constraints on primary/business keys) prior to database loading. | **MUST** |
| **FR-05** | Data Cleansing | System must trim whitespace, remove unprintable control characters, standardize phone numbers, and harmonize country representations. | **MUST** |
| **FR-06** | Temporal Normalization| System must convert all incoming date and timestamp strings into standard ISO-8601 UTC timestamps (`YYYY-MM-DD HH:MM:SS+00`). | **MUST** |
| **FR-07** | Deduplication | System must detect duplicate transaction and customer records using composite business keys and MD5 payload hashes, keeping the latest valid record. | **MUST** |
| **FR-08** | Surrogate Key Engine | System must generate immutable integer surrogate keys (`customer_key`, `product_key`, `date_key`, `sales_key`) decoupling operational IDs from the DWH. | **MUST** |
| **FR-09** | Kimball Star Schema | System must model and maintain a Gold relational star schema comprising `fact_sales`, `dim_customer`, `dim_product`, and `dim_date`. | **MUST** |
| **FR-10** | Date Dimension Gen | System must automatically generate a comprehensive `dim_date` table populating calendar attributes (Year, Quarter, Month, Day, DayOfWeek, IsWeekend). | **MUST** |
| **FR-11** | Idempotent Loading | System must utilize PostgreSQL `ON CONFLICT DO UPDATE` (UPSERT) or staging table swap logic to guarantee idempotent data loading. | **MUST** |
| **FR-12** | Dead-Letter Queue | System must isolate invalid/corrupt rows into `stg_quarantine_records` alongside error diagnostic codes without crashing the batch. | **MUST** |
| **FR-13** | Airflow Orchestration | System must orchestrate the pipeline via an Apache Airflow DAG enforcing the sequence: `Extract -> Validate -> Transform -> Load -> Quality Check`. | **MUST** |
| **FR-14** | Reporting Views | System must maintain pre-aggregated analytical SQL views calculating Daily Sales Revenue, Average Order Value (AOV), and Customer Retention. | **MUST** |
| **FR-15** | Audit Logging | System must record execution metadata (duration, row counts, pass rate, status) into `pipeline_execution_audit` upon DAG completion. | **MUST** |

---

## 4. Comprehensive Non-Functional Requirements (NFR)

Non-functional requirements establish performance, reliability, security, and architectural constraints:

```mermaid
mindmap
  root((Non-Functional Criteria))
    Performance
      P95 Batch Runtime &lt; 10 min
      Analytical Queries &lt; 2.0 sec
      Chunked Memory &lt; 400 MB
    Data Freshness & Reliability
      Daily Completion by 06:00 UTC
      ACID Atomic Transactions
      Zero Duplicate Rate (0.00%)
    Security & Privacy
      PII Masking / SHA-256 Hashing
      Non-root Container Users
      Zero Committed Secrets (.env)
    Maintainability & Portability
      PEP 8 & Flake8 Clean
      Pytest Coverage &ge; 85%
      100% Dockerized Reproduction
```

### 4.1 Performance & Scalability (NFR-01 to NFR-04)
- **NFR-01 (P95 Processing Latency)**: The end-to-end pipeline execution time for a standard daily incremental batch ($\le 50,000$ rows) must exhibit a **P95 latency of $< 10\text{ minutes}$**, and a maximum hard timeout of $15\text{ minutes}$.
- **NFR-02 (Analytical Query Response)**: Analytical SQL reporting views executed against a 1-million-row `fact_sales` dataset must return query results within **$< 2.0\text{ seconds}$** through proper B-Tree indexing.
- **NFR-03 (Worker Memory Footprint)**: Python transformation processes must utilize streaming or chunked generators (`chunksize=10,000`) maintaining resident memory usage **$< 400\text{ MB}$**, avoiding host OOM crashes.
- **NFR-04 (Bulk Ingestion Throughput)**: Database loading routines must sustain a minimum write throughput of **$\ge 5,000\text{ rows/sec}$** utilizing bulk PostgreSQL `COPY` or batched parameter arrays.

### 4.2 Data Freshness, Reliability & Integrity (NFR-05 to NFR-08)
- **NFR-05 (Data Freshness SLA)**: The scheduled daily batch must trigger at 04:00 AM UTC and complete all quality checks prior to **06:00 AM UTC**, guaranteeing maximum data latency $< 24\text{ hours}$.
- **NFR-06 (ACID Compliance & Atomicity)**: All data warehouse writes must execute within atomic transactional boundaries (`BEGIN ... COMMIT`). If a fatal constraint failure occurs, the database must execute an automatic `ROLLBACK`, leaving existing analytical records untouched.
- **NFR-07 (Strict Pipeline Idempotency)**: Re-executing any historical pipeline run or manual backfill across any past temporal partition must result in a **duplicate row rate of exactly 0.00%**.
- **NFR-08 (Orchestration Uptime)**: The Apache Airflow scheduler and PostgreSQL database must maintain **$\ge 99.9\%$ service availability** without dropping scheduled trigger windows.

### 4.3 Security, Privacy & Compliance (NFR-09 to NFR-11)
- **NFR-09 (PII Data Protection)**: Sensitive customer Personally Identifiable Information (customer phone number, email address) must be masked, truncated, or hashed (SHA-256) prior to loading into analytical Gold dimension tables.
- **NFR-10 (Secret Hygiene & Zero Hardcoded Credentials)**: No database credentials, API tokens, or encryption keys may be committed to version control. All secrets must be dynamically injected via `.env` files validated against `.env.example`.
- **NFR-11 (Least-Privilege Container Security)**: Docker containers must run under non-root system users (`UID 50000` for Airflow, `postgres` user for database), mitigating host escalation vulnerabilities.

### 4.4 Maintainability, Testability & Portability (NFR-12 to NFR-15)
- **NFR-12 (Code Cleanliness & PEP 8)**: All Python source code must strictly adhere to PEP 8 standards with zero critical errors reported by `flake8`, formatted with `black` (line length 88).
- **NFR-13 (Automated Test Coverage)**: The project test suite must maintain **$\ge 85\%$ statement coverage** across all core extraction, cleansing, transformation, and validation modules verified via `pytest-cov`.
- **NFR-14 (100% Containerized Portability)**: The entire platform must spin up cleanly across standard Linux, macOS, and Windows (WSL2) operating systems using a single `docker compose up -d` execution.
- **NFR-15 (CI/CD Pipeline Validation)**: Every commit and pull request must trigger a GitHub Actions workflow that automatically executes linting, static type verification, and unit tests, blocking merges on test regression.
