"""
tests/test_quality.py
----------------------
Unit tests for Pydantic schema contracts, DataQualityGate evaluation,
quarantine isolation, and referential integrity assertions.
"""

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
