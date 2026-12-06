# System Architecture & Component Design Specification

**Program**: Digital Egypt Pioneers Initiative (DEPI) — Data Engineering Track  
**Project**: E-Commerce Data Integration & Analytics Pipeline  
**Document**: High-Level System Architecture, UML Component Diagram & Containerized Deployment Topology  
**Milestone**: Milestone 2 — System Analysis & Design (Target: 06 November 2026)  
**Primary Architect**: Lead Data Architect & Modeler (`@architect`) & DevOps Engineer (`@devops`)  
**Status**: APPROVED / PRODUCTION BASELINE  

---

## 1. Executive Architectural Blueprint

The **E-Commerce Data Integration & Analytics Pipeline** implements a decoupled, event-aware, containerized data architecture. It unifies the **Medallion Data Pattern** (Bronze $\to$ Silver $\to$ Gold) with Ralph Kimball’s **Dimensional Modeling** and Apache Airflow’s DAG-as-code orchestration framework.

```mermaid
graph TB
    subgraph EXT ["Heterogeneous Ingestion Sources"]
        S1["REST API Catalog<br>(FakeStore / DummyJSON)"]
        S2["Web Scraper Engine<br>(Marketplace HTML)"]
        S3["Flat File Store<br>(Customer & Orders CSV)"]
    end

    subgraph ORCH ["Control & Orchestration Plane (Apache Airflow 2.x)"]
        AF_SCHED["Airflow Scheduler"]
        AF_WEB["Airflow Webserver (UI)"]
        AF_DAG["Pipeline DAG: E-V-T-L-Q"]
        AF_SCHED --> AF_DAG
    end

    subgraph CORE ["Pipeline Execution Engine (Python 3.11 Runtime)"]
        P1["Extraction Connectors<br><i>Requests + Backoff</i>"]
        P2["Data Quality Gate<br><i>Contract Validation</i>"]
        P3["Transformation Core<br><i>Deduplication & Conformance</i>"]
        P4["Database Loader<br><i>Bulk UPSERT (psycopg2)</i>"]
        P1 --> P2 --> P3 --> P4
    end

    subgraph STORAGE ["Relational Data Warehouse (PostgreSQL 16)"]
        B_RAW[("Bronze Tier<br>Raw Staging & JSONB")]
        S_DLQ[("Silver Tier<br>Quarantine DLQ")]
        G_STAR[("Gold Tier<br>Kimball Star Schema")]
        B_RAW --> P2
        P2 -- "Fails Validation" --> S_DLQ
        P4 --> G_STAR
    end

    subgraph SERVING ["Serving & Analytics Layer"]
        V1["Analytical SQL Views<br>(Revenue, AOV, Cohorts)"]
        BI["Interactive BI Portal<br>(Streamlit + Plotly :8501)"]
        G_STAR --> V1 --> BI
    end

    S1 --> P1
    S2 --> P1
    S3 --> P1
    P1 --> B_RAW
    AF_DAG -.-> CORE
```

---

## 2. High-Level Architectural Pattern Analysis

### 2.1 Integration of Medallion Pattern and Kimball Modeling
The platform merges two dominant data paradigms into a unified, high-integrity architecture:
1. **The Medallion Architecture**: Governs data lifecycle transitions from immutable raw capture to cleansed conformance:
   - **Bronze (Staging)**: Guarantees zero data loss by capturing raw API JSON payloads and unprocessed CSV strings before any transformation.
   - **Silver (Conformed & DLQ)**: Enforces validation assertions and routes bad records into `stg_quarantine_records`, preserving downstream pipeline uptime.
   - **Gold (Serving)**: Houses the curated dimensional warehouse.
2. **Kimball Dimensional Modeling**: Shapes the Gold tier into conformed dimensions (`dim_customer`, `dim_product`, `dim_date`) linked radially to `fact_sales`. This structure simplifies SQL querying for BI analysts while maximizing query performance in PostgreSQL.

---

## 3. UML Component Diagram

The UML Component Diagram below specifies the software subsystems, internal modules, provided interfaces, and required dependencies.

```plantuml
@startuml
skinparam componentStyle uml2
skinparam backgroundColor #FAFAFA
skinparam defaultFontName "Helvetica"

package "Orchestration Subsystem (Apache Airflow)" {
    [Airflow Scheduler] as Scheduler
    [Airflow Web UI] as WebUI
    [Airflow DAG Controller] as DagCtrl
    Scheduler --> DagCtrl : Triggers Schedule
}

package "Ingestion Subsystem" {
    [REST API Extractor] as ApiExt
    [Web Scraper Extractor] as ScraperExt
    [Flat File CSV Reader] as CsvExt
    interface "IExtractor" as IExt
    ApiExt ..|> IExt
    ScraperExt ..|> IExt
    CsvExt ..|> IExt
}

package "Transformation & Quality Subsystem" {
    [Data Quality Gate] as DQGate
    [Deduplication Engine] as DedupEngine
    [Surrogate Key Mapper] as KeyMapper
    [Star Transformer] as StarTrf
    interface "IValidator" as IVal
    interface "ITransformer" as ITrf
    DQGate ..|> IVal
    StarTrf ..|> ITrf
}

package "Database Loading Subsystem" {
    [Postgres Bulk Loader] as PgLoader
    interface "ILoader" as ILoad
    PgLoader ..|> ILoad
}

package "Storage Subsystem (PostgreSQL 16)" {
    database "Bronze Schema\n(Raw Staging)" as BronzeDB {
        [stg_api_products_raw]
        [stg_customer_orders_raw]
        [stg_scraped_prices_raw]
    }
    database "Silver Schema\n(Quarantine DLQ)" as SilverDB {
        [stg_quarantine_records] as DLQ
    }
    database "Gold Schema\n(Dimensional Star)" as GoldDB {
        [fact_sales]
        [dim_customer]
        [dim_product]
        [dim_date]
    }
    database "Audit Schema\n(Pipeline Logs)" as AuditDB {
        [pipeline_execution_audit]
    }
}

package "Analytics & BI Subsystem" {
    [Analytical SQL Views] as SqlViews
    [Streamlit BI Dashboard] as BiApp
}

' Orchestration Control
DagCtrl ..> IExt : <<invokes>>
DagCtrl ..> IVal : <<invokes>>
DagCtrl ..> ITrf : <<invokes>>
DagCtrl ..> ILoad : <<invokes>>
DagCtrl ..> AuditDB : <<logs telemetry>>

' Data Processing & Storage Dependencies
IExt ..> BronzeDB : <<writes raw>>
IVal ..> BronzeDB : <<reads staging>>
IVal ..> SilverDB : <<quarantines corrupt>>
IVal ..> ITrf : <<passes valid data>>

ITrf ..> DedupEngine : <<standardizes>>
ITrf ..> KeyMapper : <<resolves keys>>
ITrf ..> ILoad : <<prepares tuples>>

ILoad ..> GoldDB : <<executes UPSERT>>

SqlViews ..> GoldDB : <<queries aggregations>>
BiApp ..> SqlViews : <<serves metrics>>

@enduml
```

### 3.1 Modular Subsystem Responsibilities

| Subsystem | Core Module Files | Primary Responsibility | Interface / Protocol |
| :--- | :--- | :--- | :--- |
| **Ingestion** | `src/extraction/api_extractor.py`<br>`src/extraction/csv_extractor.py`<br>`src/extraction/scraper_extractor.py` | Connects to external APIs with exponential backoff; parses CSVs; extracts web data respecting robots.txt. | Implements `BaseExtractor.extract()` $\to$ `pd.DataFrame` / JSON. |
| **Validation & QA** | `src/quality/quality_gate.py`<br>`src/quality/contracts.py` | Evaluates Pydantic schema contracts, null bounds, and positive price checks; routes corrupt records to DLQ. | Implements `DataQualityGate.evaluate()` $\to$ `Tuple[ValidDF, QuarantineDF]`. |
| **Transformation** | `src/transformation/cleaner.py`<br>`src/transformation/star_transformer.py` | Trims strings, masks PII, normalizes datetimes to UTC, resolves surrogate foreign keys, computes revenue. | Implements `StarSchemaTransformer.build_fact_sales()`. |
| **Database Loading**| `src/loading/postgres_loader.py` | Performs atomic transactional bulk inserts using `psycopg2.extras.execute_values` and `ON CONFLICT` UPSERT. | Implements `PostgresDataLoader.upsert_fact()`. |
| **Orchestration** | `dags/ecommerce_etl_dag.py` | Manages Directed Acyclic Graph execution, retries, task dependencies, execution date partitioning, and alerts. | Airflow PythonOperators (`LocalExecutor`). |
| **Analytics Serving**| `sql/views/01_analytical_views.sql`<br>`src/dashboard/app.py` | Exposes pre-computed SQL views and 4-screen interactive Streamlit BI portal. | PostgreSQL relational views & Streamlit. |

---

## 4. UML Deployment Diagram

The UML Deployment Diagram illustrates the physical containerization topology across Docker containers, volume mounts, networks, and host ports:

```plantuml
@startuml
skinparam backgroundColor #FFFFFF
skinparam defaultFontName "Helvetica"
skinparam node {
    BackgroundColor #E8EAF6
    BorderColor #3F51B5
}
skinparam artifact {
    BackgroundColor #FFF3E0
    BorderColor #FF9800
}

node "Host Workstation / Cloud VM (Ubuntu 22.04 LTS)" {

    node "Docker Engine 26.x" {
        
        node "Container: postgres-warehouse\n(Image: postgres:16-alpine)" as C_DB {
            database "PostgreSQL 16 Engine" as DB_Engine {
                artifact "Database: ecommerce_dw"
                artifact "Port: 5432"
            }
        }

        node "Container: airflow-scheduler\n(Image: custom-airflow-etl:2.9)" as C_SCHED {
            component "Airflow Scheduler Daemon"
            component "Python 3.11 Runtime"
            component "ETL Pipeline Modules (src/)"
        }

        node "Container: airflow-webserver\n(Image: custom-airflow-etl:2.9)" as C_WEB {
            component "Airflow Web UI (Gunicorn)"
            artifact "Port: 8080"
        }

        node "Container: pgadmin-ui (Optional)\n(Image: dpage/pgadmin4)" as C_PGA {
            component "pgAdmin 4 Web Console"
            artifact "Port: 5050"
        }

        node "Docker Bridge Network: ecommerce_network" as D_NET
    }

    folder "Host Local File System" {
        folder "/Depi Project/dags" as HostDags
        folder "/Depi Project/src" as HostSrc
        folder "/Depi Project/sql" as HostSql
        folder "/Depi Project/data" as HostData
        folder "docker_postgres_data (Named Volume)" as VolDb
    }

    interface "Host Port 8080\n(Airflow Web)" as P_WEB
    interface "Host Port 5433\n(PostgreSQL DW)" as P_DB
    interface "Host Port 5050\n(pgAdmin 4)" as P_PGA
    interface "Host Port 8501\n(Streamlit BI)" as P_BI

    node "Host Process: Streamlit BI\n(src/dashboard/app.py)" as H_BI
}

' Volume Mounts
HostDags ..> C_SCHED : <<bind mount>> /opt/airflow/dags
HostDags ..> C_WEB : <<bind mount>> /opt/airflow/dags
HostSrc ..> C_SCHED : <<bind mount>> /opt/airflow/src
HostSql ..> C_SCHED : <<bind mount>> /opt/airflow/sql
HostData ..> C_SCHED : <<bind mount>> /opt/airflow/data
VolDb ..> C_DB : <<volume>> /var/lib/postgresql/data

' Explicit Bridge Network Connections
C_SCHED -down- D_NET : "connects"
C_DB -down- D_NET : "connects (postgres:5432)"
C_WEB -down- D_NET : "connects"
C_PGA -down- D_NET : "connects to postgres:5432"

' Port Forwards
C_WEB ..> P_WEB : 8080:8080
C_DB ..> P_DB : 5433:5432
C_PGA ..> P_PGA : 5050:80
H_BI ..> P_DB : localhost:5433
H_BI ..> P_BI : 8501:8501

@enduml
```

### 4.1 Container Network & Storage Specifications

| Container Name | Base Image | Memory Limit | Exposed Ports | Mounted Volumes | Role & Responsibility |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `postgres-warehouse` | `postgres:16-alpine` | `2.0 GB` | `5433:5432` | `pg_data:/var/lib/postgresql/data`<br>`./sql/ddl:/docker-entrypoint-initdb.d` | Stores Bronze staging, Silver DLQ, Gold Star Schema, analytical views, and Airflow metadata. |
| `airflow-webserver` | Custom `Dockerfile` (`apache/airflow:2.9.2-python3.11`) | `1.5 GB` | `8080:8080` | `./dags:/opt/airflow/dags`<br>`./src:/opt/airflow/src`<br>`./logs:/opt/airflow/logs` | Serves web UI for pipeline monitoring, DAG triggering, and execution history. |
| `airflow-scheduler` | Custom `Dockerfile` (`apache/airflow:2.9.2-python3.11`) | `2.5 GB` | None (Internal) | `./dags:/opt/airflow/dags`<br>`./src:/opt/airflow/src`<br>`./data:/opt/airflow/data`<br>`./logs:/opt/airflow/logs` | Monitors DAG schedules, executes task instances, manages worker processes, logs runs. |
| `pgadmin` *(Optional)* | `dpage/pgadmin4:latest` | `512 MB` | `5050:80` | `pgadmin_data:/var/lib/pgadmin` | Web-based database management interface for running ad-hoc verification queries. |

---

## 5. Technology Stack Rationalization Matrix

Every technological choice was evaluated against strict production criteria, eliminating unnecessary complexity while ensuring high performance:

| Category | Selected Technology | Alternative Evaluated | Engineering Justification |
| :--- | :--- | :--- | :--- |
| **Pipeline Language** | **Python 3.11** | Java / Scala / Go | Rich data engineering library ecosystem (`pandas`, `requests`, `sqlalchemy`, `pydantic`); high developer velocity; native Airflow compatibility. |
| **Data Processing** | **Pandas 2.2+ (with chunking)** | PySpark / DuckDB | PySpark introduces excessive multi-node cluster JVM overhead for datasets $\le 10\text{ GB}$; Pandas with chunked generators provides sub-minute transformations on low memory ($< 400\text{ MB}$). |
| **Relational DWH** | **PostgreSQL 16** | MySQL 8.0 / Snowflake | Native `JSONB` with GIN indexing for Bronze staging; robust ACID transactional integrity; powerful `ON CONFLICT` UPSERT semantics; zero cloud licensing costs. |
| **Workflow Engine** | **Apache Airflow 2.9+** | Prefect / Cron / Celery | DAG-as-code paradigm; built-in web visualization of task status; native retry with exponential backoff; automatic execution date partitioning; industry standard for DEPI. |
| **Contract Validation**| **Pydantic v2 + Custom Checks** | Great Expectations | Great Expectations introduces heavy configuration boilerplate; Pydantic provides fast C-based type validation and clean data parsing with instant DLQ routing. |
| **Containerization** | **Docker Compose v2** | Kubernetes (k8s) | Kubernetes introduces excessive orchestration overhead for single-workstation evaluation; Docker Compose provides reproducible multi-container deployment via one command (`docker compose up -d`). |
