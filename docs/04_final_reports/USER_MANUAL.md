# DEPI Capstone Data Platform: User Manual & Operator Runbook

**Program**: Digital Egypt Pioneers Initiative (DEPI) — Data Engineering Track  
**Project**: E-Commerce Data Integration & Analytics Pipeline  
**Document**: Production Operator Runbook, System Administration Guide & Disaster Recovery Manual  
**Target Delivery Window**: October 2026 – December 2026  
**Primary Authors**: DevOps & DataOps Engineer (`@devops`) & Senior Data Engineer (`@data-engineer`)  
**Status (2026-12-06 Verified)**: Verified operator runbook; Docker Compose (`postgres-warehouse` on `5433`, `airflow-webserver` on `8080`, `airflow-scheduler`, `pgadmin-ui` on `5050`), Airflow DAG, and Streamlit BI (`8501`) have passed end-to-end verification. See [`../agent/REPORT.md`](../agent/REPORT.md).

---

## 1. System Overview & Platform Architecture

The **E-Commerce Data Integration & Analytics Pipeline** is an enterprise data engineering platform designed to ingest multi-channel retail operations data (REST APIs, flat files, and web scraping), validate records against strict Pydantic contracts, and load them into a **Ralph Kimball Star Schema** hosted on **PostgreSQL 16**.

Workflow orchestration is governed by **Apache Airflow 2.9.2**, and analytical metrics are delivered via pre-computed PostgreSQL views and an interactive **Streamlit BI Dashboard**.

```mermaid
graph TD
    subgraph Multi-Container Topology
        A[Airflow Webserver - Port 8080] --- S[Airflow Scheduler]
        S --> PG[(PostgreSQL 16 DW - Host Port 5433)]
        PGA[pgAdmin 4 - Port 5050] --> PG
        ST[Streamlit BI - Port 8501] --> PG
    end
    subgraph Storage Schemas
        PG --> B[Bronze Schema: Raw Payloads]
        PG --> Q[Silver Schema: Dead-Letter Queue]
        PG --> G[Gold Schema: Star Dimensions & Fact Sales]
        PG --> AU[Gold Schema: Execution Audit Logs]
    end
```

---

## 2. Prerequisites & System Requirements

### 2.1 Hardware Requirements
- **CPU**: 4-core 64-bit x86_64 processor (or Apple Silicon / ARM64 via emulation)
- **RAM**: Minimum 8 GB RAM (16 GB recommended for full Docker Compose stack)
- **Disk Space**: At least 15 GB free disk storage for Docker images, persistent PostgreSQL volumes, and raw flat files.

### 2.2 Software Prerequisites
- **Docker Engine**: Version `24.0.0` or newer (`docker --version`)
- **Docker Compose**: Version `2.20.0` or newer (`docker compose version`)
- **Python**: Version `3.11+` (required if running tests or CLI scripts on the host)
- **GNU Make**: For automation shortcuts (`make --version`)

---

## 3. Environment Setup & Step-by-Step Initialization

### Step 1: Clone Repository & Create Environment Configuration
Clone the repository and copy the sanitized environment template:
```bash
git clone https://github.com/example/depi-ecommerce-pipeline.git
cd "Depi Project"
cp .env.example .env
```
*(The default `.env` is pre-configured with local credentials and ready to run immediately).*

### Step 2: Generate Synthetic Seed Datasets
Generate 1,000 realistic Egyptian customer profiles, 10,000 order transactions (with intentional 2% dirty records for DLQ verification), and mock catalog fixtures:
```bash
make seed-data
# Alternatively:
python3 scripts/generate_sample_data.py
```

### Step 3: Build & Launch Docker Container Stack
Build the custom ETL Airflow container image and launch all services:
```bash
make build
make up
```

Verify that all containers are healthy:
```bash
make ps
# Expected healthy containers:
# - postgres-warehouse (Up, healthy)
# - airflow-init (Exited 0)
# - airflow-webserver (Up, healthy)
# - airflow-scheduler (Up, healthy)
# - pgadmin-ui (Up)
```

---

## 4. Airflow Orchestration & Pipeline Operations Guide

### 4.1 Accessing the Airflow Web Console
1. Open your browser and navigate to: **[http://localhost:8080](http://localhost:8080)**
2. Enter default administrative credentials:
   - **Username**: `admin`
   - **Password**: `admin`

### 4.2 Unpausing and Triggering the Pipeline
1. On the DAGs inventory page, find `ecommerce_etl_dag`.
2. Toggle the switch on the left from **PAUSED** to **ACTIVE**.
3. Trigger an immediate execution:
   - Click the **Play button (Trigger DAG)** on the right side of the row.
   - Alternatively, execute via terminal:
     ```bash
     make trigger-dag
     ```

### 4.3 Monitoring Pipeline Execution & Viewing Logs
- **Graph View**: Displays real-time task transitions:
  $$\text{health\_check} \longrightarrow [\text{extract\_api}, \text{extract\_csv}, \text{extract\_scraper}] \longrightarrow \text{validate\_quality} \longrightarrow \text{transform\_load} \longrightarrow \text{audit\_log}$$
- **Color Codes**: Dark Green = Success, Red = Failed, Yellow = Upstream Failed, Bright Green = Running.
- **Reading Task Logs**: Click any task box (e.g. `validate_quality_gate`) and select **Log** to view structured telemetry, row counts, and data quality pass rates.

---

## 5. Database Administration & Querying Guide

### 5.1 CLI Access via psql
Open an interactive `psql` session into the PostgreSQL warehouse:
```bash
make psql
# Equivalent to: docker exec -it postgres-warehouse psql -U airflow -d ecommerce_dw
```

### 5.2 Access via pgAdmin 4 Web Console
1. Navigate to: **[http://localhost:5050](http://localhost:5050)**
2. Log in with pgAdmin credentials:
   - **Email**: `admin@ecommerce.local`
   - **Password**: `admin`
3. Add a new server connection:
   - **Name**: `E-Commerce Data Warehouse`
   - **Host name**: `postgres-warehouse` (or `localhost` with port `5433` if connecting from external tool)
   - **Port**: `5432` (inside Docker network) / `5433` (from host)
   - **Maintenance Database**: `ecommerce_dw`
   - **Username**: `airflow`
   - **Password**: `airflow`

### 5.3 Essential Verification SQL Queries
```sql
-- 1. Inspect Gold Fact Table record counts
SELECT COUNT(*) AS total_sales_records FROM gold.fact_sales;

-- 2. Check Customer and Product Dimension row counts
SELECT COUNT(*) AS customers FROM gold.dim_customer;
SELECT COUNT(*) AS products FROM gold.dim_product;

-- 3. Query Daily Sales Revenue View
SELECT * FROM gold.view_daily_sales_revenue ORDER BY sale_date DESC LIMIT 7;

-- 4. Check Pipeline SLA Audit Log
SELECT dag_id, execution_date, duration_seconds, rows_loaded_fact_sales, quality_pass_rate_pct, status
FROM gold.pipeline_execution_audit
ORDER BY created_at DESC LIMIT 5;
```

---

## 6. Live Analytical BI Dashboard Guide

Launch the interactive Business Intelligence dashboard:
```bash
make dashboard
```
Open **[http://localhost:8501](http://localhost:8501)** in your browser to access the 4 analytical portals:

1. **Screen 1: Executive Sales & Revenue Overview**:
   - High-level metric cards: Net Revenue, GMV, AOV, Total Completed Orders.
   - Bar/Line combo chart: Daily revenue trajectory and volume.
   - Payment method share donut chart.
   - Regional Egyptian governorate breakdown table.
2. **Screen 2: Product & Margin Performance**:
   - Category margin velocity and revenue distribution.
   - Vendor catalog vs. scraped marketplace competitor price variance tracker.
3. **Screen 3: Customer Lifecycle & Retention Cohorts**:
   - 90-day retention cohort matrix heatmap.
   - Repeat purchase rate, average purchase frequency, churn risk accounts.
4. **Screen 4: Pipeline Quality & DLQ Observability**:
   - Real-time Silver DLQ rejection breakdown (`ERR_NEGATIVE_PRICE`, `ERR_NULL_PK`, `ERR_INVALID_DATE`).
   - Data quality SLA health summary.

---

## 7. Dead-Letter Queue (DLQ) Remediation Runbook

When incoming records fail Pydantic boundary contracts, they are isolated to `silver.stg_quarantine_records` to prevent downstream data poisoning.

### 7.1 Inspecting Quarantined Records
Execute the following query to inspect rejected records:
```sql
SELECT 
    quarantine_id,
    source_table,
    source_record_identifier,
    error_code,
    error_message,
    failed_constraint,
    quarantined_at,
    raw_record_payload
FROM silver.stg_quarantine_records
ORDER BY quarantined_at DESC
LIMIT 20;
```

### 7.2 Error Code Remediation Matrix
| Error Code | Root Cause | Operator Action |
| :--- | :--- | :--- |
| `ERR_NEGATIVE_PRICE` | Unit price was less than $0.00$ in source CSV/API | Inspect `raw_record_payload`. Contact source vendor to issue a corrected credit memo or data fix. |
| `ERR_NULL_PK` | Missing `customer_id` or `order_id` in line item | Extract natural key from operational logs; repair customer identity before re-ingesting. |
| `ERR_INVALID_DATE` | Malformed or corrupted timestamp string | Check source system timezone format; reformat timestamp to ISO 8601 UTC. |
| `ERR_DISCOUNT_OUT_OF_BOUNDS` | Discount exceeded total line item value | Re-evaluate promotion rules; cap discount at gross item revenue. |

### 7.3 Reprocessing Repaired Records
Once source data is corrected in `data/raw/orders.csv`:
```bash
# Re-trigger pipeline to ingest repaired records
make trigger-dag
```
Because `gold.fact_sales` enforces `ON CONFLICT (order_id, order_item_id) DO UPDATE`, repaired items will be idempotently updated in the warehouse without creating duplicate transactions.

---

## 8. Disaster Recovery & Rollback Protocols

### 8.1 Partition Rollback Procedure
If a corrupted batch bypasses validation or an erroneous manual load occurs for a specific execution batch:
```sql
-- Step 1: Identify corrupted batch ID
SELECT _batch_id, COUNT(*) 
FROM gold.fact_sales 
GROUP BY _batch_id;

-- Step 2: Delete fact transactions for the target batch
BEGIN;
DELETE FROM gold.fact_sales WHERE _batch_id = 'BATCH_CORRUPTED_ID';

-- Step 3: Update audit log status
UPDATE gold.pipeline_execution_audit 
SET status = 'FAILED', error_message = 'Manual rollback executed by operator'
WHERE dag_id = 'ecommerce_etl_dag' AND execution_date = '2026-12-06T00:00:00Z';
COMMIT;
```

### 8.2 Database Backup & Snapshot Restoration
To generate a full SQL dump of the warehouse:
```bash
docker exec -t postgres-warehouse pg_dump -U airflow -d ecommerce_dw > backup_ecommerce_dw_$(date +%Y%m%d).sql
```
To restore a snapshot:
```bash
cat backup_ecommerce_dw_20261009.sql | docker exec -i postgres-warehouse psql -U airflow -d ecommerce_dw
```

### 8.3 Clean Teardown & Cluster Reset
To stop all containers and preserve database storage:
```bash
make down
```
To completely reset the platform (erasing all stored database volumes):
```bash
docker compose down -v
make clean
```
