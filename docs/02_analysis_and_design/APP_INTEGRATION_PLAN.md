# NileMart (سوقنا) Omni-Channel System Integration Blueprint & Architectural Specification

**Document Identifier:** `ARCH-SPEC-2026-APP-INT-001`  
**Classification:** DEPI Capstone System Architecture & Engineering Standard  
**Project Lead:** Solo Data Engineer (Representing Virtual Team: `@architect`, `@data-engineer`, `@analytics-engineer`, `@data-qa`, `@devops`)  
**Target Delivery Window:** October 2026 – December 2026  
**Status:** Approved for Implementation (Revision 2.1)

---

## 1. Executive Summary & Architectural Scope

The **NileMart (سوقنا)** platform is an enterprise-scale omni-channel retail ecosystem operating across Egypt and the broader MENA region. The customer-facing frontends comprise:
1. **Mobile Application:** Cross-platform Flutter client targeting iOS and Android devices, optimized for mobile data networks across Egyptian governorates.
2. **Web Portal:** Next.js (React 19) progressive web application delivering server-rendered storefronts and merchant portals.

This document establishes the formal engineering blueprint governing the integration between the **NileMart Omni-Channel Frontends**, the **Operational REST API Gateway**, and the **Enterprise Medallion Data Engineering Pipeline**. It resolves the fundamental engineering trade-offs between low-latency transactional execution (OLTP) and heavy analytic query aggregation (OLAP) through strict architectural decoupling, robust schema contracts, bilingual localization, and resilient data governance.

---

## 2. Architecture Topology & Dual-Database Separation of Concerns

### 2.1 Theoretical Rationale for Database Isolation

To prevent transactional lock contention, memory exhaustion, and SLA breaches, the platform strictly enforces a **Dual-Database Separation of Concerns**:

```
+---------------------------------------------------------------------------------------------------------+
|                                    NILEMART CLIENT TIER                                                 |
|        +-----------------------------------+             +------------------------------------+         |
|        |    Mobile App (Flutter / Dart)    |             |    Web Portal (Next.js / React)    |         |
|        +-----------------+-----------------+             +-----------------+------------------+         |
+--------------------------|-------------------------------------------------|----------------------------+
                           |                                                 |
                           +------------------------+------------------------+
                                                    | HTTPS / JSON (Bilingual UTF-8)
                                                    v
+---------------------------------------------------------------------------------------------------------+
|                                   BACKEND APPLICATION SERVICES                                         |
|                               +---------------------------------------+                                 |
|                               |     FastAPI Omni-Channel Gateway      |                                 |
|                               |  (Order Ingestion & Analytics Cache)  |                                 |
|                               +-------------------+-------------------+                                 |
+---------------------------------------------------|-----------------------------------------------------+
                                                    |
                         +--------------------------+--------------------------+
                         | Synchronous ACID CRUD                               | Async Analytics Cache
                         v                                                     v (Sub-Second Reads)
+--------------------------------------------------+   +--------------------------------------------------+
|          OPERATIONAL DATABASE (OLTP)             |   |         ANALYTICAL DATA WAREHOUSE (OLAP)         |
|             Engine: PostgreSQL 16                |   |              Engine: PostgreSQL 16               |
|                                                  |   |                                                  |
| - Third Normal Form (3NF) relational tables      |   | - Ralph Kimball Dimensional Star Schema          |
| - Row-level locking & high-concurrency ACID writes|   | - Columnar storage, BRIN & B-Tree indexes        |
| - B-Tree indexes optimized for single PK lookups |   | - Pre-computed analytical materialized views     |
| - Operational tables: orders, line_items, users  |   | - Schemas: bronze, silver, gold                  |
+------------------------+-------------------------+   +-----------------------^--------------------------+
                         |                                                     |
                         |                      APACHE AIRFLOW 2.9             |
                         |               Scheduled Ingestion & ELT DAG         |
                         +=====================================================>
                               1. Incremental Batch Ingestion (Bronze)
                               2. Pydantic Contract Gate & Silver DLQ
                               3. Star Schema Transformation & Bulk Load (Gold)
```

| Architectural Dimension | Operational OLTP Database | Analytical OLAP Data Warehouse |
| :--- | :--- | :--- |
| **Primary Workload** | High-concurrency, short-lived ACID CRUD transactions. | Complex analytical aggregations, window functions, and historical trends. |
| **Schema Normalization** | Third Normal Form (3NF) to minimize update anomalies and eliminate redundancy. | Ralph Kimball Dimensional Star Schema (`fact_sales`, `dim_*`) for rapid slice-and-dice queries. |
| **Concurrency & Latency** | 5,000+ writes/sec, sub-20ms transaction response times. | 100 concurrent BI analytical queries, sub-second reporting views. |
| **Indexing Strategy** | Fine-grained B-Tree indexes on Primary Keys and Foreign Keys (`order_id`, `customer_id`). | Composite B-Tree, BRIN date range indexes, and partial indexes on active records. |
| **Storage Engine & Tier** | High-IOPS NVMe storage, tuned for frequent row updates. | Optimized for sequential scans, large batch reads, and compressed historical tables. |

---

### 2.2 End-to-End Ingestion & Processing Lifecycle

```mermaid
sequenceDiagram
    autonumber
    actor Customer as Shopper (App / Web)
    participant Client as Frontend (Flutter / Next.js)
    participant Gateway as FastAPI Gateway
    participant OLTP as Operational DB (Postgres OLTP)
    participant Airflow as Apache Airflow DAG
    participant Bronze as Bronze Staging
    participant DLQ as Silver DLQ (Quarantine)
    participant Gold as Gold Warehouse (fact_sales)
    participant BI as Streamlit / BI Dashboard

    Customer->>Client: Place Order (Bilingual / EGP)
    Client->>Gateway: POST /api/v1/orders (Idempotent payload)
    Gateway->>OLTP: ACID Transaction (Insert Order + Line Items)
    OLTP-->>Gateway: Commit OK (order_id: ORD-XXXXXX)
    Gateway-->>Client: 201 Created (Tracking details)
    
    Note over Airflow,Bronze: Batch Extraction Pipeline (Daily / Micro-Batch)
    Airflow->>OLTP: Extract New Incremental Orders (Watermark)
    Airflow->>Bronze: Stage Raw Payloads (stg_customer_orders_raw)
    
    Note over Airflow,DLQ: Quality Gate Validation Tier
    Airflow->>Airflow: Evaluate RawOrderContract & Cleaner
    alt Malformed or Boundary Breach (>5% Dirty Rejected)
        Airflow->>DLQ: Route to Silver Quarantine (stg_quarantine_records)
    else Valid Contract Record
        Airflow->>Gold: Atomic Bulk Upsert (gold.fact_sales)
    end

    Note over Gold,BI: Analytical Servicing Tier
    Gold->>Gold: Refresh gold.view_daily_sales_revenue
    Gateway->>Gold: GET /api/v1/analytics/daily-summary
    Gold-->>Gateway: Fast Aggregate Result (<200ms)
    Gateway-->>BI: Render Executive Dashboard Visualizations
```

---

## 3. REST API Contract Specification (FastAPI & OpenAPI 3.1)

The platform provides a production-grade FastAPI gateway serving both transactional write ingress and analytical read egress.

### 3.1 Order Ingestion Endpoint: `POST /api/v1/orders`

Ingests live order transactions submitted by the mobile app and web portal.

#### Request Headers
* `Content-Type`: `application/json`
* `Idempotency-Key`: `UUIDv4` (Mandatory for safe client network retries)
* `Accept-Language`: `ar-EG` or `en-US`
* `Authorization`: `Bearer <jwt_access_token>`

#### Request Body Schema (JSON)
```json
{
  "order_id": "ORD-984120",
  "customer_id": "CUST-049182",
  "order_date": "2026-10-09T14:32:00Z",
  "payment_method": "InstaPay",
  "shipping_address": {
    "street": "14 شارع عباس العقاد",
    "city": "القاهرة",
    "state": "Cairo",
    "country": "Egypt",
    "postal_code": "11511"
  },
  "items": [
    {
      "order_item_id": 1,
      "product_id": "PROD-014",
      "quantity": 2,
      "unit_price": 450.00,
      "discount": 50.00
    },
    {
      "order_item_id": 2,
      "product_id": "PROD-003",
      "quantity": 1,
      "unit_price": 1250.00,
      "discount": 0.00
    }
  ]
}
```

#### Validation & Quality Boundary Rules
1. **Primary Identifiers:** `order_id`, `customer_id`, and `product_id` must be non-empty strings. Any input containing potential SQL injection patterns (`' OR 1=1`, `DROP TABLE`, `--`) is rejected with HTTP `400 Bad Request`.
2. **Financial Boundaries:** `unit_price >= 0.00` and `quantity > 0`. Astronomical prices exceeding $10,000,000\text{ EGP}$ are quarantined.
3. **Discount Bounds:** `0.00 <= discount <= 1000.00` (and `discount <= unit_price * quantity`).
4. **Temporal Consistency:** Timestamp must parse as valid ISO-8601 UTC. Dates prior to year 2020 or past 2030 trigger validation failures.

#### Response Specifications
* **HTTP 201 Created:** Order accepted and committed to operational staging.
  ```json
  {
    "status": "SUCCESS",
    "order_id": "ORD-984120",
    "line_items_count": 2,
    "gross_total": 2150.00,
    "tax_amount_vat_14pct": 294.00,
    "net_total": 2394.00,
    "currency": "EGP",
    "created_at": "2026-10-09T14:32:01.104Z"
  }
  ```
* **HTTP 400 Bad Request:** Malformed payload, invalid format, or injection attempt.
* **HTTP 409 Conflict:** Duplicate `Idempotency-Key` or `order_id` already processed.
* **HTTP 422 Unprocessable Entity:** Schema validation violation (Pydantic model failure).

---

### 3.2 Analytical Reporting Endpoint: `GET /api/v1/analytics/daily-summary`

Serves pre-aggregated business KPIs directly from the Gold Data Warehouse view `gold.view_daily_sales_revenue` for executive mobile widgets, merchant dashboards, and BI interfaces.

#### Query Parameters
| Parameter | Type | Required | Default | Description |
| :--- | :--- | :--- | :--- | :--- |
| `start_date` | `string (YYYY-MM-DD)` | Yes | — | Beginning of reporting window |
| `end_date` | `string (YYYY-MM-DD)` | Yes | — | End of reporting window |
| `currency` | `string` | No | `EGP` | Output currency denomination (`EGP`, `USD`) |
| `limit` | `integer` | No | `30` | Maximum daily records returned |

#### Response Schema (JSON)
```json
{
  "report_generated_at": "2026-10-09T18:00:00Z",
  "reporting_window": {
    "start_date": "2026-10-01",
    "end_date": "2026-10-08"
  },
  "currency": "EGP",
  "summary_metrics": {
    "total_revenue": 1425890.50,
    "total_orders": 8420,
    "average_order_value": 169.35,
    "average_vat_collected": 199624.67
  },
  "daily_time_series": [
    {
      "sales_date": "2026-10-01",
      "day_name": "Thursday",
      "total_orders": 1050,
      "total_quantity_sold": 2640,
      "daily_gross_revenue": 195400.00,
      "daily_discounts": 12400.00,
      "daily_vat_collected": 25620.00,
      "daily_net_revenue": 208620.00,
      "avg_order_value": 186.10
    }
  ]
}
```

#### Caching & Latency SLA Strategy
* **Sub-Second Performance SLA:** The endpoint guarantees response times $< 250\text{ ms}$ at 99th percentile ($P_{99}$).
* **Redis Materialized View Caching:** Query results are cached in Redis with a 15-minute TTL. Cache invalidation is triggered automatically via Airflow task `audit_and_log_sla` upon completion of batch pipeline loads.

---

## 4. Bilingual (Arabic / English) Architecture & Regional Localization

### 4.1 UTF-8 Unicode Persistence & Collation
The operational and analytical databases enforce universal UTF-8 persistence across all tiers:
- **Character Encoding:** `UTF8` with collation `ar_EG.UTF-8` for Arabic lexicographical sorting and `en_US.UTF-8` for English.
- **Unicode Support Matrix:** Complete coverage of Arabic Unicode blocks (`\u0600-\u06FF`, Arabic Presentation Forms-A `\uFB50-\uFDFF`, and Presentation Forms-B `\uFE70-\uFEFF`).
- **Sanitization Guarantee:** Arabic names (e.g. `"محمد أحمد"`, `"فاطمة علي"`) and Egyptian governorates (e.g. `"القاهرة"`, `"الإسكندرية"`) are recognized as valid primary text and are protected against stripping or corruption.

### 4.2 Eastern Arabic Numeral Normalizer
Egyptian customers frequently input numerals using Eastern Arabic characters (`٠١٢٣٤٥٦٧٨٩`) via native mobile keyboard layouts.

The `DataCleaner` module in `src/transformation/cleaner.py` executes an automated translation pipeline converting all Eastern numerals to standard ASCII digits prior to validation:

$$\text{ASCII\_Digit} = \text{translate}(\text{Char}, \text{Map}(\text{"٠١٢٣٤٥٦٧٨٩"} \to \text{"0123456789"}))$$

* Example Input: `٠١٠١٢٣٤٥٦٧٨`  
* Normalized Output: `01012345678`  
* Masked PII Output: `010******5678`

### 4.3 Fiscal & Egyptian VAT Tax Engine
All sales transactions processed through the transformation tier (`StarSchemaTransformer`) automatically enforce Egyptian tax compliance:
1. **Taxable Base Amount:** $\text{Taxable Amount} = \max(0.00, \text{Gross Revenue} - \text{Discount})$
2. **Value-Added Tax (VAT):** Strictly computed at the statutory **14.0% Egyptian VAT rate**:
   $$\text{Tax Amount} = \text{round}(\text{Taxable Amount} \times 0.14, 2)$$
3. **Net Realized Revenue:**
   $$\text{Net Revenue} = \text{Gross Revenue} - \text{Discount} + \text{Tax Amount}$$

---

## 5. High-Throughput Stress-Testing & Data Scalability Benchmark

To validate enterprise readiness for National Single-Day Sales events (e.g., White Friday / الجمعة البيضاء), the platform is subjected to a massive scale stress test:

### 5.1 Volume & Workload Targets
* **Customer Demographic Profiles:** **250,000 records** (`data/raw/customers.csv`).
* **Order Financial Transactions:** **5,000,000 records** (`data/raw/orders.csv`).
* **Execution Throughput Target:** $\ge 50,000\text{ rows/sec}$ generation rate.
* **Process Memory Ceiling:** $< 400\text{ MB}$ RSS across all Python worker runtimes.

### 5.2 Controlled Anomaly Injection Strategy
To stress-test the Silver Dead-Letter Queue (DLQ) without breaching Airflow execution SLA gates, anomalies are injected at an exact rate of **3.5%** (~175,000 defective order rows):
* Financial boundary breaches: Negative prices, astronomical values, negative/zero quantities, inverted discounts.
* Temporal anomalies: Impossible calendar dates (`2026-02-31`), unparseable text (`"yesterday"`), extreme historic dates (`1800-01-01`).
* Structural/Security injection flaws: SQL injection payloads, unescaped commas, empty primary keys.

Because the dirty record volume remains strictly below the pipeline's **5.0% quarantine limit** (Pass rate = $96.5\% \ge 95.0\%$), Airflow processes all 5 million rows without pipeline failure, while routing defective rows to `silver.stg_quarantine_records`.

---

## 6. Security, Compliance & Observability

### 6.1 Regulatory Compliance (Egyptian Data Protection Law No. 151/2020 & GDPR)
1. **Personally Identifiable Information (PII) Redaction:**
   - Emails are permanently pseudonymized before loading into Gold (`ahmed.mohamed@example.com` $\to$ `a***d@example.com`).
   - Phone numbers are masked preserving only prefix and suffix (`+201012345678` $\to$ `+20******5678`).
   - Customer street addresses are omitted from unauthenticated analytics views.
2. **Access Control & Least Privilege:**
   - Analytical reporting accounts are restricted to `SELECT` privileges on the `gold` schema only.
   - DDL modifications and Silver DLQ inspection require multi-factor elevated credentials.

### 6.2 Observability & Telemetry Governance
Every pipeline run logs comprehensive audit records to `gold.pipeline_execution_audit`:
* `dag_id`, `execution_date`, `duration_seconds`
* Ingestion row counts across API, Web Scraper, and CSV channels
* Quarantined record count and root cause error classification codes (`ERR_NEGATIVE_PRICE`, `ERR_INVALID_DATE`, `ERR_NULL_PK`)
* End-to-end data quality pass rate percentage (`quality_pass_rate_pct`)
* Task timeout safeguards (`execution_timeout = 45m`) preventing zombie workers.

---

## 7. Sign-off & Verification Matrix

| Role | Persona | Verification Status | Sign-off Date |
| :--- | :--- | :--- | :--- |
| **Lead Data Architect** | `@architect` | Approved (System Architecture & DDL) | 09 Oct 2026 |
| **Senior Data Engineer** | `@data-engineer` | Approved (FastAPI Contracts & Loader Engine) | 09 Oct 2026 |
| **Analytics & BI Engineer** | `@analytics-engineer` | Approved (Gold Metric Schema & Reporting Views)| 09 Oct 2026 |
| **Data Quality Engineer** | `@data-qa` | Approved (Contract Validation & DLQ Assertions) | 09 Oct 2026 |
| **DevOps & DataOps Engineer** | `@devops` | Approved (Airflow SLAs & Container Topology) | 09 Oct 2026 |
