const fs = require('fs');
const path = require('path');
const puppeteer = require('/home/panpo/.local/lib/node_modules/@mermaid-js/mermaid-cli/node_modules/puppeteer');

const PROJECT_DIR = path.resolve(__dirname, '..');
const DOCS_DIR = path.join(PROJECT_DIR, 'docs');
const LOGOS_DIR = path.join(DOCS_DIR, 'assets', 'logos');
const PROOFS_DIR = path.join(DOCS_DIR, 'assets', 'screenshots', 'verification_proofs');
const OUT_HTML = '/tmp/depi_compliance_matrix.html';
const OUT_PDF = path.join(DOCS_DIR, '04_final_reports', 'DEPI_Requirements_Compliance_Matrix.pdf');

function toDataUri(filePath) {
    if (!fs.existsSync(filePath)) return '';
    const ext = path.extname(filePath).slice(1).toLowerCase();
    const mime = ext === 'svg' ? 'image/svg+xml' : `image/${ext}`;
    return `data:${mime};base64,${fs.readFileSync(filePath).toString('base64')}`;
}

const depiLogo = toDataUri(path.join(LOGOS_DIR, 'depi_logo.png'));
const eyouthLogo = toDataUri(path.join(LOGOS_DIR, 'eyouth_logo.svg'));
const mcitLogo = toDataUri(path.join(LOGOS_DIR, 'mcit_logo.png'));

const imgPgAdmin = toDataUri(path.join(PROOFS_DIR, '01_pgadmin_sql_verification.png'));
const imgAirflow = toDataUri(path.join(PROOFS_DIR, '02_airflow_live_run_graph.png'));
const imgDashExec = toDataUri(path.join(PROOFS_DIR, '04_streamlit_screen1_executive.png'));
const imgDashDlq = toDataUri(path.join(PROOFS_DIR, '07_streamlit_screen4_quality_dlq.png'));
const imgPytest = toDataUri(path.join(PROOFS_DIR, '08_terminal_pytest_flake8.png'));
const imgPsql = toDataUri(path.join(PROOFS_DIR, '09_terminal_psql_idempotency.png'));

const scopeRows = [
    [
        'Extract product data through a REST API or permitted web scraping',
        'Implemented both <code>RestApiExtractor</code> (<code>src/extraction/api_extractor.py</code>) with HTTP 429 jittered exponential backoff + offline fallback, and <code>WebScraperExtractor</code> (<code>src/extraction/scraper_extractor.py</code>) via BeautifulSoup4 with polite 1.0s throttling.',
        '<code>src/extraction/api_extractor.py</code><br><code>src/extraction/scraper_extractor.py</code>'
    ],
    [
        'Ingest customer/order data from CSV/JSON files',
        'Built streaming generator <code>CsvExtractor</code> (<code>chunksize=10,000</code>) preventing OOM crashes across 250,000 customer rows (<code>customers.csv</code>) and up to 5M order rows (<code>orders.csv</code> / <code>orders_small.csv</code>), plus JSON fixture ingestion.',
        '<code>src/extraction/csv_extractor.py</code><br><code>data/raw/</code>, <code>data/test/</code>'
    ],
    [
        'Validate incoming data',
        'Enforced strict Pydantic v2 boundary schemas (<code>RawCustomerContract</code>, <code>RawOrderContract</code>, <code>RawProductContract</code>) via <code>DataQualityGate</code>; achieved <strong>97.44%</strong> pass rate and routed <strong>6,429</strong> malformed rows/run to <code>silver.stg_quarantine_records</code> with &lt;90% circuit breaker.',
        '<code>src/quality/contracts.py</code><br><code>src/quality/quality_gate.py</code>'
    ],
    [
        'Handle missing values and duplicates',
        'Implemented missing-column safe guards, strict null/empty PK contract rejection, and deterministic key deduplication across customers and order line items prior to warehouse load.',
        '<code>src/transformation/cleaner.py</code><br><code>tests/test_quality.py</code>'
    ],
    [
        'Standardize data types and formats',
        'Normalized bilingual Arabic/English text, converted Eastern Arabic numerals (<code>٠١٢٣ &rarr; 0123</code>), coerced numeric decimals, parsed UTC dates (<code>normalize_to_utc</code>), and applied customer PII masking (<code>email_masked</code>, <code>phone_masked</code>).',
        '<code>src/transformation/cleaner.py</code><br><code>tests/test_transformation.py</code>'
    ],
    [
        'Perform joins and transformations with Pandas',
        'Built <code>StarSchemaTransformer</code> in Pandas to derive line-item <code>gross_revenue</code>, <code>tax_amount</code> (14% Egyptian VAT), and <code>net_revenue</code>, and conform surrogate foreign keys with orphan rejection (<strong>99%</strong> test coverage).',
        '<code>src/transformation/star_transformer.py</code>'
    ],
    [
        'Design a relational database',
        'Architected a 3-tier Medallion Data Warehouse (<code>bronze</code>, <code>silver</code>, <code>gold</code> schemas) on <strong>PostgreSQL 16</strong> using normalized staging tables, JSONB payloads, DLQ auditing, and FK constraints (<code>ON DELETE RESTRICT</code>).',
        '<code>sql/ddl/01_bronze_staging.sql</code><br><code>sql/ddl/03_quarantine_dlq.sql</code>'
    ],
    [
        'Create a star schema containing: Fact Sales, Dim Customer, Dim Product, Dim Date',
        'Implemented full Kimball Star Schema: <code>gold.fact_sales</code> (963 verified order lines), <code>gold.dim_customer</code> (250,000 profiles), <code>gold.dim_product</code> (50 items), and <code>gold.dim_date</code> (1,461 days, 2024–2027) linked via integer surrogate keys.',
        '<code>sql/ddl/02_gold_star_schema.sql</code><br><code>docs/assets/diagrams/er_star_schema.png</code>'
    ],
    [
        'Implement incremental or append-based loading',
        'Built <code>PostgresDataLoader</code> using chunk-safe batch persistence (<code>replace_batch=False</code>), append-based Bronze/DLQ history tagged by <code>_batch_id</code>, and idempotent <code>ON CONFLICT (order_id, order_item_id) DO UPDATE</code> (<strong>0</strong> duplicates on re-runs).',
        '<code>src/loading/postgres_loader.py</code><br><code>tests/test_loading.py</code>'
    ],
    [
        'Create SQL views for common analytical queries',
        'Created 4 Gold reporting views: <code>view_daily_sales_revenue</code>, <code>view_customer_cohort_retention</code> (30/60/90d window functions), <code>view_product_category_performance</code>, and <code>view_scraped_price_variance</code>.',
        '<code>sql/ddl/06_analytical_views.sql</code>'
    ],
    [
        'Add indexes to frequently queried fields',
        'Defined 13 B-Tree, composite covering (<code>INCLUDE (net_revenue, quantity)</code>), active partial (<code>WHERE is_active = TRUE</code> / <code>is_available = TRUE</code>), and batch/DLQ lookup indexes plus <code>ANALYZE</code>.',
        '<code>sql/ddl/04_indexes_and_optimizations.sql</code>'
    ],
    [
        'Build an Airflow DAG for: Extract &rarr; Validate &rarr; Transform &rarr; Load &rarr; Quality Check',
        'Orchestrated 7-task <code>ecommerce_etl_dag</code> (<code>health_check</code> &rarr; 3 parallel Bronze extractors &rarr; <code>validate_quality_gate</code> &rarr; <code>transform_and_load_gold</code> &rarr; <code>audit_and_log_sla</code>); verified <strong>7/7 success</strong> in live run #43.',
        '<code>dags/ecommerce_etl_dag.py</code><br><code>tests/test_dag.py</code>'
    ],
    [
        'Add logging and retry/error handling',
        'Implemented <code>_DynamicStdoutHandler</code> for live Airflow task logs, Airflow task retries (<code>retries=2</code>), API exponential backoff, Silver DLQ error classification, and <code>TriggerRule.ALL_DONE</code> SLA auditing in <code>gold.pipeline_execution_audit</code>.',
        '<code>src/utils/logger.py</code><br><code>sql/ddl/05_audit_logging.sql</code>'
    ]
];

const deliverableRows = [
    ['Python ETL modules', 'Complete OOP pipeline package covering extraction, validation, transformation, PostgreSQL loading, and shared utilities (94% core coverage).', '<code>src/extraction/</code>, <code>src/quality/</code>, <code>src/transformation/</code>, <code>src/loading/</code>, <code>src/utils/</code>'],
    ['Database schema / ERD', 'Conceptual Chen ERD, Physical Kimball Star Schema ERD, and complete DDL specifications.', '<code>sql/ddl/02_gold_star_schema.sql</code>, <code>docs/assets/diagrams/chen_erd.png</code>, <code>er_star_schema.png</code>'],
    ['SQL scripts', '6 initialization DDL scripts plus verification queries verified live against PostgreSQL 16 in <code>psql</code> and pgAdmin.', '<code>sql/ddl/01..06*.sql</code>, <code>sql/queries/01_verification_queries.sql</code>'],
    ['Airflow DAG', 'Production Apache Airflow 2.9.2 DAG executing daily/manual Medallion workflows cleanly end-to-end.', '<code>dags/ecommerce_etl_dag.py</code>'],
    ['Sample input datasets', 'Committed fast-verification dataset & API mock fixtures plus deterministic generator for 250K customers & 5M orders locally.', '<code>data/test/orders_small.csv</code>, <code>tests/fixtures/</code>, <code>scripts/generate_sample_data.py</code>'],
    ['Data-quality checks', 'Pydantic boundary contracts, SLA circuit breaker, and 9 automated Pytest test suites (61 passed local / 62 passed CI).', '<code>src/quality/</code>, <code>tests/test_*.py</code>'],
    ['Pipeline documentation', 'Full SRS/Architecture specification PDF, Technical Audit (<code>summary.md</code>), User Manual, Test Plan, and 11-slide Defense Deck.', '<code>docs/01_planning/</code>..<code>04_final_reports/</code>, <code>summary.md</code>'],
    ['Architecture diagram', '14 high-resolution UML/DFD/System diagrams covering high-level topology, deployment, sequence, class, and state flows.', '<code>docs/assets/diagrams/*.png</code>'],
    ['Screenshots of successful Airflow runs', 'Live verified Airflow Graph & Task Log screenshots proving 7/7 green execution & 97.44% SLA telemetry.', '<code>docs/assets/screenshots/verification_proofs/02..03*.png</code>'],
    ['README explaining end-to-end architecture', 'Formal repository README with CI badge, architecture blueprint, setup commands, and live dashboard previews.', '<code>README.md</code>']
];

const extensionRows = [
    ['Containerize pipeline with Docker (Optional Extension)', 'Multi-container Docker Compose stack (<code>postgres:16-alpine</code> on :5433, <code>apache/airflow:2.9.2-python3.11</code> webserver &amp; scheduler on :8080, <code>pgadmin4</code> on :5050) running non-root <code>UID 50000</code> with <code>Makefile</code> shortcuts.', '<code>Dockerfile</code>, <code>docker-compose.yml</code>, <code>Makefile</code>'],
    ['GitHub Actions CI/CD workflow (Optional Extension)', 'Automated pipeline executing <code>flake8</code> (0 errors), Python bytecode compilation, live PostgreSQL 16 schema init, and full <code>pytest --cov</code> (<strong>62/62 passed</strong>, 90% full repo coverage).', '<code>.github/workflows/ci-cd.yml</code>'],
    ['Live Interactive BI Portal &amp; Walkthrough Media (Value-Add Bonus)', '4-screen dark-mode Streamlit &amp; Plotly analytics dashboard connected live to Gold views (:8501), plus &lt;2-minute narrated demo video &amp; animated defense PPTX.', '<code>src/dashboard/app.py</code>, <code>docs/04_final_reports/DEPI_Capstone_Video_Demo.mp4</code>']
];

function renderRows(rows) {
    return rows.map((r, i) => `
      <tr>
        <td class="idx">${i + 1}</td>
        <td class="req"><strong>${r[0]}</strong></td>
        <td class="status"><span class="badge-pass">&#10004; DONE</span></td>
        <td class="how">${r[1]}</td>
        <td class="ev">${r[2]}</td>
      </tr>
    `).join('\n');
}

const html = `<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<style>
  @page {
    size: A4 portrait;
    margin: 12mm 11mm 13mm 11mm;
    @bottom-right {
      content: "Page " counter(page) " of " counter(pages);
      font-family: 'Segoe UI', Arial, sans-serif;
      font-size: 8.5pt;
      color: #64748B;
    }
    @bottom-left {
      content: "DEPI Capstone Compliance Matrix • E-Commerce Data Integration & Analytics Pipeline";
      font-family: 'Segoe UI', Arial, sans-serif;
      font-size: 8.5pt;
      color: #64748B;
    }
  }
  * { box-sizing: border-box; }
  body {
    margin: 0; padding: 0;
    font-family: 'Segoe UI', Roboto, Arial, sans-serif;
    color: #1E293B;
    font-size: 8.8pt;
    line-height: 1.38;
    background: #FFFFFF;
  }
  .header-logos {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 4px 8px 8px 8px;
    border-bottom: 2.5px solid #0F2942;
    margin-bottom: 10px;
  }
  .header-logos img.depi { height: 42px; }
  .header-logos img.eyouth { height: 22px; }
  .header-logos img.mcit { height: 40px; }

  .hero-banner {
    background: linear-gradient(135deg, #0B192C, #0F2942);
    color: #FFFFFF;
    padding: 13px 16px;
    border-radius: 8px;
    border-left: 5px solid #10B981;
    margin-bottom: 10px;
  }
  .hero-kicker {
    font-size: 8pt;
    font-weight: 700;
    letter-spacing: 0.7px;
    color: #38BDF8;
    text-transform: uppercase;
    margin-bottom: 3px;
  }
  .hero-title {
    font-size: 16pt;
    font-weight: 800;
    margin: 0 0 4px 0;
    color: #FFFFFF;
  }
  .hero-sub {
    font-size: 8.8pt;
    color: #E2E8F0;
    margin: 0;
  }

  .meta-strip {
    display: grid;
    grid-template-columns: 1.4fr 1fr 1fr;
    gap: 8px;
    margin-bottom: 11px;
  }
  .meta-card {
    background: #F8FAFC;
    border: 1px solid #CBD5E1;
    border-radius: 6px;
    padding: 7px 10px;
  }
  .meta-lbl {
    font-size: 7.2pt;
    font-weight: 700;
    text-transform: uppercase;
    color: #1D4ED8;
    margin-bottom: 2px;
  }
  .meta-val {
    font-size: 8.6pt;
    font-weight: 700;
    color: #0F172A;
  }
  .score-val {
    font-size: 10pt;
    font-weight: 800;
    color: #059669;
  }

  .kpi-row {
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 8px;
    margin-bottom: 12px;
  }
  .kpi {
    background: #ECFDF5;
    border: 1px solid #A7F3D0;
    border-top: 3px solid #059669;
    border-radius: 6px;
    padding: 7px 8px;
    text-align: center;
  }
  .kpi.blue { background: #EFF6FF; border-color: #BFDBFE; border-top-color: #1D4ED8; }
  .kpi .num { font-size: 13pt; font-weight: 800; color: #0F2942; }
  .kpi .lbl { font-size: 7.5pt; font-weight: 700; color: #475569; margin-top: 1px; }

  .sec-hdr {
    background: #0F2942;
    color: #FFFFFF;
    padding: 6px 11px;
    border-radius: 5px;
    font-size: 10pt;
    font-weight: 700;
    margin: 10px 0 6px 0;
    display: flex;
    justify-content: space-between;
    align-items: center;
    page-break-after: avoid;
    break-after: avoid;
  }
  .sec-pill {
    background: #10B981;
    color: #FFFFFF;
    padding: 1.5px 8px;
    border-radius: 99px;
    font-size: 7.8pt;
    font-weight: 800;
  }

  table {
    width: 100%;
    border-collapse: collapse;
    margin-bottom: 8px;
    font-size: 8pt;
  }
  th {
    background: #F1F5F9;
    color: #0F2942;
    font-weight: 700;
    text-align: left;
    padding: 5px 6px;
    border: 1px solid #CBD5E1;
    font-size: 7.8pt;
  }
  td {
    padding: 5px 6px;
    border: 1px solid #CBD5E1;
    vertical-align: top;
  }
  tr { break-inside: avoid; page-break-inside: avoid; }
  tr:nth-child(even) td { background: #FAFBFD; }
  td.idx { width: 22px; text-align: center; font-weight: 700; color: #64748B; }
  td.req { width: 23%; color: #0F172A; }
  td.status { width: 64px; text-align: center; vertical-align: middle; }
  td.how { width: 47%; color: #334155; }
  td.ev { width: 22%; color: #1E293B; word-break: break-word; }

  .badge-pass {
    display: inline-block;
    background: #ECFDF5;
    color: #047857;
    border: 1px solid #34D399;
    border-radius: 4px;
    padding: 2px 5px;
    font-size: 7.2pt;
    font-weight: 800;
    white-space: nowrap;
  }
  code {
    font-family: 'Consolas', 'DejaVu Sans Mono', monospace;
    font-size: 7.3pt;
    background: #F1F5F9;
    color: #0F2942;
    padding: 0.5px 3px;
    border-radius: 3px;
  }

  .page-break { page-break-before: always; break-before: page; }

  .proof-grid {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 10px;
    margin-top: 6px;
  }
  .proof-card {
    border: 1px solid #CBD5E1;
    border-radius: 6px;
    padding: 6px;
    background: #F8FAFC;
    break-inside: avoid;
    page-break-inside: avoid;
  }
  .proof-card img {
    width: 100%;
    height: auto;
    border-radius: 4px;
    border: 1px solid #E2E8F0;
    display: block;
  }
  .proof-cap {
    margin-top: 4px;
    font-size: 7.6pt;
    font-weight: 700;
    color: #0F2942;
    text-align: center;
  }
  .sign-box {
    margin-top: 10px;
    padding: 9px 12px;
    border: 1px solid #A7F3D0;
    background: #ECFDF5;
    border-radius: 6px;
    font-size: 8.2pt;
    color: #065F46;
  }
</style>
</head>
<body>

  <div class="header-logos">
    ${depiLogo ? `<img class="depi" src="${depiLogo}" alt="DEPI">` : ''}
    ${eyouthLogo ? `<img class="eyouth" src="${eyouthLogo}" alt="EYouth">` : ''}
    ${mcitLogo ? `<img class="mcit" src="${mcitLogo}" alt="MCIT">` : ''}
  </div>

  <div class="hero-banner">
    <div class="hero-kicker">Digital Egypt Pioneers Initiative (DEPI) • Official Rubric Compliance Verification</div>
    <h1 class="hero-title">1. E-Commerce Data Integration &amp; Analytics Pipeline</h1>
    <p class="hero-sub">Traceability Matrix Mapping Every Required Scope Feature, Expected Deliverable &amp; Optional Extension to Verified Implementation Evidence</p>
  </div>

  <div class="meta-strip">
    <div class="meta-card">
      <div class="meta-lbl">Graduation Team (Authors)</div>
      <div class="meta-val">1. Bola Gehad Sarofim<br>2. Mohammed Ali Abubaker</div>
    </div>
    <div class="meta-card">
      <div class="meta-lbl">Mentor &amp; Supervisor</div>
      <div class="meta-val">Atta Mohammed<br><span style="font-weight:400;color:#475569">Data Engineering Track</span></div>
    </div>
    <div class="meta-card">
      <div class="meta-lbl">Overall Compliance Score</div>
      <div class="score-val">&#10004; 26 / 26 Items Verified<br><span style="font-size:7.6pt;color:#0F2942">100% Core + Optional Extensions</span></div>
    </div>
  </div>

  <div class="kpi-row">
    <div class="kpi"><div class="num">13 / 13 &#10004;</div><div class="lbl">Scope &amp; Features Met</div></div>
    <div class="kpi"><div class="num">10 / 10 &#10004;</div><div class="lbl">Deliverables Verified</div></div>
    <div class="kpi blue"><div class="num">3 / 3 &#10004;</div><div class="lbl">Docker + CI/CD + Live BI</div></div>
    <div class="kpi blue"><div class="num">97.44% | 62/62</div><div class="lbl">SLA Quality &amp; CI Tests</div></div>
  </div>

  <div class="sec-hdr">
    <span>Problem Statement &amp; Project Objective Alignment</span>
    <span class="sec-pill">&#10004; FULLY ADDRESSED</span>
  </div>
  <table>
    <thead>
      <tr><th>#</th><th>Initiative Specification</th><th>Status</th><th>How We Solved It</th><th>Evidence</th></tr>
    </thead>
    <tbody>
      <tr>
        <td class="idx">P</td>
        <td class="req"><strong>Problem Statement &amp; Project Objective</strong><br>Collect API, web &amp; CSV data; eliminate duplicates, missing values &amp; inconsistencies; store clean analytical model.</td>
        <td class="status"><span class="badge-pass">&#10004; DONE</span></td>
        <td class="how">Built a containerized Medallion pipeline (<code>bronze &rarr; silver &rarr; gold</code>) on PostgreSQL 16 orchestrated by Airflow 2.9.2. Dirty inputs are quarantined in Silver DLQ with error codes (<code>58,083</code> cumulative rows), leaving Gold Star Schema (<code>250,000</code> masked customers, <code>963</code> verified order lines) 100% clean and reporting-ready in <strong>2m 43s–4m 19s</strong>.</td>
        <td class="ev"><code>dags/ecommerce_etl_dag.py</code><br><code>src/dashboard/app.py</code></td>
      </tr>
    </tbody>
  </table>

  <div class="sec-hdr">
    <span>Section 1: Key Features &amp; Technical Scope</span>
    <span class="sec-pill">&#10004; 13 / 13 COMPLETED</span>
  </div>
  <table>
    <thead>
      <tr><th>#</th><th>Required Feature / Scope</th><th>Status</th><th>Implementation Details</th><th>Code / Artifact Reference</th></tr>
    </thead>
    <tbody>
      ${renderRows(scopeRows)}
    </tbody>
  </table>

  <div class="page-break"></div>

  <div class="sec-hdr" style="margin-top:0;">
    <span>Section 2: Expected Repository Deliverables</span>
    <span class="sec-pill">&#10004; 10 / 10 VERIFIED</span>
  </div>
  <table>
    <thead>
      <tr><th>#</th><th>Expected Deliverable</th><th>Status</th><th>What Was Delivered &amp; Verified</th><th>Repository Path</th></tr>
    </thead>
    <tbody>
      ${renderRows(deliverableRows)}
    </tbody>
  </table>

  <div class="sec-hdr">
    <span>Section 3: Optional Extensions &amp; Bonus Engineering Value</span>
    <span class="sec-pill">&#10004; 3 / 3 COMPLETED</span>
  </div>
  <table>
    <thead>
      <tr><th>#</th><th>Optional Extension / Bonus</th><th>Status</th><th>Implementation Details</th><th>Repository Path</th></tr>
    </thead>
    <tbody>
      ${renderRows(extensionRows)}
    </tbody>
  </table>

  <div class="page-break"></div>

  <div class="sec-hdr" style="margin-top:0;">
    <span>Section 4: Live Runtime Evidence Gallery (Captured December 12, 2026)</span>
    <span class="sec-pill">&#10004; LIVE IN CHROME &amp; CLI</span>
  </div>

  <div class="proof-grid">
    <div class="proof-card">
      ${imgAirflow ? `<img src="${imgAirflow}" alt="Airflow Graph">` : ''}
      <div class="proof-cap">1. Airflow UI (:8080) — 7/7 Tasks Green (Run #43 / manual__2026-12-12)</div>
    </div>
    <div class="proof-card">
      ${imgPgAdmin ? `<img src="${imgPgAdmin}" alt="pgAdmin SQL">` : ''}
      <div class="proof-cap">2. pgAdmin 4 (:5050) — Connected PostgreSQL DW &amp; Live 9-Table SQL Output</div>
    </div>
    <div class="proof-card">
      ${imgDashExec ? `<img src="${imgDashExec}" alt="Streamlit Screen 1">` : ''}
      <div class="proof-cap">3. Streamlit BI (:8501) Screen 1 — $1.39M Revenue, $5,658.91 AOV, 245 Orders</div>
    </div>
    <div class="proof-card">
      ${imgDashDlq ? `<img src="${imgDashDlq}" alt="Streamlit Screen 4">` : ''}
      <div class="proof-cap">4. Streamlit BI (:8501) Screen 4 — Latest Run #43 SUCCESS (97.44%, 58,083 DLQ)</div>
    </div>
    <div class="proof-card">
      ${imgPytest ? `<img src="${imgPytest}" alt="Pytest & Flake8">` : ''}
      <div class="proof-cap">5. Automated Tests — 61 Passed, 1 Skipped (94% ETL Coverage) &amp; 0 Flake8 Errors</div>
    </div>
    <div class="proof-card">
      ${imgPsql ? `<img src="${imgPsql}" alt="psql Verification">` : ''}
      <div class="proof-cap">6. PostgreSQL Integrity — Idempotent fact_sales=963, 0 Errors, Masked PII</div>
    </div>
  </div>

  <div class="sign-box">
    <strong>Verification Sign-Off (2026-12-12):</strong> Every core requirement, repository deliverable, and optional extension in the DEPI Capstone Specification has been implemented, executed live across Docker/Airflow/PostgreSQL/pgAdmin/Streamlit, and verified with automated tests (<code>61 passed, 1 skipped</code> locally; <code>62/62</code> on GitHub Actions CI).
  </div>

</body>
</html>`;

fs.writeFileSync(OUT_HTML, html, 'utf8');

(async () => {
    const browser = await puppeteer.launch({
        executablePath: '/usr/bin/google-chrome-stable',
        args: ['--no-sandbox', '--disable-setuid-sandbox']
    });
    const page = await browser.newPage();
    await page.goto(`file://${OUT_HTML}`, { waitUntil: 'networkidle0' });
    await page.pdf({
        path: OUT_PDF,
        format: 'A4',
        printBackground: true,
        displayHeaderFooter: true,
        headerTemplate: '<span></span>',
        footerTemplate: '<span></span>'
    });
    await browser.close();
    const stat = fs.statSync(OUT_PDF);
    console.log(`[SUCCESS] Compliance PDF built: ${OUT_PDF} (${(stat.size / 1024).toFixed(1)} KB)`);
})();
