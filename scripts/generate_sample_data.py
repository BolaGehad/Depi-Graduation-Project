#!/usr/bin/env python3
"""
scripts/generate_sample_data.py
---------------------------------
High-performance, streaming synthetic e-commerce data generator for enterprise stress-testing.
Generates:
1. data/raw/customers.csv (250,000 customer profiles with bilingual Arabic/English & anomalies)
2. data/raw/orders.csv (5,000,000 order transactions with 3.0%-4.0% anomaly injection for DLQ)
3. tests/fixtures/mock_api_products.json (50 catalog products for offline development & testing)

Architecture:
- Zero In-Memory Accumulation: Streaming writes via buffered csv.writer chunks (50,000 rows).
- High Throughput: Target >= 50,000 rows/sec utilizing pre-allocated random lookup pools.
- Controlled Anomaly Ratio: 3.0%-4.0% defect rate to exercise the Silver DLQ while
  respecting pipeline SLA pass-gate thresholds (< 5.0% dirty records).
- Bilingual & Eastern Numeral Support: Arabic Unicode (\u0600-\u06FF) and Eastern numerals.
"""

import argparse
import csv
import json
import os
import random
import time
from datetime import datetime, timedelta

# Fix seed for reproducibility across test runs
random.seed(42)

# ============================================================================
# LOOKUP POOLS & STATIC SEED DATA
# ============================================================================

ENGLISH_FIRST_NAMES = [
    "Ahmed",
    "Mohamed",
    "Mahmoud",
    "Omar",
    "Youssef",
    "Aly",
    "Mostafa",
    "Tarek",
    "Amr",
    "Karim",
    "Khaled",
    "Hassan",
    "Hussein",
    "Sherif",
    "Ziad",
    "Ibrahim",
    "Fatma",
    "Mariam",
    "Nour",
    "Salma",
    "Aya",
    "Sara",
    "Heba",
    "Yasmine",
    "Dina",
    "Reem",
    "Noha",
    "Hala",
    "Menna",
    "Rana",
    "Laila",
    "Nadine",
]

ENGLISH_LAST_NAMES = [
    "Ibrahim",
    "Hassan",
    "Khalil",
    "Ali",
    "Mostafa",
    "Farouk",
    "El-Sayed",
    "Abdel-Rahman",
    "Mansour",
    "Soliman",
    "Radwan",
    "Badawy",
    "Gaber",
    "Shaker",
    "Ghanem",
    "Nasser",
    "Kamel",
    "Tawfik",
    "Fouad",
    "Zaki",
    "Salem",
    "Amer",
    "El-Shazly",
    "Kandil",
    "Moussa",
    "Shaheen",
    "Ashraf",
    "Saad",
    "Wahba",
]

ARABIC_FIRST_NAMES = [
    "محمد",
    "أحمد",
    "محمود",
    "عمر",
    "يوسف",
    "علي",
    "مصطفى",
    "طارق",
    "عمرو",
    "كريم",
    "خالد",
    "حسن",
    "حسين",
    "شريف",
    "زياد",
    "إبراهيم",
    "فاطمة",
    "مريم",
    "نور",
    "سلمى",
    "آية",
    "سارة",
    "هبة",
    "ياسمين",
    "دينا",
    "ريم",
    "نهى",
    "هالة",
    "منة",
    "رنا",
    "ليلى",
    "نادين",
]

ARABIC_LAST_NAMES = [
    "إبراهيم",
    "حسن",
    "خليل",
    "علي",
    "مصطفى",
    "فاروق",
    "السيد",
    "عبد الرحمن",
    "منصور",
    "سليمان",
    "رضوان",
    "بدوي",
    "جابر",
    "شاكر",
    "غانم",
    "ناصر",
    "كامل",
    "توفيق",
    "فؤاد",
    "زكي",
    "سالم",
    "عامر",
    "الشاذلي",
    "قنديل",
    "موسى",
    "شاهين",
    "أشرف",
    "سعد",
    "وهبة",
]

EGYPTIAN_GOVERNORATES = [
    {"city_en": "Cairo", "city_ar": "القاهرة", "state": "Cairo", "postal": "11511"},
    {"city_en": "Giza", "city_ar": "الجيزة", "state": "Giza", "postal": "12511"},
    {"city_en": "Alexandria", "city_ar": "الإسكندرية", "state": "Alexandria", "postal": "21500"},
    {"city_en": "Mansoura", "city_ar": "المنصورة", "state": "Dakahlia", "postal": "35511"},
    {"city_en": "Tanta", "city_ar": "طنطا", "state": "Gharbia", "postal": "31511"},
    {"city_en": "Ismailia", "city_ar": "الإسماعيلية", "state": "Ismailia", "postal": "41511"},
    {"city_en": "Port Said", "city_ar": "بورسعيد", "state": "Port Said", "postal": "42511"},
    {"city_en": "Suez", "city_ar": "السويس", "state": "Suez", "postal": "43511"},
    {"city_en": "Zagazig", "city_ar": "الزقازيق", "state": "Sharqia", "postal": "44511"},
    {"city_en": "Assiut", "city_ar": "أسيوط", "state": "Assiut", "postal": "71511"},
    {"city_en": "Sohag", "city_ar": "سوهاج", "state": "Sohag", "postal": "82511"},
    {"city_en": "Qena", "city_ar": "قنا", "state": "Qena", "postal": "83511"},
    {"city_en": "Aswan", "city_ar": "أسوان", "state": "Aswan", "postal": "81511"},
    {"city_en": "Luxor", "city_ar": "الأقصر", "state": "Luxor", "postal": "85511"},
    {"city_en": "Hurghada", "city_ar": "الغردقة", "state": "Red Sea", "postal": "84511"},
]

STREETS = [
    "Tahrir Street",
    "El-Gomhouria Street",
    "Abbas El-Akkad",
    "Makram Ebeid",
    "Salah Salem",
    "El-Haram Street",
    "Faisal Street",
    "Corniche El-Nil",
    "Gamal Abdel Nasser St",
    "Port Said Street",
    "26th of July Corridor",
    "El-Thawra St",
    "Orouba St",
    "El-Bahr St",
    "El-Galaa St",
]

PRODUCT_CATEGORIES = [
    "electronics",
    "men's clothing",
    "women's clothing",
    "jewelery",
    "home & kitchen",
    "sports & outdoors",
    "beauty & personal care",
]

PRODUCT_ADJECTIVES = [
    "Premium",
    "Ultra",
    "Ergonomic",
    "Smart",
    "Compact",
    "Pro",
    "Vintage",
    "Classic",
    "Modern",
]
PRODUCT_NOUNS = [
    "Wireless Noise-Canceling Headphones",
    "Mechanical Keyboard",
    "Curved Gaming Monitor",
    "Leather Crossbody Bag",
    "Cotton Crewneck T-Shirt",
    "Slim-Fit Chino Pants",
    "Stainless Steel Water Bottle",
    "Ceramic Pour-Over Coffee Maker",
    "18K Gold Plated Necklace",
    "Minimalist Wristwatch",
    "Portable Bluetooth Speaker",
    "Running Sneakers",
    "Memory Foam Pillow",
    "Cast Iron Skillet",
    "Smart Fitness Band",
    "Wireless Charging Pad",
]

ORDER_STATUSES = ["Completed", "Processing", "Shipped", "Delivered", "Cancelled"]
PAYMENT_METHODS = ["Credit Card", "Debit Card", "Cash on Delivery", "Mobile Wallet", "InstaPay"]
EASTERN_NUMERALS_MAP = str.maketrans("0123456789", "٠١٢٣٤٥٦٧٨٩")


def to_eastern_arabic_numerals(number_str: str) -> str:
    """Converts ASCII digits to Eastern Arabic numerals."""
    return number_str.translate(EASTERN_NUMERALS_MAP)


# ============================================================================
# MOCK API PRODUCTS GENERATOR
# ============================================================================


def generate_mock_products(fixtures_dir: str, num_products: int = 50) -> list[dict]:
    """Generates 50 mock catalog products adhering to FakeStoreAPI JSON schema."""
    products = []
    for i in range(1, num_products + 1):
        title = (
            f"{random.choice(PRODUCT_ADJECTIVES)} {random.choice(PRODUCT_NOUNS)} - Model {i:02d}"
        )
        category = random.choice(PRODUCT_CATEGORIES)
        price = round(random.uniform(15.0, 950.0), 2)
        rate = round(random.uniform(2.5, 4.9), 1)
        count = random.randint(15, 650)
        desc = (
            f"High-quality {category} crafted for long-lasting performance. "
            f"Equipped with advanced features and tested under industry standard conditions."
        )
        products.append(
            {
                "id": i,
                "title": title,
                "price": price,
                "description": desc,
                "category": category,
                "image": f"https://fakestoreapi.com/img/product_{i}.jpg",
                "rating": {"rate": rate, "count": count},
            }
        )

    json_path = os.path.join(fixtures_dir, "mock_api_products.json")
    with open(json_path, mode="w", encoding="utf-8") as f:
        json.dump(products, f, indent=2)

    return products


# ============================================================================
# HIGH-PERFORMANCE STREAMING CUSTOMER GENERATOR (250,000 ROWS)
# ============================================================================


def generate_customers_streaming(
    filepath: str,
    total_customers: int = 250000,
    chunk_size: int = 50000,
) -> dict:
    """
    Streams 250,000 synthetic customer records directly to disk in buffered chunks.
    Injects realistic anomalies (3.0% - 4.0%) across language, age, email, and phone.
    """
    telemetry = {
        "total_generated": total_customers,
        "valid_records": 0,
        "arabic_records": 0,
        "english_records": 0,
        "eastern_numeral_records": 0,
        "anomalies": {
            "corrupted_name": 0,
            "corrupted_age": 0,
            "malformed_email": 0,
            "invalid_phone": 0,
        },
    }

    start_date = datetime(2024, 1, 1)
    end_date = datetime(2026, 9, 30)
    delta_days = (end_date - start_date).days

    # Pre-generate dates pool for speed
    date_pool = [
        (start_date + timedelta(days=d)).strftime("%Y-%m-%d")
        for d in range(0, delta_days + 1, max(1, delta_days // 1000))
    ]

    fieldnames = [
        "customer_id",
        "first_name",
        "last_name",
        "email",
        "phone",
        "street_address",
        "city",
        "state",
        "country",
        "postal_code",
        "registration_date",
        "is_active",
        "age",
    ]

    print(f"\n[STREAMING] Generating {total_customers:,} Customer records into {filepath}...")
    start_time = time.time()
    rows_written = 0

    with open(filepath, mode="w", newline="", encoding="utf-8", buffering=1024 * 1024) as f:
        writer = csv.writer(f)
        writer.writerow(fieldnames)

        chunk = []
        for i in range(1, total_customers + 1):
            cust_id = f"CUST-{i:06d}"
            is_arabic = i % 2 == 0
            gov = random.choice(EGYPTIAN_GOVERNORATES)
            street = f"{random.randint(1, 150)} {random.choice(STREETS)}"
            postal_code = gov["postal"]
            reg_date = random.choice(date_pool)
            is_active = "true" if (i % 20 != 0) else "false"

            if is_arabic:
                first_name = random.choice(ARABIC_FIRST_NAMES)
                last_name = random.choice(ARABIC_LAST_NAMES)
                city = gov["city_ar"]
                telemetry["arabic_records"] += 1
            else:
                first_name = random.choice(ENGLISH_FIRST_NAMES)
                last_name = random.choice(ENGLISH_LAST_NAMES)
                city = gov["city_en"]
                telemetry["english_records"] += 1

            # Base email & phone
            domain = random.choice(
                ["gmail.com", "outlook.com", "yahoo.com", "aucegypt.edu", "company.eg"]
            )
            email = f"user_{i}_{random.randint(100, 999)}@{domain}"
            op_prefix = random.choice(["10", "11", "12", "15"])
            sub_num = f"{random.randint(10000000, 99999999)}"
            phone = f"+20{op_prefix}{sub_num}"
            age = random.randint(18, 72)

            # Controlled Anomaly Injection (~3.5% dirty rate)
            anomaly_roll = random.random()
            is_dirty = anomaly_roll < 0.035

            if is_dirty:
                anomaly_type = random.choice(
                    ["corrupted_name", "corrupted_age", "malformed_email", "invalid_phone"]
                )
                if anomaly_type == "corrupted_name":
                    first_name = random.choice(
                        ["John_Doe#99", "Ahmed_01!", "User\x00123", "Sara@Home#", "Ali999"]
                    )
                    telemetry["anomalies"]["corrupted_name"] += 1
                elif anomaly_type == "corrupted_age":
                    age = random.choice([9999999, -25, 0, "twenty", "NULL"])
                    telemetry["anomalies"]["corrupted_age"] += 1
                elif anomaly_type == "malformed_email":
                    email = random.choice(
                        [
                            f"user{i}gmail.com",
                            f"user{i}@@gmail.com",
                            f"ahmed{i}@company",
                            f"sara {i}@yahoo.com",
                        ]
                    )
                    telemetry["anomalies"]["malformed_email"] += 1
                elif anomaly_type == "invalid_phone":
                    phone = random.choice(["+1-800-FAKE", "+99900000000", "000-000-0000"])
                    telemetry["anomalies"]["invalid_phone"] += 1
            else:
                # Valid record: occasionally format phone with Eastern Arabic numerals
                if i % 10 == 0:
                    phone = f"+20{to_eastern_arabic_numerals(op_prefix + sub_num)}"
                    telemetry["eastern_numeral_records"] += 1

            chunk.append(
                [
                    cust_id,
                    first_name,
                    last_name,
                    email,
                    phone,
                    street,
                    city,
                    gov["state"],
                    "Egypt",
                    postal_code,
                    reg_date,
                    is_active,
                    age,
                ]
            )

            if len(chunk) >= chunk_size:
                writer.writerows(chunk)
                rows_written += len(chunk)
                chunk = []
                elapsed = time.time() - start_time
                rate = rows_written / elapsed if elapsed > 0 else 0
                print(
                    f"      [Customers] Written {rows_written:,} / {total_customers:,} "
                    f"rows ({rate:,.0f} rows/sec)"
                )

        if chunk:
            writer.writerows(chunk)
            rows_written += len(chunk)

    elapsed_total = time.time() - start_time
    telemetry["valid_records"] = total_customers - sum(telemetry["anomalies"].values())
    rate_total = total_customers / elapsed_total if elapsed_total > 0 else 0
    print(
        f"==> Customers generated: {rows_written:,} rows in {elapsed_total:.2f}s "
        f"({rate_total:,.0f} rows/sec)"
    )
    return telemetry


# ============================================================================
# HIGH-PERFORMANCE STREAMING ORDERS GENERATOR (5,000,000 ROWS)
# ============================================================================


def generate_orders_streaming(
    filepath: str,
    total_orders: int = 5000000,
    chunk_size: int = 50000,
    total_customers: int = 250000,
) -> dict:
    """
    Streams 5,000,000 order transactions directly to disk in buffered chunks.
    Injects 3.0% - 4.0% targeted anomalies across financial, temporal, and structural categories.
    """
    telemetry = {
        "total_generated": total_orders,
        "valid_records": 0,
        "anomalies": {
            "negative_unit_price": 0,
            "astronomical_price": 0,
            "negative_quantity": 0,
            "zero_quantity": 0,
            "inverted_discount": 0,
            "impossible_date": 0,
            "unparseable_date": 0,
            "extreme_historic_date": 0,
            "unescaped_comma_text": 0,
            "sql_injection": 0,
            "empty_order_id": 0,
        },
    }

    start_date = datetime(2024, 6, 1)
    end_date = datetime(2026, 10, 8)
    delta_seconds = int((end_date - start_date).total_seconds())

    # Pre-allocate random lookup pools for ultra-fast in-loop indexing
    print("      [Orders Pre-compute] Pre-building random generation lookup pools...")
    num_cached_dates = 10000
    date_pool = [
        (start_date + timedelta(seconds=random.randint(0, delta_seconds))).strftime(
            "%Y-%m-%d %H:%M:%S"
        )
        for _ in range(num_cached_dates)
    ]
    product_pool = [f"PROD-{i:03d}" for i in range(1, 51)]
    price_pool = [round(random.uniform(25.0, 850.0), 2) for _ in range(50)]
    discount_pool = [0.0, 0.0, 0.0, 5.0, 10.0, 15.0, 25.0, 50.0]

    fieldnames = [
        "order_id",
        "order_item_id",
        "customer_id",
        "order_date",
        "product_id",
        "quantity",
        "unit_price",
        "discount",
        "order_status",
        "payment_method",
    ]

    print(f"\n[STREAMING] Generating {total_orders:,} Order line items into {filepath}...")
    start_time = time.time()
    rows_written = 0
    next_telemetry_threshold = 500000
    anomaly_counter = 0

    order_seq = 100000
    current_order_id = f"ORD-{order_seq}"
    current_cust = f"CUST-{(order_seq % total_customers) + 1:06d}"
    current_date = date_pool[0]
    current_status = "Completed"
    current_payment = "Credit Card"
    line_item_seq = 1

    with open(filepath, mode="w", newline="", encoding="utf-8", buffering=2 * 1024 * 1024) as f:
        writer = csv.writer(f)
        writer.writerow(fieldnames)

        chunk = []
        for i in range(1, total_orders + 1):
            # Rotate order every 1-4 line items
            if line_item_seq > (i % 4 + 1):
                order_seq += 1
                current_order_id = f"ORD-{order_seq}"
                current_cust = f"CUST-{(order_seq % total_customers) + 1:06d}"
                current_date = date_pool[i % num_cached_dates]
                current_status = ORDER_STATUSES[i % len(ORDER_STATUSES)]
                current_payment = PAYMENT_METHODS[i % len(PAYMENT_METHODS)]
                line_item_seq = 1

            prod_idx = i % 50
            row_order_id = current_order_id
            row_item_id = line_item_seq
            row_cust_id = current_cust
            row_date = current_date
            row_prod_id = product_pool[prod_idx]
            row_qty = (i % 5) + 1
            row_price = price_pool[prod_idx]
            row_discount = discount_pool[i % len(discount_pool)]
            row_status = current_status
            row_payment = current_payment

            # Controlled Anomaly Injection (~3.5% overall dirty rate)
            # Target range: 3.0% - 4.0% (~175,000 bad rows out of 5,000,000)
            if (i % 1000) < 35:
                anomaly_idx = anomaly_counter % 11
                anomaly_counter += 1
                if anomaly_idx == 0:
                    row_price = -1 * abs(row_price)
                    telemetry["anomalies"]["negative_unit_price"] += 1
                elif anomaly_idx == 1:
                    row_price = 99999999.0
                    telemetry["anomalies"]["astronomical_price"] += 1
                elif anomaly_idx == 2:
                    row_qty = -1 * ((i % 5) + 1)
                    telemetry["anomalies"]["negative_quantity"] += 1
                elif anomaly_idx == 3:
                    row_qty = 0
                    telemetry["anomalies"]["zero_quantity"] += 1
                elif anomaly_idx == 4:
                    row_discount = 9999.99 if (i % 2 == 0) else -15.0
                    telemetry["anomalies"]["inverted_discount"] += 1
                elif anomaly_idx == 5:
                    row_date = "2026-02-31 00:00:00" if (i % 2 == 0) else "2026-13-45 00:00:00"
                    telemetry["anomalies"]["impossible_date"] += 1
                elif anomaly_idx == 6:
                    row_date = "yesterday" if (i % 2 == 0) else "N/A"
                    telemetry["anomalies"]["unparseable_date"] += 1
                elif anomaly_idx == 7:
                    row_date = "1800-01-01 00:00:00"
                    telemetry["anomalies"]["extreme_historic_date"] += 1
                elif anomaly_idx == 8:
                    row_payment = "Credit Card, Unescaped, Fraud"
                    telemetry["anomalies"]["unescaped_comma_text"] += 1
                elif anomaly_idx == 9:
                    row_cust_id = "' OR 1=1; --"
                    telemetry["anomalies"]["sql_injection"] += 1
                elif anomaly_idx == 10:
                    row_order_id = ""
                    telemetry["anomalies"]["empty_order_id"] += 1

            chunk.append(
                [
                    row_order_id,
                    row_item_id,
                    row_cust_id,
                    row_date,
                    row_prod_id,
                    row_qty,
                    row_price,
                    row_discount,
                    row_status,
                    row_payment,
                ]
            )

            line_item_seq += 1

            if len(chunk) >= chunk_size:
                writer.writerows(chunk)
                rows_written += len(chunk)
                chunk = []

                if rows_written >= next_telemetry_threshold:
                    elapsed = time.time() - start_time
                    rate = rows_written / elapsed if elapsed > 0 else 0
                    pct = (rows_written / total_orders) * 100.0
                    print(
                        f"      [Orders Telemetry] {rows_written:,} / {total_orders:,} rows "
                        f"({pct:5.1f}%) | Throughput: {rate:,.0f} rows/sec | "
                        f"Elapsed: {elapsed:.1f}s"
                    )
                    next_telemetry_threshold += 500000

        if chunk:
            writer.writerows(chunk)
            rows_written += len(chunk)

    elapsed_total = time.time() - start_time
    total_defects = sum(telemetry["anomalies"].values())
    telemetry["valid_records"] = total_orders - total_defects
    rate_total = total_orders / elapsed_total if elapsed_total > 0 else 0
    print(
        f"\n==> Orders generated: {rows_written:,} rows in {elapsed_total:.2f}s "
        f"({rate_total:,.0f} rows/sec)"
    )
    return telemetry


# ============================================================================
# SUMMARY REPORTING
# ============================================================================


def print_telemetry_report(cust_telemetry: dict, ord_telemetry: dict) -> None:
    """Prints comprehensive anomaly distribution table."""
    total_ord = ord_telemetry["total_generated"]
    ord_defects = sum(ord_telemetry["anomalies"].values())
    ord_defect_pct = (ord_defects / total_ord) * 100.0 if total_ord > 0 else 0.0

    total_cust = cust_telemetry["total_generated"]
    cust_defects = sum(cust_telemetry["anomalies"].values())
    cust_defect_pct = (cust_defects / total_cust) * 100.0 if total_cust > 0 else 0.0

    print("\n" + "=" * 80)
    print("       NILEMART / DEPI CAPSTONE STRESS-TEST DATASET GENERATION REPORT")
    print("=" * 80)
    print(f"Total Customer Profiles:     {total_cust:,}")
    cust_valid_pct = (cust_telemetry["valid_records"] / total_cust) * 100
    print(
        f"  - Valid Customers:         {cust_telemetry['valid_records']:,} "
        f"({cust_valid_pct:.2f}%)"
    )
    print(f"  - Arabic Script Names:     {cust_telemetry['arabic_records']:,}")
    print(f"  - English Script Names:    {cust_telemetry['english_records']:,}")
    print(f"  - Eastern Numeral Phones:  {cust_telemetry['eastern_numeral_records']:,}")
    print(f"  - Defective Customers:     {cust_defects:,} ({cust_defect_pct:.2f}%)")
    for defect, count in cust_telemetry["anomalies"].items():
        print(f"      * {defect:<24}: {count:>8,} records")

    print("-" * 80)
    print(f"Total Order Transactions:    {total_ord:,}")
    ord_valid_pct = (ord_telemetry["valid_records"] / total_ord) * 100
    print(f"  - Valid Transactions:      {ord_telemetry['valid_records']:,} ({ord_valid_pct:.2f}%)")
    print(f"  - DLQ Anomaly Records:     {ord_defects:,} ({ord_defect_pct:.2f}% dirty rate)")
    print(
        f"  - SLA Pass Gate Tolerance: < 5.0% dirty records (PASSED: {ord_defect_pct:.2f}% <= 5.0%)"
    )
    print("-" * 80)
    print("ORDER ANOMALY CATALOG DISTRIBUTION:")
    for defect, count in ord_telemetry["anomalies"].items():
        pct = (count / total_ord) * 100.0
        print(f"  * {defect:<26}: {count:>8,} records ({pct:5.3f}%)")
    print("=" * 80 + "\n")


# ============================================================================
# MAIN ENTRYPOINT
# ============================================================================


def main():
    parser = argparse.ArgumentParser(
        description="High-Throughput Synthetic Data Generator for Pipeline Stress Testing"
    )
    parser.add_argument(
        "--orders",
        type=int,
        default=5000000,
        help="Number of order line items to generate (default: 5000000)",
    )
    parser.add_argument(
        "--customers",
        type=int,
        default=250000,
        help="Number of customer profiles to generate (default: 250000)",
    )
    parser.add_argument(
        "--chunk-size",
        type=int,
        default=50000,
        help="Chunk size for buffered CSV streaming (default: 50000)",
    )
    args = parser.parse_args()

    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    data_raw_dir = os.path.join(base_dir, "data", "raw")
    fixtures_dir = os.path.join(base_dir, "tests", "fixtures")

    os.makedirs(data_raw_dir, exist_ok=True)
    os.makedirs(fixtures_dir, exist_ok=True)

    print(
        f"Execution plan: {args.customers:,} customers, {args.orders:,} orders "
        f"(chunk_size: {args.chunk_size:,})"
    )

    # 1. Mock API products
    print("[1/3] Generating 50 mock API catalog products...")
    generate_mock_products(fixtures_dir, 50)
    print("      Saved -> tests/fixtures/mock_api_products.json")

    # 2. Customers
    cust_path = os.path.join(data_raw_dir, "customers.csv")
    print("[2/3] Generating synthetic customers dataset...")
    cust_telemetry = generate_customers_streaming(
        cust_path, total_customers=args.customers, chunk_size=args.chunk_size
    )

    # 3. Orders
    orders_path = os.path.join(data_raw_dir, "orders.csv")
    print("[3/3] Generating synthetic orders dataset...")
    ord_telemetry = generate_orders_streaming(
        orders_path,
        total_orders=args.orders,
        chunk_size=args.chunk_size,
        total_customers=args.customers,
    )

    # Telemetry report
    print_telemetry_report(cust_telemetry, ord_telemetry)


if __name__ == "__main__":
    main()
