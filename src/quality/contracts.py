"""
src/quality/contracts.py
------------------------
Pydantic schema contracts for strict ingestion and transformation boundary validation.
"""

from datetime import datetime
from typing import Any, Optional, Union
from pydantic import BaseModel, Field, field_validator


class RawCustomerContract(BaseModel):
    """Schema contract for raw customer records."""
    customer_id: str = Field(min_length=1, description="Primary business customer identifier")
    first_name: str = Field(min_length=1, description="Customer given name")
    last_name: str = Field(min_length=1, description="Customer family name")
    email: Optional[str] = Field(default=None, description="Email address")
    phone: Optional[str] = Field(default=None, description="Phone number")
    street_address: Optional[str] = Field(default=None)
    city: str = Field(min_length=1, description="City of residence")
    state: Optional[str] = Field(default=None)
    country: str = Field(default="Egypt")
    postal_code: Optional[str] = Field(default=None)
    registration_date: Optional[str] = Field(default=None)
    is_active: Optional[str] = Field(default="true")

    @field_validator("customer_id")
    @classmethod
    def validate_customer_id(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError("Customer ID cannot be empty or whitespace.")
        return v.strip()


class RawOrderContract(BaseModel):
    """Schema contract for raw unvalidated order records."""
    order_id: str = Field(min_length=1, description="Order identifier")
    order_item_id: int = Field(ge=1, description="Line item sequence number")
    customer_id: str = Field(min_length=1, description="Customer reference identifier")
    order_date: str = Field(min_length=1, description="Order timestamp")
    product_id: str = Field(min_length=1, description="Product reference identifier")
    quantity: int = Field(gt=0, description="Quantity must be strictly greater than 0")
    unit_price: float = Field(ge=0.0, description="Unit price cannot be negative")
    discount: float = Field(ge=0.0, default=0.0, description="Discount amount cannot be negative")
    order_status: str = Field(default="Completed")
    payment_method: str = Field(default="Credit Card")

    @field_validator("order_id", "customer_id", "product_id")
    @classmethod
    def check_non_empty_strings(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError("Field cannot be null, empty, or whitespace.")
        return v.strip()

    @field_validator("order_date")
    @classmethod
    def check_valid_date(cls, v: str) -> str:
        if not v or not v.strip() or "INVALID" in v.upper():
            raise ValueError(f"Malformed order timestamp: '{v}'")
        # Validate parseability
        try:
            pd_parsed = datetime.fromisoformat(v.replace("Z", "+00:00"))
        except Exception:
            try:
                datetime.strptime(v, "%Y-%m-%d %H:%M:%S")
            except Exception:
                raise ValueError(f"Unparseable date string: '{v}'")
        return v

    @field_validator("discount")
    @classmethod
    def check_discount_bounds(cls, v: float) -> float:
        if v > 1000.0:
            raise ValueError(f"Suspiciously high discount value: {v}")
        return v


class CleansedOrderContract(BaseModel):
    """Cleansed order model after type coercion and business logic calculation."""
    order_id: str
    order_item_id: int
    customer_id: str
    order_date: datetime
    product_id: str
    quantity: int
    unit_price: float
    discount_amount: float
    tax_amount: float
    gross_revenue: float
    net_revenue: float
    order_status: str
    payment_method: str


class RawProductContract(BaseModel):
    """Schema contract for product catalog records."""
    id: Union[int, str]
    title: str = Field(min_length=1)
    price: float = Field(ge=0.0)
    category: str = Field(min_length=1)
    description: Optional[str] = Field(default="")
