"""
src/transformation/cleaner.py
-----------------------------
DataCleaner module conforming to Figure 5.7 UML Class Diagram.
Performs data sanitation, PII masking (email/phone/hash),
UTC datetime normalization, and duplicate elimination.
"""

import hashlib
import re
from typing import Optional
import pandas as pd

from src.utils.logger import get_logger

logger = get_logger("data_cleaner")


class DataCleaner:
    """
    Cleans raw datasets, redacts sensitive Personally Identifiable Information (PII),
    and normalizes data formats across all pipeline ingestion channels.
    """

    EASTERN_ARABIC_NUMERALS = "٠١٢٣٤٥٦٧٨٩"
    ASCII_NUMERALS = "0123456789"
    NUMERAL_TRANSLATION_TABLE = str.maketrans(EASTERN_ARABIC_NUMERALS, ASCII_NUMERALS)

    @classmethod
    def normalize_numerals(cls, text: Optional[str]) -> str:
        """
        Converts Eastern Arabic numerals (٠١٢٣٤٥٦٧٨٩) to standard ASCII digits (0123456789).

        Args:
            text: Input string potentially containing Eastern Arabic numerals

        Returns:
            str: Normalized string with standard ASCII digits
        """
        if text is None or pd.isna(text):
            return ""
        return str(text).translate(cls.NUMERAL_TRANSLATION_TABLE)

    @classmethod
    def sanitize_bilingual_text(cls, text: Optional[str], is_name: bool = True) -> str:
        """
        Cleanses text preserving Arabic Unicode ranges (\u0600-\u06FF) alongside English (a-zA-Z).
        Strips unprintable/control characters and corrupt symbols (e.g. #, _, digits if name).
        Valid Arabic names (e.g. 'محمد أحمد', 'القاهرة') are preserved and not flagged as corrupt.

        Args:
            text: Input string
            is_name: If True, strips numbers and non-name symbols

        Returns:
            str: Cleansed bilingual string
        """
        if text is None or pd.isna(text):
            return ""
        s = str(text).strip()
        # Remove unprintable/control characters
        s = "".join(ch for ch in s if ch.isprintable())

        if is_name:
            # Replace underscores with space and strip corrupt symbols/digits
            s = s.replace("_", " ")
            # Allowed: Arabic \u0600-\u06FF, English a-zA-Z, spaces, hyphens, apostrophes, dots
            s = re.sub(r"[^\u0600-\u06FFA-Za-z\s\-\'\.]", "", s)
        else:
            # Geographical / city text: allow Arabic, English, spaces, hyphens, dots
            s = s.replace("_", " ")
            s = re.sub(r"[^\u0600-\u06FFA-Za-z0-9\s\-\'\.]", "", s)

        # Collapse multiple spaces
        s = re.sub(r"\s+", " ", s).strip()
        return s

    def mask_pii(self, text: Optional[str], mask_type: str = "email") -> str:
        """
        Masks sensitive PII according to privacy regulations (GDPR / Egyptian Data Protection Law).

        Args:
            text: Raw sensitive text string
            mask_type: Masking strategy ('email', 'phone', or 'hash')

        Returns:
            str: Anonymized or pseudonymized string
        """
        if not text or pd.isna(text):
            return ""

        text_str = str(text).strip()

        if mask_type == "email":
            # Mask format: e***e@domain.com
            parts = text_str.split("@")
            if len(parts) == 2:
                name, domain = parts
                if len(name) <= 2:
                    masked_name = name[0] + "***"
                else:
                    masked_name = name[0] + "***" + name[-1]
                return f"{masked_name}@{domain}"
            return "masked_email@domain.com"

        elif mask_type == "phone":
            # Normalize Eastern numerals first before phone masking
            normalized_text = self.normalize_numerals(text_str)
            # Mask format: +20******45
            cleaned_digits = re.sub(r"[^\d+]", "", normalized_text)
            if len(cleaned_digits) >= 8:
                prefix = cleaned_digits[:3]
                suffix = cleaned_digits[-4:]
                return f"{prefix}******{suffix}"
            return "+20******00"

        elif mask_type == "hash":
            return hashlib.sha256(text_str.encode("utf-8")).hexdigest()

        return text_str

    def normalize_to_utc(self, date_series: pd.Series) -> pd.Series:
        """
        Parses diverse datetime formats and normalizes them to UTC timestamps.

        Args:
            date_series: Input Pandas Series containing string or date values

        Returns:
            pd.Series: Normalized UTC datetime Series
        """
        return pd.to_datetime(date_series, errors="coerce", utc=True)

    def clean_customer_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Cleanses customer profiles, strips whitespace, masks PII, and eliminates duplicates.
        Supports bilingual Arabic/English names and cities without corruption.

        Args:
            df: Raw customer DataFrame

        Returns:
            pd.DataFrame: Cleaned customer records
        """
        if df.empty:
            return df.copy()

        cleaned = df.copy()

        # Strip whitespace on string columns
        str_cols = cleaned.select_dtypes(include=["object"]).columns
        for col in str_cols:
            cleaned[col] = cleaned[col].astype(str).str.strip()

        # Normalize Eastern Arabic numerals in phone and postal_code
        if "phone" in cleaned.columns:
            cleaned["phone"] = cleaned["phone"].apply(self.normalize_numerals)
        if "postal_code" in cleaned.columns:
            cleaned["postal_code"] = cleaned["postal_code"].apply(self.normalize_numerals)

        # Sanitize names and cities supporting bilingual Arabic/English
        if "first_name" in cleaned.columns:
            cleaned["first_name"] = cleaned["first_name"].apply(
                lambda x: self.sanitize_bilingual_text(x, is_name=True)
            )
        if "last_name" in cleaned.columns:
            cleaned["last_name"] = cleaned["last_name"].apply(
                lambda x: self.sanitize_bilingual_text(x, is_name=True)
            )
        if "city" in cleaned.columns:
            cleaned["city"] = cleaned["city"].apply(
                lambda x: self.sanitize_bilingual_text(x, is_name=False)
            )

        # Anonymize PII
        if "email" in cleaned.columns:
            cleaned["email_masked"] = cleaned["email"].apply(lambda x: self.mask_pii(x, "email"))
        else:
            cleaned["email_masked"] = ""

        if "phone" in cleaned.columns:
            cleaned["phone_masked"] = cleaned["phone"].apply(lambda x: self.mask_pii(x, "phone"))
        else:
            cleaned["phone_masked"] = ""

        # Normalize active status
        if "is_active" in cleaned.columns:
            cleaned["is_active"] = (
                cleaned["is_active"].astype(str).str.lower().isin(["true", "1", "yes"])
            )
        else:
            cleaned["is_active"] = True

        # Ensure country default
        if "country" not in cleaned.columns or cleaned["country"].isnull().all():
            cleaned["country"] = "Egypt"

        # Deduplicate by natural key
        if "customer_id" in cleaned.columns:
            cleaned = cleaned.drop_duplicates(subset=["customer_id"], keep="last")

        logger.info("Cleaned %d customer records successfully.", len(cleaned))
        return cleaned

    def clean_order_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Sanitizes order line items, casts numeric values, and parses timestamps.

        Args:
            df: Raw order DataFrame

        Returns:
            pd.DataFrame: Sanitized order records
        """
        if df.empty:
            return df.copy()

        cleaned = df.copy()

        # Coerce types safely even when optional columns are omitted
        qty_raw = (
            cleaned["quantity"]
            if "quantity" in cleaned.columns
            else pd.Series(1, index=cleaned.index)
        )
        price_raw = (
            cleaned["unit_price"]
            if "unit_price" in cleaned.columns
            else pd.Series(0.0, index=cleaned.index)
        )
        disc_raw = (
            cleaned["discount"]
            if "discount" in cleaned.columns
            else pd.Series(0.0, index=cleaned.index)
        )

        cleaned["quantity"] = pd.to_numeric(qty_raw, errors="coerce").fillna(1).astype(int)
        cleaned["unit_price"] = pd.to_numeric(price_raw, errors="coerce").fillna(0.0).round(2)
        cleaned["discount"] = pd.to_numeric(disc_raw, errors="coerce").fillna(0.0).round(2)

        if "order_item_id" in cleaned.columns:
            cleaned["order_item_id"] = (
                pd.to_numeric(cleaned["order_item_id"], errors="coerce").fillna(1).astype(int)
            )
        else:
            cleaned["order_item_id"] = 1

        # Normalize timestamp
        if "order_date" in cleaned.columns:
            cleaned["order_date_utc"] = self.normalize_to_utc(cleaned["order_date"])
        else:
            cleaned["order_date_utc"] = pd.Timestamp.utcnow()

        # Deduplicate order line items
        if "order_id" in cleaned.columns and "order_item_id" in cleaned.columns:
            cleaned = cleaned.drop_duplicates(subset=["order_id", "order_item_id"], keep="last")

        logger.info("Cleaned %d order records successfully.", len(cleaned))
        return cleaned
