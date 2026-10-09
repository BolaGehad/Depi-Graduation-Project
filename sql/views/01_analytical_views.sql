-- ============================================================================
-- SCRIPT: 01_analytical_views.sql
-- DESCRIPTION: Pre-computed Analytical SQL Views for Downstream BI & Executive Reporting
-- ARCHITECTURE: Gold Tier Serving Layer (Metabase / Power BI / Streamlit)
-- DATABASE: PostgreSQL 16
-- PROJECT: E-Commerce Data Integration & Analytics Pipeline (DEPI Capstone)
-- ============================================================================

-- Ensure gold schema exists
CREATE SCHEMA IF NOT EXISTS gold;

-- ----------------------------------------------------------------------------
-- 1. VIEW: gold.view_daily_sales_revenue
-- DESCRIPTION: Daily Gross Merchandise Value (GMV), Net Revenue, Order Count, and AOV
-- ----------------------------------------------------------------------------
CREATE OR REPLACE VIEW gold.view_daily_sales_revenue AS
SELECT
    d.date_key,
    d.full_date AS sale_date,
    d.year,
    d.month_name,
    d.day_name,
    d.is_weekend,
    COUNT(DISTINCT f.order_id) AS total_orders,
    SUM(f.quantity) AS total_units_sold,
    ROUND(SUM(f.gross_revenue), 2) AS daily_gmv,
    ROUND(SUM(f.discount_amount), 2) AS total_discounts_granted,
    ROUND(SUM(f.tax_amount), 2) AS total_tax_collected,
    ROUND(SUM(f.net_revenue), 2) AS daily_net_revenue,
    ROUND(
        SUM(f.net_revenue) / NULLIF(COUNT(DISTINCT f.order_id), 0),
        2
    ) AS average_order_value_aov
FROM gold.fact_sales f
INNER JOIN gold.dim_date d ON f.date_key = d.date_key
GROUP BY
    d.date_key,
    d.full_date,
    d.year,
    d.month_name,
    d.day_name,
    d.is_weekend
ORDER BY d.full_date DESC;

COMMENT ON VIEW gold.view_daily_sales_revenue IS 'Daily aggregated revenue, order count, and AOV for executive dashboards';

-- ----------------------------------------------------------------------------
-- 2. VIEW: gold.view_customer_cohort_retention
-- DESCRIPTION: 90-day Customer Repeat Purchase Cohorts and Frequency Velocity
-- ----------------------------------------------------------------------------
CREATE OR REPLACE VIEW gold.view_customer_cohort_retention AS
WITH customer_first_orders AS (
    SELECT
        f.customer_key,
        MIN(d.full_date) AS cohort_date,
        DATE_TRUNC('month', MIN(d.full_date))::DATE AS cohort_month
    FROM gold.fact_sales f
    INNER JOIN gold.dim_date d ON f.date_key = d.date_key
    GROUP BY f.customer_key
),
customer_order_activity AS (
    SELECT
        f.customer_key,
        cfo.cohort_month,
        d.full_date AS order_date,
        (d.full_date - cfo.cohort_date) AS days_since_first_order,
        f.net_revenue
    FROM gold.fact_sales f
    INNER JOIN gold.dim_date d ON f.date_key = d.date_key
    INNER JOIN customer_first_orders cfo ON f.customer_key = cfo.customer_key
)
SELECT
    coa.cohort_month,
    COUNT(DISTINCT coa.customer_key) AS total_cohort_customers,
    COUNT(DISTINCT CASE WHEN coa.days_since_first_order BETWEEN 1 AND 30 THEN coa.customer_key END) AS retained_30_days,
    ROUND(
        100.0 * COUNT(DISTINCT CASE WHEN coa.days_since_first_order BETWEEN 1 AND 30 THEN coa.customer_key END) 
        / NULLIF(COUNT(DISTINCT coa.customer_key), 0),
        2
    ) AS retention_rate_30d_pct,
    COUNT(DISTINCT CASE WHEN coa.days_since_first_order BETWEEN 31 AND 60 THEN coa.customer_key END) AS retained_60_days,
    ROUND(
        100.0 * COUNT(DISTINCT CASE WHEN coa.days_since_first_order BETWEEN 31 AND 60 THEN coa.customer_key END) 
        / NULLIF(COUNT(DISTINCT coa.customer_key), 0),
        2
    ) AS retention_rate_60d_pct,
    COUNT(DISTINCT CASE WHEN coa.days_since_first_order BETWEEN 61 AND 90 THEN coa.customer_key END) AS retained_90_days,
    ROUND(
        100.0 * COUNT(DISTINCT CASE WHEN coa.days_since_first_order BETWEEN 61 AND 90 THEN coa.customer_key END) 
        / NULLIF(COUNT(DISTINCT coa.customer_key), 0),
        2
    ) AS retention_rate_90d_pct,
    ROUND(SUM(coa.net_revenue), 2) AS cohort_cumulative_net_revenue
FROM customer_order_activity coa
GROUP BY coa.cohort_month
ORDER BY coa.cohort_month DESC;

COMMENT ON VIEW gold.view_customer_cohort_retention IS 'Monthly customer cohorts tracking 30, 60, and 90 day repeat purchase retention rates';

-- ----------------------------------------------------------------------------
-- 3. VIEW: gold.view_product_category_performance
-- DESCRIPTION: Category Sales Distribution, Margin Velocity, and Revenue Share
-- ----------------------------------------------------------------------------
CREATE OR REPLACE VIEW gold.view_product_category_performance AS
WITH category_metrics AS (
    SELECT
        p.category,
        COUNT(DISTINCT p.product_key) AS active_product_count,
        COALESCE(SUM(f.quantity), 0) AS total_units_sold,
        COALESCE(ROUND(SUM(f.net_revenue), 2), 0.00) AS total_category_revenue,
        ROUND(AVG(p.current_retail_price), 2) AS avg_retail_price,
        ROUND(AVG(p.rating_rate), 2) AS avg_customer_rating,
        SUM(p.rating_count) AS total_review_count
    FROM gold.dim_product p
    LEFT JOIN gold.fact_sales f ON p.product_key = f.product_key
    GROUP BY p.category
)
SELECT
    category,
    active_product_count,
    total_units_sold,
    total_category_revenue,
    avg_retail_price,
    avg_customer_rating,
    total_review_count,
    ROUND(
        100.0 * total_category_revenue / NULLIF(SUM(total_category_revenue) OVER(), 0),
        2
    ) AS revenue_share_pct,
    RANK() OVER (ORDER BY total_category_revenue DESC) AS category_revenue_rank
FROM category_metrics
ORDER BY total_category_revenue DESC;

COMMENT ON VIEW gold.view_product_category_performance IS 'Category-level performance metrics, volume, rating, and overall revenue share percentage';

-- ----------------------------------------------------------------------------
-- 4. VIEW: gold.view_scraped_price_variance
-- DESCRIPTION: Discrepancy between internal vendor catalog price and scraped market prices
-- ----------------------------------------------------------------------------
CREATE OR REPLACE VIEW gold.view_scraped_price_variance AS
WITH parsed_scraped_prices AS (
    SELECT
        scraped_url,
        raw_title,
        -- Extract numeric digits and decimals from raw currency string (e.g., '£19.99' -> 19.99)
        NULLIF(regexp_replace(raw_price_text, '[^0-9.]', '', 'g'), '')::NUMERIC(12, 2) AS market_price,
        raw_availability,
        scraped_at,
        _batch_id
    FROM bronze.stg_scraped_prices_raw
)
SELECT
    p.product_id,
    p.title AS catalog_title,
    p.category,
    p.current_retail_price AS catalog_price,
    s.market_price AS benchmark_market_price,
    ROUND(p.current_retail_price - s.market_price, 2) AS price_variance_amount,
    ROUND(
        100.0 * (p.current_retail_price - s.market_price) / NULLIF(s.market_price, 0),
        2
    ) AS price_variance_pct,
    CASE
        WHEN p.current_retail_price < (s.market_price * 0.90) THEN 'UNDERPRICED_OPPORTUNITY'
        WHEN p.current_retail_price > (s.market_price * 1.10) THEN 'OVERPRICED_RISK'
        ELSE 'MARKET_COMPETITIVE'
    END AS pricing_competitiveness_band,
    s.scraped_at AS benchmark_timestamp
FROM gold.dim_product p
CROSS JOIN LATERAL (
    SELECT market_price, scraped_at
    FROM parsed_scraped_prices sp
    WHERE sp.market_price IS NOT NULL
    ORDER BY sp.scraped_at DESC
    LIMIT 1
) s
WHERE p.is_available = TRUE;

COMMENT ON VIEW gold.view_scraped_price_variance IS 'Price discrepancy benchmark between company catalog prices and scraped external competitor prices';
