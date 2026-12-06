"""
tests/test_dashboard.py
-----------------------
Unit tests for Streamlit dashboard data loading helper functions.
"""

import pandas as pd
import pytest

import src.dashboard.app as dashboard
from src.dashboard.app import (
    format_audit_summary,
    load_category_performance,
    load_cohort_retention,
    load_customer_metrics,
    load_daily_sales,
    load_latest_audit,
    load_payment_mix,
    load_price_variance,
    load_quality_metrics,
    load_regional_performance,
)


def test_dashboard_data_loaders_offline(monkeypatch):
    """Verify deterministic offline fixture fallback when live DB is unavailable."""
    monkeypatch.setattr(dashboard, "is_live_db", False)
    monkeypatch.setattr(dashboard, "engine", None)

    df_sales = load_daily_sales()
    assert not df_sales.empty
    assert "daily_net_revenue" in df_sales.columns

    df_reg = load_regional_performance()
    assert not df_reg.empty
    assert "territory" in df_reg.columns
    assert len(df_reg) == 4

    df_cat = load_category_performance()
    assert not df_cat.empty
    assert "revenue_share_pct" in df_cat.columns

    df_var = load_price_variance()
    assert not df_var.empty
    assert "price_variance_amount" in df_var.columns

    df_cohort = load_cohort_retention()
    assert not df_cohort.empty
    assert "total_cohort_customers" in df_cohort.columns

    df_pay = load_payment_mix()
    assert not df_pay.empty
    assert {"method", "line_items"}.issubset(df_pay.columns)

    cust_metrics = load_customer_metrics()
    assert cust_metrics["unique_customers"] > 0

    df_qual = load_quality_metrics()
    assert not df_qual.empty
    assert {"error_classification", "count"}.issubset(df_qual.columns)

    assert load_latest_audit().empty


def test_dashboard_live_providers_use_warehouse_queries(monkeypatch):
    queries = []

    def fake_read_sql(query, engine):
        queries.append(query)
        if "view_product_category_performance" in query:
            return pd.DataFrame([{"category": "A", "revenue_share_pct": 100.0}])
        if "view_daily_sales_revenue" in query:
            return pd.DataFrame([{"daily_net_revenue": 5.0}])
        return pd.DataFrame([{"warehouse_value": 1}])

    monkeypatch.setattr(dashboard, "is_live_db", True)
    monkeypatch.setattr(dashboard, "engine", object())
    monkeypatch.setattr(dashboard.pd, "read_sql", fake_read_sql)

    category = dashboard.load_category_performance()
    dashboard.load_daily_sales()
    dashboard.load_payment_mix()
    dashboard.load_regional_performance()
    dashboard.load_customer_metrics()
    dashboard.load_quality_metrics()
    dashboard.load_latest_audit()

    assert category.loc[0, "revenue_share_pct"] == 100.0
    assert any("gold.fact_sales" in query for query in queries)
    assert any("silver.stg_quarantine_records" in query for query in queries)


def test_dashboard_live_query_errors_raise_runtime_error(monkeypatch):
    def failing_read_sql(query, engine):
        raise ConnectionError("warehouse unreachable")

    monkeypatch.setattr(dashboard, "is_live_db", True)
    monkeypatch.setattr(dashboard, "engine", object())
    monkeypatch.setattr(dashboard.pd, "read_sql", failing_read_sql)

    for loader_fn in (
        load_daily_sales,
        load_regional_performance,
        load_payment_mix,
        load_customer_metrics,
        load_quality_metrics,
        load_latest_audit,
        load_category_performance,
        load_price_variance,
        load_cohort_retention,
    ):
        with pytest.raises(RuntimeError):
            loader_fn()


def test_format_audit_summary_handles_populated_dataframe_and_empty():
    assert format_audit_summary(pd.DataFrame()) == "No pipeline audit run is available."
    populated = pd.DataFrame(
        [
            {
                "status": "SUCCESS",
                "rows_loaded_fact_sales": 963,
                "quality_pass_rate_pct": 97.44,
            }
        ]
    )
    summary = format_audit_summary(populated)
    assert "SUCCESS" in summary
    assert "963 rows" in summary
    assert "97.44%" in summary
