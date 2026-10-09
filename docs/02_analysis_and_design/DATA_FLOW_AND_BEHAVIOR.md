# Data Flow & Behavioral Design Specification

**Program**: Digital Egypt Pioneers Initiative (DEPI) — Data Engineering Track  
**Project**: E-Commerce Data Integration & Analytics Pipeline  
**Document**: Data Flow Diagrams (DFD Levels 0, 1, 2), UML Use Cases, Sequence, Activity, State, and Class Diagrams  
**Milestone**: Milestone 2 — System Analysis & Design (Target: 06 November 2026)  
**Primary Architect**: Lead Data Architect & Modeler (`@architect`) & Data Engineer (`@data-engineer`)  
**Status**: APPROVED / PRODUCTION BASELINE  

---

## 1. Executive Behavioral Modeling Overview

This document establishes the dynamic, behavioral, and structural object-oriented models of the **E-Commerce Data Integration & Analytics Pipeline** according to the official DEPI documentation standards:
1. **Data Flow Diagrams (DFD Levels 0, 1, 2)**: Tracing information flow through system boundaries, transformation processes, and physical data stores.
2. **Use Case Modeling**: Actor interactions and formal specifications for core operational use cases.
3. **Sequence & Activity Diagrams**: Temporal task coordination, parallel extraction, error branching, and transactional boundaries.
4. **State Transition Modeling**: Formal finite state machines for pipeline executions and data record lifecycles.
5. **Object-Oriented Class Diagram**: Class hierarchies, interfaces, and methods for the core Python ETL modules (`src/`).

---

## 2. Data Flow Diagrams (DFD)

### 2.1 Level 0: Context Diagram
The Level 0 Context Diagram establishes the highest-level view of the pipeline, illustrating external boundaries and data flows into the central platform:

```mermaid
graph TD
    API["External REST API<br>(Vendor Catalog)"] -->|Product JSON Payloads| SYS("0.0<br>Central E-Commerce<br>Data Pipeline System")
    WEB["Permitted Web Target<br>(Marketplace HTML)"] -->|Scraped Product HTML| SYS
    CSV["Operational Storage<br>(Orders/Customers CSV)"] -->|Flat File Order Batches| SYS

    SYS -->|Audit Logs & Alerts| OPS["Data Platform Ops / Data Engineer"]
    SYS -->|Gold Star Schema & Views| BI["BI & Sales Analysts"]
    SYS -->|Executive Sales Summaries| EXEC["Executive Management (C-Suite)"]
```

---

### 2.2 Level 1: Subsystem Process Decomposition
The Level 1 DFD decomposes the central system into six core functional processes and four distinct data stores, enforcing strict I/O balancing and process-mediated store access:

```mermaid
flowchart TD
    subgraph Sources ["External Sources"]
        S_API["REST API Catalog"]
        S_CSV["Order / Customer CSVs"]
        S_WEB["Web Scraper"]
    end

    subgraph Processes ["Pipeline Functional Processes"]
        P1["1.0<br>Ingest Raw Multi-Source Data"]
        P2["2.0<br>Validate Schema & Enforce Contracts"]
        P3["3.0<br>Transform, Cleanse & Map Surrogate Keys"]
        P4["4.0<br>Load Kimball Star Schema (UPSERT)"]
        P5["5.0<br>Calculate KPIs & Serve Analytical Views"]
        P6["6.0<br>Monitor DLQ & Generate DataOps Alerts"]
    end

    subgraph Stores ["Data Stores (PostgreSQL 16)"]
        D_BRONZE[("D1: Bronze Staging Tables")]
        D_DLQ[("D2: Silver Quarantine DLQ")]
        D_GOLD[("D3: Gold Kimball Star Schema")]
        D_AUDIT[("D4: Pipeline Execution Audit")]
    end

    subgraph Consumers ["Data Consumers (Sinks)"]
        C_OPS["Data Platform Ops / Data Engineer"]
        C_BI["BI & Sales Analysts"]
        C_EXEC["Executive Management (C-Suite)"]
    end

    S_API --> P1
    S_CSV --> P1
    S_WEB --> P1

    P1 -->|Store Raw Payloads| D_BRONZE
    D_BRONZE -->|Read Batch Records| P2

    P2 -->|Isolate Corrupt Records| D_DLQ
    P2 -->|Stream Valid DataFrames| P3

    P3 -->|Cleaned Tuples + Surrogate Keys| P4
    P4 -->|Idempotent Bulk UPSERT| D_GOLD
    P4 -->|Log Batch Statistics| D_AUDIT

    D_GOLD --> P5
    P5 -->|Query Accelerated Views| C_BI
    P5 -->|Executive KPI Summaries| C_EXEC

    D_DLQ --> P6
    D_AUDIT --> P6
    P6 -->|Pipeline Telemetry & DLQ Alerts| C_OPS
```

---

### 2.3 Level 2: Expansion of Process 2.0 & 3.0 (Transform & Quality Gate)
The Level 2 DFD details the internal mechanics of data scrubbing, schema contract enforcement, quarantine isolation, and surrogate key assignment:

```mermaid
flowchart LR
    IN_REC["Raw Staging Record"] --> P2_1["2.1<br>Schema & Type Coercion<br>(Pydantic Contract)"]
    
    P2_1 -- "Malformed Schema / Unparseable Type" --> P2_Q["2.Q<br>Format Error Diagnostic<br>& Route to DLQ"]
    P2_Q --> DLQ_STORE[("Silver DLQ Table")]
    
    P2_1 -- "Valid Contract" --> P2_2["2.2<br>Business Rule Assertions<br>(Price >= 0, Valid Email)"]
    
    P2_2 -- "Constraint Violation" --> P2_Q
    P2_2 -- "Passes All Checks" --> P3_1["3.1<br>PII Masking & String Sanitization<br>(Clean Whitespace, Mask Phone/Email)"]
    
    P3_1 --> P3_2["3.2<br>Temporal & Currency Normalization<br>(Convert to ISO UTC Datetime)"]
    P3_2 --> P3_3["3.3<br>Deduplication Engine<br>(MD5 Row Hash & Composite Key)"]
    P3_3 --> P3_4["3.4<br>Surrogate Key Mapping<br>(Lookup/Generate Integer Keys)"]
    P3_4 --> P3_5["3.5<br>Fact Measure Calculation<br>(Net Revenue = Gross - Discount + Tax)"]
    P3_5 --> OUT_GOLD["Cleaned Gold Row Tuple"]
```

---

## 3. Use Case Modeling & Detailed Specifications

### 3.1 PlantUML Use Case Diagram

```plantuml
@startuml
skinparam actorStyle awesome
skinparam packageStyle rectangle
skinparam defaultFontName "Helvetica"

left to right direction

actor "Airflow Scheduler\n(System Actor)" as Sched
actor "Data Engineer / DataOps" as DE
actor "Operations Manager" as Ops
actor "BI & Sales Analyst" as Analyst

rectangle "E-Commerce Data Integration & Analytics Platform" {
    package "Ingestion & Core Execution" {
        usecase "UC-01: Ingest Multi-Source Data\n(API, Scraper, CSV)" as UC01
        usecase "UC-02: Quarantine Malformed Records\n(Dead-Letter Queue)" as UC02
        usecase "UC-03: Execute Idempotent Daily\nStar Schema Load" as UC03
    }
    
    package "Monitoring & Operations" {
        usecase "UC-05: Monitor Pipeline Telemetry\n& SLA Miss Alerts" as UC05
        usecase "UC-06: Inspect & Reprocess\nQuarantined Records" as UC06
    }
    
    package "Analytics & Reporting" {
        usecase "UC-04: Query Daily Sales &\nAOV Reporting Views" as UC04
    }
}

Sched --> UC01
Sched --> UC03
UC01 ..> UC02 : <<include>>
UC03 ..> UC05 : <<include>>

DE --> UC05
DE --> UC06

Ops --> UC04
Analyst --> UC04

@enduml
```

---

### 3.2 Formal Use Case Specifications

#### UC-01: Ingest Multi-Source E-Commerce Data
- **Primary Actor**: Apache Airflow Scheduler (Triggered via cron `0 4 * * *`).
- **Secondary Actor**: Senior Data Engineer (`@data-engineer`).
- **Pre-Conditions**:
  1. Docker containers (`postgres-warehouse`, `airflow-scheduler`) are in healthy state.
  2. External REST API endpoint is reachable; CSV source files reside in `/data/raw/`.
- **Main Success Scenario**:
  1. Airflow triggers `extract_sources` task passing current batch date partition `ds`.
  2. The REST API extractor connects to vendor endpoint using exponential backoff retry.
  3. The CSV extractor reads batched order and customer files with chunked streaming.
  4. The web scraper parses target catalog pages respecting rate limits.
  5. Extracted raw payloads are written to `bronze.stg_api_products_raw` and `bronze.stg_customer_orders_raw`.
  6. Extraction metadata (row count, status) is logged to the audit table.
- **Alternate / Failure Flows**:
  - *4a. External API returns HTTP 429 / 503*: Extractor catches exception, retries 5 times with jitter. If failures persist, activates fallback mock snapshot (`mock_api_products.json`) and flags warning in Airflow logs.
- **Post-Conditions**: Raw data safely persisted in Bronze staging tables; next DAG validation task unblocked.

---

#### UC-02: Quarantine Malformed Records (Dead-Letter Queue)
- **Primary Actor**: Data Quality Gate Module (`@data-qa`).
- **Pre-Conditions**: Raw staging tables populated with current batch records.
- **Main Success Scenario**:
  1. The validation module reads staged records and applies Pydantic schema contracts.
  2. Records are evaluated against business rules: positive unit price, valid ISO dates, non-null customer keys.
  3. Malformed rows (e.g. unescaped commas, negative sale amounts) are separated from valid rows.
  4. For every malformed row, the original raw string, error code, and failure stage are written to `silver.stg_quarantine_records`.
  5. The valid rows proceed to downstream transformation.
  6. Quality pass rate is calculated and compared against the $\ge 99.5\%$ SLA.
- **Alternate / Failure Flows**:
  - *5a. Quarantine rate exceeds 5.0% threshold*: Pipeline raises a critical alert to Airflow on-failure callback, halting the batch to prevent corrupt data proliferation.
- **Post-Conditions**: Corrupt rows isolated without crashing the pipeline; valid records pass to transformation.

---

#### UC-03: Execute Idempotent Daily Star Schema Load
- **Primary Actor**: Apache Airflow Scheduler / Database Loader (`@data-engineer`).
- **Pre-Conditions**: Validated records transformed and enriched into fact and dimension tuples.
- **Main Success Scenario**:
  1. Loader initiates an atomic database transaction (`BEGIN TRANSACTION`).
  2. Conformed dimensions (`dim_customer`, `dim_product`, `dim_date`) are loaded using `ON CONFLICT (natural_key) DO UPDATE`.
  3. Surrogate keys are fetched and joined to transactional order lines.
  4. Sales facts are bulk inserted into `gold.fact_sales` using `ON CONFLICT (order_id, order_item_id) DO UPDATE`.
  5. Transaction commits atomically (`COMMIT`).
  6. Database statistics (`ANALYZE`) updated.
- **Alternate / Failure Flows**:
  - *4a. Foreign key constraint violation occurs during fact load*: Transaction triggers `ROLLBACK`; no partial rows committed; error logged to `pipeline_execution_audit`.
- **Post-Conditions**: Gold Star Schema updated with zero duplicate rows; analytical queries instantly reflect new batch data.

---

#### UC-04: Generate Daily Revenue and AOV Analytical Reports
- **Primary Actor**: BI & Sales Analyst (`@analytics-engineer`).
- **Pre-Conditions**: Gold layer updated and validated for target date.
- **Main Success Scenario**:
  1. Analyst connects BI tool (Metabase / Power BI / SQL client) to PostgreSQL warehouse.
  2. Analyst selects `gold.view_daily_sales_revenue` or `gold.view_customer_cohort_retention`.
  3. PostgreSQL executes the query leveraging B-Tree indexes on `date_key` and composite indexes.
  4. Results return in $< 2.0\text{ seconds}$ showing daily Net Revenue, GMV, Order Count, and AOV.
- **Alternate / Failure Flows**:
  - *3a. Query requires date range outside generated date dimension*: View returns empty result set; system raises diagnostic prompt to execute `dim_date` generation script for missing years.
- **Post-Conditions**: Executive and commercial leadership consume accurate, trusted analytics.

---

## 4. UML Sequence Diagram: End-to-End Pipeline Execution

The Sequence Diagram below details the temporal message passing and task orchestration during an automated Airflow batch run:

```plantuml
@startuml
autonumber
skinparam defaultFontName "Helvetica"
skinparam sequenceMessageAlign center
skinparam BoxPadding 10

box "Orchestrator" #E8EAF6
actor "Airflow Scheduler" as Sched
end box

box "ETL Engine (Python 3.11)" #E0F2F1
participant "API / CSV Extractor" as Ext
participant "Data Quality Gate" as DQ
participant "Star Transformer" as Trf
participant "Postgres Loader" as Loader
end box

box "PostgreSQL 16 Warehouse" #FFF3E0
database "Bronze Staging" as Bronze
database "Silver DLQ" as DLQ
database "Gold Star Schema" as Gold
database "Audit Log" as Audit
end box

Sched -> Ext: Trigger extract_task(batch_id, ds)
activate Ext
Ext -> Ext: Fetch REST API with Backoff & Parse CSVs
Ext -> Bronze: Bulk INSERT raw payloads
Bronze --> Ext: Insert Confirmation
Ext --> Sched: Task Complete (Extracted OK)
deactivate Ext

Sched -> DQ: Trigger validate_task(batch_id)
activate DQ
DQ -> Bronze: SELECT * FROM stg_* WHERE batch_id = ?
Bronze --> DQ: Return Raw DataFrames
DQ -> DQ: Evaluate Pydantic Contracts & Assertions

alt Records Fail Quality Check
    DQ -> DLQ: INSERT INTO stg_quarantine_records
    DLQ --> DQ: Quarantined OK
end

DQ --> Sched: Task Complete (Pass Rate >= 99.5%)
deactivate DQ

Sched -> Trf: Trigger transform_task(batch_id)
activate Trf
Trf -> Bronze: SELECT * FROM stg_* WHERE batch_id = ? AND is_valid = TRUE
Bronze --> Trf: Return Validated Staging DataFrames
Trf -> Trf: Sanitize Strings, Mask PII, Normalize UTC
Trf -> Trf: Calculate Net Revenue & Map Surrogate Keys
Trf --> Sched: Transformation Complete (Tuples Ready)
deactivate Trf

Sched -> Loader: Trigger load_task(batch_id)
activate Loader
Loader -> Gold: BEGIN TRANSACTION
Loader -> Gold: UPSERT dim_customer & dim_product
Loader -> Gold: UPSERT fact_sales ON CONFLICT DO UPDATE
alt Constraint Failure
    Gold --> Loader: DB Error
    Loader -> Gold: ROLLBACK
    Loader --> Sched: Task FAILED
else Success
    Loader -> Gold: COMMIT
    Loader -> Audit: INSERT INTO pipeline_execution_audit (SUCCESS)
    Loader --> Sched: Task Complete (Loaded OK)
end
deactivate Loader

@enduml
```

---

## 5. UML Activity Diagram: Execution Logic & Decision Branching

The Activity Diagram models decision forks, parallel extraction branches, and transaction commit/rollback guards:

```plantuml
@startuml
skinparam defaultFontName "Helvetica"
skinparam activityDiamondBackgroundColor #FFF9C4
skinparam activityDiamondBorderColor #FBC02D
skinparam activityBackgroundColor #E1F5FE
skinparam activityBorderColor #0288D1
skinparam activityBarColor #212121

start
:Start Airflow Scheduled Run;

fork
    :Extract Product REST API\n(Exponential Backoff);
fork again
    :Extract Customer & Orders CSV\n(Chunked Parser);
fork again
    :Extract Competitor Prices\n(Rate-Limited Scraper);
end fork

:Persist Raw Payloads to Bronze Staging;

if (Evaluate Schema Contracts\n& Business Assertions) then (Passes Assertion)
    :Sanitize Data, Mask PII\n& Standardize UTC Datetime;
    :Resolve Surrogate Keys\n& Calculate Financial Metrics;
    :Database: BEGIN TRANSACTION;
    :Load / UPSERT Dimensions\n(dim_customer, dim_product, dim_date);
    :Bulk UPSERT fact_sales\n(ON CONFLICT DO UPDATE);
    if (Database Constraints\nSatisfied?) then (Success)
        :Database: COMMIT Transaction\n& ANALYZE Tables;
        :Write Audit Log: SUCCESS;
        :Warm Analytical SQL Views;
        stop
    else (Integrity Error)
        :Database: ROLLBACK\n& Log Critical Alert;
        :Write Audit Log: FAILED;
        stop
    endif
else (Violates Assertion)
    :Isolate Malformed Rows\nto Silver DLQ Table;
    :Log Quarantine Telemetry\n& Send Alert;
    stop
endif

@enduml
```

---

## 6. UML State Transition Diagrams

### 6.1 Pipeline Batch Run State Machine

```mermaid
stateDiagram-v2
    [*] --> PENDING: Airflow Cron Triggered
    PENDING --> EXTRACTING: Worker Assigned
    EXTRACTING --> VALIDATING: Raw Data Loaded to Bronze
    EXTRACTING --> FAILED: API Timeout / Network Exhausted
    
    VALIDATING --> TRANSFORMING: Quality Gate Passed (>= 99.5%)
    VALIDATING --> FAILED: Quarantine SLA Breached (> 5.0%)
    
    TRANSFORMING --> LOADING: Fact/Dim Tuples Generated
    TRANSFORMING --> FAILED: Unexpected Transform Error
    
    LOADING --> AUDITING: Transaction Committed
    LOADING --> FAILED: Constraint Violation / Rollback
    
    AUDITING --> COMPLETED: Audit Record Persisted
    FAILED --> [*]
    COMPLETED --> [*]
```

---

### 6.2 Data Record Lifecycle State Machine

```mermaid
stateDiagram-v2
    [*] --> RAW_INGESTED: Captured into Bronze Staging
    
    state Validation_Choice <<choice>>
    RAW_INGESTED --> Validation_Choice: Quality Gate Evaluation
    
    Validation_Choice --> QUARANTINED: Fails Contract / Dirty Data
    Validation_Choice --> VALIDATED: Passes Contract & Range Checks
    
    QUARANTINED --> AUDITED: Stored in stg_quarantine_records
    AUDITED --> [*]
    
    VALIDATED --> ENRICHED: PII Masked, Datetime UTC, Keys Assigned
    ENRICHED --> GOLD_LOADED: Committed to fact_sales or dim_*
    GOLD_LOADED --> CONSUMED_BY_BI: Aggregated via Analytical Views
    CONSUMED_BY_BI --> [*]
```

---

## 7. UML Class Diagram: Object-Oriented ETL Architecture

The Class Diagram below establishes the modular object-oriented architecture implemented in `src/`:

```plantuml
@startuml
skinparam classAttributeIconSize 0
skinparam defaultFontName "Helvetica"
skinparam class {
    BackgroundColor #F1F8E9
    BorderColor #558B2F
}

abstract class BaseExtractor {
    # source_name: str
    # batch_id: str
    + __init__(source_name: str, batch_id: str)
    + {abstract} extract() : pd.DataFrame
    # log_extraction_metrics(row_count: int) : void
}

class RestApiExtractor {
    - base_url: str
    - timeout_seconds: int
    - max_retries: int
    + __init__(base_url: str, batch_id: str)
    + extract() : pd.DataFrame
    - _execute_request_with_backoff(endpoint: str) : dict
}

class CsvExtractor {
    - file_path: str
    - chunk_size: int
    + __init__(file_path: str, chunk_size: int, batch_id: str)
    + extract() : pd.DataFrame
    + extract_chunks() : Generator[pd.DataFrame]
}

class WebScraperExtractor {
    - target_url: str
    - rate_limit_delay: float
    + __init__(target_url: str, batch_id: str)
    + extract() : pd.DataFrame
    - _parse_html_catalog(html_content: str) : list
}

class DataQualityGate {
    - error_records: list
    - pass_rate: float
    + evaluate(df: pd.DataFrame, schema_model: Any) : Tuple[pd.DataFrame, pd.DataFrame]
    + check_referential_integrity(fact_df: pd.DataFrame, dim_keys: set) : bool
    + get_pass_rate() : float
}

class DataCleaner {
    + clean_customer_data(df: pd.DataFrame) : pd.DataFrame
    + clean_order_data(df: pd.DataFrame) : pd.DataFrame
    + mask_pii(text: str, mask_type: str) : str
    + normalize_to_utc(date_series: pd.Series) : pd.Series
}

class StarSchemaTransformer {
    - cleaner: DataCleaner
    + __init__(cleaner: DataCleaner)
    + build_dim_date(start_year: int, end_year: int) : pd.DataFrame
    + build_dim_customer(raw_customers: pd.DataFrame) : pd.DataFrame
    + build_dim_product(raw_products: pd.DataFrame) : pd.DataFrame
    + build_fact_sales(orders: pd.DataFrame, dim_lookup: dict) : pd.DataFrame
}

class PostgresDataLoader {
    - db_connection_uri: str
    - connection_pool: Any
    + __init__(db_connection_uri: str)
    + stage_raw_data(table_name: str, df: pd.DataFrame) : int
    + upsert_dimension(table_name: str, df: pd.DataFrame, conflict_key: str) : int
    + upsert_fact(df: pd.DataFrame, conflict_keys: list) : int
    + route_to_quarantine(quarantine_df: pd.DataFrame) : int
    + log_audit_run(audit_payload: dict) : void
}

BaseExtractor <|-- RestApiExtractor
BaseExtractor <|-- CsvExtractor
BaseExtractor <|-- WebScraperExtractor

StarSchemaTransformer *--> DataCleaner : "composes / owns"
DataQualityGate ..> BaseExtractor : Validates Output
PostgresDataLoader ..> StarSchemaTransformer : Consumes Gold DataFrames
PostgresDataLoader ..> DataQualityGate : Consumes Quarantined Rows

@enduml
```
