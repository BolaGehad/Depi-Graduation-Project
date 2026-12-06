"""
src/quality/quality_gate.py
---------------------------
Data Quality Gate conforming to Figure 5.7 UML Class Diagram.
Evaluates ingested records against Pydantic schema contracts and business rules,
splitting batches into valid records and quarantined records for the Silver DLQ table.
"""

import json
from datetime import datetime, timezone
from typing import Any, Tuple
import pandas as pd
from pydantic import ValidationError

from src.utils.logger import get_logger

logger = get_logger("quality_gate")


class DataQualityGate:
    """
    Enforces structural and business data quality contracts.
    Computes quality pass-rates and routes corrupted records to the quarantine queue.
    """

    def __init__(self) -> None:
        """Initializes empty error records list and zero pass rate."""
        self.error_records: list = []
        self.pass_rate: float = 0.0

    def evaluate(self, df: pd.DataFrame, schema_model: Any) -> Tuple[pd.DataFrame, pd.DataFrame]:
        """
        Evaluates a DataFrame against a Pydantic schema model.

        Args:
            df: Input records DataFrame to validate
            schema_model: Pydantic model class (e.g. RawOrderContract)

        Returns:
            Tuple[pd.DataFrame, pd.DataFrame]: (valid_df, quarantine_df)
        """
        if df.empty:
            self.pass_rate = 1.0
            self.error_records = []
            return pd.DataFrame(), pd.DataFrame()

        valid_list = []
        quarantine_list = []
        source_name = getattr(schema_model, "__name__", "UnknownSchema")

        for idx, row in df.iterrows():
            row_dict = row.to_dict()
            batch_id = str(row_dict.get("_batch_id", "BATCH_UNKNOWN"))
            rec_id = str(row_dict.get("order_id") or row_dict.get("customer_id") or f"row_{idx}")

            try:
                # Validate against Pydantic schema
                schema_model(**row_dict)
                # Keep original or validated dictionary
                valid_list.append(row_dict)
            except (ValidationError, ValueError, TypeError) as exc:
                err_msg = str(exc)
                err_code = "ERR_SCHEMA_CONTRACT"
                failed_constraint = "schema_validation"

                # Classify error code for observability
                if "unit_price" in err_msg or "negative" in err_msg.lower():
                    err_code = "ERR_NEGATIVE_PRICE"
                    failed_constraint = "check_unit_price_non_negative"
                elif "quantity" in err_msg:
                    err_code = "ERR_INVALID_QUANTITY"
                    failed_constraint = "check_quantity_positive"
                elif "discount" in err_msg:
                    err_code = "ERR_DISCOUNT_OUT_OF_BOUNDS"
                    failed_constraint = "check_discount_bounds"
                elif (
                    "order_date" in err_msg
                    or "date" in err_msg.lower()
                    or "unparseable" in err_msg.lower()
                ):
                    err_code = "ERR_INVALID_DATE"
                    failed_constraint = "check_order_date_iso"
                elif (
                    "cannot be empty" in err_msg
                    or "whitespace" in err_msg.lower()
                    or "customer_id" in err_msg
                    or "order_id" in err_msg
                    or "least 1 character" in err_msg.lower()
                ):
                    err_code = "ERR_NULL_PK"
                    failed_constraint = "check_required_keys"

                quarantine_entry = {
                    "source_table": source_name,
                    "source_record_identifier": rec_id,
                    "raw_record_payload": json.dumps(row_dict, default=str),
                    "failure_stage": "VALIDATION",
                    "error_code": err_code,
                    "error_message": err_msg[:500],
                    "failed_constraint": failed_constraint,
                    "quarantined_at": datetime.now(timezone.utc),
                    "_batch_id": batch_id,
                }
                quarantine_list.append(quarantine_entry)

        total_records = len(df)
        valid_count = len(valid_list)
        quarantine_count = len(quarantine_list)

        self.error_records = quarantine_list
        self.pass_rate = round(valid_count / total_records, 4) if total_records > 0 else 1.0

        logger.info(
            "Quality gate evaluation finished for %s: %d valid, %d quarantined (Pass rate: %.2f%%)",
            source_name,
            valid_count,
            quarantine_count,
            self.pass_rate * 100.0,
        )

        valid_df = pd.DataFrame(valid_list) if valid_list else pd.DataFrame(columns=df.columns)
        quarantine_df = (
            pd.DataFrame(quarantine_list)
            if quarantine_list
            else pd.DataFrame(
                columns=[
                    "source_table",
                    "source_record_identifier",
                    "raw_record_payload",
                    "failure_stage",
                    "error_code",
                    "error_message",
                    "failed_constraint",
                    "quarantined_at",
                    "_batch_id",
                ]
            )
        )

        return valid_df, quarantine_df

    def check_referential_integrity(self, fact_df: pd.DataFrame, dim_keys: set) -> bool:
        """
        Validates referential integrity between a fact column and a set of dimension primary keys.

        Args:
            fact_df: Fact dataset containing foreign key references
            dim_keys: Set of valid surrogate/business keys in the dimension

        Returns:
            bool: True if 100% of foreign keys exist in dimension, False otherwise
        """
        if fact_df.empty:
            return True
        if not dim_keys:
            return False

        # Infer the natural-key column from observed overlap, not an ID prefix convention.
        candidate_columns = [
            column for column in ("customer_id", "product_id") if column in fact_df.columns
        ]
        normalized_keys = {str(key) for key in dim_keys}
        overlap_counts = {
            column: len(set(fact_df[column].dropna().astype(str)) & normalized_keys)
            for column in candidate_columns
        }
        if not overlap_counts:
            return True
        best_overlap = max(overlap_counts.values())
        best_columns = [column for column, count in overlap_counts.items() if count == best_overlap]
        if best_overlap == 0 or len(best_columns) != 1:
            logger.warning(
                "Unable to determine a unique fact key column for referential integrity."
            )
            return False
        target_col = best_columns[0]

        fk_series = set(fact_df[target_col].dropna().astype(str).unique())
        missing_keys = fk_series - normalized_keys
        if missing_keys:
            logger.warning(
                "Referential integrity breach: %d %s keys missing from dimension (e.g. %s)",
                len(missing_keys),
                target_col,
                list(missing_keys)[:5],
            )
            return False

        return True

    def get_pass_rate(self) -> float:
        """
        Returns the computed pass rate of the last evaluation.

        Returns:
            float: Pass rate between 0.0 and 1.0
        """
        return self.pass_rate
