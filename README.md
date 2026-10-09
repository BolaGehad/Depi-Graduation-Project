# E-Commerce Data Integration & Analytics Pipeline

> **Digital Egypt Pioneers Initiative (DEPI) — Data Engineering Capstone Project**  
> **Author & Lead**: Solo Data Engineer (Emulating a 5-Role Virtual Cross-Functional Team)  
> **Target Delivery**: October 2026 – December 2026  

---

## 📌 Executive Overview

An end-to-end, automated data engineering platform designed to ingest, cleanse, transform, and model multi-source e-commerce data (REST API, Web Scraping, and CSV/JSON files) into an analytical **Kimball Star Schema** hosted on **PostgreSQL**. The entire pipeline is orchestrated via **Apache Airflow** and containerized with **Docker Compose**, providing reliable business intelligence and sales analytics.

```mermaid
flowchart LR
    S1[REST API Products] --> B[(Bronze Staging)]
    S2[Scraped Web Catalog] --> B
    S3[Customer & Order CSVs] --> B
    B --> T[Python / Pandas Cleansing & Quality Gate]
    T --> G[(Gold Kimball Star Schema)]
    G --> V[Analytical Reporting SQL Views]
    V --> BI[BI Dashboards & Insights]
```

---

## 📂 Phase 1 Deliverables: Planning & Requirements

All deliverables for **Phase 1: Project Planning & Requirements Gathering** (Target Deadline: **16 October 2026**) are available in [`docs/01_planning/`](file:///home/panpo/Depi%20Project/docs/01_planning):

| Deliverable File | Core Contents & Focus Areas |
| :--- | :--- |
| **[`AGENTS.md`](file:///home/panpo/Depi%20Project/AGENTS.md)** | Virtual team operational charter mapping the 5 specialized engineering personas (`@architect`, `@data-engineer`, `@analytics-engineer`, `@data-qa`, `@devops`) to the solo fellow. |
| **[`PROJECT_PROPOSAL.md`](file:///home/panpo/Depi%20Project/docs/01_planning/PROJECT_PROPOSAL.md)** | Detailed business problem statement, SMART objectives, comprehensive in-scope / out-of-scope matrix, stakeholder value proposition, and architecture blueprint. |
| **[`PROJECT_PLAN.md`](file:///home/panpo/Depi%20Project/docs/01_planning/PROJECT_PLAN.md)** | Complete 8-week master execution schedule, Mermaid Gantt chart, milestone breakdown (M1 to M4), and RACI Task Assignment Matrix. |
| **[`RISK_MANAGEMENT.md`](file:///home/panpo/Depi%20Project/docs/01_planning/RISK_MANAGEMENT.md)** | Risk scoring matrix (RPN) covering API failures, schema drift, corrupt CSVs, OOM limits, idempotency, and concrete engineering mitigations. |
| **[`KPIS.md`](file:///home/panpo/Depi%20Project/docs/01_planning/KPIS.md)** | Dual-tier metrics framework: Business KPIs (Net Revenue, AOV, Customer Retention) and Engineering KPIs (P95 latency, 99.5% DQ pass rate, 99.9% uptime). |
| **[`LITERATURE_REVIEW.md`](file:///home/panpo/Depi%20Project/docs/01_planning/LITERATURE_REVIEW.md)** | Theoretical review: Batch vs. Stream processing, Medallion Architecture (Bronze/Silver/Gold), Kimball Star Schema vs. Data Vault 2.0, and modern tooling. |
| **[`REQUIREMENTS.md`](file:///home/panpo/Depi%20Project/docs/01_planning/REQUIREMENTS.md)** | Stakeholder analysis, 6 agile user stories with strict Gherkin acceptance criteria, 15 Functional Requirements (FR), and 15 Non-Functional Requirements (NFR). |

---

## 🗓️ DEPI Capstone Roadmap & Milestones

```mermaid
timeline
    title DEPI Capstone Milestone Timeline
    16 Oct 2026 : Milestone 1 - Project Planning & Requirements Gathering
    06 Nov 2026 : Milestone 2 - System Analysis, ERD & Data Architecture Design
    30 Nov 2026 : Milestone 3 - Core Implementation (ETL, Airflow DAG, Docker)
    04 Dec 2026 : Milestone 4 - Quality Assurance, Testing, Final Defense & Reports
```

---

## 🛠️ Technology Stack

- **Data Processing**: Python 3.11+, Pandas 2.2+, Requests, BeautifulSoup4
- **Database & Warehouse**: PostgreSQL 16 (Relational Star Schema, JSONB staging)
- **Workflow Orchestration**: Apache Airflow 2.9+ (LocalExecutor)
- **Containerization & CI/CD**: Docker, Docker Compose, GitHub Actions
- **Testing & Quality Assurance**: pytest, pytest-cov, flake8, black, Pydantic
