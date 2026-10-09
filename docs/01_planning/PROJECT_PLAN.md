# Project Plan & Execution Timeline

**Program**: Digital Egypt Pioneers Initiative (DEPI) — Data Engineering Track  
**Project**: E-Commerce Data Integration & Analytics Pipeline  
**Document**: Project Master Schedule, Gantt Breakdown & Task Assignment Matrix  
**Current Date**: 09 October 2026  
**Final Defense Deadline**: 04 December 2026  
**Status**: ACTIVE BASELINE  

---

## 1. Project Management Overview

This master project plan establishes the schedule baseline, critical path, work breakdown structure (WBS), and resource assignment matrix for delivering the **E-Commerce Data Integration & Analytics Pipeline**. 

The project executes across an intensive **8-week lifecycle** aligned strictly with the official DEPI Capstone milestones. While engineered by a single fellow, tasks are partitioned and tracked across **5 specialized virtual roles** to ensure institutional-grade engineering rigor and comprehensive deliverable ownership.

---

## 2. Work Breakdown Structure (WBS) & Milestones

The project comprises four sequential phases culminating in the graduation defense:

```mermaid
flowchart TD
    P1["Phase 1: Project Planning & Requirements<br><b>09 Oct 2026 – 16 Oct 2026</b>"]
    P2["Phase 2: System Analysis & Data Modeling<br><b>17 Oct 2026 – 06 Nov 2026</b>"]
    P3["Phase 3: Implementation & Orchestration<br><b>07 Nov 2026 – 30 Nov 2026</b>"]
    P4["Phase 4: Testing, Verification & Defense<br><b>01 Dec 2026 – 04 Dec 2026</b>"]

    P1 -->|Milestone 1: Planning Approved| P2
    P2 -->|Milestone 2: Design Signed Off| P3
    P3 -->|Milestone 3: Codebase Complete| P4
    P4 -->|Milestone 4: Capstone Certified| Defense(["Final Presentation & Capstone Defense<br>04 Dec 2026"])
```

### 2.1 Milestone Schedule Breakdown

| Milestone ID | Milestone Description | Start Date | End Date | Critical Deliverables | Primary Role Owner |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **M1** | **Project Planning & Requirements** | 09-Oct-2026 | **16-Oct-2026** | • Project Proposal<br>• Master Plan & Gantt<br>• Risk Assessment Matrix<br>• KPI Definitions<br>• Literature Review<br>• Requirements & Gherkin Specs | `@architect`<br>`@data-engineer` |
| **M2** | **System Analysis & Architecture Design** | 17-Oct-2026 | **06-Nov-2026** | • System Architecture Diagram<br>• Conceptual, Logical & Physical ERD<br>• Data Flow Diagrams (Level 0, 1, 2)<br>• Kimball Star Schema DDL<br>• Component & Deployment Diagrams | `@architect`<br>`@analytics-engineer` |
| **M3** | **ETL Implementation & Airflow Orchestration** | 07-Nov-2026 | **30-Nov-2026** | • REST API & Scraper Extractors<br>• Flat File Ingestion Engine<br>• Pandas Cleansing Modules<br>• Idempotent Postgres Loader<br>• Airflow DAG (`E-V-T-L-Q`)<br>• Docker Compose Environment | `@data-engineer`<br>`@devops` |
| **M4** | **Testing, Documentation & Final Defense** | 01-Dec-2026 | **04-Dec-2026** | • Pytest Test Suite ($\ge 85\%$ coverage)<br>• Data Quality Reports<br>• Analytical Reporting SQL Views<br>• Technical README & User Manual<br>• Presentation Slides & Video Demo | `@data-qa`<br>`@analytics-engineer`<br>All Personas |

---

## 3. Comprehensive Master Gantt Chart

The timeline below illustrates work packages, durations, and critical dependencies leading to the 04 December 2026 defense.

```mermaid
gantt
    title E-Commerce Data Pipeline Engineering Schedule (DEPI 2026)
    dateFormat  YYYY-MM-DD
    axisFormat  %d %b

    section Phase 1: Planning & Specs
    Project Proposal & Scope Matrix       :done, p1_prop, 2026-10-09, 2026-10-11
    Project Plan & Task Matrix            :done, p1_plan, 2026-10-10, 2026-10-12
    Risk Management & Mitigations         :active, p1_risk, 2026-10-11, 2026-10-13
    Business & Engineering KPIs           :active, p1_kpi,  2026-10-12, 2026-10-14
    Literature Review                     :p1_lit,  2026-10-13, 2026-10-15
    Requirements Gathering & Gherkin      :p1_req,  2026-10-14, 2026-10-16
    Milestone 1: Planning Sign-Off        :milestone, m1, 2026-10-16, 0d

    section Phase 2: Analysis & Design
    System Architecture Design            :p2_arch, 2026-10-17, 2026-10-23
    Relational Database & ERD Design      :p2_erd,  2026-10-24, 2026-10-29
    Kimball Star Schema DDL Specification :p2_ddl,  2026-10-30, 2026-11-03
    DFD & Component Behavioral Diagrams   :p2_dfd,  2026-11-03, 2026-11-06
    Milestone 2: Design Sign-Off          :milestone, m2, 2026-11-06, 0d

    section Phase 3: Core Implementation
    Docker Compose & Local Infrastructure :p3_dock, 2026-11-07, 2026-11-10
    Source Ingestion (API, Scraper, CSV)  :p3_ing,  2026-11-10, 2026-11-16
    Transformation & Deduplication Engine :p3_trf,  2026-11-16, 2026-11-21
    Postgres Loader & Idempotent UPSERT   :p3_load, 2026-11-21, 2026-11-25
    Airflow DAG Orchestration & Logging   :p3_dag,  2026-11-25, 2026-11-30
    Milestone 3: Implementation Complete  :milestone, m3, 2026-11-30, 0d

    section Phase 4: Testing & Defense
    Pytest Suites & Quality Assertions    :p4_test, 2026-12-01, 2026-12-02
    Analytical SQL Views & Reporting      :p4_view, 2026-12-01, 2026-12-03
    Technical Docs, Screenshots & Demo    :p4_doc,  2026-12-02, 2026-12-03
    Presentation Preparation & Defense    :p4_pres, 2026-12-03, 2026-12-04
    Milestone 4: Final Capstone Defense   :milestone, m4, 2026-12-04, 0d
```

---

## 4. Virtual Team Task Assignment Matrix (RACI)

To maintain accountability and mimic enterprise engineering rigor, the single project member executes each work package under a specific **Virtual Persona**. 

### 4.1 Persona Key
- **ARCH**: Lead Data Architect & Modeler
- **DE**: Senior Data Engineer (ETL/ELT)
- **AE**: Analytics & BI Engineer
- **QA**: Data Quality & Observability Engineer
- **OPS**: DevOps & DataOps Engineer
- **SOLO**: Project Fellow (Executing Member)

### 4.2 RACI Designation Key
- **R (Responsible)**: Persona who authors the deliverable and writes the code/text.
- **A (Accountable)**: Persona with final sign-off authority and veto power.
- **C (Consulted)**: Persona whose inputs and interface requirements are required.
- **I (Informed)**: Persona notified of progress and completion.

### 4.3 Detailed RACI Matrix

| Work Package (WBS) | ARCH | DE | AE | QA | OPS | Solo Fellow Mapping & Duties |
| :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| **1.1 Project Proposal & Scope Matrix** | **A** | **R** | C | C | I | Formulates business problem, scope boundaries, and SMART objectives. |
| **1.2 Master Schedule & Resource Plan** | C | **A** | I | I | **R** | Develops Gantt chart, milestones, and virtual role allocations. |
| **1.3 Risk Assessment & Mitigations** | C | **R** | I | **A** | C | Documents technical and operational failure modes with mitigations. |
| **1.4 Business & Engineering KPIs** | C | C | **A** | **R** | C | Defines financial metrics and pipeline performance telemetry. |
| **1.5 Literature Review** | **A** | **R** | C | I | I | Synthesizes Batch vs Stream, Medallion, and Kimball vs Data Vault. |
| **1.6 Requirements & Gherkin Specs** | C | **R** | **A** | C | I | Gathers stakeholder needs and authors executable user stories. |
| **2.1 High-Level Architecture Design** | **A** | **R** | C | I | C | Creates software architecture diagrams and component interactions. |
| **2.2 Relational Data Modeling & ERD** | **A** | C | **R** | C | I | Authors 3NF Bronze/Silver entities and logical schemas. |
| **2.3 Kimball Star Schema DDL Design** | **A** | C | **R** | C | I | Designs `fact_sales` and dimensions with constraints and indexes. |
| **2.4 Data Flow Diagrams (DFD)** | **R** | **A** | I | I | I | Visualizes Context (Level 0), Level 1, and Level 2 process flows. |
| **3.1 Docker Compose Environment** | I | C | I | I | **A/R** | Configures multi-service containers (Airflow, Postgres, PgAdmin). |
| **3.2 API & Web Scraper Ingestion** | C | **A/R**| I | C | I | Implements Python modules with pagination, rate limiting, and retries. |
| **3.3 Flat File Ingestion (CSV/JSON)**| I | **A/R**| I | C | I | Authors robust file parsers with encoding and type normalization. |
| **3.4 Transformation & Cleansing** | C | **A/R**| C | C | I | Implements Pandas/SQL cleaning, deduplication, and surrogate keys. |
| **3.5 Database Loader & UPSERTs** | C | **A/R**| I | C | I | Codes idempotent merge and append-only loading logic. |
| **3.6 Airflow DAG Orchestration** | I | **A/R**| I | C | C | Builds 5-stage pipeline with failure callbacks and retries. |
| **4.1 Automated Pytest Suite** | I | C | I | **A/R**| C | Develops unit and integration tests across all ETL modules. |
| **4.2 Data Quality Gate & DLQ** | C | C | I | **A/R**| I | Enforces schema validation and quarantines corrupt records. |
| **4.3 Analytical Reporting Views** | I | C | **A/R**| C | I | Authors SQL views with window functions and aggregations. |
| **4.4 Technical Documentation & README**| C | **A/R**| C | C | C | Prepares end-to-end documentation and setup instructions. |
| **4.5 Final Presentation & Defense** | C | C | C | C | C | **Solo Lead** presents slides, demo video, and defends architecture. |

---

## 5. Resource Allocation & Environment Requirements

### 5.1 Computing & Infrastructure Resources
- **Local Development Host**: Linux x86_64 / Ubuntu 22.04 LTS (minimum 4 vCPUs, 16 GB RAM, 50 GB free disk space).
- **Container Memory Allocation**:
  - PostgreSQL Data Warehouse: 2.0 GB RAM limit.
  - Apache Airflow (Webserver + Scheduler): 4.0 GB RAM limit.
  - PgAdmin / Adminer: 512 MB RAM limit.
- **Repository Hosting**: GitHub (public repository with protected branches, branch rules, and secret protection).

### 5.2 Tooling & Software Stack
- **Languages**: Python 3.11+, SQL (PostgreSQL Dialect).
- **Data Manipulation**: Pandas 2.2+, NumPy, Pydantic v2.
- **Web Extraction**: Requests 2.31+, BeautifulSoup4, Fake-UserAgent.
- **Database Engine**: PostgreSQL 16.x Relational Database Management System.
- **Database Drivers**: psycopg2-binary, SQLAlchemy 2.0+.
- **Orchestration**: Apache Airflow 2.9+ (LocalExecutor via Docker).
- **Testing & Quality**: pytest, pytest-cov, flake8, black, isort.
- **CI/CD Automation**: GitHub Actions (Ubuntu-latest runners).

---

## 6. Project Control, Tracking & Governance

### 6.1 Daily Sprint Cadence (Solo Fellow Workflow)
- **Morning Standup Review (15 min)**: The fellow assumes the `@architect` and `@data-engineer` hats to inspect progress against the weekly Gantt target and check for blockers.
- **Engineering Execution (4–6 hours)**: Core hands-on implementation under the designated persona (`@data-engineer`, `@devops`, etc.).
- **Evening Integration & Verification (30 min)**: The fellow assumes the `@data-qa` hat to run automated tests, verify branch hygiene, and commit code conforming to Conventional Commits.

### 6.2 Milestone Exit Criteria Checklist
A phase is considered officially closed only when all items satisfy the **Definition of Done (DoD)**:
1. All phase markdown documents reside in the designated `docs/` subdirectory with zero placeholder text.
2. Code assets are formatted according to PEP 8 with zero linter errors.
3. Unit tests achieve $\ge 85\%$ test coverage across new modules.
4. All Git commits are signed and pushed to the designated `feature/*` or `develop` branch.
5. GitHub Actions CI pipeline reports a clean green build status.
