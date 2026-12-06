"""
tests/test_loading.py
---------------------
Unit tests for PostgresDataLoader methods using mocked database connections.
"""

from unittest.mock import MagicMock, patch
import pandas as pd
from src.loading.postgres_loader import PostgresDataLoader


@patch("src.loading.postgres_loader.get_db_connection")
def test_postgres_loader_empty_dfs(mock_get_conn):
    loader = PostgresDataLoader("postgresql://user:pass@localhost:5432/test_dw")

    assert loader.stage_raw_data("bronze.stg_api_products_raw", pd.DataFrame()) == 0
    assert loader.route_to_quarantine(pd.DataFrame()) == 0
    assert loader.upsert_dimension("gold.dim_customer", pd.DataFrame()) == 0
    assert loader.upsert_fact(pd.DataFrame()) == 0

    mock_get_conn.assert_not_called()


@patch("src.loading.postgres_loader.execute_values")
@patch("src.loading.postgres_loader.get_db_connection")
def test_postgres_loader_stage_raw_data(mock_get_conn, mock_exec_val):
    mock_conn = MagicMock()
    mock_cur = MagicMock()
    mock_conn.__enter__.return_value = mock_conn
    mock_conn.cursor.return_value.__enter__.return_value = mock_cur
    mock_get_conn.return_value = mock_conn

    loader = PostgresDataLoader("postgresql://user:pass@localhost:5432/test_dw")
    df = pd.DataFrame([{"id": 1, "title": "Test Product", "_batch_id": "BATCH_1"}])

    count = loader.stage_raw_data("bronze.stg_api_products_raw", df)
    assert count == 1
    assert mock_cur.execute.call_args.args[0].startswith("DELETE FROM bronze.stg_api_products_raw")
    mock_exec_val.assert_called_once()


@patch("src.loading.postgres_loader.execute_values")
@patch("src.loading.postgres_loader.get_db_connection")
def test_api_stage_json_serializes_pandas_timestamps(mock_get_conn, mock_exec_val):
    mock_conn = MagicMock()
    mock_cur = MagicMock()
    mock_conn.__enter__.return_value = mock_conn
    mock_conn.cursor.return_value.__enter__.return_value = mock_cur
    mock_get_conn.return_value = mock_conn

    def serialize_adapters(_cur, _query, records, **_kwargs):
        for record in records:
            record[1].getquoted()

    mock_exec_val.side_effect = serialize_adapters
    loader = PostgresDataLoader("postgresql://user:pass@localhost:5432/test_dw")
    df = pd.DataFrame([{
        "id": 1,
        "title": "Test Product",
        "updated_at": pd.Timestamp("2026-12-04T12:30:00Z"),
        "_batch_id": "BATCH_TS",
    }])

    assert loader.stage_raw_data("bronze.stg_api_products_raw", df) == 1


@patch("src.loading.postgres_loader.execute_values")
@patch("src.loading.postgres_loader.get_db_connection")
def test_postgres_loader_route_quarantine(mock_get_conn, mock_exec_val):
    mock_conn = MagicMock()
    mock_cur = MagicMock()
    mock_conn.__enter__.return_value = mock_conn
    mock_conn.cursor.return_value.__enter__.return_value = mock_cur
    mock_get_conn.return_value = mock_conn

    loader = PostgresDataLoader("postgresql://user:pass@localhost:5432/test_dw")
    df_quarantine = pd.DataFrame([{
        "source_table": "RawOrderContract",
        "source_record_identifier": "ORD-1",
        "raw_record_payload": '{"order_id": "ORD-1"}',
        "failure_stage": "VALIDATION",
        "error_code": "ERR_NEGATIVE_PRICE",
        "error_message": "Negative price",
        "failed_constraint": "price_ge_zero",
        "quarantined_at": "2026-10-09 12:00:00",
        "_batch_id": "BATCH_1",
    }])

    count = loader.route_to_quarantine(df_quarantine)
    assert count == 1
    assert mock_cur.execute.call_args.args[0].startswith(
        "DELETE FROM silver.stg_quarantine_records"
    )
    mock_exec_val.assert_called_once()


@patch("src.loading.postgres_loader.execute_values")
@patch("src.loading.postgres_loader.get_db_connection")
def test_postgres_loader_upsert_dimensions_and_fact(mock_get_conn, mock_exec_val):
    mock_conn = MagicMock()
    mock_cur = MagicMock()
    mock_conn.__enter__.return_value = mock_conn
    mock_conn.cursor.return_value.__enter__.return_value = mock_cur
    mock_get_conn.return_value = mock_conn

    loader = PostgresDataLoader("postgresql://user:pass@localhost:5432/test_dw")

    # Dim Date
    df_date = pd.DataFrame([{
        "date_key": 20261015,
        "full_date": "2026-10-15",
        "day_of_week": 4,
        "day_name": "Thursday",
        "day_of_month": 15,
        "day_of_year": 288,
        "week_of_year": 42,
        "month_number": 10,
        "month_name": "October",
        "quarter": 4,
        "year": 2026,
        "is_weekend": False,
        "is_holiday": False,
        "fiscal_year": 2027,
        "fiscal_quarter": 2,
    }])
    assert loader.upsert_dimension("gold.dim_date", df_date) == 1

    # Dim Customer
    df_cust = pd.DataFrame([{
        "customer_id": "CUST-1",
        "first_name": "Omar",
        "last_name": "Ali",
        "email_masked": "o***i@domain.com",
        "phone_masked": "+20******1234",
        "street_address": "123 Nile St",
        "city": "Cairo",
        "state": "Cairo",
        "country": "Egypt",
        "postal_code": "11511",
        "registration_date": "2025-01-01",
        "is_active": True,
        "_valid_from": "2026-10-09 12:00:00",
        "_is_current": True,
        "_loaded_at": "2026-10-09 12:00:00",
    }])
    assert loader.upsert_dimension("gold.dim_customer", df_cust) == 1

    # Dim Product
    df_prod = pd.DataFrame([{
        "product_id": "PROD-001",
        "title": "Ergonomic Desk",
        "category": "Office",
        "description": "Adjustable",
        "source_system": "API",
        "base_price": 150.0,
        "current_retail_price": 150.0,
        "rating_rate": 4.5,
        "rating_count": 25,
        "is_available": True,
        "_loaded_at": "2026-10-09 12:00:00",
    }])
    assert loader.upsert_dimension("gold.dim_product", df_prod) == 1

    # Fact Sales
    df_fact = pd.DataFrame([{
        "order_id": "ORD-1",
        "order_item_id": 1,
        "customer_key": 1,
        "product_key": 1,
        "date_key": 20261015,
        "quantity": 2,
        "unit_price": 150.0,
        "discount_amount": 0.0,
        "tax_amount": 42.0,
        "gross_revenue": 300.0,
        "net_revenue": 342.0,
        "order_status": "Completed",
        "payment_method": "Credit Card",
        "_batch_id": "BATCH_1",
        "_loaded_at": "2026-10-09 12:00:00",
    }])
    assert loader.upsert_fact(df_fact) == 1


@patch("src.loading.postgres_loader.execute_values")
@patch("src.loading.postgres_loader.get_db_connection")
def test_postgres_loader_staging_orders_and_scraped(mock_get_conn, mock_exec_val):
    mock_conn = MagicMock()
    mock_cur = MagicMock()
    mock_conn.__enter__.return_value = mock_conn
    mock_conn.cursor.return_value.__enter__.return_value = mock_cur
    mock_get_conn.return_value = mock_conn

    loader = PostgresDataLoader("postgresql://user:pass@localhost:5432/test_dw")

    # Staging Orders
    df_orders = pd.DataFrame([{
        "order_id": "ORD-101",
        "customer_id": "CUST-1",
        "order_date": "2026-10-09",
        "product_id": "PROD-1",
        "quantity": "2",
        "unit_price": "100.0",
        "discount": "0.0",
        "order_status": "Completed",
        "payment_method": "InstaPay",
        "source_filename": "orders.csv",
        "extracted_at": "2026-10-09 12:00:00",
        "_batch_id": "BATCH_1",
    }])
    assert loader.stage_raw_data("bronze.stg_customer_orders_raw", df_orders) == 1

    # Staging Scraped Prices
    df_scraped = pd.DataFrame([{
        "scraped_url": "https://example.com/item",
        "raw_title": "Item 1",
        "raw_price_text": "$20",
        "raw_availability": "In stock",
        "scraped_at": "2026-10-09 12:00:00",
        "_batch_id": "BATCH_1",
    }])
    assert loader.stage_raw_data("bronze.stg_scraped_prices_raw", df_scraped) == 1


@patch("src.loading.postgres_loader.get_db_connection")
def test_postgres_loader_get_dimension_lookup(mock_get_conn):
    mock_conn = MagicMock()
    mock_cur = MagicMock()
    mock_conn.__enter__.return_value = mock_conn
    mock_conn.cursor.return_value.__enter__.return_value = mock_cur
    mock_get_conn.return_value = mock_conn

    # First fetch: customers, Second fetch: products
    mock_cur.fetchall.side_effect = [
        [("CUST-1", 10), ("CUST-2", 20)],
        [("PROD-1", 101), ("PROD-2", 102)],
    ]

    loader = PostgresDataLoader("postgresql://user:pass@localhost:5432/test_dw")
    lookup = loader.get_dimension_lookup()

    assert lookup["customer_keys"]["CUST-1"] == 10
    assert lookup["product_keys"]["PROD-1"] == 101


@patch("src.loading.postgres_loader.get_db_connection")
def test_postgres_loader_log_audit(mock_get_conn):
    mock_conn = MagicMock()
    mock_cur = MagicMock()
    mock_conn.__enter__.return_value = mock_conn
    mock_conn.cursor.return_value.__enter__.return_value = mock_cur
    mock_get_conn.return_value = mock_conn

    loader = PostgresDataLoader("postgresql://user:pass@localhost:5432/test_dw")
    payload = {
        "dag_id": "ecommerce_etl_dag",
        "execution_date": "2026-10-09T00:00:00Z",
        "start_time": "2026-10-09T00:00:00Z",
        "end_time": "2026-10-09T00:01:00Z",
        "duration_seconds": 60.0,
        "rows_extracted_api": 50,
        "rows_extracted_scraper": 20,
        "rows_extracted_csv": 1000,
        "rows_quarantined": 15,
        "rows_loaded_fact_sales": 985,
        "quality_pass_rate_pct": 98.5,
        "status": "SUCCESS",
        "error_message": None,
    }

    loader.log_audit_run(payload)
    mock_cur.execute.assert_called_once()


@patch("src.loading.postgres_loader.execute_values")
@patch("src.loading.postgres_loader.get_db_connection")
def test_postgres_loader_replace_batch_false_preserves_chunks(mock_get_conn, mock_exec_val):
    mock_conn = MagicMock()
    mock_cur = MagicMock()
    mock_conn.__enter__.return_value = mock_conn
    mock_conn.cursor.return_value.__enter__.return_value = mock_cur
    mock_get_conn.return_value = mock_conn

    loader = PostgresDataLoader("postgresql://user:pass@localhost:5432/test_dw")
    df_chunk = pd.DataFrame([{
        "source_table": "RawOrderContract",
        "source_record_identifier": "ORD-2",
        "raw_record_payload": '{"order_id": "ORD-2"}',
        "failure_stage": "VALIDATION",
        "error_code": "ERR_NULL_PK",
        "error_message": "Null PK",
        "failed_constraint": "check_required_keys",
        "quarantined_at": "2026-12-06 12:00:00",
        "_batch_id": "BATCH_MULTI",
    }])

    loader.route_to_quarantine(df_chunk, replace_batch=True)
    assert mock_cur.execute.call_count == 1
    loader.route_to_quarantine(df_chunk, replace_batch=False)
    assert mock_cur.execute.call_count == 1
    assert mock_exec_val.call_count == 2
