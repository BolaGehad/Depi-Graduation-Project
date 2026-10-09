# Risk Assessment & Mitigation Management Plan

**Program**: Digital Egypt Pioneers Initiative (DEPI) — Data Engineering Track  
**Project**: E-Commerce Data Integration & Analytics Pipeline  
**Document**: Risk Matrix, Failure Mode Analysis & Engineering Mitigations  
**Current Date**: 09 October 2026  
**Primary Overseer**: `@data-qa` & `@data-engineer` (DEPI Engineering Fellow)  
**Status**: APPROVED / ACTIVE  

---

## 1. Risk Management Framework

Data engineering pipelines operating in heterogeneous environments face severe operational risks including third-party endpoint volatility, unpredictable source schemas, dirty input data, and infrastructure limits. This document establishes an engineering risk framework to proactively identify, quantify, monitor, and mitigate risks across the lifecycle of the **E-Commerce Data Integration & Analytics Pipeline**.

### 1.1 Risk Scoring Methodology
Every identified failure mode is evaluated using a standard **Risk Priority Number (RPN)**:

$$\text{RPN} = \text{Likelihood (1–5)} \times \text{Impact (1–5)}$$

```mermaid
quadrantChart
    title Risk Priority Matrix
    x-axis Low Likelihood --> High Likelihood
    y-axis Low Impact --> High Impact
    quadrant-1 High Priority / Immediate Mitigation
    quadrant-2 High Impact / Plan Contingency
    quadrant-3 Low Priority / Monitor
    quadrant-4 Medium Priority / Operational Control
    "R-01: API Failures & Rate Limits": [0.8, 0.7]
    "R-02: Schema Drift": [0.65, 0.8]
    "R-03: Dirty CSV Data": [0.9, 0.75]
    "R-04: System Memory Limits (OOM)": [0.55, 0.85]
    "R-05: Non-Idempotent Pipeline Re-runs": [0.5, 0.9]
    "R-06: Scraper Anti-Bot Blocking": [0.75, 0.6]
    "R-07: Airflow Deadlocks / Scheduler Crash": [0.4, 0.75]
    "R-08: Solo Developer Schedule Slippage": [0.45, 0.85]
```

- **Likelihood Scale (1 to 5)**:  
  1 = Rare ($< 5\%$), 2 = Unlikely ($10\%$), 3 = Moderate ($25\%$), 4 = Likely ($50\%$), 5 = Frequent / Almost Certain ($> 75\%$).
- **Impact Scale (1 to 5)**:  
  1 = Negligible (minor log noise), 2 = Minor (temporary delay in non-critical task), 3 = Moderate (bad records dropped), 4 = Critical (pipeline crash, partial corrupted data), 5 = Catastrophic (permanent data loss, silent corrupted financial reports).
- **Severity Tiers**:
  - **High Severity (RPN 15–25)**: Mandatory architectural control required prior to production deployment.
  - **Medium Severity (RPN 8–14)**: Automated operational safeguards and alerting required.
  - **Low Severity (RPN 1–7)**: Standard logging and routine monitoring.

---

## 2. Comprehensive Risk Register

The table below catalogs the identified operational, technical, and project management risks:

| Risk ID | Risk Category | Failure Mode / Event Description | Likelihood (1-5) | Impact (1-5) | RPN | Severity Tier | Primary Role Owner |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| **R-01** | External Ingestion | **REST API Failures & Rate Limiting**: The external product API returns HTTP 429 (Too Many Requests), HTTP 500/503 (Server Error), or hangs on slow connections. | 4 | 4 | **16** | **HIGH** | `@data-engineer` |
| **R-02** | Data Contracts | **Schema Drift & Data Evolution**: Source API or CSV changes column names (e.g. `product_price` $\to$ `price_usd`), adds new attributes, or shifts data types unexpectedly. | 3 | 4 | **12** | **MEDIUM** | `@architect` |
| **R-03** | Data Quality | **Dirty & Malformed CSV Records**: Unescaped commas in text fields, null customer primary keys, duplicate order IDs, negative sale amounts, or invalid ISO date strings. | 5 | 4 | **20** | **HIGH** | `@data-qa` |
| **R-04** | Infrastructure | **System Resource Exhaustion (OOM & Disk Full)**: Loading massive CSVs into Pandas blows worker memory; unbounded Docker container logs exhaust local disk space. | 3 | 5 | **15** | **HIGH** | `@devops` |
| **R-05** | Pipeline Reliability | **Non-Idempotent Pipeline Re-runs**: Re-executing a failed DAG or backfilling historic dates inserts duplicate sales rows, inflating financial totals. | 3 | 5 | **15** | **HIGH** | `@data-engineer` |
| **R-06** | Web Extraction | **Web Scraper Anti-Bot Blocks & DOM Changes**: E-commerce website changes its HTML/CSS class structure or blocks scraper requests with HTTP 403 / Cloudflare challenges. | 4 | 3 | **12** | **MEDIUM** | `@data-engineer` |
| **R-07** | Orchestration | **Airflow Scheduler Deadlocks & Zombie Tasks**: Unhandled task timeouts lock database connection pools, causing DAG runs to hang indefinitely. | 2 | 4 | **8** | **MEDIUM** | `@devops` |
| **R-08** | Project Governance | **Solo Developer Schedule Slippage**: Unforeseen technical complexity or illness delays milestone delivery past the rigid 16-Oct or 30-Nov DEPI deadlines. | 3 | 4 | **12** | **MEDIUM** | **Lead Fellow** |

---

## 3. Concrete Engineering Mitigations

```mermaid
flowchart TD
    subgraph Ingestion_Defenses ["Ingestion Layer Defenses"]
        R1_M["Exponential Backoff with Jitter<br>+ Local Mock Fallback Cache"]
        R6_M["User-Agent Rotation & Rate Limits<br>+ CSS Fallback Selectors"]
    end

    subgraph Validation_Defenses ["Data Quality Defenses"]
        R2_M["Pydantic Schema Contract Validation<br>+ Schema Versioning"]
        R3_M["Dead-Letter Queue (DLQ Table)<br>+ Multi-stage Cleansing Suite"]
    end

    subgraph Storage_Defenses ["Database & Execution Defenses"]
        R4_M["Chunked File Streaming (chunksize=10,000)<br>+ Docker Container Memory Caps"]
        R5_M["Idempotent UPSERT (ON CONFLICT)<br>+ Staging Table Swap Pattern"]
        R7_M["Airflow Task Timeouts (execution_timeout)<br>+ Connection Pooling & SLA Callbacks"]
    end

    Ingestion_Defenses --> Validation_Defenses
    Validation_Defenses --> Storage_Defenses
```

### 3.1 Mitigation for R-01: REST API Failures & Rate Limiting
- **Exponential Backoff with Jitter**: Ingestion modules utilize `urllib3` / `requests.adapters.HTTPAdapter` configured with `max_retries=5` and exponential backoff factors ($2^n + \text{random\_jitter}$).
- **Circuit Breaker Pattern**: If an external API returns 5 consecutive HTTP 5xx errors, the extractor halts requests and raises a clean alert rather than hammering the vendor.
- **Offline Mock Fallback**: In development or during catastrophic upstream outages, the extractor seamlessly pivots to a versioned raw JSON snapshot located in `tests/fixtures/mock_api_products.json` to enable uninterrupted pipeline execution.

### 3.2 Mitigation for R-02: Schema Drift & Field Evolution
- **Pydantic Contract Validation**: Ingestion models parse incoming payloads against strict Pydantic schemas. Unrecognized additional fields are safely captured in a flexible `metadata_extra` JSONB column rather than failing the parse.
- **Critical Field Guardrails**: Core business keys (`product_id`, `category`, `base_price`) are marked non-nullable. If an essential key is missing, only the affected row is routed to the quarantine table while valid rows continue processing.
- **Schema Drift Alerting**: A schema hash check compares current column lists with baseline schemas. Any deviation generates a warning in the Airflow log.

### 3.3 Mitigation for R-03: Dirty & Malformed CSV Records
- **Dead-Letter Queue (DLQ / Quarantine Table)**: Rather than crashing the entire batch when encountering an invalid record (e.g., negative order total, invalid email, null customer ID), the system isolates bad rows into `stg_quarantine_records` alongside error diagnostic codes and original raw strings.
- **Deduplication Strategy**: Duplicate records are identified using composite business keys (`order_id`, `order_date`, `customer_id`) and an MD5 hash of the row payload. When collisions occur, the latest record is preserved using Pandas `drop_duplicates(keep='last')`.
- **Defensive Type Coercion**: Timestamps are parsed using strict ISO format parsers with explicit UTC timezone localization (`pd.to_datetime(col, utc=True, errors='coerce')`). Unparseable dates fall back to a sentinel null and are quarantined.

### 3.4 Mitigation for R-04: System Resource Exhaustion (OOM & Disk Space)
- **Chunked File Streaming**: Large CSV ingestion employs Pandas chunked processing (`chunksize=10_000`) or line-by-line generators, maintaining a flat memory footprint $< 300\text{ MB}$ regardless of source file volume.
- **Efficient Data Types**: High-cardinality text fields are mapped to optimized categories or string types; integers are downcast from `int64` to `int32` or `int16`.
- **Database Bulk Loading**: Cleaned records bypass slow single-row `INSERT` statements in favor of PostgreSQL `COPY` commands or batch inserts (`execute_values` with `page_size=5000`).
- **Docker Resource Constraints**: Docker Compose enforces hard limits (`mem_limit: 4g` for Airflow, `mem_limit: 2g` for PostgreSQL) and configures Docker log rotation (`max-size: "10m"`, `max-file: "3"`).

### 3.5 Mitigation for R-05: Non-Idempotent Pipeline Re-runs
- **PostgreSQL UPSERT Semantics**: All table loads employ `ON CONFLICT (business_key) DO UPDATE` or staging-table swap logic.
- **Atomic Transactional Batches**: Database loads occur inside explicit transaction blocks (`BEGIN TRANSACTION; ... COMMIT;`). If any task fails midway, the database rolls back completely to the pre-run state, preventing partial data corruption.
- **Airflow Execution Date Partitioning**: Data loads and intermediate staging files are partitioned by Airflow's logical execution date (`ds`), guaranteeing that re-running DAG execution `2026-10-15` only impacts that specific partition.

### 3.6 Mitigation for R-06: Web Scraper Anti-Bot Blocking & DOM Shifts
- **Polite Scraping Policy**: Scraper enforces randomized request intervals ($1.5\text{ to }3.5\text{ seconds}$ delay), rotates realistic `User-Agent` headers, and caches scraped pages locally.
- **DOM Selector Fallbacks**: Parser uses multiple redundant CSS selectors (e.g. `[data-testid='price']`, `.product-price`, `.price-tag`) to insulate against minor frontend redesigns.
- **Robots.txt Compliance**: Extractor queries `robots.txt` upon initialization and respects disallow directives.

### 3.7 Mitigation for R-07: Airflow Scheduler Deadlocks & Zombie Tasks
- **Task-Level Execution Timeouts**: Every Airflow task specifies an explicit `execution_timeout=timedelta(minutes=15)`. Tasks exceeding this limit are terminated automatically to free connection slots.
- **Connection Pool Isolation**: PostgreSQL connections in Airflow utilize dedicated connection pools with strict limits (`max_connections=20`), preventing worker starvation.
- **Task Retries with Exponential Backoff**: Tasks are configured with `retries=3` and `retry_delay=timedelta(minutes=2)`.

### 3.8 Mitigation for R-08: Solo Developer Schedule Slippage
- **Strict MVP Scope Prioritization**: The implementation cleanly separates mandatory core deliverables (API + CSV $\to$ Postgres Star Schema $\to$ Airflow DAG $\to$ SQL views) from optional extensions (Docker containerization, CI/CD, web scraping).
- **Timeboxed Sprints**: Daily milestones are tracked on the Master Gantt chart. If a feature hits a 4-hour blocker, it is escalated to the virtual `@architect` to simplify the technical design before continuing.

---

## 4. Disaster Recovery & Rollback Protocols

```mermaid
sequenceDiagram
    autonumber
    actor Admin as Engineering Lead (@data-qa)
    participant AF as Apache Airflow
    participant DB as PostgreSQL Warehouse
    participant DLQ as Quarantine / DLQ Table
    participant BKP as Automated DB Backup

    AF->>AF: Pipeline Task Fails (Post-Load Quality Gate)
    AF->>Admin: Trigger On-Failure Callback (Log Alert)
    Admin->>AF: Pause DAG Schedule
    Admin->>DB: Execute Rollback Script (scripts/rollback_batch.sh)
    DB->>DB: ROLLBACK Transaction / Revert to Previous Staging Snapshot
    Admin->>DLQ: Inspect Corrupted Row Hashes in stg_quarantine_records
    Admin->>AF: Trigger Dry-Run Validation on Fixed Batch
    AF->>DB: Re-execute Pipeline with Idempotent UPSERT
    DB-->>AF: 100% Quality Gate Passed
    AF->>Admin: Resume Normal Scheduled Operations
```

1. **Automated Point-in-Time Backups**: A lightweight cron task triggers daily `pg_dump` exports of the Gold schema before the scheduled 06:00 AM UTC ETL execution, retaining rolling 7-day snapshots.
2. **One-Command Rollback**: The project includes a dedicated rollback script (`scripts/rollback_batch.sh`) that accepts an execution date parameter to safely purge and restore fact records for any specific batch run.
3. **Quarantine Audit & Reprocessing**: An automated query exports unprocessable records from `stg_quarantine_records` into a CSV diagnostic report for inspection without disrupting active analytical queries.
