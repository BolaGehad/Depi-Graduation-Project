-- ============================================================================
-- SCRIPT: 04_indexes_and_optimizations.sql
-- DESCRIPTION: High-Performance B-Tree, Composite & Partial Indexing
-- ARCHITECTURE: Query Optimization for Star Schema & Downstream BI
-- DATABASE: PostgreSQL 16
-- PROJECT: E-Commerce Data Integration & Analytics Pipeline (DEPI Capstone)
-- ============================================================================

-- ----------------------------------------------------------------------------
-- 1. GOLD TIER: FACT TABLE FOREIGN KEY B-TREE INDEXES
-- Purpose: Accelerate dimensional joins and eliminate sequential scans
-- ----------------------------------------------------------------------------
CREATE INDEX IF NOT EXISTS idx_fact_sales_customer_key 
    ON gold.fact_sales(customer_key);

CREATE INDEX IF NOT EXISTS idx_fact_sales_product_key 
    ON gold.fact_sales(product_key);

CREATE INDEX IF NOT EXISTS idx_fact_sales_date_key 
    ON gold.fact_sales(date_key);

-- ----------------------------------------------------------------------------
-- 2. GOLD TIER: COMPOSITE ANALYTICAL INDEXES
-- Purpose: Accelerate common multi-dimensional aggregation patterns (Time + Entity)
-- ----------------------------------------------------------------------------
-- Accelerates queries aggregating revenue by Date and Product (e.g. Daily Category sales)
CREATE INDEX IF NOT EXISTS idx_fact_sales_date_product 
    ON gold.fact_sales(date_key, product_key) 
    INCLUDE (net_revenue, quantity);

-- Accelerates queries calculating Customer purchase frequency by Date
CREATE INDEX IF NOT EXISTS idx_fact_sales_date_customer 
    ON gold.fact_sales(date_key, customer_key) 
    INCLUDE (net_revenue);

-- ----------------------------------------------------------------------------
-- 3. GOLD TIER: DIMENSION PARTIAL & FILTER INDEXES
-- Purpose: Index high-cardinality subsets while keeping B-Tree footprint compact
-- ----------------------------------------------------------------------------
-- Accelerates cohort queries for active customers
CREATE INDEX IF NOT EXISTS idx_dim_customer_active 
    ON gold.dim_customer(customer_key) 
    WHERE is_active = TRUE;

-- Accelerates in-stock product lookups and catalog margin joins
CREATE INDEX IF NOT EXISTS idx_dim_product_available 
    ON gold.dim_product(product_key, category) 
    WHERE is_available = TRUE;

-- Accelerates dimensional filtering by product category
CREATE INDEX IF NOT EXISTS idx_dim_product_category 
    ON gold.dim_product(category);

-- Accelerates date lookups by calendar year and month
CREATE INDEX IF NOT EXISTS idx_dim_date_year_month 
    ON gold.dim_date(year, month_number);

-- ----------------------------------------------------------------------------
-- 4. BRONZE & SILVER TIER: AUDITING & DLQ INDEXES
-- Purpose: Accelerate Airflow execution lookups and quarantine reporting
-- ----------------------------------------------------------------------------
CREATE INDEX IF NOT EXISTS idx_quarantine_batch_id 
    ON silver.stg_quarantine_records(_batch_id);

CREATE INDEX IF NOT EXISTS idx_quarantine_error_code 
    ON silver.stg_quarantine_records(error_code);

CREATE INDEX IF NOT EXISTS idx_bronze_api_batch 
    ON bronze.stg_api_products_raw(_batch_id);

CREATE INDEX IF NOT EXISTS idx_bronze_orders_batch 
    ON bronze.stg_customer_orders_raw(_batch_id);

-- ----------------------------------------------------------------------------
-- 5. RUN DATABASE STATISTICS UPDATE
-- ----------------------------------------------------------------------------
ANALYZE gold.dim_date;
ANALYZE gold.dim_customer;
ANALYZE gold.dim_product;
ANALYZE gold.fact_sales;
ANALYZE silver.stg_quarantine_records;
