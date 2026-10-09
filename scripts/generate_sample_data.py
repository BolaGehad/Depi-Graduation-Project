#!/usr/bin/env python3
"""
scripts/generate_sample_data.py
---------------------------------
Generates realistic, reproducible synthetic e-commerce seed data:
1. data/raw/customers.csv (1,000 customers with Egyptian governorates and phone numbers)
2. data/raw/orders.csv (10,000 order line items with ~2% deliberate dirty records to test DLQ)
3. tests/fixtures/mock_api_products.json (50 catalog products for offline development)

Project: E-Commerce Data Integration & Analytics Pipeline (DEPI Capstone)
Author: Solo Data Engineer (@data-engineer)
"""

import csv
import json
import os
import random
from datetime import datetime, timedelta

# Set fixed seed for strict reproducibility
random.seed(42)

# Egyptian Demographic Seed Dictionaries
FIRST_NAMES = [
    "Ahmed", "Mohamed", "Mahmoud", "Omar", "Youssef", "Aly", "Mostafa", "Tarek",
    "Amr", "Karim", "Khaled", "Hassan", "Hussein", "Sherif", "Ziad", "Ibrahim",
    "Fatma", "Mariam", "Nour", "Salma", "Aya", "Sara", "Heba", "Yasmine",
    "Dina", "Reem", "Noha", "Hala", "Menna", "Rana", "Laila", "Nadine"
]

LAST_NAMES = [
    "Ibrahim", "Hassan", "Khalil", "Ali", "Mostafa", "Farouk", "El-Sayed",
    "Abdel-Rahman", "Mansour", "Soliman", "Radwan", "Badawy", "Gaber", "Shaker",
    "Ghanem", "Nasser", "Kamel", "Tawfik", "Fouad", "Zaki", "Salem", "Amer",
    "El-Shazly", "Kandil", "Moussa", "Shaheen", "Ashraf", "Saad", "Wahba"
]

EGYPTIAN_GOVERNORATES = [
    {"city": "Cairo", "state": "Cairo", "postal_prefix": "11"},
    {"city": "Giza", "state": "Giza", "postal_prefix": "12"},
    {"city": "Alexandria", "state": "Alexandria", "postal_prefix": "21"},
    {"city": "Mansoura", "state": "Dakahlia", "postal_prefix": "35"},
    {"city": "Tanta", "state": "Gharbia", "postal_prefix": "31"},
    {"city": "Ismailia", "state": "Ismailia", "postal_prefix": "41"},
    {"city": "Port Said", "state": "Port Said", "postal_prefix": "42"},
    {"city": "Suez", "state": "Suez", "postal_prefix": "43"},
    {"city": "Zagazig", "state": "Sharqia", "postal_prefix": "44"},
    {"city": "Assiut", "state": "Assiut", "postal_prefix": "71"},
    {"city": "Sohag", "state": "Sohag", "postal_prefix": "82"},
    {"city": "Qena", "state": "Qena", "postal_prefix": "83"},
    {"city": "Aswan", "state": "Aswan", "postal_prefix": "81"},
    {"city": "Luxor", "state": "Luxor", "postal_prefix": "85"},
    {"city": "Hurghada", "state": "Red Sea", "postal_prefix": "84"},
]

STREETS = [
    "Tahrir Street", "El-Gomhouria Street", "Abbas El-Akkad", "Makram Ebeid",
    "Salah Salem", "El-Haram Street", "Faisal Street", "Corniche El-Nil",
    "Gamal Abdel Nasser St", "Port Said Street", "26th of July Corridor",
    "El-Thawra St", "Orouba St", "El-Bahr St", "El-Galaa St"
]

PRODUCT_CATEGORIES = [
    "electronics", "men's clothing", "women's clothing", "jewelery",
    "home & kitchen", "sports & outdoors", "beauty & personal care"
]

PRODUCT_ADJECTIVES = ["Premium", "Ultra", "Ergonomic", "Smart", "Compact", "Pro", "Vintage", "Classic", "Modern"]
PRODUCT_NOUNS = [
    "Wireless Noise-Canceling Headphones", "Mechanical Keyboard", "Curved Gaming Monitor",
    "Leather Crossbody Bag", "Cotton Crewneck T-Shirt", "Slim-Fit Chino Pants",
    "Stainless Steel Water Bottle", "Ceramic Pour-Over Coffee Maker", "18K Gold Plated Necklace",
    "Minimalist Wristwatch", "Portable Bluetooth Speaker", "Running Sneakers",
    "Memory Foam Pillow", "Cast Iron Skillet", "Smart Fitness Band", "Wireless Charging Pad"
]

ORDER_STATUSES = ["Completed", "Processing", "Shipped", "Delivered", "Cancelled"]
PAYMENT_METHODS = ["Credit Card", "Debit Card", "Cash on Delivery", "Mobile Wallet", "InstaPay"]


def generate_egyptian_phone() -> str:
    """Generates localized Egyptian mobile phone number with +20 country code."""
    operator_prefix = random.choice(["10", "11", "12", "15"])
    subscriber_number = "".join(str(random.randint(0, 9)) for _ in range(8))
    return f"+20{operator_prefix}{subscriber_number}"


def generate_customers(num_records: int = 1000) -> list[dict]:
    """Generates synthetic customer demographic dataset."""
    customers = []
    start_date = datetime(2024, 1, 1)
    end_date = datetime(2026, 9, 30)
    delta_days = (end_date - start_date).days

    for i in range(1, num_records + 1):
        cust_id = f"CUST-{i:04d}"
        first_name = random.choice(FIRST_NAMES)
        last_name = random.choice(LAST_NAMES)
        domain = random.choice(["gmail.com", "outlook.com", "yahoo.com", "aucegypt.edu", "company.eg"])
        email = f"{first_name.lower()}.{last_name.lower()}{random.randint(10, 999)}@{domain}"
        phone = generate_egyptian_phone()
        gov = random.choice(EGYPTIAN_GOVERNORATES)
        street = f"{random.randint(1, 150)} {random.choice(STREETS)}"
        postal_code = f"{gov['postal_prefix']}{random.randint(100, 999)}"
        reg_date = (start_date + timedelta(days=random.randint(0, delta_days))).strftime("%Y-%m-%d")

        customers.append({
            "customer_id": cust_id,
            "first_name": first_name,
            "last_name": last_name,
            "email": email,
            "phone": phone,
            "street_address": street,
            "city": gov["city"],
            "state": gov["state"],
            "country": "Egypt",
            "postal_code": postal_code,
            "registration_date": reg_date,
            "is_active": "true" if random.random() > 0.05 else "false",
        })
    return customers


def generate_mock_products(num_records: int = 50) -> list[dict]:
    """Generates mock API products adhering to FakeStoreAPI JSON schema."""
    products = []
    for i in range(1, num_records + 1):
        title = f"{random.choice(PRODUCT_ADJECTIVES)} {random.choice(PRODUCT_NOUNS)} - Model {i:02d}"
        category = random.choice(PRODUCT_CATEGORIES)
        price = round(random.uniform(15.0, 950.0), 2)
        rate = round(random.uniform(2.5, 4.9), 1)
        count = random.randint(15, 650)
        desc = (
            f"High-quality {category} crafted for long-lasting performance. "
            f"Equipped with advanced features and tested under industry standard conditions."
        )
        products.append({
            "id": i,
            "title": title,
            "price": price,
            "description": desc,
            "category": category,
            "image": f"https://fakestoreapi.com/img/product_{i}.jpg",
            "rating": {
                "rate": rate,
                "count": count
            }
        })
    return products


def generate_orders(customers: list[dict], products: list[dict], num_records: int = 10000) -> list[dict]:
    """
    Generates 10,000 order line items with intentional ~2% dirty records
    designed to trigger Dead-Letter Queue (DLQ) quarantine assertions.
    """
    orders = []
    start_date = datetime(2024, 6, 1)
    end_date = datetime(2026, 10, 8)
    delta_days = (end_date - start_date).days

    order_id_counter = 100001
    current_order_id = f"ORD-{order_id_counter}"
    current_cust = random.choice(customers)["customer_id"]
    current_date = (start_date + timedelta(days=random.randint(0, delta_days))).strftime("%Y-%m-%d %H:%M:%S")
    current_status = random.choices(ORDER_STATUSES, weights=[65, 10, 10, 10, 5])[0]
    current_payment = random.choice(PAYMENT_METHODS)
    line_item_seq = 1

    for row_idx in range(1, num_records + 1):
        # Move to next order roughly every 1-4 items
        if line_item_seq > random.randint(1, 4):
            order_id_counter += 1
            current_order_id = f"ORD-{order_id_counter}"
            current_cust = random.choice(customers)["customer_id"]
            current_date = (start_date + timedelta(days=random.randint(0, delta_days))).strftime("%Y-%m-%d %H:%M:%S")
            current_status = random.choices(ORDER_STATUSES, weights=[65, 10, 10, 10, 5])[0]
            current_payment = random.choice(PAYMENT_METHODS)
            line_item_seq = 1

        selected_product = random.choice(products)
        product_id = f"PROD-{selected_product['id']:03d}"
        quantity = random.randint(1, 5)
        unit_price = selected_product["price"]
        discount = round(random.choice([0.0, 0.0, 0.0, 5.0, 10.0, 15.0, 25.0]), 2)

        # --------------------------------------------------------------------
        # Deliberate Dirty Records Injection (~2% rate)
        # --------------------------------------------------------------------
        is_dirty = random.random() < 0.02
        dirty_type = random.choice(["negative_price", "null_customer", "negative_qty", "malformed_date", "extreme_discount"]) if is_dirty else None

        row_order_id = current_order_id
        row_cust_id = current_cust
        row_date = current_date
        row_prod_id = product_id
        row_qty = quantity
        row_price = unit_price
        row_discount = discount

        if dirty_type == "negative_price":
            row_price = -1 * abs(unit_price)
        elif dirty_type == "null_customer":
            row_cust_id = ""  # Violates non-null foreign key / customer contract
        elif dirty_type == "negative_qty":
            row_qty = -1 * random.randint(1, 3)
        elif dirty_type == "malformed_date":
            row_date = "INVALID_TIMESTAMP_CORRUPT"
        elif dirty_type == "extreme_discount":
            row_discount = 9999.99  # Exceeds total order value

        orders.append({
            "order_id": row_order_id,
            "order_item_id": line_item_seq,
            "customer_id": row_cust_id,
            "order_date": row_date,
            "product_id": row_prod_id,
            "quantity": row_qty,
            "unit_price": row_price,
            "discount": row_discount,
            "order_status": current_status,
            "payment_method": current_payment
        })

        line_item_seq += 1

    return orders


def main():
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    data_raw_dir = os.path.join(base_dir, "data", "raw")
    fixtures_dir = os.path.join(base_dir, "tests", "fixtures")

    os.makedirs(data_raw_dir, exist_ok=True)
    os.makedirs(fixtures_dir, exist_ok=True)

    print("[1/3] Generating 1,000 synthetic Egyptian customer profiles...")
    customers = generate_customers(1000)
    customers_csv_path = os.path.join(data_raw_dir, "customers.csv")
    with open(customers_csv_path, mode="w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(customers[0].keys()))
        writer.writeheader()
        writer.writerows(customers)
    print(f"      Saved -> {customers_csv_path} ({len(customers)} rows)")

    print("[2/3] Generating 50 mock API catalog products...")
    products = generate_mock_products(50)
    products_json_path = os.path.join(fixtures_dir, "mock_api_products.json")
    with open(products_json_path, mode="w", encoding="utf-8") as f:
        json.dump(products, f, indent=2)
    print(f"      Saved -> {products_json_path} ({len(products)} products)")

    print("[3/3] Generating 10,000 order line items (including ~2% DLQ dirty records)...")
    orders = generate_orders(customers, products, 10000)
    orders_csv_path = os.path.join(data_raw_dir, "orders.csv")
    with open(orders_csv_path, mode="w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(orders[0].keys()))
        writer.writeheader()
        writer.writerows(orders)
    print(f"      Saved -> {orders_csv_path} ({len(orders)} rows)")

    print("==> Sample synthetic data generation successfully finished!")


if __name__ == "__main__":
    main()
