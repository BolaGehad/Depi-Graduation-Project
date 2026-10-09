-- ============================================================================
-- SCRIPT: 05_audit_logging.sql
-- DESCRIPTION: Pipeline Execution Audit & SLA Observability Log Table
-- ARCHITECTURE: Observability Tier / Gold Metrics
-- DATABASE: PostgreSQL 16
-- PROJECT: E-Commerce Data Integration & Analytics Pipeline (DEPI Capstone)
-- ============================================================================

-- Create schema if not exists
CREATE SCHEMA IF NOT EXISTS gold;

-- ----------------------------------------------------------------------------
-- TABLE: gold.pipeline_execution_audit
-- DESCRIPTION: Programmatically tracks engineering KPIs, SLAs and quality rates
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS gold.pipeline_execution_audit (
    audit_id SERIAL PRIMARY KEY,
    dag_id VARCHAR(100) NOT NULL,
    execution_date TIMESTAMP WITH TIME ZONE NOT NULL,
    start_time TIMESTAMP WITH TIME ZONE NOT NULL,
    end_time TIMESTAMP WITH TIME ZONE,
    duration_seconds NUMERIC(10, 2),
    rows_extracted_api INT DEFAULT 0,
    rows_extracted_scraper INT DEFAULT 0,
    rows_extracted_csv INT DEFAULT 0,
    rows_quarantined INT DEFAULT 0,
    rows_loaded_fact_sales INT DEFAULT 0,
    quality_pass_rate_pct NUMERIC(5, 2),
    status VARCHAR(20) NOT NULL CHECK (status IN ('SUCCESS', 'FAILED', 'PARTIAL')),
    error_message TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_audit_dag_execution 
    ON gold.pipeline_execution_audit (dag_id, execution_date);

CREATE INDEX IF NOT EXISTS idx_audit_status 
    ON gold.pipeline_execution_audit (status);

COMMENT ON TABLE gold.pipeline_execution_audit IS 'Tracks execution metadata, SLA metrics, and data quality pass rates for each pipeline run';
