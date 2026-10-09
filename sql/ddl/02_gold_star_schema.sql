-- ============================================================================
-- SCRIPT: 02_gold_star_schema.sql
-- DESCRIPTION: DDL for Gold Tier Kimball Dimensional Star Schema
-- ARCHITECTURE: Medallion Architecture (Gold Analytical Warehouse)
-- DATABASE: PostgreSQL 16
-- PROJECT: E-Commerce Data Integration & Analytics Pipeline (DEPI Capstone)
-- ============================================================================

-- Create Gold schema if not exists
CREATE SCHEMA IF NOT EXISTS gold;

-- Drop existing tables to ensure clean initialization
DROP TABLE IF EXISTS gold.fact_sales CASCADE;
DROP TABLE IF EXISTS gold.dim_customer CASCADE;
DROP TABLE IF EXISTS gold.dim_product CASCADE;
DROP TABLE IF EXISTS gold.dim_date CASCADE;

-- ----------------------------------------------------------------------------
-- TABLE: gold.dim_date
-- DESCRIPTION: Conformed Date Dimension supporting calendar and fiscal reporting
-- ----------------------------------------------------------------------------
CREATE TABLE gold.dim_date (
    date_key INT PRIMARY KEY,                       -- Format: YYYYMMDD (e.g., 20261015)
    full_date DATE NOT NULL UNIQUE,
    day_of_week INT NOT NULL CHECK (day_of_week BETWEEN 1 AND 7), -- 1=Monday, 7=Sunday
    day_name VARCHAR(15) NOT NULL,
    day_of_month INT NOT NULL CHECK (day_of_month BETWEEN 1 AND 31),
    day_of_year INT NOT NULL CHECK (day_of_year BETWEEN 1 AND 366),
    week_of_year INT NOT NULL CHECK (week_of_year BETWEEN 1 AND 53),
    month_number INT NOT NULL CHECK (month_number BETWEEN 1 AND 12),
    month_name VARCHAR(15) NOT NULL,
    quarter INT NOT NULL CHECK (quarter BETWEEN 1 AND 4),
    year INT NOT NULL CHECK (year >= 2000),
    is_weekend BOOLEAN NOT NULL DEFAULT FALSE,
    is_holiday BOOLEAN NOT NULL DEFAULT FALSE,
    fiscal_year INT NOT NULL,
    fiscal_quarter INT NOT NULL CHECK (fiscal_quarter BETWEEN 1 AND 4)
);

COMMENT ON TABLE gold.dim_date IS 'Conformed Date dimension covering all historical and transactional dates';
COMMENT ON COLUMN gold.dim_date.date_key IS 'Smart surrogate key in integer format YYYYMMDD';

-- ----------------------------------------------------------------------------
-- TABLE: gold.dim_customer
-- DESCRIPTION: Customer Dimension storing demographic and profile attributes
-- ----------------------------------------------------------------------------
CREATE TABLE gold.dim_customer (
    customer_key SERIAL PRIMARY KEY,                -- Surrogate Key
    customer_id VARCHAR(100) NOT NULL UNIQUE,       -- Natural Business Key
    first_name VARCHAR(100) NOT NULL,
    last_name VARCHAR(100) NOT NULL,
    email_masked VARCHAR(255),                      -- Masked PII: e***e@domain.com
    phone_masked VARCHAR(50),                       -- Masked PII: +20******45
    street_address VARCHAR(255),
    city VARCHAR(100) NOT NULL,
    state VARCHAR(100),
    country VARCHAR(100) NOT NULL DEFAULT 'Egypt',
    postal_code VARCHAR(20),
    registration_date DATE,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    _valid_from TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP NOT NULL,
    _valid_to TIMESTAMP WITH TIME ZONE,
    _is_current BOOLEAN NOT NULL DEFAULT TRUE,
    _loaded_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP NOT NULL
);

COMMENT ON TABLE gold.dim_customer IS 'Customer dimension capturing anonymized buyer profiles with SCD capability';
COMMENT ON COLUMN gold.dim_customer.customer_key IS 'Synthetic integer surrogate primary key';
COMMENT ON COLUMN gold.dim_customer.customer_id IS 'Unique natural key originating from source ERP/CSV';

-- ----------------------------------------------------------------------------
-- TABLE: gold.dim_product
-- DESCRIPTION: Product Dimension storing catalog details, categories, and prices
-- ----------------------------------------------------------------------------
CREATE TABLE gold.dim_product (
    product_key SERIAL PRIMARY KEY,                 -- Surrogate Key
    product_id VARCHAR(100) NOT NULL,               -- Natural Business Key
    title VARCHAR(255) NOT NULL,
    category VARCHAR(100) NOT NULL,
    description TEXT,
    source_system VARCHAR(50) NOT NULL DEFAULT 'API',
    base_price NUMERIC(12, 2) NOT NULL CHECK (base_price >= 0.00),
    current_retail_price NUMERIC(12, 2) NOT NULL CHECK (current_retail_price >= 0.00),
    rating_rate NUMERIC(3, 2) DEFAULT 0.00 CHECK (rating_rate BETWEEN 0.00 AND 5.00),
    rating_count INT DEFAULT 0 CHECK (rating_count >= 0),
    is_available BOOLEAN NOT NULL DEFAULT TRUE,
    _loaded_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP NOT NULL,
    CONSTRAINT uq_product_source UNIQUE (product_id, source_system)
);

COMMENT ON TABLE gold.dim_product IS 'Conformed Product dimension unified across API catalog and scraped market feeds';
COMMENT ON COLUMN gold.dim_product.base_price IS 'Original wholesale or vendor catalog base price in USD/EGP';

-- ----------------------------------------------------------------------------
-- TABLE: gold.fact_sales
-- DESCRIPTION: Central Fact Table recording sales line-item transactions
-- ----------------------------------------------------------------------------
CREATE TABLE gold.fact_sales (
    sales_key BIGSERIAL PRIMARY KEY,                -- Surrogate Key
    order_id VARCHAR(100) NOT NULL,                 -- Degenerate Dimension / Business Key
    order_item_id INT NOT NULL DEFAULT 1,           -- Line Item Sequence Number
    customer_key INT NOT NULL,                      -- Foreign Key to dim_customer
    product_key INT NOT NULL,                       -- Foreign Key to dim_product
    date_key INT NOT NULL,                          -- Foreign Key to dim_date
    quantity INT NOT NULL CHECK (quantity > 0),
    unit_price NUMERIC(12, 2) NOT NULL CHECK (unit_price >= 0.00),
    discount_amount NUMERIC(12, 2) NOT NULL DEFAULT 0.00 CHECK (discount_amount >= 0.00),
    tax_amount NUMERIC(12, 2) NOT NULL DEFAULT 0.00 CHECK (tax_amount >= 0.00),
    gross_revenue NUMERIC(12, 2) NOT NULL CHECK (gross_revenue >= 0.00),
    net_revenue NUMERIC(12, 2) NOT NULL CHECK (net_revenue >= 0.00),
    order_status VARCHAR(50) NOT NULL DEFAULT 'Completed',
    payment_method VARCHAR(50) NOT NULL DEFAULT 'Credit Card',
    _batch_id VARCHAR(64) NOT NULL,
    _loaded_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP NOT NULL,

    -- Referential Integrity Constraints
    CONSTRAINT fk_sales_customer FOREIGN KEY (customer_key)
        REFERENCES gold.dim_customer (customer_key)
        ON DELETE RESTRICT ON UPDATE CASCADE,

    CONSTRAINT fk_sales_product FOREIGN KEY (product_key)
        REFERENCES gold.dim_product (product_key)
        ON DELETE RESTRICT ON UPDATE CASCADE,

    CONSTRAINT fk_sales_date FOREIGN KEY (date_key)
        REFERENCES gold.dim_date (date_key)
        ON DELETE RESTRICT ON UPDATE CASCADE,

    -- Business Key Idempotency Constraint
    CONSTRAINT uq_order_line_item UNIQUE (order_id, order_item_id)
);

COMMENT ON TABLE gold.fact_sales IS 'Central transaction fact table recording individual line-item sales metrics';
COMMENT ON COLUMN gold.fact_sales.gross_revenue IS 'Calculated as quantity * unit_price';
COMMENT ON COLUMN gold.fact_sales.net_revenue IS 'Calculated as gross_revenue - discount_amount + tax_amount';
