-- ============================================================================
-- SCRIPT: 01_verification_queries.sql
-- DESCRIPTION: Ad-hoc & Data Warehouse Verification Queries
-- ARCHITECTURE: Gold Tier & Silver DLQ Observability
-- DATABASE: PostgreSQL 16
-- PROJECT: E-Commerce Data Integration & Analytics Pipeline (DEPI Capstone)
-- ============================================================================

-- 1. Verify row counts across Bronze, Silver, and Gold tiers
SELECT 'bronze.stg_api_products_raw' AS table_name, COUNT(*) AS row_count FROM bronze.stg_api_products_raw
UNION ALL
SELECT 'bronze.stg_customer_orders_raw', COUNT(*) FROM bronze.stg_customer_orders_raw
UNION ALL
SELECT 'bronze.stg_scraped_prices_raw', COUNT(*) FROM bronze.stg_scraped_prices_raw
UNION ALL
SELECT 'silver.stg_quarantine_records', COUNT(*) FROM silver.stg_quarantine_records
UNION ALL
SELECT 'gold.dim_date', COUNT(*) FROM gold.dim_date
UNION ALL
SELECT 'gold.dim_customer', COUNT(*) FROM gold.dim_customer
UNION ALL
SELECT 'gold.dim_product', COUNT(*) FROM gold.dim_product
UNION ALL
SELECT 'gold.fact_sales', COUNT(*) FROM gold.fact_sales
UNION ALL
SELECT 'gold.pipeline_execution_audit', COUNT(*) FROM gold.pipeline_execution_audit;

-- 2. Verify referential integrity & financial sanity in Gold
SELECT
    COUNT(*) AS negative_or_zero_violations
FROM gold.fact_sales
WHERE net_revenue < 0 OR gross_revenue < 0 OR quantity <= 0;

-- 3. Quarantine error breakdown by error_code and failure_stage
SELECT
    failure_stage,
    error_code,
    COUNT(*) AS quarantined_count
FROM silver.stg_quarantine_records
GROUP BY failure_stage, error_code
ORDER BY quarantined_count DESC;

-- 4. Latest pipeline execution SLA telemetry
SELECT
    audit_id,
    dag_id,
    execution_date,
    duration_seconds,
    rows_extracted_csv,
    rows_quarantined,
    rows_loaded_fact_sales,
    quality_pass_rate_pct,
    status
FROM gold.pipeline_execution_audit
ORDER BY execution_date DESC
LIMIT 10;
