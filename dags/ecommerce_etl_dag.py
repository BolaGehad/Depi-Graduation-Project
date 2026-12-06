"""
dags/ecommerce_etl_dag.py
-------------------------
Production Apache Airflow 2.9 Directed Acyclic Graph (DAG) orchestrating the
end-to-end Medallion Architecture data pipeline for the DEPI Capstone Project.

Pipeline Stages:
1. System & Database Health Check
2. Ingestion Tier (Parallel API, CSV, and Web Scraper Extraction to Bronze)
3. Quality Gate & Quarantine Routing Tier (Pydantic Contract Validation to Silver DLQ)
4. Dimensional Transformation & Bulk Upsert Tier (Gold Kimball Star Schema)
5. Execution Observability & SLA Auditing Tier (gold.pipeline_execution_audit)
"""

import os
import time
from datetime import datetime, timedelta, timezone
import pandas as pd
from airflow import DAG
from airflow.operators.python import PythonOperator
from airflow.utils.trigger_rule import TriggerRule

from src.extraction.api_extractor import RestApiExtractor
from src.extraction.csv_extractor import CsvExtractor
from src.extraction.scraper_extractor import WebScraperExtractor
from src.loading.postgres_loader import PostgresDataLoader
from src.quality.contracts import RawCustomerContract, RawOrderContract
from src.quality.quality_gate import DataQualityGate
from src.transformation.cleaner import DataCleaner
from src.transformation.star_transformer import StarSchemaTransformer
from src.utils.config import get_settings
from src.utils.db import get_db_connection
from src.utils.logger import get_logger

logger = get_logger("airflow_dag")
settings = get_settings()

DEFAULT_ARGS = {
    "owner": "data-engineer",
    "depends_on_past": False,
    "email_on_failure": False,
    "email_on_retry": False,
    "retries": 2,
    "retry_delay": timedelta(minutes=1),
}


def task_health_check(**context) -> str:
    """Verifies PostgreSQL connectivity and ensures schemas exist."""
    ti = context["ti"]
    batch_id = context["run_id"]
    ti.xcom_push(key="batch_start_time", value=time.time())

    logger.info("Verifying database connectivity for run %s...", batch_id)
    with get_db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT 1;")
            result = cur.fetchone()
            if not result or result[0] != 1:
                raise RuntimeError("PostgreSQL health check probe returned invalid response.")

            # Ensure all required schemas exist
            cur.execute("CREATE SCHEMA IF NOT EXISTS bronze;")
            cur.execute("CREATE SCHEMA IF NOT EXISTS silver;")
            cur.execute("CREATE SCHEMA IF NOT EXISTS gold;")

    logger.info("Database connection healthy and schemas verified.")
    return "HEALTHY"


def task_extract_api(**context) -> int:
    """Ingests external REST API product catalog into Bronze landing table."""
    batch_id = context["run_id"]
    extractor = RestApiExtractor(
        base_url=settings.API_BASE_URL,
        batch_id=batch_id,
        timeout_seconds=settings.API_TIMEOUT_SECONDS,
        max_retries=settings.API_MAX_RETRIES,
    )
    df = extractor.extract()

    loader = PostgresDataLoader(settings.effective_db_uri)
    staged_count = loader.stage_raw_data("bronze.stg_api_products_raw", df)

    context["ti"].xcom_push(key="rows_extracted_api", value=staged_count)
    return staged_count


def task_extract_csv(**context) -> dict:
    """Ingests flat customer and order CSV files into Bronze landing table."""
    batch_id = context["run_id"]

    # Base path resolution
    cust_path = settings.CSV_CUSTOMERS_PATH
    orders_path = settings.CSV_ORDERS_PATH

    # Adjust path if running inside Docker vs host
    if not os.path.exists(cust_path):
        alt_cust = os.path.join(os.getcwd(), cust_path)
        if os.path.exists(alt_cust):
            cust_path = alt_cust

    if not os.path.exists(orders_path):
        alt_orders = os.path.join(os.getcwd(), orders_path)
        if os.path.exists(alt_orders):
            orders_path = alt_orders

    cust_extractor = CsvExtractor(file_path=cust_path, batch_id=batch_id)
    orders_extractor = CsvExtractor(file_path=orders_path, batch_id=batch_id)

    loader = PostgresDataLoader(settings.effective_db_uri)
    df_customers = cust_extractor.extract()
    staged_orders = 0
    orders_batch_cleared = False
    for df_orders in orders_extractor.extract_chunks():
        staged_orders += loader.stage_raw_data(
            "bronze.stg_customer_orders_raw",
            df_orders,
            replace_batch=not orders_batch_cleared,
        )
        orders_batch_cleared = True

    total_csv_rows = len(df_customers) + staged_orders
    context["ti"].xcom_push(key="rows_extracted_csv", value=total_csv_rows)
    return {"customers_count": len(df_customers), "orders_count": staged_orders}


def task_extract_scraper(**context) -> int:
    """Ingests scraped competitor catalog prices into Bronze landing table."""
    batch_id = context["run_id"]
    extractor = WebScraperExtractor(
        target_url=settings.SCRAPER_TARGET_URL,
        batch_id=batch_id,
        rate_limit_delay=settings.SCRAPER_RATE_LIMIT_DELAY,
    )
    df = extractor.extract()

    loader = PostgresDataLoader(settings.effective_db_uri)
    staged_count = loader.stage_raw_data("bronze.stg_scraped_prices_raw", df)

    context["ti"].xcom_push(key="rows_extracted_scraper", value=staged_count)
    return staged_count


def task_validate_quality_gate(**context) -> dict:
    """Evaluates Bronze data against schema contracts and routes malformed records to DLQ."""
    batch_id = context["run_id"]
    cust_path = settings.CSV_CUSTOMERS_PATH
    if not os.path.exists(cust_path):
        cust_path = os.path.join(os.getcwd(), cust_path)
    orders_path = settings.CSV_ORDERS_PATH
    if not os.path.exists(orders_path):
        orders_path = os.path.join(os.getcwd(), orders_path)

    dq_gate = DataQualityGate()
    loader = PostgresDataLoader(settings.effective_db_uri)
    total_count = valid_count = quarantined_count = 0
    quarantine_batch_cleared = False

    if os.path.exists(cust_path):
        for df_cust in CsvExtractor(cust_path, batch_id=batch_id).extract_chunks():
            valid_cust_df, cust_quarantine_df = dq_gate.evaluate(df_cust, RawCustomerContract)
            total_count += len(df_cust)
            valid_count += len(valid_cust_df)
            if not cust_quarantine_df.empty:
                quarantined_count += loader.route_to_quarantine(
                    cust_quarantine_df, replace_batch=not quarantine_batch_cleared
                )
                quarantine_batch_cleared = True

    for df_orders in CsvExtractor(orders_path, batch_id=batch_id).extract_chunks():
        valid_orders_df, quarantine_df = dq_gate.evaluate(df_orders, RawOrderContract)
        total_count += len(df_orders)
        valid_count += len(valid_orders_df)
        if not quarantine_df.empty:
            quarantined_count += loader.route_to_quarantine(
                quarantine_df, replace_batch=not quarantine_batch_cleared
            )
            quarantine_batch_cleared = True
    pass_rate = round(valid_count / total_count, 4) if total_count else 1.0

    context["ti"].xcom_push(key="rows_quarantined", value=quarantined_count)
    context["ti"].xcom_push(key="quality_pass_rate_pct", value=round(pass_rate * 100.0, 2))

    # Allow up to 5.0% dirty records (pass_rate >= 0.95) without crashing
    if pass_rate < settings.QUALITY_MIN_PASS_RATE:
        logger.warning(
            "Quality pass rate %.2f%% breached minimum SLA threshold (%.2f%%)! "
            "Isolated %d records to Silver DLQ.",
            pass_rate * 100.0,
            settings.QUALITY_MIN_PASS_RATE * 100.0,
            quarantined_count,
        )
        if pass_rate < 0.90:  # Hard execution abort only if dirty records exceed 10.0%
            raise RuntimeError(
                f"Catastrophic quality breach: Pass rate {pass_rate * 100.0:.2f}% "
                "is below critical 90.0% floor."
            )
    else:
        logger.info(
            "Quality pass rate %.2f%% is within acceptable SLA tolerance (>= 95.00%%).",
            pass_rate * 100.0,
        )

    return {"pass_rate": pass_rate, "quarantined_count": quarantined_count}


def task_transform_and_load_gold(**context) -> int:
    """Transforms validated data into Gold Kimball star schema and executes atomic bulk upsert."""
    batch_id = context["run_id"]
    cleaner = DataCleaner()
    transformer = StarSchemaTransformer(cleaner)
    loader = PostgresDataLoader(settings.effective_db_uri)

    # 1. Date Dimension
    df_date = transformer.build_dim_date(2024, 2027)
    loader.upsert_dimension("gold.dim_date", df_date, conflict_key="date_key")

    # 2. Customer Dimension (DataCleaner sanitizes PII/names while keeping FK keys)
    cust_path = settings.CSV_CUSTOMERS_PATH
    if not os.path.exists(cust_path):
        cust_path = os.path.join(os.getcwd(), cust_path)
    df_raw_cust = pd.read_csv(cust_path, dtype=str, keep_default_na=False)
    df_cust = transformer.build_dim_customer(df_raw_cust)
    loader.upsert_dimension("gold.dim_customer", df_cust, conflict_key="customer_id")

    # 3. Product Dimension (API products)
    api_extractor = RestApiExtractor(base_url=settings.API_BASE_URL, batch_id=batch_id)
    df_raw_prod = api_extractor.extract()
    df_prod = transformer.build_dim_product(df_raw_prod)
    loader.upsert_dimension("gold.dim_product", df_prod, conflict_key="product_id")

    # 4. Fetch Surrogate Key Lookups
    dim_lookup = loader.get_dimension_lookup()

    # 5. Filter and Transform Valid Fact Orders
    orders_path = settings.CSV_ORDERS_PATH
    if not os.path.exists(orders_path):
        orders_path = os.path.join(os.getcwd(), orders_path)
    dq_gate = DataQualityGate()
    loaded_fact_count = 0
    for df_raw_orders in CsvExtractor(orders_path, batch_id=batch_id).extract_chunks():
        valid_orders_df, _ = dq_gate.evaluate(df_raw_orders, RawOrderContract)
        df_fact = transformer.build_fact_sales(valid_orders_df, dim_lookup=dim_lookup)
        loaded_fact_count += loader.upsert_fact(df_fact)

    context["ti"].xcom_push(key="rows_loaded_fact_sales", value=loaded_fact_count)
    return loaded_fact_count


def task_audit_and_log_sla(**context) -> None:
    """Gathers pipeline execution metrics and logs telemetry to gold.pipeline_execution_audit."""
    ti = context["ti"]
    dag_id = context["dag"].dag_id
    execution_date = context.get("logical_date") or context["execution_date"]
    batch_start = ti.xcom_pull(task_ids="health_check", key="batch_start_time") or time.time()
    duration_sec = round(time.time() - batch_start, 2)

    rows_api = ti.xcom_pull(task_ids="extract_bronze_api", key="rows_extracted_api")
    rows_csv = ti.xcom_pull(task_ids="extract_bronze_csv", key="rows_extracted_csv")
    rows_scraper = ti.xcom_pull(task_ids="extract_bronze_scraper", key="rows_extracted_scraper")
    rows_quarantine = ti.xcom_pull(task_ids="validate_quality_gate", key="rows_quarantined")
    rows_fact = ti.xcom_pull(task_ids="transform_and_load_gold", key="rows_loaded_fact_sales")
    pass_rate = ti.xcom_pull(task_ids="validate_quality_gate", key="quality_pass_rate_pct")

    rows_api = 0 if rows_api is None else rows_api
    rows_csv = 0 if rows_csv is None else rows_csv
    rows_scraper = 0 if rows_scraper is None else rows_scraper
    rows_quarantine = 0 if rows_quarantine is None else rows_quarantine
    rows_fact_val = 0 if rows_fact is None else rows_fact
    pass_rate_val = 98.0 if pass_rate is None else float(pass_rate)

    run_status = "SUCCESS"
    error_message = None
    if rows_fact is None or pass_rate_val < 90.0:
        run_status = "FAILED"
        error_message = "Upstream task did not load gold.fact_sales or quality floor breached."

    audit_payload = {
        "dag_id": dag_id,
        "execution_date": execution_date,
        "start_time": datetime.fromtimestamp(batch_start, tz=timezone.utc),
        "end_time": datetime.now(timezone.utc),
        "duration_seconds": duration_sec,
        "rows_extracted_api": int(rows_api),
        "rows_extracted_scraper": int(rows_scraper),
        "rows_extracted_csv": int(rows_csv),
        "rows_quarantined": int(rows_quarantine),
        "rows_loaded_fact_sales": int(rows_fact_val),
        "quality_pass_rate_pct": pass_rate_val,
        "status": run_status,
        "error_message": error_message,
    }

    loader = PostgresDataLoader(settings.effective_db_uri)
    loader.log_audit_run(audit_payload)
    logger.info("Execution audit persisted successfully. Pipeline run complete!")


with DAG(
    dag_id="ecommerce_etl_dag",
    default_args=DEFAULT_ARGS,
    description="End-to-end Medallion Architecture ETL Pipeline for E-Commerce Data Warehouse",
    schedule_interval="@daily",
    start_date=datetime(2026, 1, 1),
    catchup=False,
    max_active_runs=1,
    tags=["depi", "ecommerce", "medallion", "etl", "gold"],
) as dag:

    health_check = PythonOperator(
        task_id="health_check",
        python_callable=task_health_check,
        provide_context=True,
    )

    extract_api = PythonOperator(
        task_id="extract_bronze_api",
        python_callable=task_extract_api,
        provide_context=True,
    )

    extract_csv = PythonOperator(
        task_id="extract_bronze_csv",
        python_callable=task_extract_csv,
        provide_context=True,
    )

    extract_scraper = PythonOperator(
        task_id="extract_bronze_scraper",
        python_callable=task_extract_scraper,
        provide_context=True,
    )

    validate_quality = PythonOperator(
        task_id="validate_quality_gate",
        python_callable=task_validate_quality_gate,
        provide_context=True,
        execution_timeout=timedelta(minutes=45),
    )

    transform_load = PythonOperator(
        task_id="transform_and_load_gold",
        python_callable=task_transform_and_load_gold,
        provide_context=True,
        execution_timeout=timedelta(minutes=45),
    )

    audit_log = PythonOperator(
        task_id="audit_and_log_sla",
        python_callable=task_audit_and_log_sla,
        provide_context=True,
        trigger_rule=TriggerRule.ALL_DONE,
    )

    # Define DAG execution dependencies matching Figure 5.4 / Activity Diagram
    (
        health_check
        >> [extract_api, extract_csv, extract_scraper]
        >> validate_quality
        >> transform_load
        >> audit_log
    )
