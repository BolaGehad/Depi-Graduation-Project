"""
tests/test_dashboard.py
-----------------------
Unit tests for Streamlit dashboard data loading helper functions.
"""

from src.dashboard.app import (
    load_daily_sales,
    load_regional_performance,
    load_category_performance,
    load_price_variance,
    load_cohort_retention,
)


def test_dashboard_data_loaders():
    df_sales = load_daily_sales()
    assert not df_sales.empty
    assert "daily_net_revenue" in df_sales.columns

    df_reg = load_regional_performance()
    assert not df_reg.empty
    assert "territory" in df_reg.columns
    assert len(df_reg) == 4

    df_cat = load_category_performance()
    assert not df_cat.empty
    assert "gross_margin_pct" in df_cat.columns

    df_var = load_price_variance()
    assert not df_var.empty
    assert "price_variance_amount" in df_var.columns

    df_cohort = load_cohort_retention()
    assert not df_cohort.empty
    assert "total_cohort_customers" in df_cohort.columns
