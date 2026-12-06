"""
tests/test_quality.py
----------------------
Unit tests for Pydantic schema contracts, DataQualityGate evaluation,
quarantine isolation, and referential integrity assertions.
"""

import pandas as pd

from src.quality.contracts import RawCustomerContract, RawOrderContract
from src.quality.quality_gate import DataQualityGate


def test_quality_gate_all_valid(sample_order_records):
    gate = DataQualityGate()
    valid_df, quarantine_df = gate.evaluate(sample_order_records, RawOrderContract)

    assert len(valid_df) == 2
    assert quarantine_df.empty
    assert gate.get_pass_rate() == 1.0


def test_quality_gate_with_dirty_records(sample_dirty_order_records):
    gate = DataQualityGate()
    valid_df, quarantine_df = gate.evaluate(sample_dirty_order_records, RawOrderContract)

    # Out of 4 records: 1 is valid, 3 are dirty (negative price, null customer_id, malformed date)
    assert len(valid_df) == 1
    assert len(quarantine_df) == 3
    assert gate.get_pass_rate() == 0.25

    # Check error codes assigned
    error_codes = set(quarantine_df["error_code"].tolist())
    assert "ERR_NEGATIVE_PRICE" in error_codes
    assert "ERR_NULL_PK" in error_codes
    assert "ERR_INVALID_DATE" in error_codes


def test_quality_gate_customer_contracts(sample_customer_records):
    gate = DataQualityGate()
    valid_df, quarantine_df = gate.evaluate(sample_customer_records, RawCustomerContract)

    assert len(valid_df) == 2
    assert quarantine_df.empty
    assert gate.get_pass_rate() == 1.0


def test_referential_integrity(sample_order_records):
    gate = DataQualityGate()
    valid_customers = {"CUST-0001", "CUST-0002"}
    assert gate.check_referential_integrity(sample_order_records, valid_customers) is True

    missing_customers = {"CUST-9999"}
    assert gate.check_referential_integrity(sample_order_records, missing_customers) is False


def test_quality_gate_bilingual_customers():
    import pandas as pd

    gate = DataQualityGate()

    # Valid Arabic and English customers
    df_customers = pd.DataFrame(
        [
            {
                "customer_id": "CUST-AR-01",
                "first_name": "محمد",
                "last_name": "أحمد",
                "email": "mohamed.ahmed@example.eg",
                "phone": "+201012345678",
                "street_address": "شارع التحرير",
                "city": "القاهرة",
                "state": "القاهرة",
                "country": "Egypt",
                "postal_code": "11511",
                "is_active": "true",
                "age": 30,
            },
            {
                "customer_id": "CUST-EN-02",
                "first_name": "Sarah",
                "last_name": "Johnson",
                "email": "sarah.j@example.com",
                "phone": "+201198765432",
                "street_address": "15 Nile Corniche",
                "city": "Alexandria",
                "state": "Alexandria",
                "country": "Egypt",
                "postal_code": "21500",
                "is_active": "true",
                "age": "28",
            },
            # Defective customer: malformed email and out-of-bounds age
            {
                "customer_id": "CUST-BAD-03",
                "first_name": "Bad_User#99",
                "last_name": "Defect",
                "email": "usergmail.com",
                "phone": "+1-800-FAKE",
                "street_address": "Unknown",
                "city": "Cairo",
                "state": "Cairo",
                "country": "Egypt",
                "postal_code": "11511",
                "is_active": "true",
                "age": 9999999,
            },
        ]
    )

    valid_df, quarantine_df = gate.evaluate(df_customers, RawCustomerContract)
    assert len(valid_df) == 2
    assert len(quarantine_df) == 1
    assert valid_df["first_name"].iloc[0] == "محمد"
    assert valid_df["city"].iloc[0] == "القاهرة"
    assert gate.get_pass_rate() == 0.6667


def test_quality_gate_empty_dataframe():
    import pandas as pd

    gate = DataQualityGate()
    valid_df, quarantine_df = gate.evaluate(pd.DataFrame(), RawOrderContract)
    assert valid_df.empty
    assert quarantine_df.empty
    assert gate.get_pass_rate() == 1.0


def test_raw_order_contract_edge_and_invalid_inputs():
    import pandas as pd

    gate = DataQualityGate()
    df = pd.DataFrame(
        [
            # SQL injection attempt in customer_id
            {
                "order_id": "ORD-SQLI",
                "order_item_id": 1,
                "customer_id": "' OR 1=1; --",
                "order_date": "2026-10-05 10:00:00",
                "product_id": "PROD-001",
                "quantity": 1,
                "unit_price": 50.0,
                "discount": 0.0,
            },
            # Zero quantity
            {
                "order_id": "ORD-ZEROQ",
                "order_item_id": 1,
                "customer_id": "CUST-0001",
                "order_date": "2026-10-05 10:00:00",
                "product_id": "PROD-001",
                "quantity": 0,
                "unit_price": 50.0,
                "discount": 0.0,
            },
            # Astronomical price
            {
                "order_id": "ORD-ASTRO",
                "order_item_id": 1,
                "customer_id": "CUST-0001",
                "order_date": "2026-10-05 10:00:00",
                "product_id": "PROD-001",
                "quantity": 1,
                "unit_price": 99_999_999.0,
                "discount": 0.0,
            },
            # Out-of-epoch date (year 1999)
            {
                "order_id": "ORD-EPOCH",
                "order_item_id": 1,
                "customer_id": "CUST-0001",
                "order_date": "1999-12-31 23:59:59",
                "product_id": "PROD-001",
                "quantity": 1,
                "unit_price": 50.0,
                "discount": 0.0,
            },
            # Discount exceeding gross revenue (F-05 regression: discount > unit_price * quantity)
            {
                "order_id": "ORD-DISC-EXCEED",
                "order_item_id": 1,
                "customer_id": "CUST-0001",
                "order_date": "2026-10-05 10:00:00",
                "product_id": "PROD-001",
                "quantity": 1,
                "unit_price": 10.0,
                "discount": 50.0,
            },
            # Boundary valid date (year 2000, ISO Z)
            {
                "order_id": "ORD-VALID-BOUNDARY",
                "order_item_id": 1,
                "customer_id": "CUST-0001",
                "order_date": "2000-01-01T00:00:00Z",
                "product_id": "PROD-001",
                "quantity": 1,
                "unit_price": 100.0,
                "discount": 100.0,
            },
        ]
    )
    valid_df, quarantine_df = gate.evaluate(df, RawOrderContract)
    assert len(valid_df) == 1
    assert valid_df["order_id"].iloc[0] == "ORD-VALID-BOUNDARY"
    assert len(quarantine_df) == 5
    assert "ORD-DISC-EXCEED" in set(quarantine_df["source_record_identifier"])


def test_referential_integrity_empty_dim_keys_fails(sample_order_records):
    """Regression test for F-08: empty dim_keys must fail when fact_df is non-empty."""
    gate = DataQualityGate()
    assert gate.check_referential_integrity(sample_order_records, set()) is False
    assert gate.check_referential_integrity(sample_order_records, {"PROD-001", "PROD-002"}) is True
    assert gate.check_referential_integrity(sample_order_records, {"PROD-001"}) is False


def test_referential_integrity_resolves_key_column_by_values():
    gate = DataQualityGate()
    fact_df = pd.DataFrame({"customer_id": ["C1"], "product_id": ["SKU1"]})
    assert gate.check_referential_integrity(fact_df, {"SKU1"}) is True
