---
title: "E-Commerce Data Integration & Analytics Pipeline"
subtitle: "Comprehensive System Requirements Specification (SRS) & Architecture Design Document"
author:
  - "Digital Egypt Pioneers Initiative (DEPI) — Data Engineering Track"
  - "Ministry of Communications and Information Technology (MCIT)"
  - "Solo Engineering Fellow (Emulating 5 Virtual Cross-Functional Personas)"
date: "October 2026"
geometry: "margin=1in"
fontsize: "11pt"
documentclass: "report"
toc: true
toc-depth: 3
---

\newpage

# Document Control & Governance

| Attribute | Specification Details |
| :--- | :--- |
| **Project Name** | E-Commerce Data Integration & Analytics Pipeline |
| **Initiative** | Digital Egypt Pioneers Initiative (DEPI) — Capstone Track |
| **Sponsoring Body**| Ministry of Communications and Information Technology (MCIT), Egypt |
| **Author / Lead** | Solo Data Engineering Fellow |
| **Virtual Team** | `@architect`, `@data-engineer`, `@analytics-engineer`, `@data-qa`, `@devops` |
| **Document Version**| 2.0 (Milestone 1 & Milestone 2 Integrated Baseline) |
| **Standard** | IEEE 830-1998 (SRS) & ISO/IEC/IEEE 42010 (Architecture Description) |
| **Classification** | Academic / Technical Capstone Defense Specification |

---

# Executive Abstract

The **E-Commerce Data Integration & Analytics Pipeline** is an automated, production-grade data platform engineered to solve multi-source data fragmentation, severe data quality defects, and high analytics latency across modern e-commerce enterprises. The platform continuously extracts disparate data feeds—including vendor product catalogs via REST APIs, dynamic marketplace pricing via ethical web scrapers, and legacy customer/order transactions via CSV/JSON flat files. 

Utilizing a relational **Medallion Data Architecture** (Bronze $\to$ Silver $\to$ Gold) hosted on **PostgreSQL 16**, the pipeline validates incoming records against strict schema contracts, isolates malformed rows into an auditable Dead-Letter Queue (DLQ), cleanses and standardizes formats, and populates Ralph Kimball’s **Dimensional Star Schema** (`fact_sales`, `dim_customer`, `dim_product`, `dim_date`). Orchestrated end-to-end via **Apache Airflow 2.x** with automated retries and idempotency guarantees, and containerized within **Docker Compose**, the platform cuts analytical reporting latency from 72 hours to under 10 minutes while maintaining a 99.5%+ data quality pass rate and zero duplicate fact rows.

\newpage

# Table of Figures

- **Figure 1.1**: E-Commerce Data Pipeline Architectural Overview
- **Figure 1.2**: Root Causes of E-Commerce Data Bottlenecks
- **Figure 1.3**: Stakeholder Value Realization Tree
- **Figure 1.4**: Scheduled Batch vs. Real-Time Stream Processing
- **Figure 1.5**: The Multi-Tier Relational Medallion Architecture
- **Figure 1.6**: Ralph Kimball Dimensional Model Class Hierarchy
- **Figure 1.7**: Modern Data Stack (MDS) Architectural Tooling
- **Figure 2.1**: Stakeholder Power vs. Interest Grid
- **Figure 2.2**: Agile User Story Hierarchy & Traceability
- **Figure 2.3**: Non-Functional Criteria Taxonomy
- **Figure 3.1**: End-to-End System Pipeline & Control Plane
- **Figure 3.2**: UML Component Diagram of the Pipeline Subsystems
- **Figure 3.3**: UML Deployment Diagram & Container Topology
- **Figure 4.1**: Conceptual Data Model (Peter Chen's ERD Notation)
- **Figure 4.2**: Logical Relational Schema & Entity Relationships
- **Figure 4.3**: 1NF to 3NF Normalization Analysis vs. Analytical Star Schema
- **Figure 4.4**: Physical Storage & Data Type Optimization
- **Figure 4.5**: Physical B-Tree and Composite Indexing Topology
- **Figure 5.1**: Data Flow Diagram (DFD) Level 0 — Context Diagram
- **Figure 5.2**: Data Flow Diagram (DFD) Level 1 — Subsystem Decomposition
- **Figure 5.3**: Data Flow Diagram (DFD) Level 2 — Transformation & DLQ Expansion
- **Figure 5.4**: UML Use Case Diagram
- **Figure 5.5**: UML Sequence Diagram: End-to-End Airflow Pipeline Trace
- **Figure 5.6**: UML Activity Diagram: Ingestion & Transaction Decision Flow
- **Figure 5.7**: Pipeline Batch Execution State Machine
- **Figure 5.8**: Data Record Lifecycle State Machine
- **Figure 5.9**: Object-Oriented ETL Class Diagram (`src/`)
- **Figure 6.1**: Analytical UI Design System & Visual Hierarchy
- **Figure 7.1**: Risk Priority Number (RPN) Matrix
- **Figure 7.2**: Multi-Layer Pipeline Defense Architecture
- **Figure 7.3**: Disaster Recovery & Rollback Protocol
- **Figure 7.4**: KPI Dual-Hierarchy Framework
- **Figure 7.5**: Engineering Operational Pillars
- **Figure 8.1**: Work Breakdown Structure (WBS) Phases
- **Figure 8.2**: Master Engineering Gantt Schedule

\newpage

# SECTION 1: Project Overview & Literature Review

## 1.1 Organizational Context & Problem Statement
In retail commerce, business operations depend on data originating from multiple uncoordinated channels. A typical mid-to-large e-commerce platform utilizes external supplier REST APIs for product descriptions, runs nightly exports of customer order transactions into CSV files, and monitors competitor price fluctuations via periodic web scraping.

Without an automated, centralized data platform, three critical failure modes emerge:
1. **Severe Data Siloing**: Sales analysts cannot cross-reference customer lifetime value with supplier product categories without performing manual VLOOKUP operations across spreadsheets.
2. **Data Quality Degradation**: Raw files contain duplicate order entries, unescaped comma delimiters, negative item amounts, and inconsistent date/time representations.
3. **High Reporting Latency**: Financial and sales summaries take up to 72 hours to produce, leaving inventory managers blind to stock-outs and rapid margin decay.

![Figure 1.1: E-Commerce Data Pipeline Architectural Overview](assets/diagrams/proposal_architecture.png)

![Figure 1.2: Root Causes of E-Commerce Data Bottlenecks](assets/diagrams/problem_mindmap.png)

## 1.2 Project SMART Objectives
- **Specific**: Build an automated end-to-end data pipeline extracting multi-source e-commerce data (REST API, CSV, Web Scraping), cleansing and validating it, and loading an analytical Kimball Star Schema in PostgreSQL.
- **Measurable**: Achieve a data quality pass rate $\ge 99.5\%$, $0.00\%$ duplicate fact rows, and a P95 batch execution latency $< 10\text{ minutes}$.
- **Achievable**: Implemented using modular Python 3.11, PostgreSQL 16, Apache Airflow 2.9, and Docker Compose on standard developer hardware.
- **Relevant**: Delivers automated daily Net Revenue, GMV, AOV, and customer cohort retention metrics before 06:00 AM UTC.
- **Time-Bound**: Full capstone defense delivery completed within the 8-week DEPI schedule (09 October – 04 December 2026).

![Figure 1.3: Stakeholder Value Realization Tree](assets/diagrams/stakeholder_value_tree.png)

## 1.3 Literature Review & Architectural Paradigms

### 1.3.1 Scheduled Batch vs. Real-Time Stream Processing
In data integration literature, batch and streaming paradigms represent fundamental trade-offs between latency, operational complexity, and data consistency:
- **Batch Processing**: Groups records into bounded temporal windows and processes them in high-throughput vectorized operations. It provides deterministic, transactional (`ACID`) integrity and cost efficiency.
- **Stream Processing**: Processes events continuously with sub-second latencies using distributed brokers (Kafka) and stateful streaming engines (Flink). However, it introduces high operational complexity, state-store management overhead, and complex late-arriving data reconciliations.

*Architectural Choice*: Because executive reporting and inventory forecasting operate on daily/hourly decision cadences, **Scheduled Micro-Batch Processing via Apache Airflow** is selected.

![Figure 1.4: Scheduled Batch vs. Real-Time Stream Processing](assets/diagrams/batch_vs_stream.png)

### 1.3.2 The Relational Medallion Architecture
The Medallion pattern organizes data progression through three distinct quality stages:
1. **Bronze (Raw Landing)**: Ingests raw source payloads verbatim with metadata (`_batch_id`, `_ingested_at`) in PostgreSQL `JSONB` and staging tables, preserving complete source fidelity.
2. **Silver (Cleansed & Conformed)**: Enforces schema contracts, deduplicates records, normalizes UTC datetimes, and isolates bad records into a Dead-Letter Queue (`stg_quarantine_records`).
3. **Gold (Curated Analytical Warehouse)**: Structures conformed dimensions and transactional facts into a Kimball Star Schema optimized for high-speed SQL querying.

![Figure 1.5: The Multi-Tier Relational Medallion Architecture](assets/diagrams/medallion_architecture.png)

### 1.3.3 Data Modeling Paradigms: Kimball vs. Inmon vs. Data Vault
- **Ralph Kimball's Star Schema**: Organizes data around business processes into central numeric Fact tables surrounded by denormalized Dimension tables. It provides single-hop joins and sub-second analytical query response times.
- **Bill Inmon's 3NF Enterprise Warehouse**: Highly normalized to eliminate redundancy, but requires 8–12 joins for basic sales reports, severely impairing BI query speeds.
- **Dan Linstedt's Data Vault 2.0**: Divides data into Hubs, Links, and Satellites for auditability, but suffers from extreme table proliferation.

*Architectural Choice*: **Ralph Kimball's Dimensional Star Schema** is selected for the Gold layer.

![Figure 1.6: Ralph Kimball Dimensional Model Class Hierarchy](assets/diagrams/kimball_star_schema_class.png)

![Figure 1.7: Modern Data Stack (MDS) Architectural Tooling](assets/diagrams/modern_data_stack.png)

\newpage

# SECTION 2: System Requirements Specification (SRS)

## 2.1 Stakeholder Analysis
The system addresses four key organizational stakeholder groups:

![Figure 2.1: Stakeholder Power vs. Interest Grid](assets/diagrams/stakeholder_grid.png)

| Stakeholder Role | Primary Objectives | Data Consumption Needs |
| :--- | :--- | :--- |
| **Executive Management** | Strategic revenue velocity, profit margin protection, business growth. | Pre-aggregated SQL views, daily revenue dashboards, executive KPIs. |
| **BI & Sales Analysts** | Customer cohort analysis, category velocity, basket analytics. | Direct SQL access to `fact_sales` and conformed dimensions; Metabase/Power BI. |
| **Operations & Inventory** | Stock replenishment, catalog pricing consistency, return rate monitoring. | Product price variance reports, vendor API vs. scraped market price comparisons. |
| **Data Platform / DevOps** | Pipeline reliability, zero maintenance overhead, automated testing, alerting. | Apache Airflow UI, Docker Compose orchestration, automated Pytest suite. |

## 2.2 Agile User Stories with Strict Gherkin Acceptance Criteria

![Figure 2.2: Agile User Story Hierarchy & Traceability](assets/diagrams/user_stories_tree.png)

### User Story 1 (BI Analyst): Daily Sales & AOV Reporting
> **As a** Senior Business Intelligence Analyst,  
> **I want** a unified, deduplicated `fact_sales` table linked to customer, product, and date dimensions,  
> **So that** I can generate daily sales and Average Order Value (AOV) reports in Metabase without manual data munging.

```gherkin
Feature: Unified Sales Reporting and Aggregation

  Scenario: Successfully querying daily sales revenue and AOV
    Given the daily ETL pipeline has completed execution for date partition "2026-10-15"
    And "fact_sales" contains valid records linked to "dim_date", "dim_customer", and "dim_product"
    When an analyst executes the reporting query against "view_daily_sales_revenue"
    Then the query must return total Net Revenue, total Order Count, and AOV grouped by date
    And the query response execution time must be less than 2.0 seconds
    And there must be exactly 0 duplicate orders across the dataset
```

### User Story 2 (Data Quality Engineer): Dead-Letter Queue Quarantine
> **As a** Data Quality & Compliance Engineer,  
> **I want** malformed, unparseable, and dirty CSV records diverted into a Dead-Letter Queue table,  
> **So that** bad data does not halt the entire pipeline while leaving an auditable trail for root-cause analysis.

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

## 2.3 Functional Requirements (FR-01 to FR-15)

| Req ID | Requirement Statement | Priority |
| :--- | :--- | :---: |
| **FR-01** | The system must ingest product catalog data from an external REST API with pagination and exponential backoff retry logic. | **MUST** |
| **FR-02** | The system must parse batch customer and sales order records from CSV and JSON flat files using chunked streaming. | **MUST** |
| **FR-03** | The system must scrape permitted e-commerce competitor product pages using BeautifulSoup respecting robots.txt and rate limits. | **SHOULD** |
| **FR-04** | The system must validate incoming records against schema contracts and non-null key constraints prior to loading. | **MUST** |
| **FR-05** | The system must cleanse string fields, strip control characters, and mask customer PII (phone numbers, email addresses). | **MUST** |
| **FR-06** | The system must standardize all date and timestamp values into ISO-8601 UTC format (`YYYY-MM-DD HH:MM:SS+00`). | **MUST** |
| **FR-07** | The system must deduplicate transaction records using composite business keys and MD5 payload hashes. | **MUST** |
| **FR-08** | The system must generate synthetic integer surrogate keys for all conformed dimension tables. | **MUST** |
| **FR-09** | The system must load and maintain a Kimball Star Schema comprising `fact_sales`, `dim_customer`, `dim_product`, and `dim_date`. | **MUST** |
| **FR-10** | The system must populate a complete calendar date dimension (`dim_date`) with fiscal and calendar attributes. | **MUST** |
| **FR-11** | The system must execute idempotent database loading via PostgreSQL `ON CONFLICT DO UPDATE` (UPSERT) semantics. | **MUST** |
| **FR-12** | The system must isolate invalid records into `stg_quarantine_records` alongside error diagnostic codes without crashing the batch. | **MUST** |
| **FR-13** | The system must orchestrate execution using an Apache Airflow DAG enforcing the sequence: Extract $\to$ Validate $\to$ Transform $\to$ Load $\to$ Quality Check. | **MUST** |
| **FR-14** | The system must provide pre-aggregated SQL views for Daily Revenue, AOV, Customer Retention Cohorts, and Margin Velocity. | **MUST** |
| **FR-15** | The system must persist execution metadata (duration, row counts, pass rate, status) in `pipeline_execution_audit`. | **MUST** |

## 2.4 Non-Functional Requirements (NFR-01 to NFR-15)

![Figure 2.3: Non-Functional Criteria Taxonomy](assets/diagrams/nfr_mindmap.png)

- **NFR-01 (P95 Batch Latency)**: End-to-end pipeline runtime for a daily batch ($\le 50,000$ rows) must exhibit a **P95 latency of $< 10\text{ minutes}$**, with a hard timeout of $15\text{ minutes}$.
- **NFR-02 (Analytical Query Speed)**: Pre-aggregated SQL views executed against a 1-million-row `fact_sales` dataset must return in **$< 2.0\text{ seconds}$**.
- **NFR-03 (Worker Memory Footprint)**: Python transformation tasks must maintain a flat memory footprint **$< 400\text{ MB}$** using generator chunking (`chunksize=10,000`).
- **NFR-04 (Bulk Ingestion Throughput)**: Database loading routines must sustain a minimum write throughput of **$\ge 5,000\text{ rows/sec}$** utilizing bulk PostgreSQL `COPY` or batched parameter arrays.
- **NFR-05 (Data Freshness SLA)**: The scheduled daily batch must complete all quality assertions before **06:00 AM UTC**, maintaining maximum data latency $< 24\text{ hours}$.
- **NFR-06 (ACID Compliance & Atomicity)**: All data warehouse writes must execute within atomic transactional boundaries (`BEGIN ... COMMIT`). If a fatal constraint failure occurs, the database must execute an automatic `ROLLBACK`.
- **NFR-07 (Strict Pipeline Idempotency)**: Re-executing any historical pipeline run or manual backfill across any past temporal partition must result in a **duplicate row rate of exactly 0.00%**.
- **NFR-08 (System Availability)**: The Apache Airflow scheduler and PostgreSQL database must maintain **$\ge 99.9\%$ service availability**.
- **NFR-09 (PII Data Protection)**: Customer phone numbers and email addresses must be masked or hashed (SHA-256) prior to loading into analytical Gold tables.
- **NFR-10 (Zero Hardcoded Secrets)**: Database credentials, API tokens, and passwords must be injected via `.env` files and never committed to version control.
- **NFR-11 (Least-Privilege Container Security)**: Docker containers must run under non-root system users (`UID 50000` for Airflow, `postgres` user for database).
- **NFR-12 (Code Cleanliness & PEP 8)**: All Python source code must strictly adhere to PEP 8 standards with zero errors reported by `flake8`, formatted with `black` (line length 88).
- **NFR-13 (Automated Test Coverage)**: The project test suite must maintain **$\ge 85\%$ statement coverage** across all core modules verified via `pytest-cov`.
- **NFR-14 (100% Containerized Portability)**: The entire platform must spin up cleanly across Linux, macOS, and Windows (WSL2) operating systems using a single `docker compose up -d` execution.
- **NFR-15 (CI/CD Automated Gate)**: Every pull request must pass automated GitHub Actions linting, type checks, and unit tests before merging into `main`.

\newpage

# SECTION 3: System Architecture & Infrastructure

## 3.1 High-Level Architecture & Control Plane
The system implements a decoupled, event-aware, containerized data architecture unifying the Medallion Data Pattern with Apache Airflow’s DAG-as-code orchestration framework.

![Figure 3.1: End-to-End System Pipeline & Control Plane](assets/diagrams/high_level_architecture.png)

## 3.2 UML Component Diagram
The system decomposes into five modular subsystems communicating across well-defined interfaces:
1. **Ingestion Subsystem**: `RestApiExtractor`, `CsvExtractor`, `WebScraperExtractor` implementing `BaseExtractor`.
2. **Transformation & Quality Subsystem**: `DataQualityGate`, `DataCleaner`, `StarSchemaTransformer`.
3. **Database Loading Subsystem**: `PostgresDataLoader` implementing atomic UPSERT operations.
4. **Storage Subsystem**: PostgreSQL 16 housing Bronze, Silver DLQ, Gold Star Schema, and Audit tables.
5. **Orchestration Subsystem**: Apache Airflow 2.9 managing the DAG control plane.

![Figure 3.2: UML Component Diagram of the Pipeline Subsystems](assets/diagrams/component_diagram.png)

## 3.3 UML Deployment Diagram & Container Topology
The platform deploys as an isolated multi-container topology orchestrated via Docker Compose:
- `postgres-warehouse`: Image `postgres:16-alpine`, port 5432, 2.0 GB RAM limit, persistent volume mount for warehouse data.
- `airflow-scheduler`: Image custom Python 3.11 ETL runtime, 2.5 GB RAM limit, volume mounts for `/dags`, `/src`, `/data`.
- `airflow-webserver`: Image custom Python 3.11 ETL runtime, port 8080, 1.5 GB RAM limit.
- `pgadmin-ui` *(Optional)*: Port 5050 for database administration.

![Figure 3.3: UML Deployment Diagram & Container Topology](assets/diagrams/deployment_diagram.png)

\newpage

# SECTION 4: Database Design & Data Modeling

## 4.1 Conceptual Data Model (Peter Chen's ERD Notation)
The conceptual model formalizes semantic entities, weak entities, attributes (key, composite, multivalued, derived), and structural cardinality constraints:
- **CUSTOMER** Strong Entity: Places $(0, N)$ Orders. Contains composite Name (`first_name`, `last_name`), composite Address (`street`, `city`, `country`), multivalued `phone_numbers`, and derived `total_spend`.
- **ORDER** Strong Entity: Contains $(1, N)$ OrderItems. Identified by `order_id`. Settled by $(1, 1)$ Payment.
- **ORDER_ITEM** Weak Entity: Owned by `ORDER`. Partial key `item_seq_no`. Includes $(1, 1)$ Product.
- **PRODUCT** Strong Entity: Belongs to $(1, 1)$ Category. Supplied by $(1, 1)$ Supplier/API source.
- **CATEGORY** Strong Entity: Contains $(1, N)$ Products.

![Figure 4.1: Conceptual Data Model (Peter Chen's ERD Notation)](assets/diagrams/chen_erd.png)

## 4.2 Logical Relational Schema & Star Schema Topology

![Figure 4.2: Logical Relational Schema & Entity Relationships](assets/diagrams/er_star_schema.png)

### Formal Relational Signatures:
- $\text{DIM\_DATE} (\underline{\text{date\_key}}, \text{full\_date}, \text{day\_of\_week}, \text{day\_name}, \text{day\_of\_month}, \text{day\_of\_year}, \text{week\_of\_year}, \text{month\_number}, \text{month\_name}, \text{quarter}, \text{year}, \text{is\_weekend}, \text{is\_holiday}, \text{fiscal\_year}, \text{fiscal\_quarter})$
- $\text{DIM\_CUSTOMER} (\underline{\text{customer\_key}}, \text{customer\_id}, \text{first\_name}, \text{last\_name}, \text{email\_masked}, \text{phone\_masked}, \text{street\_address}, \text{city}, \text{state}, \text{country}, \text{postal\_code}, \text{registration\_date}, \text{is\_active}, \text{\_valid\_from}, \text{\_valid\_to}, \text{\_is\_current}, \text{\_loaded\_at})$
- $\text{DIM\_PRODUCT} (\underline{\text{product\_key}}, \text{product\_id}, \text{title}, \text{category}, \text{description}, \text{source\_system}, \text{base\_price}, \text{current\_retail\_price}, \text{rating\_rate}, \text{rating\_count}, \text{is\_available}, \text{\_loaded\_at})$
- $\text{FACT\_SALES} (\underline{\text{sales\_key}}, \text{order\_id}, \text{order\_item\_id}, \text{customer\_key} [\text{FK}], \text{product\_key} [\text{FK}], \text{date\_key} [\text{FK}], \text{quantity}, \text{unit\_price}, \text{discount\_amount}, \text{tax\_amount}, \text{gross\_revenue}, \text{net\_revenue}, \text{order\_status}, \text{payment\_method}, \text{\_batch\_id}, \text{\_loaded\_at})$

## 4.3 Normalization Analysis (1NF $\to$ 2NF $\to$ 3NF) vs. Denormalized Gold Layer

![Figure 4.3: 1NF to 3NF Normalization Analysis vs. Analytical Star Schema](assets/diagrams/normalization_vs_star.png)

1. **1NF**: Atomizes customer addresses and phone arrays into discrete attributes.
2. **2NF**: Eliminates partial dependencies on composite keys `(order_id, product_id)`.
3. **3NF**: Decomposes transitive dependencies ($\text{product\_id} \to \text{category\_name} \to \text{category\_description}$).
4. **Gold Denormalization Rationale**: While 3NF is necessary to eliminate update anomalies in OLTP systems, denormalizing into Kimball Star Schema reduces table joins from 10+ down to single-hop radial joins, accelerating analytical query throughput by over $800\%$ in PostgreSQL.

## 4.4 Physical Storage & Indexing Strategy

![Figure 4.4: Physical Storage & Data Type Optimization](assets/diagrams/storage_optimization.png)

![Figure 4.5: Physical B-Tree and Composite Indexing Topology](assets/diagrams/indexing_strategy.png)

- **Numeric Precision**: Monetary attributes use `NUMERIC(12,2)` instead of binary floating-point types (`FLOAT`/`DOUBLE`), eliminating IEEE 754 rounding inaccuracies.
- **Temporal Consistency**: Stored in `TIMESTAMP WITH TIME ZONE` localized to UTC.
- **Indexing**:
  - Foreign key B-Tree indexes: `idx_fact_sales_customer_key`, `idx_fact_sales_product_key`, `idx_fact_sales_date_key`.
  - Composite analytical indexes: `idx_fact_sales_date_product` on `(date_key, product_key) INCLUDE (net_revenue, quantity)`.
  - Partial index: `idx_dim_customer_active` on `(customer_key) WHERE is_active = TRUE`.

\newpage

# SECTION 5: Behavioral Modeling & Data Flow

## 5.1 Data Flow Diagrams (DFD)

### Level 0: Context Diagram
Captures the interactions between external entities (API, Scraper, Flat Files, Analysts, Airflow) and the central system boundary.

![Figure 5.1: Data Flow Diagram (DFD) Level 0 — Context Diagram](assets/diagrams/dfd_level_0.png)

### Level 1: Subsystem Process Decomposition
Decomposes the system into 1.0 Ingestion, 2.0 Validation, 3.0 Transformation, 4.0 Loading, and 5.0 Serving.

![Figure 5.2: Data Flow Diagram (DFD) Level 1 — Subsystem Decomposition](assets/diagrams/dfd_level_1.png)

### Level 2: Transformation & Dead-Letter Queue Expansion
Details the internal steps of contract validation, assertion evaluation, quarantine isolation, PII masking, and surrogate key mapping.

![Figure 5.3: Data Flow Diagram (DFD) Level 2 — Transformation & DLQ Expansion](assets/diagrams/dfd_level_2.png)

## 5.2 Use Case Modeling
Formalizes system actor interactions across operational workflows:

![Figure 5.4: UML Use Case Diagram](assets/diagrams/use_case_diagram.png)

- **UC-01**: Ingest Multi-Source E-Commerce Data (API, Scraper, CSV).
- **UC-02**: Quarantine Malformed Records (Dead-Letter Queue).
- **UC-03**: Execute Idempotent Daily Star Schema Load.
- **UC-04**: Generate Daily Sales and AOV Reporting Views.

## 5.3 UML Sequence Diagram: End-to-End Pipeline Execution Trace
Traces the chronological message exchanges between the Airflow Scheduler, ETL extractors, Data Quality Gate, PostgreSQL staging, DLQ, and Gold warehouse tables.

![Figure 5.5: UML Sequence Diagram: End-to-End Airflow Pipeline Trace](assets/diagrams/sequence_diagram.png)

## 5.4 UML Activity Diagram: Ingestion & Transaction Decision Flow
Models parallel extraction forks, validation assertions, DLQ routing branches, and atomic transaction commit/rollback guards.

![Figure 5.6: UML Activity Diagram: Ingestion & Transaction Decision Flow](assets/diagrams/activity_diagram.png)

## 5.5 Finite State Machine Diagrams

### Pipeline Batch Run Lifecycle State Machine
Traces batch states: $\text{PENDING} \to \text{EXTRACTING} \to \text{VALIDATING} \to \text{TRANSFORMING} \to \text{LOADING} \to \text{AUDITING} \to \text{COMPLETED} \text{ or } \text{FAILED}$.

![Figure 5.7: Pipeline Batch Execution State Machine](assets/diagrams/state_machine.png)

### Data Record Lifecycle State Machine
Traces record transitions: $\text{RAW\_INGESTED} \to \text{VALIDATED} \to \text{ENRICHED} \to \text{GOLD\_LOADED} \text{ or } \text{QUARANTINED}$.

![Figure 5.8: Data Record Lifecycle State Machine](assets/diagrams/record_state_machine.png)

## 5.6 Object-Oriented ETL Class Diagram (`src/`)
Illustrates the modular Python architecture in `src/`, featuring `BaseExtractor` inheritance, `DataQualityGate`, `DataCleaner`, `StarSchemaTransformer`, and `PostgresDataLoader`.

![Figure 5.9: Object-Oriented ETL Class Diagram](assets/diagrams/class_diagram.png)

\newpage

# SECTION 6: UI/UX & Analytical Dashboards

## 6.1 Dashboard Layout Wireframes

### Screen 1: Executive Sales Overview Wireframe
```text
+---------------------------------------------------------------------------------------------------------+
| [LOGO] E-COMMERCE EXECUTIVE ANALYTICS PORTAL              [Filter: Last 30 Days v] [Store: All v] [PDF] |
+---------------------------------------------------------------------------------------------------------+
|  +--------------------+  +--------------------+  +--------------------+  +--------------------+         |
|  | NET REVENUE        |  | GROSS MDSE VALUE   |  | AVERAGE ORDER VAL  |  | TOTAL ORDERS       |         |
|  | $1,428,950.00      |  | $1,610,200.00      |  | $84.50             |  | 16,910             |         |
|  | [▲ +12.4% vs LM]   |  | [▲ +14.1% vs LM]   |  | [▲ +3.2% vs LM]    |  | [▲ +8.9% vs LM]    |         |
|  +--------------------+  +--------------------+  +--------------------+  +--------------------+         |
|  +-------------------------------------------------------------------+  +----------------------------+  |
|  | DAILY NET REVENUE & ORDER VOLUME TREND (OCTOBER 2026)             |  | PAYMENT METHOD SHARE       |  |
|  | $k                                                                |  | [###] Credit Card (62%)    |  |
|  | 60 |                 *---*                                        |  | [===] Cash on Del (24%)    |  |
|  | 40 |     *---*               *---*                                |  | [***] PayPal      (14%)    |  |
|  | 20 | *--*                         *---*                           |  | Total Volume: 16,910       |  |
|  |    +----------------------------------------                      |  | Settlement Latency: < 24h  |  |
|  |      01   05   09   13   17   21   25   29                        |  +----------------------------+  |
|  +-------------------------------------------------------------------+                                  |
|  +---------------------------------------------------------------------------------------------------+  |
|  | REGIONAL PERFORMANCE BREAKDOWN (EGYPT GOVERNORATES)                                               |  |
|  | Territory       Orders      Gross Revenue     Net Revenue       AOV         Return Rate           |  |
|  | Cairo           7,450       $710,200          $645,100          $86.59      1.8% [Normal]         |  |
|  | Giza            4,210       $395,400          $358,000          $85.03      2.1% [Normal]         |  |
|  | Alexandria      3,120       $289,100          $259,850          $83.28      2.4% [Normal]         |  |
|  +---------------------------------------------------------------------------------------------------+  |
+---------------------------------------------------------------------------------------------------------+
```

## 6.2 UI/UX Design System & Accessibility Guidelines

![Figure 6.1: Analytical UI Design System & Visual Hierarchy](assets/diagrams/ui_design_tokens.png)

- **Color Tokens**: Slate Navy (`#0F172A`) dark mode canvas, Card Surface (`#1E293B`), Emerald Green (`#10B981`) for positive trends, Amber (`#F59E0B`) for warnings, Rose Red (`#EF4444`) for errors.
- **Typography**: `Inter` font stack with `tabular-nums` CSS feature to prevent number jittering across tabular re-renders.
- **Accessibility**: Strict compliance with WCAG 2.1 AA standards ($> 4.5:1$ contrast ratio and non-color-dependent status tags).

\newpage

# SECTION 7: Risk Management & Key Performance Indicators

## 7.1 Risk Assessment & Mitigation Framework
Every potential technical and operational failure mode is evaluated using the Risk Priority Number ($\text{RPN} = \text{Likelihood} \times \text{Impact}$):

![Figure 7.1: Risk Priority Number (RPN) Matrix](assets/diagrams/risk_quadrant.png)

![Figure 7.2: Multi-Layer Pipeline Defense Architecture](assets/diagrams/risk_defense_architecture.png)

![Figure 7.3: Disaster Recovery & Rollback Protocol](assets/diagrams/disaster_recovery_flow.png)

| Risk ID | Failure Mode | Severity | Concrete Engineering Mitigation |
| :--- | :--- | :---: | :--- |
| **R-01** | REST API Downtime / HTTP 429 | **HIGH (16)** | Exponential backoff with random jitter; offline mock snapshot fallback. |
| **R-02** | Schema Drift in Source Data | **MED (12)** | Strict Pydantic contract validation; dynamic attributes stored in `JSONB`. |
| **R-03** | Dirty / Corrupt CSV Files | **HIGH (20)** | Pre-load validation assertions; routing bad rows to `stg_quarantine_records`. |
| **R-04** | System Resource Exhaustion (OOM) | **HIGH (15)** | Chunked streaming (`chunksize=10,000`); Docker container RAM limits. |
| **R-05** | Pipeline Non-Idempotency | **HIGH (15)** | PostgreSQL `ON CONFLICT DO UPDATE` UPSERT; Airflow partition tagging. |

## 7.2 Key Performance Indicators (KPIs)

![Figure 7.4: KPI Dual-Hierarchy Framework](assets/diagrams/kpi_hierarchy.png)

![Figure 7.5: Engineering Operational Pillars](assets/diagrams/kpi_pillars.png)

### Dual-Tier KPI Summary:
1. **Business Performance KPIs**:
   - **Net Sales Revenue**: $\sum [(\text{unit\_price} \times \text{quantity}) - \text{discount} - \text{refund}]$
   - **Average Order Value (AOV)**: $\frac{\text{Total Net Sales Revenue}}{\text{Total Distinct Orders}} \quad (\text{Target} > \$65.00)$
   - **Customer Repeat Purchase Rate**: $\ge 28\%$ across a 90-day cohort window.
2. **Engineering Operational KPIs**:
   - **Batch Execution Latency**: P95 $< 10\text{ minutes}$ for a daily batch.
   - **Data Quality Pass Rate**: $\ge 99.5\%$ valid rows loaded to Gold.
   - **Duplicate Fact Row Rate**: **0.00%** duplicate rows across reruns.
   - **System Availability**: $\ge 99.9\%$ operational uptime.

\newpage

# SECTION 8: Academic Evaluation & Project Execution Plan

## 8.1 Work Breakdown Structure (WBS) & Timeline

![Figure 8.1: Work Breakdown Structure (WBS) Phases](assets/diagrams/wbs_phases.png)

![Figure 8.2: Master Engineering Gantt Schedule](assets/diagrams/gantt_chart.png)

### Milestone Roadmap:
- **Milestone 1 (16 Oct 2026)**: Project Planning, Management & Requirements Gathering — **100% COMPLETED**.
- **Milestone 2 (06 Nov 2026)**: System Analysis, Conceptual Architecture & ERD Design — **100% COMPLETED**.
- **Milestone 3 (30 Nov 2026)**: ETL Implementation, Source Connectors & Airflow DAG — **READY FOR SPRINT**.
- **Milestone 4 (04 Dec 2026)**: Quality Assurance, Final Presentation & Graduation Defense — **SCHEDULED**.

## 8.2 DEPI Capstone Grading Criteria Alignment
The project architecture strictly aligns with the DEPI Capstone Evaluation Rubric:

| Grading Category | Target Weight | Verification Evidence & Deliverable Artifact |
| :--- | :---: | :--- |
| **1. System Architecture & Design** | 25% | Complete Medallion Architecture, Chen Conceptual ERD, UML Component & Deployment Diagrams. |
| **2. ETL Implementation & Code Quality** | 30% | Modular Python packages (`src/`), Airflow DAG-as-code, Docker Compose multi-container reproducibility. |
| **3. Data Quality & Observability** | 20% | Pydantic contracts, Dead-Letter Queue isolation, $\ge 85\%$ test coverage via Pytest, audit telemetry. |
| **4. Analytical Modeling & BI Views** | 15% | Kimball Star Schema DDL, SQL reporting views (AOV, Revenue, Cohorts), Metabase wireframe design. |
| **5. Documentation & Presentation** | 10% | Master IEEE/ISO SRS Document, comprehensive Markdown guides, presentation slides and video demo. |

---

# Appendix: Production PostgreSQL DDL Scripts

### A.1 Bronze Staging DDL (`sql/ddl/01_bronze_staging.sql`)
```sql
CREATE SCHEMA IF NOT EXISTS bronze;

CREATE TABLE bronze.stg_api_products_raw (
    staging_id BIGSERIAL PRIMARY KEY,
    source_endpoint VARCHAR(255) NOT NULL,
    raw_payload JSONB NOT NULL,
    extracted_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP NOT NULL,
    _batch_id VARCHAR(64) NOT NULL
);

CREATE TABLE bronze.stg_customer_orders_raw (
    staging_id BIGSERIAL PRIMARY KEY,
    raw_order_id VARCHAR(100),
    raw_customer_id VARCHAR(100),
    raw_order_date VARCHAR(100),
    raw_product_id VARCHAR(100),
    raw_quantity VARCHAR(50),
    raw_unit_price VARCHAR(50),
    raw_discount VARCHAR(50),
    raw_order_status VARCHAR(50),
    raw_payment_method VARCHAR(50),
    source_filename VARCHAR(255) NOT NULL,
    extracted_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP NOT NULL,
    _batch_id VARCHAR(64) NOT NULL
);
```

### A.2 Gold Star Schema DDL (`sql/ddl/02_gold_star_schema.sql`)
```sql
CREATE SCHEMA IF NOT EXISTS gold;

CREATE TABLE gold.dim_date (
    date_key INT PRIMARY KEY,
    full_date DATE NOT NULL UNIQUE,
    day_of_week INT NOT NULL CHECK (day_of_week BETWEEN 1 AND 7),
    day_name VARCHAR(15) NOT NULL,
    day_of_month INT NOT NULL CHECK (day_of_month BETWEEN 1 AND 31),
    day_of_year INT NOT NULL CHECK (day_of_year BETWEEN 1 AND 366),
    week_of_year INT NOT NULL CHECK (week_of_year BETWEEN 1 AND 53),
    month_number INT NOT NULL CHECK (month_number BETWEEN 1 AND 12),
    month_name VARCHAR(15) NOT NULL,
    quarter INT NOT NULL CHECK (quarter BETWEEN 1 AND 4),
    year INT NOT NULL CHECK (year >= 2000),
    is_weekend BOOLEAN NOT NULL DEFAULT FALSE,
    is_holiday BOOLEAN NOT NULL DEFAULT FALSE,
    fiscal_year INT NOT NULL,
    fiscal_quarter INT NOT NULL CHECK (fiscal_quarter BETWEEN 1 AND 4)
);

CREATE TABLE gold.dim_customer (
    customer_key SERIAL PRIMARY KEY,
    customer_id VARCHAR(100) NOT NULL UNIQUE,
    first_name VARCHAR(100) NOT NULL,
    last_name VARCHAR(100) NOT NULL,
    email_masked VARCHAR(255),
    phone_masked VARCHAR(50),
    street_address VARCHAR(255),
    city VARCHAR(100) NOT NULL,
    state VARCHAR(100),
    country VARCHAR(100) NOT NULL DEFAULT 'Egypt',
    postal_code VARCHAR(20),
    registration_date DATE,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    _valid_from TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP NOT NULL,
    _valid_to TIMESTAMP WITH TIME ZONE,
    _is_current BOOLEAN NOT NULL DEFAULT TRUE,
    _loaded_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP NOT NULL
);

CREATE TABLE gold.dim_product (
    product_key SERIAL PRIMARY KEY,
    product_id VARCHAR(100) NOT NULL,
    title VARCHAR(255) NOT NULL,
    category VARCHAR(100) NOT NULL,
    description TEXT,
    source_system VARCHAR(50) NOT NULL DEFAULT 'API',
    base_price NUMERIC(12, 2) NOT NULL CHECK (base_price >= 0.00),
    current_retail_price NUMERIC(12, 2) NOT NULL CHECK (current_retail_price >= 0.00),
    rating_rate NUMERIC(3, 2) DEFAULT 0.00 CHECK (rating_rate BETWEEN 0.00 AND 5.00),
    rating_count INT DEFAULT 0 CHECK (rating_count >= 0),
    is_available BOOLEAN NOT NULL DEFAULT TRUE,
    _loaded_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP NOT NULL,
    CONSTRAINT uq_product_source UNIQUE (product_id, source_system)
);

CREATE TABLE gold.fact_sales (
    sales_key BIGSERIAL PRIMARY KEY,
    order_id VARCHAR(100) NOT NULL,
    order_item_id INT NOT NULL DEFAULT 1,
    customer_key INT NOT NULL REFERENCES gold.dim_customer (customer_key),
    product_key INT NOT NULL REFERENCES gold.dim_product (product_key),
    date_key INT NOT NULL REFERENCES gold.dim_date (date_key),
    quantity INT NOT NULL CHECK (quantity > 0),
    unit_price NUMERIC(12, 2) NOT NULL CHECK (unit_price >= 0.00),
    discount_amount NUMERIC(12, 2) NOT NULL DEFAULT 0.00 CHECK (discount_amount >= 0.00),
    tax_amount NUMERIC(12, 2) NOT NULL DEFAULT 0.00 CHECK (tax_amount >= 0.00),
    gross_revenue NUMERIC(12, 2) NOT NULL CHECK (gross_revenue >= 0.00),
    net_revenue NUMERIC(12, 2) NOT NULL CHECK (net_revenue >= 0.00),
    order_status VARCHAR(50) NOT NULL DEFAULT 'Completed',
    payment_method VARCHAR(50) NOT NULL DEFAULT 'Credit Card',
    _batch_id VARCHAR(64) NOT NULL,
    _loaded_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP NOT NULL,
    CONSTRAINT uq_order_line_item UNIQUE (order_id, order_item_id)
);
```

### A.3 Silver Dead-Letter Queue DDL (`sql/ddl/03_quarantine_dlq.sql`)
```sql
CREATE SCHEMA IF NOT EXISTS silver;

CREATE TABLE silver.stg_quarantine_records (
    quarantine_id BIGSERIAL PRIMARY KEY,
    source_table VARCHAR(100) NOT NULL,
    source_record_identifier VARCHAR(100),
    raw_record_payload JSONB NOT NULL,
    failure_stage VARCHAR(50) NOT NULL,
    error_code VARCHAR(50) NOT NULL,
    error_message TEXT NOT NULL,
    failed_constraint VARCHAR(100),
    quarantined_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP NOT NULL,
    _batch_id VARCHAR(64) NOT NULL
);
```

### A.4 Index Optimization DDL (`sql/ddl/04_indexes_and_optimizations.sql`)
```sql
CREATE INDEX IF NOT EXISTS idx_fact_sales_customer_key ON gold.fact_sales(customer_key);
CREATE INDEX IF NOT EXISTS idx_fact_sales_product_key ON gold.fact_sales(product_key);
CREATE INDEX IF NOT EXISTS idx_fact_sales_date_key ON gold.fact_sales(date_key);

CREATE INDEX IF NOT EXISTS idx_fact_sales_date_product 
    ON gold.fact_sales(date_key, product_key) INCLUDE (net_revenue, quantity);

CREATE INDEX IF NOT EXISTS idx_fact_sales_date_customer 
    ON gold.fact_sales(date_key, customer_key) INCLUDE (net_revenue);

CREATE INDEX IF NOT EXISTS idx_dim_customer_active 
    ON gold.dim_customer(customer_key) WHERE is_active = TRUE;

CREATE INDEX IF NOT EXISTS idx_dim_product_available 
    ON gold.dim_product(product_key, category) WHERE is_available = TRUE;
```
