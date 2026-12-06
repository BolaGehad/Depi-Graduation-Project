"""
tests/test_dag.py
-----------------
Tests verifying Airflow DAG structure, absence of cycles, schedule/catchup settings,
and unit behavior of all task callables in dags/ecommerce_etl_dag.py.
"""

import ast
import importlib
import os
import sys
import types
from contextlib import contextmanager
from datetime import datetime, timezone
from unittest.mock import MagicMock

import pandas as pd
import pytest

DAG_FILE = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "dags",
    "ecommerce_etl_dag.py",
)


def _import_dag_module(monkeypatch):
    """Imports dags.ecommerce_etl_dag with minimal Airflow stubs when Airflow is absent."""
    if "airflow" not in sys.modules:
        airflow_mod = types.ModuleType("airflow")
        operators_mod = types.ModuleType("airflow.operators")
        python_mod = types.ModuleType("airflow.operators.python")
        utils_mod = types.ModuleType("airflow.utils")
        trigger_mod = types.ModuleType("airflow.utils.trigger_rule")

        class _DummyDAG:
            def __init__(self, **kwargs):
                self.dag_id = kwargs.get("dag_id", "ecommerce_etl_dag")

            def __enter__(self):
                return self

            def __exit__(self, exc_type, exc_val, exc_tb):
                return False

        class _DummyOperator:
            def __init__(self, **kwargs):
                self.task_id = kwargs.get("task_id")

            def __rshift__(self, other):
                return other

            def __rrshift__(self, other):
                return self

        class _DummyTriggerRule:
            ALL_DONE = "all_done"

        airflow_mod.DAG = _DummyDAG
        python_mod.PythonOperator = _DummyOperator
        trigger_mod.TriggerRule = _DummyTriggerRule

        monkeypatch.setitem(sys.modules, "airflow", airflow_mod)
        monkeypatch.setitem(sys.modules, "airflow.operators", operators_mod)
        monkeypatch.setitem(sys.modules, "airflow.operators.python", python_mod)
        monkeypatch.setitem(sys.modules, "airflow.utils", utils_mod)
        monkeypatch.setitem(sys.modules, "airflow.utils.trigger_rule", trigger_mod)

    if "dags.ecommerce_etl_dag" in sys.modules:
        return importlib.reload(sys.modules["dags.ecommerce_etl_dag"])
    return importlib.import_module("dags.ecommerce_etl_dag")


class _FakeTI:
    def __init__(self, initial=None):
        self.store = dict(initial or {})

    def xcom_push(self, key, value):
        self.store[key] = value

    def xcom_pull(self, task_ids=None, key=None):
        return self.store.get((task_ids, key), self.store.get(key))


def test_dag_file_syntax_and_structure():
    """Verify DAG file parses cleanly and defines expected tasks and dependencies."""
    with open(DAG_FILE, "r", encoding="utf-8") as f:
        source = f.read()

    tree = ast.parse(source, filename=DAG_FILE)
    assert isinstance(tree, ast.Module)

    expected_tasks = [
        "health_check",
        "extract_bronze_api",
        "extract_bronze_csv",
        "extract_bronze_scraper",
        "validate_quality_gate",
        "transform_and_load_gold",
        "audit_and_log_sla",
    ]
    for task_id in expected_tasks:
        assert f'task_id="{task_id}"' in source, f"Missing task_id {task_id} in DAG"

    assert 'dag_id="ecommerce_etl_dag"' in source
    assert "catchup=False" in source
    assert "max_active_runs=1" in source


def test_airflow_dagbag_import_if_available():
    """If apache-airflow is installed (e.g., inside Docker), load via DagBag and verify graph."""
    airflow_mod = pytest.importorskip("airflow")
    assert airflow_mod is not None

    from airflow.models import DagBag

    dag_bag = DagBag(dag_folder=os.path.dirname(DAG_FILE), include_examples=False)
    assert len(dag_bag.import_errors) == 0, f"DAG import errors: {dag_bag.import_errors}"

    dag = dag_bag.dags.get("ecommerce_etl_dag")
    assert dag is not None
    assert dag.catchup is False
    assert dag.max_active_runs == 1

    expected_task_ids = {
        "health_check",
        "extract_bronze_api",
        "extract_bronze_csv",
        "extract_bronze_scraper",
        "validate_quality_gate",
        "transform_and_load_gold",
        "audit_and_log_sla",
    }
    assert set(dag.task_ids) == expected_task_ids

    assert dag.get_task("health_check").downstream_task_ids == {
        "extract_bronze_api",
        "extract_bronze_csv",
        "extract_bronze_scraper",
    }
    for ext_id in ("extract_bronze_api", "extract_bronze_csv", "extract_bronze_scraper"):
        assert dag.get_task(ext_id).downstream_task_ids == {"validate_quality_gate"}

    assert dag.get_task("validate_quality_gate").downstream_task_ids == {"transform_and_load_gold"}
    assert dag.get_task("transform_and_load_gold").downstream_task_ids == {"audit_and_log_sla"}
    assert dag.get_task("audit_and_log_sla").downstream_task_ids == set()


def test_task_health_check_success_and_failure(monkeypatch):
    dag_mod = _import_dag_module(monkeypatch)
    executed = []

    class _FakeCursor:
        def __init__(self, row):
            self._row = row

        def execute(self, sql):
            executed.append(sql)

        def fetchone(self):
            return self._row

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

    @contextmanager
    def _fake_conn(row=(1,)):
        conn = MagicMock()
        conn.cursor.return_value = _FakeCursor(row)
        yield conn

    monkeypatch.setattr(dag_mod, "get_db_connection", lambda: _fake_conn((1,)))
    ti = _FakeTI()
    assert dag_mod.task_health_check(ti=ti, run_id="RUN-1") == "HEALTHY"
    assert "batch_start_time" in ti.store
    assert any("CREATE SCHEMA IF NOT EXISTS gold;" in s for s in executed)

    monkeypatch.setattr(dag_mod, "get_db_connection", lambda: _fake_conn((0,)))
    with pytest.raises(RuntimeError, match="invalid response"):
        dag_mod.task_health_check(ti=_FakeTI(), run_id="RUN-2")


def test_task_extractors_push_xcoms(monkeypatch, tmp_path):
    dag_mod = _import_dag_module(monkeypatch)
    fake_loader = MagicMock()
    fake_loader.stage_raw_data.side_effect = lambda table, df, **kwargs: len(df)
    monkeypatch.setattr(dag_mod, "PostgresDataLoader", lambda uri: fake_loader)

    # API & Scraper extractors
    monkeypatch.setattr(
        dag_mod.RestApiExtractor,
        "extract",
        lambda self: pd.DataFrame([{"id": 1, "title": "Item"}]),
    )
    monkeypatch.setattr(
        dag_mod.WebScraperExtractor,
        "extract",
        lambda self: pd.DataFrame([{"raw_title": "Book", "raw_price_text": "£10.00"}]),
    )

    ti = _FakeTI()
    assert dag_mod.task_extract_api(ti=ti, run_id="RUN-API") == 1
    assert ti.store["rows_extracted_api"] == 1

    assert dag_mod.task_extract_scraper(ti=ti, run_id="RUN-SCR") == 1
    assert ti.store["rows_extracted_scraper"] == 1

    # CSV extractor with temp files
    cust_file = tmp_path / "customers.csv"
    ord_file = tmp_path / "orders.csv"
    cust_file.write_text("customer_id,first_name,last_name,city\nC1,Ali,Hassan,Cairo\n")
    ord_file.write_text(
        "order_id,order_item_id,customer_id,order_date,product_id,quantity,unit_price\n"
        "O1,1,C1,2026-10-01 10:00:00,P1,1,50.0\n"
    )
    monkeypatch.setattr(dag_mod.settings, "CSV_CUSTOMERS_PATH", str(cust_file))
    monkeypatch.setattr(dag_mod.settings, "CSV_ORDERS_PATH", str(ord_file))

    csv_res = dag_mod.task_extract_csv(ti=ti, run_id="RUN-CSV")
    assert csv_res == {"customers_count": 1, "orders_count": 1}
    assert ti.store["rows_extracted_csv"] == 2


def test_task_validate_quality_gate_pass_and_abort(monkeypatch, tmp_path):
    dag_mod = _import_dag_module(monkeypatch)
    fake_loader = MagicMock()
    fake_loader.route_to_quarantine.side_effect = lambda df, **kwargs: len(df)
    monkeypatch.setattr(dag_mod, "PostgresDataLoader", lambda uri: fake_loader)

    cust_file = tmp_path / "customers.csv"
    ord_file = tmp_path / "orders.csv"
    cust_file.write_text("customer_id,first_name,last_name,city\nC1,Ali,Hassan,Cairo\n")
    ord_file.write_text(
        "order_id,order_item_id,customer_id,order_date,product_id,quantity,unit_price\n"
        "O1,1,C1,2026-10-01 10:00:00,P1,1,50.0\n"
    )
    monkeypatch.setattr(dag_mod.settings, "CSV_CUSTOMERS_PATH", str(cust_file))
    monkeypatch.setattr(dag_mod.settings, "CSV_ORDERS_PATH", str(ord_file))

    ti = _FakeTI()
    res = dag_mod.task_validate_quality_gate(ti=ti, run_id="RUN-Q1")
    assert res["pass_rate"] == 1.0
    assert res["quarantined_count"] == 0
    assert ti.store["quality_pass_rate_pct"] == 100.0

    # Catastrophic breach (<90%) must abort
    ord_file.write_text(
        "order_id,order_item_id,customer_id,order_date,product_id,quantity,unit_price\n"
        "O1,1,C1,INVALID,P1,-1,-5.0\n"
        "O2,1,C1,INVALID,P1,-1,-5.0\n"
    )
    with pytest.raises(RuntimeError, match="Catastrophic quality breach"):
        dag_mod.task_validate_quality_gate(ti=_FakeTI(), run_id="RUN-Q2")


def test_task_audit_and_log_sla_preserves_zero_and_failed_status(monkeypatch):
    dag_mod = _import_dag_module(monkeypatch)
    captured = {}

    class _FakeLoader:
        def __init__(self, uri):
            pass

        def log_audit_run(self, payload):
            captured["payload"] = payload

    monkeypatch.setattr(dag_mod, "PostgresDataLoader", _FakeLoader)

    ti = _FakeTI(
        {
            ("health_check", "batch_start_time"): 100.0,
            ("extract_bronze_api", "rows_extracted_api"): 20,
            ("extract_bronze_csv", "rows_extracted_csv"): 100,
            ("extract_bronze_scraper", "rows_extracted_scraper"): 10,
            ("validate_quality_gate", "rows_quarantined"): 100,
            ("validate_quality_gate", "quality_pass_rate_pct"): 0.0,
            ("transform_and_load_gold", "rows_loaded_fact_sales"): None,
        }
    )
    dag_mock = MagicMock()
    dag_mock.dag_id = "ecommerce_etl_dag"

    dag_mod.task_audit_and_log_sla(
        ti=ti,
        dag=dag_mock,
        execution_date=datetime(2026, 12, 6, tzinfo=timezone.utc),
    )

    payload = captured["payload"]
    assert payload["quality_pass_rate_pct"] == 0.0
    assert payload["status"] == "FAILED"
    assert payload["rows_loaded_fact_sales"] == 0


def test_task_transform_and_load_gold(monkeypatch, tmp_path):
    dag_mod = _import_dag_module(monkeypatch)
    fake_loader = MagicMock()
    fake_loader.get_dimension_lookup.return_value = {
        "customer_keys": {"C1": 1},
        "product_keys": {"PROD-001": 10},
    }
    fake_loader.upsert_fact.side_effect = lambda df: len(df)
    monkeypatch.setattr(dag_mod, "PostgresDataLoader", lambda uri: fake_loader)
    monkeypatch.setattr(
        dag_mod.RestApiExtractor,
        "extract",
        lambda self: pd.DataFrame(
            [{"id": 1, "title": "Widget", "price": 50.0, "category": "Tech"}]
        ),
    )

    cust_file = tmp_path / "customers.csv"
    ord_file = tmp_path / "orders.csv"
    cust_file.write_text("customer_id,first_name,last_name,city\nC1,Ali,Hassan,Cairo\n")
    ord_file.write_text(
        "order_id,order_item_id,customer_id,order_date,product_id,quantity,unit_price\n"
        "O1,1,C1,2026-10-01 10:00:00,PROD-001,2,50.0\n"
    )
    monkeypatch.setattr(dag_mod.settings, "CSV_CUSTOMERS_PATH", str(cust_file))
    monkeypatch.setattr(dag_mod.settings, "CSV_ORDERS_PATH", str(ord_file))

    ti = _FakeTI()
    loaded = dag_mod.task_transform_and_load_gold(ti=ti, run_id="RUN-GOLD")
    assert loaded == 1
    assert ti.store["rows_loaded_fact_sales"] == 1
    assert fake_loader.upsert_dimension.call_count == 3
