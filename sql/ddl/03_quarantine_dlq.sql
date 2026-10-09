-- ============================================================================
-- SCRIPT: 03_quarantine_dlq.sql
-- DESCRIPTION: DDL for Silver Tier Dead-Letter Queue (DLQ / Quarantine) Table
-- ARCHITECTURE: Medallion Architecture (Silver Quarantine Zone)
-- DATABASE: PostgreSQL 16
-- PROJECT: E-Commerce Data Integration & Analytics Pipeline (DEPI Capstone)
-- ============================================================================

-- Create Silver schema if not exists
CREATE SCHEMA IF NOT EXISTS silver;

-- Drop existing table for clean initialization
DROP TABLE IF EXISTS silver.stg_quarantine_records CASCADE;

-- ----------------------------------------------------------------------------
-- TABLE: silver.stg_quarantine_records
-- DESCRIPTION: Dead-Letter Queue isolating malformed or invalid records
-- ----------------------------------------------------------------------------
CREATE TABLE silver.stg_quarantine_records (
    quarantine_id BIGSERIAL PRIMARY KEY,
    source_table VARCHAR(100) NOT NULL,            -- e.g., 'stg_customer_orders_raw', 'api_products'
    source_record_identifier VARCHAR(100),         -- Business key if readable (e.g. 'order_id_1029')
    raw_record_payload JSONB NOT NULL,             -- Complete raw text or JSON payload of bad record
    failure_stage VARCHAR(50) NOT NULL,            -- 'INGESTION', 'VALIDATION', 'TRANSFORMATION', 'LOAD'
    error_code VARCHAR(50) NOT NULL,               -- e.g., 'ERR_NULL_PK', 'ERR_NEGATIVE_PRICE', 'ERR_INVALID_DATE'
    error_message TEXT NOT NULL,                   -- Human-readable diagnostic reason
    failed_constraint VARCHAR(100),                -- e.g., 'check_unit_price_non_negative'
    quarantined_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP NOT NULL,
    _batch_id VARCHAR(64) NOT NULL
);

COMMENT ON TABLE silver.stg_quarantine_records IS 'Dead-Letter Queue storing rejected records that fail data quality gates';
COMMENT ON COLUMN silver.stg_quarantine_records.raw_record_payload IS 'Exact copy of rejected record payload preserved for post-mortem auditing';
COMMENT ON COLUMN silver.stg_quarantine_records.error_code IS 'Standardized classification code for automated error monitoring';
