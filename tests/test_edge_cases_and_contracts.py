"""
tests/test_edge_cases_and_contracts.py
--------------------------------------
Comprehensive edge-case, contract validation, connection pool rollback,
error-handling, and multi-chunk DAG verification tests.
"""

from unittest.mock import MagicMock, patch

import pandas as pd
import pytest

from src.extraction.api_extractor import RestApiExtractor
from src.loading.postgres_loader import PostgresDataLoader
from src.quality.contracts import RawCustomerContract, RawOrderContract, RawProductContract
from src.quality.quality_gate import DataQualityGate
from src.transformation.cleaner import DataCleaner
from src.transformation.star_transformer import StarSchemaTransformer
from src.utils.db import DatabasePoolManager, get_db_connection, get_db_cursor


def test_raw_customer_contract_exhaustive_validation():
    gate = DataQualityGate()
    df = pd.DataFrame(
        [
            # Valid with Eastern numerals in phone & age
            {
                "customer_id": "CUST-VALID-1",
                "first_name": "سارة",
                "last_name": "محمود",
                "email": "sara@example.com",
                "phone": "+٢٠١٠١٢٣٤٥٦٧٨",
                "city": "القاهرة",
                "age": "٢٨",
            },
            # Valid with empty email/phone/age -> None
            {
                "customer_id": "CUST-VALID-2",
                "first_name": "Omar",
                "last_name": "Hassan",
                "email": "   ",
                "phone": "",
                "city": "Giza",
                "age": "NULL",
            },
            # Invalid: whitespace customer_id
            {
                "customer_id": "   ",
                "first_name": "Ali",
                "last_name": "Nour",
                "email": "ali@example.com",
                "phone": "+201000000000",
                "city": "Alexandria",
                "age": 30,
            },
            # Invalid: malformed email (missing @ / spaces / missing TLD)
            {
                "customer_id": "CUST-BAD-EMAIL",
                "first_name": "Hana",
                "last_name": "Adel",
                "email": "hana example.com",
                "phone": "+201000000001",
                "city": "Cairo",
                "age": 25,
            },
            # Invalid: mock fake phone
            {
                "customer_id": "CUST-BAD-PHONE",
                "first_name": "Tarek",
                "last_name": "Zaki",
                "email": "tarek@example.com",
                "phone": "+1-800-FAKE-99",
                "city": "Cairo",
                "age": 25,
            },
            # Invalid: out-of-range age (>120)
            {
                "customer_id": "CUST-BAD-AGE-HIGH",
                "first_name": "Nour",
                "last_name": "Sami",
                "email": "nour@example.com",
                "phone": "+201000000002",
                "city": "Cairo",
                "age": 150,
            },
            # Invalid: non-integer age string
            {
                "customer_id": "CUST-BAD-AGE-STR",
                "first_name": "Mona",
                "last_name": "Fathy",
                "email": "mona@example.com",
                "phone": "+201000000003",
                "city": "Cairo",
                "age": "twenty",
            },
            # Invalid: corrupt symbol in city
            {
                "customer_id": "CUST-BAD-CITY",
                "first_name": "Karim",
                "last_name": "Amr",
                "email": "karim@example.com",
                "phone": "+201000000004",
                "city": "Cairo$123",
                "age": 29,
            },
        ]
    )
    valid_df, quarantine_df = gate.evaluate(df, RawCustomerContract)
    assert set(valid_df["customer_id"]) == {"CUST-VALID-1", "CUST-VALID-2"}
    assert len(quarantine_df) == 6


def test_raw_product_contract_and_referential_tie_break():
    prod = RawProductContract(id=1, title="Laptop", price=999.99, category="electronics")
    assert prod.description == ""

    with pytest.raises(Exception):
        RawProductContract(id=1, title="", price=-1.0, category="electronics")

    # SQL injection & epoch bounds in RawOrderContract
    with pytest.raises(Exception):
        RawOrderContract(
            order_id="ORD-1; DROP TABLE",
            order_item_id=1,
            customer_id="C1",
            order_date="2026-10-01 10:00:00",
            product_id="P1",
            quantity=1,
            unit_price=10.0,
        )
    with pytest.raises(Exception):
        RawOrderContract(
            order_id="ORD-2",
            order_item_id=1,
            customer_id="C1",
            order_date="1995-01-01 00:00:00",
            product_id="P1",
            quantity=1,
            unit_price=10.0,
        )

    gate = DataQualityGate()
    # Ambiguous tie-break: both customer_id and product_id match 1 key -> fail closed
    ambiguous_df = pd.DataFrame({"customer_id": ["K1"], "product_id": ["K1"]})
    assert gate.check_referential_integrity(ambiguous_df, {"K1"}) is False

    # Zero overlap -> fail closed
    no_overlap_df = pd.DataFrame({"customer_id": ["C99"], "product_id": ["P99"]})
    assert gate.check_referential_integrity(no_overlap_df, {"C1"}) is False

    # No candidate columns -> True
    other_df = pd.DataFrame({"store_id": ["S1"]})
    assert gate.check_referential_integrity(other_df, {"S1"}) is True


def test_db_pool_manager_commit_rollback_and_cursor_lifecycle():
    DatabasePoolManager.reset()
    mock_conn = MagicMock()
    mock_cur = MagicMock()
    mock_conn.cursor.return_value = mock_cur

    with patch("src.utils.db.pool.ThreadedConnectionPool") as mock_pool_cls, patch(
        "src.utils.db.create_engine"
    ) as mock_engine_fn:
        mock_pool = MagicMock()
        mock_pool.getconn.return_value = mock_conn
        mock_pool_cls.return_value = mock_pool

        with get_db_cursor("postgresql+psycopg2://u:p@host:5433/db") as cur:
            cur.execute("SELECT 1;")

        mock_conn.commit.assert_called_once()
        mock_cur.close.assert_called_once()
        mock_pool.putconn.assert_called_once_with(mock_conn)

        # Rollback on exception
        mock_conn.reset_mock()
        mock_pool.reset_mock()
        with pytest.raises(RuntimeError, match="boom"):
            with get_db_connection("postgresql+psycopg2://u:p@host:5433/db"):
                raise RuntimeError("boom")

        mock_conn.rollback.assert_called_once()
        mock_conn.commit.assert_not_called()
        mock_pool.putconn.assert_called_once_with(mock_conn)

        # get_engine and reset disposal
        mgr = DatabasePoolManager("postgresql+psycopg2://u:p@host:5433/db")
        mgr.get_engine()
        assert mock_engine_fn.called
        DatabasePoolManager.reset()
        mock_pool.closeall.assert_called()


def test_postgres_loader_unsupported_table_and_audit_failure_raises():
    loader = PostgresDataLoader("postgresql://user:pass@localhost:5433/test_dw")
    df = pd.DataFrame([{"id": 1}])
    with pytest.raises(ValueError, match="Unsupported Bronze table"):
        loader.stage_raw_data("bronze.not_a_real_table", df)

    with patch("src.loading.postgres_loader.get_db_connection") as mock_get_conn:
        mock_conn = MagicMock()
        mock_cur = MagicMock()
        mock_cur.execute.side_effect = RuntimeError("DB constraint failed")
        mock_conn.__enter__.return_value = mock_conn
        mock_conn.cursor.return_value.__enter__.return_value = mock_cur
        mock_get_conn.return_value = mock_conn

        with pytest.raises(RuntimeError, match="DB constraint failed"):
            loader.log_audit_run({"dag_id": "test", "status": "FAILED"})


def test_api_extractor_raises_when_retries_and_fixture_unavailable(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    ext = RestApiExtractor(
        base_url="https://invalid.example.test",
        batch_id="BATCH_ERR",
        timeout_seconds=1,
        max_retries=1,
    )
    resp_500 = MagicMock()
    resp_500.status_code = 500
    with patch("requests.get", return_value=resp_500), patch("time.sleep"), patch(
        "os.path.exists", return_value=False
    ):
        with pytest.raises(RuntimeError, match="Failed to fetch data"):
            ext.extract()


def test_cleaner_and_transformer_handle_edge_formats():
    cleaner = DataCleaner()
    assert cleaner.mask_pii("ab@test.com", "email") == "a***@test.com"
    assert cleaner.mask_pii("invalid-email", "email") == "masked_email@domain.com"
    assert cleaner.mask_pii("123", "phone") == "+20******00"
    assert cleaner.mask_pii("secret", "unknown") == "secret"

    transformer = StarSchemaTransformer(cleaner)
    # Scalar fallback ID and non-numeric ID formatting in build_dim_product
    prod_df = pd.DataFrame(
        [
            {"id": "CUSTOM-SKU"},
            {"id": None, "product_id": None},
        ]
    )
    dim_prod = transformer.build_dim_product(prod_df)
    assert list(dim_prod["product_id"]) == ["CUSTOM-SKU", "PROD-UNKNOWN"]

    # Direct discount > gross_revenue guard in build_fact_sales
    with pytest.raises(ValueError, match="Discount cannot exceed gross revenue"):
        transformer.build_fact_sales(
            pd.DataFrame(
                [
                    {
                        "order_id": "ORD-X",
                        "order_item_id": 1,
                        "customer_id": "C1",
                        "product_id": "P1",
                        "order_date": "2026-10-01 10:00:00",
                        "quantity": 1,
                        "unit_price": 10.0,
                        "discount": 20.0,
                    }
                ]
            ),
            dim_lookup={"customer_keys": {"C1": 1}, "product_keys": {"P1": 1}},
        )


def test_dag_multichunk_and_warning_sla_band(monkeypatch, tmp_path):
    from tests.test_dag import _FakeTI, _import_dag_module

    dag_mod = _import_dag_module(monkeypatch)
    stage_calls = []
    quarantine_calls = []

    class _RecordingLoader:
        def __init__(self, uri):
            pass

        def stage_raw_data(self, table, df, replace_batch=True):
            stage_calls.append((table, len(df), replace_batch))
            return len(df)

        def route_to_quarantine(self, df, replace_batch=True):
            quarantine_calls.append((len(df), replace_batch))
            return len(df)

    monkeypatch.setattr(dag_mod, "PostgresDataLoader", _RecordingLoader)
    monkeypatch.setattr(dag_mod.settings, "CSV_CHUNK_SIZE", 1)

    cust_file = tmp_path / "customers.csv"
    ord_file = tmp_path / "orders.csv"
    cust_file.write_text(
        "customer_id,first_name,last_name,city,email\n"
        "C1,Ali,Hassan,Cairo,bad_email\n"
        "C2,Mona,Adel,Giza,bad_email_2\n"
    )
    # 19 valid orders + 1 invalid order = 95% (warning band if customers absent, or check >=90%)
    rows = [
        f"O{i},1,C1,2026-10-01 10:00:00,P1,1,10.0" for i in range(1, 39)
    ] + ["O_BAD,1,C1,INVALID,P1,-1,-5.0"]
    ord_file.write_text(
        "order_id,order_item_id,customer_id,order_date,product_id,quantity,unit_price\n"
        + "\n".join(rows)
        + "\n"
    )

    # Test multi-chunk staging in task_extract_csv (chunk_size=1 -> 1st True, subsequent False)
    orig_csv_extractor = dag_mod.CsvExtractor
    monkeypatch.setattr(
        dag_mod,
        "CsvExtractor",
        lambda file_path, batch_id="", chunk_size=1: orig_csv_extractor(
            file_path=file_path, batch_id=batch_id, chunk_size=1
        ),
    )
    monkeypatch.setattr(dag_mod.settings, "CSV_CUSTOMERS_PATH", str(cust_file))
    monkeypatch.setattr(dag_mod.settings, "CSV_ORDERS_PATH", str(ord_file))

    ti = _FakeTI()
    res_csv = dag_mod.task_extract_csv(ti=ti, run_id="RUN-MULTI")
    assert res_csv == {"customers_count": 2, "orders_count": 39}
    assert stage_calls[0][2] is True
    assert all(call[2] is False for call in stage_calls[1:])

    # Test warning SLA band (90% <= pass_rate < 95%) succeeds without aborting
    res_q = dag_mod.task_validate_quality_gate(ti=ti, run_id="RUN-MULTI")
    assert 0.90 <= res_q["pass_rate"] < 0.95
    assert res_q["quarantined_count"] == 3
    assert quarantine_calls[0][1] is True
    assert all(call[1] is False for call in quarantine_calls[1:])
