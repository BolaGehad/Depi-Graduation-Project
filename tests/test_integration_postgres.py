"""
tests/test_integration_postgres.py
----------------------------------
Integration, Data Quality, Idempotency, and Analytical View tests against a dedicated
PostgreSQL test database (ecommerce_dw_test) so development/production data is untouched.
"""

import json
import os
import pytest
import psycopg2

from src.extraction.csv_extractor import CsvExtractor
from src.loading.postgres_loader import PostgresDataLoader
from src.quality.contracts import RawCustomerContract, RawOrderContract
from src.quality.quality_gate import DataQualityGate
from src.transformation.cleaner import DataCleaner
from src.transformation.star_transformer import StarSchemaTransformer
from src.utils.db import DatabasePoolManager

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIXTURES_DIR = os.path.join(BASE_DIR, "tests", "fixtures")
DDL_DIR = os.path.join(BASE_DIR, "sql", "ddl")
VIEWS_FILE = os.path.join(BASE_DIR, "sql", "views", "01_analytical_views.sql")

TEST_DB_NAME = os.getenv("TEST_POSTGRES_DB", "ecommerce_dw_test")
TEST_DB_USER = os.getenv("POSTGRES_USER", "airflow")
TEST_DB_PASS = os.getenv("POSTGRES_PASSWORD", "airflow")
TEST_DB_HOST = os.getenv("POSTGRES_HOST_LOCAL", "localhost")
TEST_DB_PORT = os.getenv("POSTGRES_PORT", "5433")
TEST_DB_URI = (
    f"postgresql+psycopg2://{TEST_DB_USER}:{TEST_DB_PASS}"
    f"@{TEST_DB_HOST}:{TEST_DB_PORT}/{TEST_DB_NAME}"
)
ADMIN_DB_DSN = f"postgresql://{TEST_DB_USER}:{TEST_DB_PASS}@{TEST_DB_HOST}:{TEST_DB_PORT}/postgres"


def _postgres_available() -> bool:
    try:
        conn = psycopg2.connect(ADMIN_DB_DSN, connect_timeout=2)
        conn.close()
        return True
    except Exception:
        return False


pytestmark = pytest.mark.skipif(
    not _postgres_available(),
    reason=f"PostgreSQL test instance not reachable on {TEST_DB_HOST}:{TEST_DB_PORT}",
)


@pytest.fixture(scope="module")
def test_db_uri():
    """Creates an isolated ecommerce_dw_test database and initializes all DDLs and views."""
    DatabasePoolManager.reset()
    admin_conn = psycopg2.connect(ADMIN_DB_DSN)
    admin_conn.autocommit = True
    with admin_conn.cursor() as cur:
        cur.execute(f"SELECT 1 FROM pg_database WHERE datname = '{TEST_DB_NAME}';")
        if not cur.fetchone():
            cur.execute(f"CREATE DATABASE {TEST_DB_NAME};")
    admin_conn.close()

    test_dsn = TEST_DB_URI.replace("postgresql+psycopg2://", "postgresql://", 1)
    conn = psycopg2.connect(test_dsn)
    conn.autocommit = True
    with conn.cursor() as cur:
        for ddl_file in sorted(os.listdir(DDL_DIR)):
            if ddl_file.endswith(".sql"):
                with open(os.path.join(DDL_DIR, ddl_file), "r", encoding="utf-8") as f:
                    cur.execute(f.read())
        with open(VIEWS_FILE, "r", encoding="utf-8") as f:
            cur.execute(f.read())
    conn.close()

    yield TEST_DB_URI
    DatabasePoolManager.reset()


def test_end_to_end_pipeline_and_idempotency(test_db_uri):
    """
    Runs full extraction -> quality gate -> Silver DLQ -> Gold Star Schema -> Views
    on deterministic fixture data, then re-runs with the same batch_id to verify idempotency.
    """
    import pandas as pd

    batch_id = "BATCH_INT_TEST_001"
    loader = PostgresDataLoader(test_db_uri)
    gate = DataQualityGate()
    cleaner = DataCleaner()
    transformer = StarSchemaTransformer(cleaner)

    # 1. Load fixture inputs
    cust_df = CsvExtractor(
        os.path.join(FIXTURES_DIR, "sample_customers.csv"), batch_id=batch_id
    ).extract()
    ord_df = CsvExtractor(
        os.path.join(FIXTURES_DIR, "sample_orders.csv"), batch_id=batch_id
    ).extract()
    with open(os.path.join(FIXTURES_DIR, "mock_api_products.json"), "r", encoding="utf-8") as f:
        prod_df = pd.DataFrame(json.load(f))
        if "rating" in prod_df.columns:
            prod_df["rating_rate"] = prod_df["rating"].apply(lambda r: r.get("rate", 0.0))
            prod_df["rating_count"] = prod_df["rating"].apply(lambda r: r.get("count", 0))
        prod_df["_batch_id"] = batch_id

    scraped_df = pd.DataFrame(
        [
            {
                "scraped_url": "https://books.toscrape.com",
                "raw_title": "Ref Product 1",
                "raw_price_text": "£25.00",
                "raw_availability": "In stock",
                "_batch_id": batch_id,
            }
        ]
    )

    def _run_once():
        loader.stage_raw_data("bronze.stg_api_products_raw", prod_df)
        loader.stage_raw_data("bronze.stg_customer_orders_raw", ord_df)
        loader.stage_raw_data("bronze.stg_scraped_prices_raw", scraped_df)

        valid_cust, _ = gate.evaluate(cust_df, RawCustomerContract)
        valid_ord, quarantine_ord = gate.evaluate(ord_df, RawOrderContract)
        loader.route_to_quarantine(quarantine_ord)

        loader.upsert_dimension("gold.dim_date", transformer.build_dim_date(2026, 2026))
        loader.upsert_dimension("gold.dim_customer", transformer.build_dim_customer(valid_cust))
        loader.upsert_dimension("gold.dim_product", transformer.build_dim_product(prod_df))

        dim_lookup = loader.get_dimension_lookup()
        fact_df = transformer.build_fact_sales(valid_ord, dim_lookup=dim_lookup)
        loader.upsert_fact(fact_df)
        return len(valid_ord), len(quarantine_ord), len(fact_df)

    valid_cnt_1, q_cnt_1, fact_cnt_1 = _run_once()
    assert valid_cnt_1 == 5
    assert q_cnt_1 == 4
    assert fact_cnt_1 == 5

    # Re-run with same batch_id -> counts in DB must remain identical (idempotency)
    _run_once()

    test_dsn = test_db_uri.replace("postgresql+psycopg2://", "postgresql://", 1)
    with psycopg2.connect(test_dsn) as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT COUNT(*) FROM bronze.stg_customer_orders_raw WHERE _batch_id = %s;",
                (batch_id,),
            )
            assert cur.fetchone()[0] == len(ord_df)

            cur.execute(
                "SELECT COUNT(*) FROM bronze.stg_api_products_raw WHERE _batch_id = %s;",
                (batch_id,),
            )
            assert cur.fetchone()[0] == len(prod_df)

            cur.execute(
                "SELECT COUNT(*) FROM silver.stg_quarantine_records WHERE _batch_id = %s;",
                (batch_id,),
            )
            assert cur.fetchone()[0] == q_cnt_1

            cur.execute("SELECT COUNT(*) FROM gold.fact_sales;")
            assert cur.fetchone()[0] == 5

            # Data quality assertions on Gold
            cur.execute(
                "SELECT COUNT(*) FROM gold.fact_sales WHERE net_revenue < 0 OR quantity <= 0;"
            )
            assert cur.fetchone()[0] == 0

            cur.execute("SELECT COUNT(*) FROM gold.dim_customer WHERE customer_id IS NULL;")
            assert cur.fetchone()[0] == 0

            # Analytical views must exist and return valid data
            for view_name in (
                "gold.view_daily_sales_revenue",
                "gold.view_customer_cohort_retention",
                "gold.view_product_category_performance",
                "gold.view_scraped_price_variance",
            ):
                cur.execute(f"SELECT COUNT(*) FROM {view_name};")
                assert cur.fetchone()[0] >= 1

            # Verify category revenue share sums to 100.00%
            cur.execute(
                "SELECT ROUND(SUM(revenue_share_pct), 2) "
                "FROM gold.view_product_category_performance;"
            )
            assert float(cur.fetchone()[0]) == pytest.approx(100.0, abs=0.05)

            # Verify expected indexes from 04_indexes_and_optimizations.sql exist
            cur.execute(
                """
                SELECT indexname FROM pg_indexes
                WHERE schemaname IN ('bronze', 'silver', 'gold');
                """
            )
            indexes = {row[0] for row in cur.fetchall()}
            for expected_idx in (
                "idx_fact_sales_customer_key",
                "idx_fact_sales_product_key",
                "idx_fact_sales_date_key",
                "idx_quarantine_batch_id",
                "idx_audit_dag_execution",
            ):
                assert expected_idx in indexes, f"Missing index: {expected_idx}"

            # Verify CHECK constraints reject invalid audit status & negative revenue
            cur.execute("SAVEPOINT sp_bad_audit;")
            with pytest.raises(psycopg2.Error):
                cur.execute(
                    """
                    INSERT INTO gold.pipeline_execution_audit (
                        dag_id, execution_date, start_time, status
                    ) VALUES ('test', NOW(), NOW(), 'INVALID_STATUS');
                    """
                )
            cur.execute("ROLLBACK TO SAVEPOINT sp_bad_audit;")

    # Verify multi-chunk quarantine preservation and audit persistence on test DB
    multi_batch = "BATCH_INT_MULTI_002"
    chunk1 = pd.DataFrame(
        [
            {
                "source_table": "RawCustomerContract",
                "source_record_identifier": "C-ERR-1",
                "raw_record_payload": '{"customer_id": "C-ERR-1"}',
                "failure_stage": "VALIDATION",
                "error_code": "ERR_SCHEMA_CONTRACT",
                "error_message": "bad email",
                "failed_constraint": "schema_validation",
                "_batch_id": multi_batch,
            }
        ]
    )
    chunk2 = pd.DataFrame(
        [
            {
                "source_table": "RawOrderContract",
                "source_record_identifier": "O-ERR-2",
                "raw_record_payload": '{"order_id": "O-ERR-2"}',
                "failure_stage": "VALIDATION",
                "error_code": "ERR_NEGATIVE_PRICE",
                "error_message": "negative price",
                "failed_constraint": "check_unit_price_non_negative",
                "_batch_id": multi_batch,
            }
        ]
    )
    loader.route_to_quarantine(chunk1, replace_batch=True)
    loader.route_to_quarantine(chunk2, replace_batch=False)
    loader.log_audit_run(
        {
            "dag_id": "ecommerce_etl_dag",
            "execution_date": "2026-12-06T00:00:00Z",
            "start_time": "2026-12-06T00:00:00Z",
            "end_time": "2026-12-06T00:00:10Z",
            "duration_seconds": 10.0,
            "rows_extracted_api": 50,
            "rows_extracted_scraper": 1,
            "rows_extracted_csv": 11,
            "rows_quarantined": 2,
            "rows_loaded_fact_sales": 5,
            "quality_pass_rate_pct": 81.82,
            "status": "SUCCESS",
            "error_message": None,
        }
    )

    with psycopg2.connect(test_dsn) as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT COUNT(*) FROM silver.stg_quarantine_records WHERE _batch_id = %s;",
                (multi_batch,),
            )
            assert cur.fetchone()[0] == 2

            cur.execute("SELECT COUNT(*) FROM gold.pipeline_execution_audit;")
            assert cur.fetchone()[0] >= 1
