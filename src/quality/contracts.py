"""
src/quality/contracts.py
------------------------
Pydantic schema contracts for strict ingestion and transformation boundary validation.
"""

from datetime import datetime
from typing import Optional, Union
from pydantic import BaseModel, Field, field_validator, model_validator


import re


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
    age: Optional[Union[int, str]] = Field(default=None, description="Customer age")

    @field_validator("customer_id")
    @classmethod
    def validate_customer_id(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError("Customer ID cannot be empty or whitespace.")
        return v.strip()

    @field_validator("first_name", "last_name", "city")
    @classmethod
    def validate_bilingual_names(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError("Name or city field cannot be empty.")
        v_clean = v.strip()
        # Ensure name doesn't contain unprintable characters or corrupt symbols like # or digits
        if any(not ch.isprintable() for ch in v_clean) or re.search(
            r"[#~`!$%^&*()+=<>{}[\]|\\:;?0-9]", v_clean
        ):
            raise ValueError(f"Field contains invalid or corrupted characters: '{v_clean}'")
        return v_clean

    @field_validator("email")
    @classmethod
    def validate_email_format(cls, v: Optional[str]) -> Optional[str]:
        if v is None or not str(v).strip():
            return None
        v_clean = str(v).strip()
        if " " in v_clean or v_clean.count("@") != 1:
            raise ValueError(f"Malformed email address: '{v_clean}'")
        local, domain = v_clean.split("@")
        if not local or not domain or "." not in domain:
            raise ValueError(f"Malformed email domain or missing TLD: '{v_clean}'")
        return v_clean

    @field_validator("phone")
    @classmethod
    def validate_phone_number(cls, v: Optional[str]) -> Optional[str]:
        if v is None or not str(v).strip():
            return None
        v_str = str(v).strip()
        # Normalize Eastern numerals
        v_norm = v_str.translate(str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789"))
        if "+1-800-FAKE" in v_norm or "FAKE" in v_norm.upper():
            raise ValueError(f"Invalid mock phone prefix: '{v_str}'")
        return v_norm

    @field_validator("age")
    @classmethod
    def validate_age_boundary(cls, v: Optional[Union[int, str]]) -> Optional[Union[int, str]]:
        if v is None:
            return None
        v_str = str(v).strip()
        if not v_str or v_str.upper() in ("NULL", "NONE"):
            return None
        v_norm = v_str.translate(str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789"))
        try:
            val = int(v_norm)
            if val <= 0 or val > 120:
                raise ValueError(f"Age {val} is outside valid biological range (1-120).")
            return val
        except ValueError:
            raise ValueError(f"Invalid non-integer age string: '{v_str}'")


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
        s = v.strip()
        if any(kw in s.upper() for kw in ["OR 1=1", "DROP TABLE", "--"]):
            raise ValueError(f"Potential injection string detected: '{s}'")
        return s

    @field_validator("order_date")
    @classmethod
    def check_valid_date(cls, v: str) -> str:
        if not v or not v.strip() or "INVALID" in v.upper():
            raise ValueError(f"Malformed order timestamp: '{v}'")
        # Validate parseability
        dt = None
        try:
            dt = datetime.fromisoformat(v.replace("Z", "+00:00"))
        except Exception:
            try:
                dt = datetime.strptime(v, "%Y-%m-%d %H:%M:%S")
            except Exception:
                raise ValueError(f"Unparseable date string: '{v}'")
        if dt.year < 2000 or dt.year > 2050:
            raise ValueError(f"Order timestamp year out of valid epoch: {dt.year}")
        return v

    @field_validator("unit_price")
    @classmethod
    def check_unit_price_bounds(cls, v: float) -> float:
        if v < 0:
            raise ValueError("Unit price cannot be negative.")
        if v > 10_000_000.0:
            raise ValueError(f"Astronomical price violation: {v}")
        return v

    @field_validator("discount")
    @classmethod
    def check_discount_bounds(cls, v: float) -> float:
        if v < 0:
            raise ValueError("Discount cannot be negative.")
        if v > 1000.0:
            raise ValueError(f"Suspiciously high discount value: {v}")
        return v

    @model_validator(mode="after")
    def check_discount_does_not_exceed_gross_revenue(self):
        """Keep net revenue nonnegative before the record reaches the warehouse."""
        gross_revenue = self.quantity * self.unit_price
        if self.discount > gross_revenue:
            raise ValueError("Discount cannot exceed gross revenue (quantity * unit_price).")
        return self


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
