-- ============================================================================
-- SCRIPT: 01_bronze_staging.sql
-- DESCRIPTION: DDL for Bronze Raw Landing and Staging Tables
-- ARCHITECTURE: Medallion Architecture (Bronze Tier)
-- DATABASE: PostgreSQL 16
-- PROJECT: E-Commerce Data Integration & Analytics Pipeline (DEPI Capstone)
-- ============================================================================

-- Create Bronze staging schema if not exists
CREATE SCHEMA IF NOT EXISTS bronze;

-- Drop existing tables to ensure clean initialization
DROP TABLE IF EXISTS bronze.stg_api_products_raw CASCADE;
DROP TABLE IF EXISTS bronze.stg_customer_orders_raw CASCADE;
DROP TABLE IF EXISTS bronze.stg_scraped_prices_raw CASCADE;

-- ----------------------------------------------------------------------------
-- TABLE: bronze.stg_api_products_raw
-- DESCRIPTION: Landing table for raw product catalog data from REST API
-- ----------------------------------------------------------------------------
CREATE TABLE bronze.stg_api_products_raw (
    staging_id BIGSERIAL PRIMARY KEY,
    source_endpoint VARCHAR(255) NOT NULL,
    raw_payload JSONB NOT NULL,
    extracted_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP NOT NULL,
    _batch_id VARCHAR(64) NOT NULL
);

COMMENT ON TABLE bronze.stg_api_products_raw IS 'Raw JSON payloads ingested from external e-commerce REST API endpoints';
COMMENT ON COLUMN bronze.stg_api_products_raw.raw_payload IS 'Unparsed JSONB document containing title, price, category, rating, etc.';
COMMENT ON COLUMN bronze.stg_api_products_raw._batch_id IS 'Unique identifier of the Airflow execution run';

-- ----------------------------------------------------------------------------
-- TABLE: bronze.stg_customer_orders_raw
-- DESCRIPTION: Landing table for raw customer and order flat files (CSV/JSON)
-- ----------------------------------------------------------------------------
CREATE TABLE bronze.stg_customer_orders_raw (
    staging_id BIGSERIAL PRIMARY KEY,
    raw_order_id VARCHAR(100),
    raw_customer_id VARCHAR(100),
    raw_order_date VARCHAR(100),
    raw_product_id VARCHAR(100),
    raw_quantity VARCHAR(50),
    raw_unit_price VARCHAR(50),
    raw_discount VARCHAR(50),
    raw_order_status VARCHAR(50),
    raw_payment_method VARCHAR(50),
    source_filename VARCHAR(255) NOT NULL,
    extracted_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP NOT NULL,
    _batch_id VARCHAR(64) NOT NULL
);

COMMENT ON TABLE bronze.stg_customer_orders_raw IS 'Staging zone capturing unvalidated raw CSV text records prior to type casting';
COMMENT ON COLUMN bronze.stg_customer_orders_raw.source_filename IS 'Relative path and filename of the ingested CSV/JSON file';

-- ----------------------------------------------------------------------------
-- TABLE: bronze.stg_scraped_prices_raw
-- DESCRIPTION: Landing table for scraped e-commerce competitor/market prices
-- ----------------------------------------------------------------------------
CREATE TABLE bronze.stg_scraped_prices_raw (
    staging_id BIGSERIAL PRIMARY KEY,
    scraped_url TEXT NOT NULL,
    raw_title TEXT,
    raw_price_text VARCHAR(100),
    raw_availability VARCHAR(100),
    scraped_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP NOT NULL,
    _batch_id VARCHAR(64) NOT NULL
);

COMMENT ON TABLE bronze.stg_scraped_prices_raw IS 'Raw web scraped product pricing and availability data';
