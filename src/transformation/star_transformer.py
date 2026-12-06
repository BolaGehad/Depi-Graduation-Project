"""
src/transformation/star_transformer.py
--------------------------------------
StarSchemaTransformer conforming to Figure 5.7 UML Class Diagram.
Composes DataCleaner to construct Kimball dimensional entities (dim_date, dim_customer, dim_product)
and central transaction fact records (fact_sales) with calculated financial metrics.
"""

from datetime import date, datetime, timedelta, timezone
from typing import Any, Dict, Optional
import pandas as pd

from src.transformation.cleaner import DataCleaner
from src.utils.logger import get_logger

logger = get_logger("star_transformer")


class StarSchemaTransformer:
    """
    Transforms staging and cleansed operational data into a Ralph Kimball Dimensional Model.
    Generates smart surrogate date keys, resolves dimensional foreign keys, and calculates
    financial KPIs (gross_revenue, net_revenue, VAT tax).
    """

    def __init__(self, cleaner: Optional[DataCleaner] = None) -> None:
        """
        Initializes the Star Schema Transformer.

        Args:
            cleaner: Injected DataCleaner instance (creates default instance if omitted)
        """
        self.cleaner: DataCleaner = cleaner or DataCleaner()

    def build_dim_date(self, start_year: int = 2024, end_year: int = 2027) -> pd.DataFrame:
        """
        Generates a conformed Date Dimension covering every day between start_year and end_year.

        Args:
            start_year: Beginning calendar year (inclusive)
            end_year: Ending calendar year (inclusive)

        Returns:
            pd.DataFrame: Conformed Date Dimension records
        """
        logger.info("Generating conformed Date Dimension from %d to %d...", start_year, end_year)
        start_date = date(start_year, 1, 1)
        end_date = date(end_year, 12, 31)

        dates = []
        curr = start_date
        while curr <= end_date:
            date_key = int(curr.strftime("%Y%m%d"))
            day_of_week = curr.isoweekday()  # 1=Monday, 7=Sunday
            day_name = curr.strftime("%A")
            day_of_month = curr.day
            day_of_year = curr.timetuple().tm_yday
            week_of_year = curr.isocalendar()[1]
            month_number = curr.month
            month_name = curr.strftime("%B")
            quarter = (curr.month - 1) // 3 + 1
            year = curr.year
            is_weekend = day_of_week in [6, 7]  # Saturday / Sunday
            is_holiday = False

            # Egyptian / Middle East Fiscal Year (July 1 to June 30)
            if curr.month >= 7:
                fiscal_year = curr.year + 1
                fiscal_quarter = ((curr.month - 7) // 3) + 1
            else:
                fiscal_year = curr.year
                fiscal_quarter = ((curr.month + 5) // 3) + 1

            dates.append({
                "date_key": date_key,
                "full_date": curr,
                "day_of_week": day_of_week,
                "day_name": day_name,
                "day_of_month": day_of_month,
                "day_of_year": day_of_year,
                "week_of_year": week_of_year,
                "month_number": month_number,
                "month_name": month_name,
                "quarter": quarter,
                "year": year,
                "is_weekend": is_weekend,
                "is_holiday": is_holiday,
                "fiscal_year": fiscal_year,
                "fiscal_quarter": fiscal_quarter,
            })
            curr += timedelta(days=1)

        df = pd.DataFrame(dates)
        logger.info("Generated %d date dimension rows.", len(df))
        return df

    def build_dim_customer(self, raw_customers: pd.DataFrame) -> pd.DataFrame:
        """
        Cleanses and transforms customer demographics into gold.dim_customer records.

        Args:
            raw_customers: Raw customers DataFrame from flat file

        Returns:
            pd.DataFrame: Transformed customer dimension DataFrame
        """
        if raw_customers.empty:
            return pd.DataFrame()

        cleaned = self.cleaner.clean_customer_data(raw_customers)

        reg_dates = (
            pd.to_datetime(cleaned["registration_date"], errors="coerce").dt.date
            if "registration_date" in cleaned.columns
            else None
        )
        now_utc = datetime.now(timezone.utc)
        dim_cust = pd.DataFrame({
            "customer_id": cleaned["customer_id"],
            "first_name": cleaned.get("first_name", "Unknown"),
            "last_name": cleaned.get("last_name", "Customer"),
            "email_masked": cleaned.get("email_masked", ""),
            "phone_masked": cleaned.get("phone_masked", ""),
            "street_address": cleaned.get("street_address", ""),
            "city": cleaned.get("city", "Cairo"),
            "state": cleaned.get("state", "Cairo"),
            "country": cleaned.get("country", "Egypt"),
            "postal_code": cleaned.get("postal_code", ""),
            "registration_date": reg_dates,
            "is_active": cleaned.get("is_active", True),
            "_valid_from": now_utc,
            "_valid_to": None,
            "_is_current": True,
            "_loaded_at": now_utc,
        })

        return dim_cust

    def build_dim_product(self, raw_products: pd.DataFrame) -> pd.DataFrame:
        """
        Normalizes product catalogs from API and scrapers into gold.dim_product records.

        Args:
            raw_products: Raw products DataFrame

        Returns:
            pd.DataFrame: Unified product dimension DataFrame
        """
        if raw_products.empty:
            return pd.DataFrame()

        now_utc = datetime.now(timezone.utc)

        def _format_product_id(row):
            pid = row.get("product_id")
            if pd.notnull(pid) and str(pid).strip() and str(pid) != "nan":
                return str(pid).strip()
            item_id = row.get("id")
            if pd.notnull(item_id) and str(item_id).strip() and str(item_id) != "nan":
                try:
                    return f"PROD-{int(float(item_id)):03d}"
                except (ValueError, TypeError):
                    return str(item_id).strip()
            return "PROD-UNKNOWN"

        product_id_series = raw_products.apply(_format_product_id, axis=1)

        title_series = raw_products.get("title", raw_products.get("raw_title", "Untitled Product"))
        category_series = raw_products.get("category", "General")
        desc_series = raw_products.get("description", "")
        source_system = raw_products.get("source_system", "API")

        price_raw = (
            raw_products["price"]
            if "price" in raw_products.columns
            else pd.Series(0.0, index=raw_products.index)
        )
        base_price_series = pd.to_numeric(price_raw, errors="coerce").fillna(0.0).round(2)
        retail_price_series = base_price_series

        rate_raw = (
            raw_products["rating_rate"]
            if "rating_rate" in raw_products.columns
            else pd.Series(0.0, index=raw_products.index)
        )
        rating_rate_series = (
            pd.to_numeric(rate_raw, errors="coerce").fillna(0.0).clip(0.0, 5.0).round(2)
        )
        count_raw = (
            raw_products["rating_count"]
            if "rating_count" in raw_products.columns
            else pd.Series(0, index=raw_products.index)
        )
        rating_count_series = pd.to_numeric(count_raw, errors="coerce").fillna(0).astype(int)

        dim_prod = pd.DataFrame({
            "product_id": product_id_series,
            "title": title_series,
            "category": category_series,
            "description": desc_series,
            "source_system": source_system,
            "base_price": base_price_series,
            "current_retail_price": retail_price_series,
            "rating_rate": rating_rate_series,
            "rating_count": rating_count_series,
            "is_available": True,
            "_loaded_at": now_utc,
        })

        # Deduplicate on business composite key (product_id, source_system)
        dim_prod = dim_prod.drop_duplicates(subset=["product_id", "source_system"], keep="last")
        return dim_prod

    def build_fact_sales(
        self, orders: pd.DataFrame, dim_lookup: Optional[Dict[str, Any]] = None
    ) -> pd.DataFrame:
        """
        Structures sales orders into central gold.fact_sales records, resolving dimensional
        foreign keys and computing gross/net financial revenue.

        Args:
            orders: Sanitized orders DataFrame
            dim_lookup: Dictionary containing surrogate key mapping dictionaries:
                        {'customer_keys': {natural_id: surrogate_key},
                         'product_keys': {natural_id: surrogate_key}}

        Returns:
            pd.DataFrame: Central Fact Sales table records
        """
        if orders.empty:
            return pd.DataFrame()

        cleaned = self.cleaner.clean_order_data(orders)
        now_utc = datetime.now(timezone.utc)
        dim_lookup = dim_lookup or {}

        cust_lookup = dim_lookup.get("customer_keys", {})
        prod_lookup = dim_lookup.get("product_keys", {})

        # Resolve date_key (YYYYMMDD) from order_date_utc
        date_keys = cleaned["order_date_utc"].apply(
            lambda dt: int(dt.strftime("%Y%m%d"))
            if pd.notnull(dt)
            else int(datetime.utcnow().strftime("%Y%m%d"))
        )

        # Resolve customer surrogate key
        missing_customers = set(cleaned["customer_id"].astype(str)) - set(cust_lookup)
        if missing_customers:
            raise ValueError(f"Unresolved foreign key customer_id: {sorted(missing_customers)[:5]}")
        customer_keys = cleaned["customer_id"].astype(str).map(cust_lookup)

        # Resolve product surrogate key
        missing_products = set(cleaned["product_id"].astype(str)) - set(prod_lookup)
        if missing_products:
            raise ValueError(f"Unresolved foreign key product_id: {sorted(missing_products)[:5]}")
        product_keys = cleaned["product_id"].astype(str).map(prod_lookup)

        # Compute Financial KPIs
        qty = cleaned["quantity"].astype(int)
        unit_price = cleaned["unit_price"].astype(float)
        discount = cleaned["discount"].astype(float)

        gross_rev = (qty * unit_price).round(2)
        if (discount > gross_rev).any():
            raise ValueError("Discount cannot exceed gross revenue (quantity * unit_price).")
        # Apply 14% Egyptian VAT on taxable amount (Gross - Discount)
        taxable_amt = (gross_rev - discount).clip(lower=0.0)
        tax_amt = (taxable_amt * 0.14).round(2)
        net_rev = (gross_rev - discount + tax_amt).round(2)

        batch_id = cleaned.get("_batch_id", "BATCH_MANUAL")
        if isinstance(batch_id, pd.Series):
            batch_id = batch_id.fillna("BATCH_MANUAL")

        fact_sales = pd.DataFrame({
            "order_id": cleaned["order_id"].astype(str),
            "order_item_id": cleaned["order_item_id"].astype(int),
            "customer_key": customer_keys.astype(int),
            "product_key": product_keys.astype(int),
            "date_key": date_keys.astype(int),
            "quantity": qty,
            "unit_price": unit_price,
            "discount_amount": discount,
            "tax_amount": tax_amt,
            "gross_revenue": gross_rev,
            "net_revenue": net_rev,
            "order_status": cleaned.get("order_status", "Completed"),
            "payment_method": cleaned.get("payment_method", "Credit Card"),
            "_batch_id": batch_id,
            "_loaded_at": now_utc,
        })

        # Ensure idempotency by dropping duplicate line items
        fact_sales = fact_sales.drop_duplicates(subset=["order_id", "order_item_id"], keep="last")
        logger.info("Built %d fact_sales line-item records.", len(fact_sales))
        return fact_sales
