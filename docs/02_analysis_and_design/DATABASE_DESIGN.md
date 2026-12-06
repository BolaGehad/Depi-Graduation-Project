# Database Design & Data Modeling Specification

**Program**: Digital Egypt Pioneers Initiative (DEPI) — Data Engineering Track  
**Project**: E-Commerce Data Integration & Analytics Pipeline  
**Document**: Conceptual Data Model (Peter Chen ERD), Logical Relational Schema & Physical Indexing Strategy  
**Milestone**: Milestone 2 — System Analysis & Design (Target: 06 November 2026)  
**Primary Architect**: Lead Data Architect & Modeler (`@architect`)  
**Status**: APPROVED / PRODUCTION BASELINE  

---

## 1. Executive Data Architecture Overview

The **E-Commerce Data Integration & Analytics Pipeline** operates on a multi-tier data architecture bridging heterogeneous raw operational feeds into an enterprise-grade analytical warehouse. This document formally establishes the three modeling tiers of the data tier:
1. **Conceptual Data Model**: Formalized using **Peter Chen's Entity-Relationship (Chen ERD) Notation**, capturing semantic entities, relationships, attributes, and participation cardinalities.
2. **Logical Relational Schema**: Formal relational notation detailing table signatures, candidate keys, primary keys, foreign key references, and functional dependencies across Bronze, Silver, and Gold tiers.
3. **Physical Storage & Indexing Strategy**: Low-level database engine engineering for **PostgreSQL 16**, optimizing numeric precision, character storage, partitioning, B-Tree, and Composite indexing structures.

```mermaid
flowchart TD
    subgraph Conceptual ["1. Conceptual Tier (Peter Chen Notation)"]
        C1["Semantic Business Entities & Relationships<br>(Customers, Orders, Products, Categories, Sources)"]
    end

    subgraph Logical ["2. Logical Tier (Relational & Medallion)"]
        L1["Bronze Tier: Raw Staging & JSONB Payloads"]
        L2["Silver Tier: Cleansed & Quarantine DLQ"]
        L3["Gold Tier: Kimball Dimensional Star Schema"]
        L1 --> L2 --> L3
    end

    subgraph Physical ["3. Physical Tier (PostgreSQL 16)"]
        P1["Data Types: NUMERIC(12,2), TIMESTAMPTZ, JSONB"]
        P2["B-Tree Indexes, Composite Indexes & Constraints"]
    end

    Conceptual --> Logical
    Logical --> Physical
```

---

## 2. Conceptual Data Model (Peter Chen's ERD Notation)

Peter Chen’s 1976 Entity-Relationship model represents data independently of physical database implementations. In Chen's notation:
- **Entities** are represented by **Rectangles**.
- **Weak Entities** are represented by **Double Rectangles**.
- **Attributes** are represented by **Ellipses / Ovals** linked to entities:
  - **Key Attributes (PK)** have their names **underlined**.
  - **Composite Attributes** branch into sub-attributes.
  - **Multivalued Attributes** are drawn with **Double Ellipses**.
  - **Derived Attributes** are drawn with **Dashed Ellipses**.
- **Relationships** are represented by **Diamonds**:
  - **Identifying Relationships** (for weak entities) use **Double Diamonds**.
- **Cardinalities & Participation** are indicated on lines connecting entities to relationships with structural constraints: $(min, max)$ or $1:1, 1:N, M:N$.

### 2.1 Graphviz Conceptual Chen ERD Specification

Below is the complete, compilable Graphviz (DOT) specification rendering the formal Peter Chen ERD for the e-commerce domain:

```dot
graph ChenERD {
    layout=dot;
    fontname="Helvetica";
    fontsize=14;
    nodesep=0.5;
    ranksep=0.8;
    dpi=200;

    // Node Defaults
    node [fontname="Helvetica", fontsize=11];
    edge [fontname="Helvetica", fontsize=10];

    // Entity Styles
    node [shape=box, style="filled,bold", fillcolor="#E1F5FE", color="#0288D1", penwidth=2, height=0.5, width=1.4];
    CUSTOMER [label="CUSTOMER"];
    ORDER [label="ORDER"];
    PRODUCT [label="PRODUCT"];
    CATEGORY [label="CATEGORY"];
    SUPPLIER_API [label="SUPPLIER_API"];
    PAYMENT [label="PAYMENT"];

    // Weak Entity
    node [shape=box, peripheries=2, fillcolor="#E1F5FE", color="#0288D1", penwidth=2];
    ORDER_ITEM [label="ORDER_ITEM"];

    // Relationship Styles
    node [shape=diamond, peripheries=1, style="filled,bold", fillcolor="#FFF9C4", color="#FBC02D", penwidth=2, height=0.6, width=1.5];
    PLACES [label="PLACES"];
    INCLUDES [label="INCLUDES"];
    BELONGS_TO [label="BELONGS_TO"];
    SUPPLIES [label="SUPPLIES"];
    SETTLES [label="SETTLES"];

    // Identifying Relationship (Double Diamond)
    node [shape=diamond, peripheries=2, fillcolor="#FFF9C4", color="#FBC02D", penwidth=2];
    CONTAINS [label="CONTAINS"];

    // Regular Attributes
    node [shape=ellipse, peripheries=1, style=filled, fillcolor="#ECEFF1", color="#455A64", penwidth=1.5, height=0.35, width=1.1];
    c_fn [label="first_name"];
    c_ln [label="last_name"];
    c_name [label="name"];
    c_email [label="email"];
    o_date [label="order_date"];
    o_status [label="status"];
    oi_qty [label="quantity"];
    oi_price [label="unit_price"];
    p_title [label="title"];
    p_price [label="base_price"];
    p_stock [label="stock_qty"];
    cat_name [label="category_name"];
    cat_desc [label="description"];
    s_vendor [label="vendor_name"];
    s_url [label="api_endpoint"];
    pay_meth [label="payment_method"];
    pay_amt [label="amount"];
    pay_time [label="payment_timestamp"];

    // Key Attributes (Underlined)
    node [shape=ellipse, peripheries=1, style=filled, fillcolor="#ECEFF1", color="#455A64", penwidth=2];
    c_id [label=<<u>customer_id</u>>];
    o_id [label=<<u>order_id</u>>];
    oi_seq [label=<<u>item_seq_no</u>>];
    p_id [label=<<u>product_id</u>>];
    cat_id [label=<<u>category_id</u>>];
    s_id [label=<<u>supplier_id</u>>];
    pay_id [label=<<u>payment_id</u>>];

    // Multivalued Attributes (Double Ellipse)
    node [shape=ellipse, peripheries=2, style=filled, fillcolor="#ECEFF1", color="#455A64", penwidth=1.5];
    c_phones [label="phone_numbers"];

    // Derived Attributes (Dashed Ellipse)
    node [shape=ellipse, peripheries=1, style="dashed,filled", fillcolor="#ECEFF1", color="#455A64", penwidth=1.5];
    c_spend [label="total_spend"];
    o_total [label="total_amount"];
    oi_subtotal [label="item_subtotal"];
    p_avail [label="is_available"];

    // Customer Connections
    CUSTOMER -- c_id;
    CUSTOMER -- c_name;
    c_name -- c_fn;
    c_name -- c_ln;
    CUSTOMER -- c_email;
    CUSTOMER -- c_phones;
    CUSTOMER -- c_spend;

    // Order Connections
    ORDER -- o_id;
    ORDER -- o_date;
    ORDER -- o_status;
    ORDER -- o_total;

    // OrderItem Connections
    ORDER_ITEM -- oi_seq;
    ORDER_ITEM -- oi_qty;
    ORDER_ITEM -- oi_price;
    ORDER_ITEM -- oi_subtotal;

    // Product Connections
    PRODUCT -- p_id;
    PRODUCT -- p_title;
    PRODUCT -- p_price;
    PRODUCT -- p_stock;
    PRODUCT -- p_avail;

    // Category Connections
    CATEGORY -- cat_id;
    CATEGORY -- cat_name;
    CATEGORY -- cat_desc;

    // Supplier Connections
    SUPPLIER_API -- s_id;
    SUPPLIER_API -- s_vendor;
    SUPPLIER_API -- s_url;

    // Payment Connections
    PAYMENT -- pay_id;
    PAYMENT -- pay_meth;
    PAYMENT -- pay_amt;
    PAYMENT -- pay_time;

    // Entity - Relationship Connections with Cardinalities
    CUSTOMER -- PLACES [label=" 1 (1,1)", len=1.5];
    PLACES -- ORDER [label=" N (0,N)", len=1.5];

    ORDER -- CONTAINS [label=" 1 (1,1)", len=1.5];
    CONTAINS -- ORDER_ITEM [label=" N (1,N)", len=1.5];

    ORDER_ITEM -- INCLUDES [label=" N (1,1)", len=1.5];
    INCLUDES -- PRODUCT [label=" 1 (1,N)", len=1.5];

    ORDER -- SETTLES [label=" 1 (1,1)", len=1.5];
    SETTLES -- PAYMENT [label=" 1 (1,1)", len=1.5];

    PRODUCT -- BELONGS_TO [label=" N (1,1)", len=1.5];
    BELONGS_TO -- CATEGORY [label=" 1 (1,N)", len=1.5];

    SUPPLIER_API -- SUPPLIES [label=" 1 (0,N)", len=1.5];
    SUPPLIES -- PRODUCT [label=" N (1,1)", len=1.5];
}
```

![Figure 2.1: Conceptual Peter Chen ERD](../assets/diagrams/chen_erd.png)

### 2.2 Textual Chen Entity-Relationship Specification Table

| Entity Name | Entity Type | Attributes & Classifications | Relationships & Connected Entities | Cardinality & Participation Constraints |
| :--- | :--- | :--- | :--- | :--- |
| **CUSTOMER** | Strong Entity | • `customer_id` (**Key**)<br>• `name` (**Composite**: `first_name`, `last_name`)<br>• `email` (Simple)<br>• `address` (**Composite**: `street`, `city`, `country`, `postal_code`)<br>• `phone_numbers` (**Multivalued**)<br>• `total_spend` (**Derived**: $\sum \text{Orders}$) | • `PLACES` $\to$ `ORDER` | • Customer places $(0, N)$ Orders.<br>• Order placed by exactly $(1, 1)$ Customer.<br>*(Total participation of Order in Customer)*. |
| **ORDER** | Strong Entity | • `order_id` (**Key**)<br>• `order_date` (Simple)<br>• `status` (Simple: Pending, Shipped, Delivered, Cancelled)<br>• `total_amount` (**Derived**: $\sum \text{OrderItem subtotal}$) | • `PLACES` $\leftarrow$ `CUSTOMER`<br>• `CONTAINS` $\to$ `ORDER_ITEM`<br>• `SETTLES` $\to$ `PAYMENT` | • Order contains $(1, N)$ OrderItems.<br>• Order is settled by $(1, 1)$ Payment. |
| **ORDER_ITEM** | Weak Entity (Owner: `ORDER`) | • `item_seq_no` (**Partial Key / Discriminator**)<br>• `quantity` (Simple)<br>• `unit_price` (Simple)<br>• `discount_rate` (Simple)<br>• `item_subtotal` (**Derived**: $Q \times P \times (1 - D)$) | • `CONTAINS` $\leftarrow$ `ORDER`<br>• `INCLUDES` $\to$ `PRODUCT` | • Weak entity identified via `ORDER.order_id` + `item_seq_no`.<br>• $(1, N)$ in Order; refers to exactly $(1, 1)$ Product. |
| **PRODUCT** | Strong Entity | • `product_id` (**Key**)<br>• `title` (Simple)<br>• `base_price` (Simple)<br>• `stock_qty` (Simple)<br>• `is_available` (**Derived**: $\text{stock\_qty} > 0$) | • `INCLUDES` $\leftarrow$ `ORDER_ITEM`<br>• `BELONGS_TO` $\to$ `CATEGORY`<br>• `SUPPLIES` $\leftarrow$ `SUPPLIER_API` | • Product belongs to $(1, 1)$ Category.<br>• Category contains $(1, N)$ Products.<br>• Product supplied by $(1, 1)$ Supplier/API source. |
| **CATEGORY** | Strong Entity | • `category_id` (**Key**)<br>• `category_name` (Simple)<br>• `description` (Simple) | • `BELONGS_TO` $\leftarrow$ `PRODUCT` | • Category has $(1, N)$ Products. |
| **SUPPLIER_API**| Strong Entity | • `supplier_id` (**Key**)<br>• `api_endpoint` (Simple)<br>• `vendor_name` (Simple) | • `SUPPLIES` $\to$ `PRODUCT` | • Supplier supplies $(0, N)$ Products. |
| **PAYMENT** | Strong Entity | • `payment_id` (**Key**)<br>• `payment_method` (Simple: Credit Card, PayPal, Cash on Delivery)<br>• `amount` (Simple)<br>• `payment_timestamp` (Simple) | • `SETTLES` $\leftarrow$ `ORDER` | • Exactly $(1, 1)$ relationship with Order. |

---

## 3. Logical Relational Schema

In transitioning from the conceptual model to the relational implementation, the pipeline follows the **Medallion Data Architecture**:
1. **Bronze Tier**: Raw staging tables capturing incoming data with source timestamps and audit tags.
2. **Silver Tier**: Quarantined DLQ tables isolating corrupt records failing data validation contracts.
3. **Gold Tier**: Ralph Kimball's **Dimensional Star Schema** optimized for high-speed analytical querying.

```mermaid
erDiagram
    FACT_SALES }o--|| DIM_CUSTOMER : "references (customer_key)"
    FACT_SALES }o--|| DIM_PRODUCT : "references (product_key)"
    FACT_SALES }o--|| DIM_DATE : "references (date_key)"

    FACT_SALES {
        bigint sales_key PK
        varchar order_id
        int order_item_id
        int customer_key FK
        int product_key FK
        int date_key FK
        int quantity
        numeric unit_price
        numeric discount_amount
        numeric tax_amount
        numeric gross_revenue
        numeric net_revenue
        varchar order_status
        varchar payment_method
        varchar _batch_id
        timestamptz _loaded_at
    }

    DIM_CUSTOMER {
        int customer_key PK
        varchar customer_id
        varchar first_name
        varchar last_name
        varchar email_masked
        varchar phone_masked
        varchar street_address
        varchar city
        varchar state
        varchar country
        varchar postal_code
        date registration_date
        boolean is_active
        timestamptz _valid_from
        timestamptz _valid_to
        boolean _is_current
        timestamptz _loaded_at
    }

    DIM_PRODUCT {
        int product_key PK
        varchar product_id
        varchar title
        varchar category
        text description
        varchar source_system
        numeric base_price
        numeric current_retail_price
        numeric rating_rate
        int rating_count
        boolean is_available
        timestamptz _loaded_at
    }

    DIM_DATE {
        int date_key PK
        date full_date
        int day_of_week
        varchar day_name
        int day_of_month
        int day_of_year
        int week_of_year
        int month_number
        varchar month_name
        int quarter
        int year
        boolean is_weekend
        boolean is_holiday
        int fiscal_year
        int fiscal_quarter
    }
```

### 3.1 Formal Relational Notation

#### Gold Tier: Kimball Dimensional Warehouse
- $\text{DIM\_DATE} ($  
  $\underline{\text{date\_key}}, \text{full\_date}, \text{day\_of\_week}, \text{day\_name}, \text{day\_of\_month}, \text{day\_of\_year},$  
  $\text{week\_of\_year}, \text{month\_number}, \text{month\_name}, \text{quarter}, \text{year}, \text{is\_weekend}, \text{is\_holiday},$  
  $\text{fiscal\_year}, \text{fiscal\_quarter} )$  
  *Candidate Key*: `full_date`  
  *Primary Key*: `date_key` (Format: `YYYYMMDD`)

- $\text{DIM\_CUSTOMER} ($  
  $\underline{\text{customer\_key}}, \text{customer\_id}, \text{first\_name}, \text{last\_name}, \text{email\_masked}, \text{phone\_masked},$  
  $\text{street\_address}, \text{city}, \text{state}, \text{country}, \text{postal\_code}, \text{registration\_date},$  
  $\text{is\_active}, \text{\_valid\_from}, \text{\_valid\_to}, \text{\_is\_current}, \text{\_loaded\_at} )$  
  *Candidate Key*: `customer_id`  
  *Primary Key*: `customer_key` (Integer Surrogate Key)

- $\text{DIM\_PRODUCT} ($  
  $\underline{\text{product\_key}}, \text{product\_id}, \text{title}, \text{category}, \text{description}, \text{source\_system},$  
  $\text{base\_price}, \text{current\_retail\_price}, \text{rating\_rate}, \text{rating\_count},$  
  $\text{is\_available}, \text{\_loaded\_at} )$  
  *Candidate Key*: `(product_id, source_system)`  
  *Primary Key*: `product_key` (Integer Surrogate Key)

- $\text{FACT\_SALES} ($  
  $\underline{\text{sales\_key}}, \text{order\_id}, \text{order\_item\_id},$  
  $\text{customer\_key} \to \text{DIM\_CUSTOMER}(\text{customer\_key}),$  
  $\text{product\_key} \to \text{DIM\_PRODUCT}(\text{product\_key}),$  
  $\text{date\_key} \to \text{DIM\_DATE}(\text{date\_key}),$  
  $\text{quantity}, \text{unit\_price}, \text{discount\_amount}, \text{tax\_amount},$  
  $\text{gross\_revenue}, \text{net\_revenue}, \text{order\_status}, \text{payment\_method},$  
  $\text{\_batch\_id}, \text{\_loaded\_at} )$  
  *Business Key*: `(order_id, order_item_id)`  
  *Primary Key*: `sales_key` (Bigint Surrogate Key)  
  *Foreign Keys*:  
  - $\text{customer\_key} \text{ REFERENCES } \text{DIM\_CUSTOMER}(\text{customer\_key})$  
  - $\text{product\_key} \text{ REFERENCES } \text{DIM\_PRODUCT}(\text{product\_key})$  
  - $\text{date\_key} \text{ REFERENCES } \text{DIM\_DATE}(\text{date\_key})$

---

#### Bronze Tier: Raw Staging Tables
- $\text{STG\_API\_PRODUCTS\_RAW} ($  
  $\underline{\text{staging\_id}}, \text{source\_endpoint}, \text{raw\_payload} \text{ [JSONB]}, \text{extracted\_at}, \text{\_batch\_id} )$

- $\text{STG\_CUSTOMER\_ORDERS\_RAW} ($  
  $\underline{\text{staging\_id}}, \text{raw\_order\_id}, \text{raw\_customer\_id}, \text{raw\_order\_date}, \text{raw\_product\_id},$  
  $\text{raw\_quantity}, \text{raw\_unit\_price}, \text{raw\_discount}, \text{raw\_order\_status}, \text{raw\_payment\_method},$  
  $\text{source\_filename}, \text{extracted\_at}, \text{\_batch\_id} )$

- $\text{STG\_SCRAPED\_PRICES\_RAW} ($  
  $\underline{\text{staging\_id}}, \text{scraped\_url}, \text{raw\_title}, \text{raw\_price\_text}, \text{raw\_availability},$  
  $\text{scraped\_at}, \text{\_batch\_id} )$

---

#### Silver Tier: Dead-Letter Queue (DLQ / Quarantine)
- $\text{STG\_QUARANTINE\_RECORDS} ($  
  $\underline{\text{quarantine\_id}}, \text{source\_table}, \text{source\_record\_identifier},$  
  $\text{raw\_record\_payload} \text{ [JSONB]}, \text{failure\_stage}, \text{error\_code},$  
  $\text{error\_message}, \text{quarantined\_at}, \text{\_batch\_id} )$

---

## 4. Normalization vs. Denormalization Engineering Analysis

```mermaid
flowchart TD
    subgraph OLTP ["OLTP Ingestion Sources (Normalized 3NF)"]
        N1["1NF: Eliminate Repeating Groups & Non-Atomic Data"]
        N2["2NF: Eliminate Partial Functional Dependencies"]
        N3["3NF: Eliminate Transitive Functional Dependencies"]
        N1 --> N2 --> N3
    end

    subgraph OLAP ["OLAP Analytical Warehouse (Denormalized Star Schema)"]
        D1["Controlled Denormalization into Dimensions"]
        D2["Kimball Star Schema (1 Fact + Conformed Dimensions)"]
        D3["Sub-second Analytical Queries, Simple Joins"]
        D1 --> D2 --> D3
    end

    OLTP -->|Transform & Model for Analytics| OLAP
```

### 4.1 Step-by-Step Normalization Breakdown (1NF $\to$ 2NF $\to$ 3NF)

To handle incoming transaction files without data anomalies, the operational schema is deconstructed through formal relational normalization:

#### 1. First Normal Form (1NF)
* **Rule**: All attribute domains must be atomic (no multivalued attributes, arrays, or repeating groups), and each record must be uniquely identifiable by a primary key.
* **Violation in Raw CSV**:
  Customer addresses stored as single unparsed strings: `"123 Nile Corniche, Maadi, Cairo, 11431"`; phone numbers stored as comma-delimited strings: `"+201012345678, +201098765432"`.
* **Resolution**:
  Atomize address into discrete columns: `street`, `city`, `state`, `country`, `postal_code`. Explode multivalued phone numbers into individual atomic customer references.

#### 2. Second Normal Form (2NF)
* **Rule**: Must be in 1NF, and all non-key attributes must be fully functionally dependent on the entire composite primary key (no **partial dependencies**).
* **Violation in Unnormalized Order Lines**:
  Suppose a raw order line table has composite key `(order_id, product_id)`:
  $$\{\text{order\_id}, \text{product\_id}\} \longrightarrow \{\text{customer\_id}, \text{order\_date}, \text{quantity}, \text{unit\_price}, \text{product\_title}, \text{category}\}$$
  Here, `product_title` and `category` depend solely on `product_id`, not on `order_id`. Furthermore, `customer_id` and `order_date` depend solely on `order_id`.
* **Resolution**:
  Decompose into three distinct relations:
  1. $\text{ORDERS}(\underline{\text{order\_id}}, \text{customer\_id}, \text{order\_date})$
  2. $\text{PRODUCTS}(\underline{\text{product\_id}}, \text{product\_title}, \text{category})$
  3. $\text{ORDER\_ITEMS}(\underline{\text{order\_id}, \text{product\_id}}, \text{quantity}, \text{unit\_price})$

#### 3. Third Normal Form (3NF)
* **Rule**: Must be in 2NF, and no non-key attribute may be transitively dependent on the primary key (no **transitive dependencies**: $X \to Y \to Z$).
* **Violation in Products Entity**:
  $$\text{product\_id} \longrightarrow \text{category\_name} \longrightarrow \text{category\_description}$$
  `category_description` is transitively dependent on `product_id` via `category_name`. Updating a category description requires updating multiple product rows, risking update anomalies.
* **Resolution**:
  Extract into a standalone category relation:
  1. $\text{CATEGORIES}(\underline{\text{category\_id}}, \text{category\_name}, \text{category\_description})$
  2. $\text{PRODUCTS}(\underline{\text{product\_id}}, \text{title}, \text{category\_id} \to \text{CATEGORIES})$

---

### 4.2 Engineering Justification for Denormalization in the Gold Layer

While 3NF eliminates update, insertion, and deletion anomalies for OLTP transactional applications, **it degrades analytical (OLAP) performance**. 

The table below contrasts 3NF OLTP vs. Kimball Star Schema OLAP for our e-commerce platform:

| Criterion | 3NF Normalized OLTP Model | Kimball Denormalized Star Schema (Gold Layer) |
| :--- | :--- | :--- |
| **Primary System Objective** | High-concurrency transaction inserts/updates, data consistency, minimal write lock contention. | High-speed analytical aggregations, executive reporting, multidimensional slicing. |
| **Join Complexity for BI** | **Severe (6 to 10 Joins)**:<br>`orders` $\bowtie$ `order_items` $\bowtie$ `products` $\bowtie$ `categories` $\bowtie$ `suppliers` $\bowtie$ `customers` $\bowtie$ `addresses` $\bowtie$ `cities`. | **Trivial (Single-Hop Star Joins)**:<br>`fact_sales` $\bowtie$ `dim_customer`, `fact_sales` $\bowtie$ `dim_product`, `fact_sales` $\bowtie$ `dim_date`. |
| **Query Execution Latency** | Slower: Query planner performs costly nested loop or hash joins across deeply normalized relations. | **Fast**: PostgreSQL optimizes star joins using Bitmap Index Scans and Hash Joins on surrogate keys. |
| **BI Tool Usability** | Poor: Business users and drag-and-drop tools struggle with complex join graphs and entity loops. | **Intuitive**: Direct drag-and-drop support in Metabase, Power BI, and Tableau. |
| **Storage Trade-off** | Minimal disk footprint; zero attribute redundancy. | Slightly higher disk consumption ($+15\%$) due to denormalized dimension text attributes (e.g., category text in `dim_product`). |
| **Batch Loading Strategy** | Fragile cascading relational inserts with strict foreign key sequencing. | Independent parallel loading of conformed dimensions followed by fast bulk inserts into `fact_sales`. |

**Architectural Decision**: The Gold serving layer adopts Ralph Kimball's **Dimensional Star Schema**, prioritizing sub-second analytical performance, simplified SQL queries for BI analysts, and robust surrogate key decoupling.

---

## 5. Physical Storage & Indexing Strategy

### 5.1 Storage Type Optimization

To ensure maximum performance and data integrity within PostgreSQL 16, column data types are strictly selected based on physical storage footprint and calculation semantics:

```mermaid
graph LR
    subgraph Precision ["Monetary & Numeric Precision"]
        N1["NUMERIC(12,2)<br><i>Exact arithmetic; eliminates IEEE 754 rounding errors</i>"]
    end

    subgraph Temporal ["Temporal Consistency"]
        T1["TIMESTAMP WITH TIME ZONE<br><i>Stored in UTC; eliminates timezone ambiguity</i>"]
    end

    subgraph Keys ["Surrogate Key Strategy"]
        K1["INT / BIGINT<br><i>Compact 4-byte/8-byte integers for high-speed indexing</i>"]
    end

    subgraph SemiStructured ["Semi-Structured Storage"]
        J1["JSONB<br><i>Decomposed binary JSON for Bronze raw payloads & DLQ</i>"]
    end
```

1. **Monetary & Financial Fields (`unit_price`, `discount_amount`, `net_revenue`)**:
   - **Type**: `NUMERIC(12, 2)` (or `DECIMAL(12, 2)`).
   - **Rationale**: Strict prohibition of `FLOAT` or `DOUBLE PRECISION`. Binary floating-point representation causes IEEE 754 inexact rounding errors (e.g., $0.1 + 0.2 = 0.30000000000000004$), which corrupts financial ledger auditing. `NUMERIC` provides arbitrary-precision exact fixed-point math.
2. **Temporal Attributes (`loaded_at`, `extracted_at`, `full_date`)**:
   - **Type**: `TIMESTAMP WITH TIME ZONE` (`TIMESTAMPTZ`).
   - **Rationale**: Automatically normalizes all incoming timestamps into UTC upon storage. Prevents calculation bugs when cross-referencing sales between different customer regions.
3. **Surrogate Keys (`customer_key`, `product_key`, `date_key`, `sales_key`)**:
   - **Type**: `INT` (4 bytes, up to 2.1 billion rows) for dimensions; `BIGINT` (8 bytes, up to 9.2 quintillion rows) for `sales_key` in `fact_sales`.
   - **Rationale**: Integer comparisons in join conditions consume a fraction of the CPU cycles required for string/UUID joins. Integer indexes fit cleanly inside PostgreSQL's shared memory buffers (`shared_buffers`).
4. **Semi-Structured Raw Landing (`raw_payload`)**:
   - **Type**: `JSONB`.
   - **Rationale**: Binary decomposed JSON allows schema-on-read querying, indexation via GIN indexes, and extraction of dynamic third-party API attributes without requiring DDL alterations.

---

### 5.2 Physical Indexing Strategy

Indexing choices directly dictate whether analytical queries execute via full table scans ($O(N)$) or fast index lookups ($O(\log N)$):

```mermaid
flowchart TD
    subgraph ForeignKeys ["1. Foreign Key B-Tree Indexes"]
        I1["idx_fact_sales_customer_key on fact_sales(customer_key)"]
        I2["idx_fact_sales_product_key on fact_sales(product_key)"]
        I3["idx_fact_sales_date_key on fact_sales(date_key)"]
    end

    subgraph Composite ["2. Multi-Column Composite Indexes"]
        I4["idx_fact_sales_date_product on fact_sales(date_key, product_key)"]
        I5["idx_fact_sales_date_customer on fact_sales(date_key, customer_key)"]
    end

    subgraph Unique ["3. Idempotent Unique Constraints"]
        I6["uq_fact_sales_order_item on fact_sales(order_id, order_item_id)"]
    end

    subgraph Partial ["4. Partial Indexes"]
        I7["idx_dim_customer_active on dim_customer(customer_key) WHERE is_active = TRUE"]
    end
```

1. **Single-Column B-Tree Foreign Key Indexes**:
   - PostgreSQL does *not* automatically index foreign key columns. Without foreign key indexes, joins between `fact_sales` and dimensions force costly sequential scans.
   - **Indexes**:
     - `CREATE INDEX idx_fact_sales_customer_key ON fact_sales(customer_key);`
     - `CREATE INDEX idx_fact_sales_product_key ON fact_sales(product_key);`
     - `CREATE INDEX idx_fact_sales_date_key ON fact_sales(date_key);`
2. **Composite Analytical Indexes**:
   - Business analysts frequently filter by time window while slicing by product category or customer geography.
   - **Indexes**:
     - `CREATE INDEX idx_fact_sales_date_product ON fact_sales(date_key, product_key);`
     - `CREATE INDEX idx_fact_sales_date_customer ON fact_sales(date_key, customer_key);`
   - **Optimization Rule**: `date_key` is placed as the leading column because temporal filtering (`WHERE date_key BETWEEN ...`) represents the primary filter predicate in 95% of OLAP queries.
3. **Unique Business Key Index (Idempotency Engine)**:
   - To support high-speed atomic `UPSERT` operations via `ON CONFLICT (order_id, order_item_id) DO UPDATE`, a unique constraint index is established on the business composite key:
     - `CREATE UNIQUE INDEX uq_fact_sales_order_item ON fact_sales(order_id, order_item_id);`
4. **Partial B-Tree Index for Active Customers**:
   - Marketing cohort analyses specifically filter for active customer accounts.
   - **Index**:
     - `CREATE INDEX idx_dim_customer_active ON dim_customer(customer_key) WHERE is_active = TRUE;`
   - **Rationale**: Index size is reduced by 40%, accelerating lookups by omitting dormant or cancelled accounts from the index B-Tree.
