"""
src/loading/postgres_loader.py
------------------------------
PostgresDataLoader conforming to Figure 5.7 UML Class Diagram.
Implements bronze raw JSONB staging, silver DLQ routing,
atomic dimensional UPSERTs, and idempotent fact_sales bulk loading via psycopg2 execute_values.
"""

import json
from datetime import datetime, timezone
from typing import Dict, List, Optional
import pandas as pd
try:
    import psycopg2
    from psycopg2.extras import Json, execute_values
except ImportError:
    psycopg2 = None
    Json = None
    execute_values = None

from src.utils.db import DatabasePoolManager, get_db_connection
from src.utils.logger import get_logger

logger = get_logger("postgres_loader")


class PostgresDataLoader:
    """
    Manages all database loading workflows across Bronze, Silver, and Gold tiers.
    Enforces atomic transactions, idempotent upserts, and audit log persistence.
    """

    def __init__(self, db_connection_uri: str) -> None:
        """
        Initializes the PostgreSQL data loader.

        Args:
            db_connection_uri: SQLAlchemy/psycopg2 database connection URI
        """
        self.db_connection_uri: str = db_connection_uri
        self.connection_pool: DatabasePoolManager = DatabasePoolManager(db_connection_uri)

    @staticmethod
    def _chunk_dataframe(df: pd.DataFrame, chunk_size: int = 10000):
        """
        Yields chunked DataFrame slices to strictly constrain Python process memory (< 400 MB).

        Args:
            df: Input DataFrame to chunk
            chunk_size: Maximum row count per generator slice (defaults to 10000)
        """
        total = len(df)
        for i in range(0, total, chunk_size):
            yield df.iloc[i : i + chunk_size]

    def stage_raw_data(
        self, table_name: str, df: pd.DataFrame, replace_batch: bool = True
    ) -> int:
        """
        Stages raw extracted data into Bronze tier landing tables using chunked generators.

        Args:
            table_name: Target staging table name (e.g. 'bronze.stg_api_products_raw')
            df: Ingested raw DataFrame
            replace_batch: Whether to delete existing rows for the same _batch_id first

        Returns:
            int: Number of rows successfully staged
        """
        if df.empty:
            logger.info("Empty DataFrame provided to stage_raw_data for %s. Skipping.", table_name)
            return 0

        clean_table = table_name if "." in table_name else f"bronze.{table_name}"
        if clean_table not in {
            "bronze.stg_api_products_raw",
            "bronze.stg_customer_orders_raw",
            "bronze.stg_scraped_prices_raw",
        }:
            raise ValueError(f"Unsupported Bronze table: {clean_table}")
        logger.info("Staging %d raw records into %s...", len(df), clean_table)

        batch_ids = sorted({str(value) for value in df.get("_batch_id", []) if pd.notna(value)})

        with get_db_connection(self.db_connection_uri) as conn:
            with conn.cursor() as cur:
                # Replaying a known Airflow batch replaces that batch's Bronze rows atomically.
                if replace_batch and batch_ids and "BATCH_UNKNOWN" not in batch_ids:
                    cur.execute(
                        f"DELETE FROM {clean_table} WHERE _batch_id = ANY(%s)", (batch_ids,)
                    )
                if "stg_api_products_raw" in clean_table:
                    query = """
                        INSERT INTO bronze.stg_api_products_raw (
                            source_endpoint, raw_payload, extracted_at, _batch_id
                        ) VALUES %s
                    """
                    for chunk_df in self._chunk_dataframe(df, chunk_size=10000):
                        records = [
                            (
                                row.get("source_endpoint", "https://fakestoreapi.com/products"),
                                Json(
                                    row.to_dict(),
                                    dumps=lambda payload: json.dumps(payload, default=str),
                                ),
                                row.get("extracted_at", datetime.now(timezone.utc)),
                                str(row.get("_batch_id", "BATCH_UNKNOWN")),
                            )
                            for _, row in chunk_df.iterrows()
                        ]
                        execute_values(cur, query, records, page_size=10000)

                elif "stg_customer_orders_raw" in clean_table:
                    query = """
                        INSERT INTO bronze.stg_customer_orders_raw (
                            raw_order_id, raw_customer_id, raw_order_date, raw_product_id,
                            raw_quantity, raw_unit_price, raw_discount, raw_order_status,
                            raw_payment_method, source_filename, extracted_at, _batch_id
                        ) VALUES %s
                    """
                    for chunk_df in self._chunk_dataframe(df, chunk_size=10000):
                        records = [
                            (
                                str(row.get("order_id", "")),
                                str(row.get("customer_id", "")),
                                str(row.get("order_date", "")),
                                str(row.get("product_id", "")),
                                str(row.get("quantity", "")),
                                str(row.get("unit_price", "")),
                                str(row.get("discount", "")),
                                str(row.get("order_status", "")),
                                str(row.get("payment_method", "")),
                                str(row.get("source_filename", "orders.csv")),
                                row.get("extracted_at", datetime.now(timezone.utc)),
                                str(row.get("_batch_id", "BATCH_UNKNOWN")),
                            )
                            for _, row in chunk_df.iterrows()
                        ]
                        execute_values(cur, query, records, page_size=10000)

                elif "stg_scraped_prices_raw" in clean_table:
                    query = """
                        INSERT INTO bronze.stg_scraped_prices_raw (
                            scraped_url, raw_title, raw_price_text, raw_availability,
                            scraped_at, _batch_id
                        ) VALUES %s
                    """
                    for chunk_df in self._chunk_dataframe(df, chunk_size=10000):
                        records = [
                            (
                                str(row.get("scraped_url", "")),
                                str(row.get("raw_title", "")),
                                str(row.get("raw_price_text", "")),
                                str(row.get("raw_availability", "")),
                                row.get("scraped_at", datetime.now(timezone.utc)),
                                str(row.get("_batch_id", "BATCH_UNKNOWN")),
                            )
                            for _, row in chunk_df.iterrows()
                        ]
                        execute_values(cur, query, records, page_size=10000)

        logger.info("Successfully staged %d records into %s.", len(df), clean_table)
        return len(df)

    def route_to_quarantine(
        self, quarantine_df: pd.DataFrame, replace_batch: bool = True
    ) -> int:
        """
        Persists corrupted and failed records into the Silver Dead-Letter Queue (DLQ).

        Args:
            quarantine_df: DataFrame containing isolated malformed records
            replace_batch: Whether to delete existing rows for the same _batch_id first

        Returns:
            int: Number of quarantined rows persisted
        """
        if quarantine_df.empty:
            logger.info("No records to quarantine.")
            return 0

        logger.warning(
            "Routing %d corrupted records to silver.stg_quarantine_records...", len(quarantine_df)
        )

        batch_ids = sorted(
            {str(value) for value in quarantine_df.get("_batch_id", []) if pd.notna(value)}
        )

        query = """
            INSERT INTO silver.stg_quarantine_records (
                source_table, source_record_identifier, raw_record_payload,
                failure_stage, error_code, error_message, failed_constraint,
                quarantined_at, _batch_id
            ) VALUES %s
        """

        with get_db_connection(self.db_connection_uri) as conn:
            with conn.cursor() as cur:
                # Keep retries idempotent for the affected run without touching other batches.
                if replace_batch and batch_ids and "BATCH_UNKNOWN" not in batch_ids:
                    cur.execute(
                        "DELETE FROM silver.stg_quarantine_records WHERE _batch_id = ANY(%s)",
                        (batch_ids,),
                    )
                for chunk_df in self._chunk_dataframe(quarantine_df, chunk_size=10000):
                    records = [
                        (
                            str(row.get("source_table", "UNKNOWN")),
                            str(row.get("source_record_identifier", "N/A")),
                            Json(
                                row.get("raw_record_payload")
                                if isinstance(row.get("raw_record_payload"), (dict, list))
                                else json.loads(str(row.get("raw_record_payload", "{}")))
                            ),
                            str(row.get("failure_stage", "VALIDATION")),
                            str(row.get("error_code", "ERR_UNKNOWN")),
                            str(row.get("error_message", "No message")),
                            str(row.get("failed_constraint", "none")),
                            row.get("quarantined_at", datetime.now(timezone.utc)),
                            str(row.get("_batch_id", "BATCH_UNKNOWN")),
                        )
                        for _, row in chunk_df.iterrows()
                    ]
                    execute_values(cur, query, records, page_size=10000)

        logger.info("Successfully persisted %d records to Silver DLQ.", len(quarantine_df))
        return len(quarantine_df)

    def upsert_dimension(self, table_name: str, df: pd.DataFrame, conflict_key: str = "") -> int:
        """
        Executes atomic upserts against Gold tier dimension tables.

        Args:
            table_name: Target dimension table (e.g. 'gold.dim_customer', 'gold.dim_product')
            df: Transformed dimension DataFrame
            conflict_key: Natural or composite unique key for ON CONFLICT resolution

        Returns:
            int: Number of dimension rows loaded
        """
        if df.empty:
            logger.info("No dimension records to upsert into %s.", table_name)
            return 0

        clean_table = table_name if "." in table_name else f"gold.{table_name}"
        logger.info("Upserting %d dimension rows into %s...", len(df), clean_table)

        with get_db_connection(self.db_connection_uri) as conn:
            with conn.cursor() as cur:
                if "dim_date" in clean_table:
                    query = """
                        INSERT INTO gold.dim_date (
                            date_key, full_date, day_of_week, day_name, day_of_month,
                            day_of_year, week_of_year, month_number, month_name,
                            quarter, year, is_weekend, is_holiday, fiscal_year, fiscal_quarter
                        ) VALUES %s
                        ON CONFLICT (date_key) DO NOTHING
                    """
                    for chunk_df in self._chunk_dataframe(df, chunk_size=10000):
                        records = [
                            (
                                int(row["date_key"]),
                                row["full_date"],
                                int(row["day_of_week"]),
                                str(row["day_name"]),
                                int(row["day_of_month"]),
                                int(row["day_of_year"]),
                                int(row["week_of_year"]),
                                int(row["month_number"]),
                                str(row["month_name"]),
                                int(row["quarter"]),
                                int(row["year"]),
                                bool(row["is_weekend"]),
                                bool(row["is_holiday"]),
                                int(row["fiscal_year"]),
                                int(row["fiscal_quarter"]),
                            )
                            for _, row in chunk_df.iterrows()
                        ]
                        execute_values(cur, query, records, page_size=10000)

                elif "dim_customer" in clean_table:
                    query = """
                        INSERT INTO gold.dim_customer (
                            customer_id, first_name, last_name, email_masked, phone_masked,
                            street_address, city, state, country, postal_code, registration_date,
                            is_active, _valid_from, _is_current, _loaded_at
                        ) VALUES %s
                        ON CONFLICT (customer_id) DO UPDATE SET
                            first_name = EXCLUDED.first_name,
                            last_name = EXCLUDED.last_name,
                            email_masked = EXCLUDED.email_masked,
                            phone_masked = EXCLUDED.phone_masked,
                            street_address = EXCLUDED.street_address,
                            city = EXCLUDED.city,
                            state = EXCLUDED.state,
                            postal_code = EXCLUDED.postal_code,
                            is_active = EXCLUDED.is_active,
                            _loaded_at = CURRENT_TIMESTAMP
                    """
                    for chunk_df in self._chunk_dataframe(df, chunk_size=10000):
                        records = [
                            (
                                str(row["customer_id"]),
                                str(row["first_name"]),
                                str(row["last_name"]),
                                str(row.get("email_masked", "")),
                                str(row.get("phone_masked", "")),
                                str(row.get("street_address", "")),
                                str(row.get("city", "Cairo")),
                                str(row.get("state", "Cairo")),
                                str(row.get("country", "Egypt")),
                                str(row.get("postal_code", "")),
                                row.get("registration_date"),
                                bool(row.get("is_active", True)),
                                row.get("_valid_from", datetime.now(timezone.utc)),
                                bool(row.get("_is_current", True)),
                                row.get("_loaded_at", datetime.now(timezone.utc)),
                            )
                            for _, row in chunk_df.iterrows()
                        ]
                        execute_values(cur, query, records, page_size=10000)

                elif "dim_product" in clean_table:
                    query = """
                        INSERT INTO gold.dim_product (
                            product_id, title, category, description, source_system,
                            base_price, current_retail_price, rating_rate, rating_count,
                            is_available, _loaded_at
                        ) VALUES %s
                        ON CONFLICT (product_id, source_system) DO UPDATE SET
                            title = EXCLUDED.title,
                            category = EXCLUDED.category,
                            description = EXCLUDED.description,
                            base_price = EXCLUDED.base_price,
                            current_retail_price = EXCLUDED.current_retail_price,
                            rating_rate = EXCLUDED.rating_rate,
                            rating_count = EXCLUDED.rating_count,
                            is_available = EXCLUDED.is_available,
                            _loaded_at = CURRENT_TIMESTAMP
                    """
                    for chunk_df in self._chunk_dataframe(df, chunk_size=10000):
                        records = [
                            (
                                str(row["product_id"]),
                                str(row["title"]),
                                str(row["category"]),
                                str(row.get("description", "")),
                                str(row.get("source_system", "API")),
                                float(row["base_price"]),
                                float(row["current_retail_price"]),
                                float(row.get("rating_rate", 0.0)),
                                int(row.get("rating_count", 0)),
                                bool(row.get("is_available", True)),
                                row.get("_loaded_at", datetime.now(timezone.utc)),
                            )
                            for _, row in chunk_df.iterrows()
                        ]
                        execute_values(cur, query, records, page_size=10000)

        logger.info("Successfully loaded dimension rows into %s.", clean_table)
        return len(df)

    def upsert_fact(self, df: pd.DataFrame, conflict_keys: Optional[List[str]] = None) -> int:
        """
        Bulk loads fact sales transactions into gold.fact_sales with idempotent ON CONFLICT updates.
        Employs chunked generator processing to keep process memory < 400 MB.

        Args:
            df: Fact Sales DataFrame
            conflict_keys: Conflict column names (defaults to ['order_id', 'order_item_id'])

        Returns:
            int: Number of fact rows inserted/updated
        """
        if df.empty:
            logger.info("No fact records to load into gold.fact_sales.")
            return 0

        logger.info("Upserting %d fact transactions into gold.fact_sales...", len(df))

        query = """
            INSERT INTO gold.fact_sales (
                order_id, order_item_id, customer_key, product_key, date_key,
                quantity, unit_price, discount_amount, tax_amount, gross_revenue,
                net_revenue, order_status, payment_method, _batch_id, _loaded_at
            ) VALUES %s
            ON CONFLICT (order_id, order_item_id) DO UPDATE SET
                customer_key = EXCLUDED.customer_key,
                product_key = EXCLUDED.product_key,
                date_key = EXCLUDED.date_key,
                quantity = EXCLUDED.quantity,
                unit_price = EXCLUDED.unit_price,
                discount_amount = EXCLUDED.discount_amount,
                tax_amount = EXCLUDED.tax_amount,
                gross_revenue = EXCLUDED.gross_revenue,
                net_revenue = EXCLUDED.net_revenue,
                order_status = EXCLUDED.order_status,
                payment_method = EXCLUDED.payment_method,
                _batch_id = EXCLUDED._batch_id,
                _loaded_at = CURRENT_TIMESTAMP
        """

        with get_db_connection(self.db_connection_uri) as conn:
            with conn.cursor() as cur:
                for chunk_df in self._chunk_dataframe(df, chunk_size=10000):
                    records = [
                        (
                            str(row["order_id"]),
                            int(row["order_item_id"]),
                            int(row["customer_key"]),
                            int(row["product_key"]),
                            int(row["date_key"]),
                            int(row["quantity"]),
                            float(row["unit_price"]),
                            float(row["discount_amount"]),
                            float(row["tax_amount"]),
                            float(row["gross_revenue"]),
                            float(row["net_revenue"]),
                            str(row.get("order_status", "Completed")),
                            str(row.get("payment_method", "Credit Card")),
                            str(row.get("_batch_id", "BATCH_UNKNOWN")),
                            row.get("_loaded_at", datetime.now(timezone.utc)),
                        )
                        for _, row in chunk_df.iterrows()
                    ]
                    execute_values(cur, query, records, page_size=10000)

        logger.info("Successfully loaded %d records into gold.fact_sales.", len(df))
        return len(df)

    def get_dimension_lookup(self) -> Dict[str, Dict[str, int]]:
        """
        Retrieves natural-to-surrogate key mappings from dim_customer and dim_product.

        Returns:
            Dict: Mapping dictionaries {'customer_keys': {...}, 'product_keys': {...}}
        """
        lookup = {"customer_keys": {}, "product_keys": {}}
        try:
            with get_db_connection(self.db_connection_uri) as conn:
                with conn.cursor() as cur:
                    # Customers
                    cur.execute("SELECT customer_id, customer_key FROM gold.dim_customer;")
                    for row in cur.fetchall():
                        lookup["customer_keys"][str(row[0])] = int(row[1])

                    # Products
                    cur.execute("SELECT product_id, product_key FROM gold.dim_product;")
                    for row in cur.fetchall():
                        lookup["product_keys"][str(row[0])] = int(row[1])
        except Exception as e:
            logger.warning("Could not fetch dimension lookups from DB: %s", e)

        return lookup

    def log_audit_run(self, audit_payload: dict) -> None:
        """
        Persists pipeline SLA metrics and quality telemetry to gold.pipeline_execution_audit.

        Args:
            audit_payload: Dictionary containing run metrics
        """
        query = """
            INSERT INTO gold.pipeline_execution_audit (
                dag_id, execution_date, start_time, end_time, duration_seconds,
                rows_extracted_api, rows_extracted_scraper, rows_extracted_csv,
                rows_quarantined, rows_loaded_fact_sales, quality_pass_rate_pct,
                status, error_message
            ) VALUES (
                %(dag_id)s, %(execution_date)s, %(start_time)s, %(end_time)s, %(duration_seconds)s,
                %(rows_extracted_api)s, %(rows_extracted_scraper)s, %(rows_extracted_csv)s,
                %(rows_quarantined)s, %(rows_loaded_fact_sales)s, %(quality_pass_rate_pct)s,
                %(status)s, %(error_message)s
            )
        """
        try:
            with get_db_connection(self.db_connection_uri) as conn:
                with conn.cursor() as cur:
                    cur.execute(query, audit_payload)
            logger.info(
                "Persisted pipeline audit record for DAG '%s' (Status: %s).",
                audit_payload.get("dag_id"),
                audit_payload.get("status"),
            )
        except Exception as exc:
            logger.error("Failed to persist pipeline audit record: %s", exc)
            raise
