"""
tests/conftest.py
-----------------
Pytest shared fixtures providing sample records and test dataframes for the test suite.
"""

import pytest
import pandas as pd


@pytest.fixture
def sample_customer_records():
    return pd.DataFrame([
        {
            "customer_id": "CUST-0001",
            "first_name": "Ahmed",
            "last_name": "Ibrahim",
            "email": "ahmed.ibrahim@example.com",
            "phone": "+201012345678",
            "street_address": "12 Tahrir St",
            "city": "Cairo",
            "state": "Cairo",
            "country": "Egypt",
            "postal_code": "11511",
            "registration_date": "2024-01-15",
            "is_active": "true",
        },
        {
            "customer_id": "CUST-0002",
            "first_name": "Fatma",
            "last_name": "Ali",
            "email": "fatma.ali@company.eg",
            "phone": "+201198765432",
            "street_address": "45 Corniche Rd",
            "city": "Alexandria",
            "state": "Alexandria",
            "country": "Egypt",
            "postal_code": "21500",
            "registration_date": "2024-03-20",
            "is_active": "true",
        },
    ])


@pytest.fixture
def sample_order_records():
    return pd.DataFrame([
        {
            "order_id": "ORD-1001",
            "order_item_id": 1,
            "customer_id": "CUST-0001",
            "order_date": "2026-10-01 12:00:00",
            "product_id": "PROD-001",
            "quantity": 2,
            "unit_price": 100.0,
            "discount": 10.0,
            "order_status": "Completed",
            "payment_method": "Credit Card",
            "_batch_id": "BATCH_TEST_01",
        },
        {
            "order_id": "ORD-1002",
            "order_item_id": 1,
            "customer_id": "CUST-0002",
            "order_date": "2026-10-02 15:30:00",
            "product_id": "PROD-002",
            "quantity": 1,
            "unit_price": 50.0,
            "discount": 0.0,
            "order_status": "Processing",
            "payment_method": "InstaPay",
            "_batch_id": "BATCH_TEST_01",
        },
    ])


@pytest.fixture
def sample_dirty_order_records():
    return pd.DataFrame([
        # Valid row
        {
            "order_id": "ORD-2001",
            "order_item_id": 1,
            "customer_id": "CUST-0001",
            "order_date": "2026-10-05 10:00:00",
            "product_id": "PROD-001",
            "quantity": 3,
            "unit_price": 200.0,
            "discount": 0.0,
            "order_status": "Completed",
            "payment_method": "Credit Card",
            "_batch_id": "BATCH_TEST_DIRTY",
        },
        # Negative price (dirty)
        {
            "order_id": "ORD-2002",
            "order_item_id": 1,
            "customer_id": "CUST-0001",
            "order_date": "2026-10-05 10:05:00",
            "product_id": "PROD-002",
            "quantity": 1,
            "unit_price": -50.0,
            "discount": 0.0,
            "order_status": "Completed",
            "payment_method": "Credit Card",
            "_batch_id": "BATCH_TEST_DIRTY",
        },
        # Null customer_id (dirty)
        {
            "order_id": "ORD-2003",
            "order_item_id": 1,
            "customer_id": "",
            "order_date": "2026-10-05 10:10:00",
            "product_id": "PROD-003",
            "quantity": 2,
            "unit_price": 75.0,
            "discount": 0.0,
            "order_status": "Completed",
            "payment_method": "Credit Card",
            "_batch_id": "BATCH_TEST_DIRTY",
        },
        # Malformed date (dirty)
        {
            "order_id": "ORD-2004",
            "order_item_id": 1,
            "customer_id": "CUST-0002",
            "order_date": "INVALID_TIMESTAMP_CORRUPT",
            "product_id": "PROD-004",
            "quantity": 1,
            "unit_price": 120.0,
            "discount": 0.0,
            "order_status": "Completed",
            "payment_method": "Credit Card",
            "_batch_id": "BATCH_TEST_DIRTY",
        },
    ])
