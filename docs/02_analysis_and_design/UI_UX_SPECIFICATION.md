# UI/UX Design & Dashboard Specification

**Program**: Digital Egypt Pioneers Initiative (DEPI) — Data Engineering Track  
**Project**: E-Commerce Data Integration & Analytics Pipeline  
**Document**: Analytical Dashboard Wireframes, Information Hierarchy & UI/UX Standards  
**Milestone**: Milestone 2 — System Analysis & Design (Target: 06 November 2026)  
**Primary Architect**: Analytics & BI Engineer (`@analytics-engineer`)  
**Status**: APPROVED / PRODUCTION BASELINE  

---

## 1. Executive Summary & Design Principles

While the core of this capstone is data platform engineering, data value is unlocked only when delivered effectively to decision-makers. This document establishes the UI/UX specifications for the downstream Business Intelligence and Analytical Reporting interface (served via Metabase, Power BI, or web dashboard).

### 1.1 Core Design Pillars
1. **At-a-Glance Executive Scannability**: High-level financial KPIs (Net Revenue, GMV, AOV) must be immediately visible without scrolling.
2. **Action-Oriented Visual Cues**: Color-coded thresholds highlight abnormal shifts (e.g. margin drop $> 10\%$, SLA delay, price drift).
3. **Accessibility & WCAG 2.1 Compliance**: High contrast ratios ($\ge 4.5:1$), colorblind-safe palettes, and clear typographic hierarchy.

---

## 2. Dashboard Wireframes & Layout Mockups

### 2.1 Screen 1: Executive Sales & Revenue Overview

```text
+---------------------------------------------------------------------------------------------------------+
| [LOGO] E-COMMERCE EXECUTIVE ANALYTICS PORTAL              [Filter: Last 30 Days v] [Store: All v] [PDF] |
+---------------------------------------------------------------------------------------------------------+
|                                                                                                         |
|  +--------------------+  +--------------------+  +--------------------+  +--------------------+         |
|  | NET REVENUE        |  | GROSS MDSE VALUE   |  | AVERAGE ORDER VAL  |  | TOTAL ORDERS       |         |
|  | $1,428,950.00      |  | $1,610,200.00      |  | $84.50             |  | 16,910             |         |
|  | [▲ +12.4% vs LM]   |  | [▲ +14.1% vs LM]   |  | [▲ +3.2% vs LM]    |  | [▲ +8.9% vs LM]    |         |
|  +--------------------+  +--------------------+  +--------------------+  +--------------------+         |
|                                                                                                         |
|  +-------------------------------------------------------------------+  +----------------------------+  |
|  | DAILY NET REVENUE & ORDER VOLUME TREND (OCTOBER 2026)             |  | PAYMENT METHOD SHARE       |  |
|  | $k                                                                |  |                            |  |
|  | 60 |                 *---*                                        |  |   [###] Credit Card (62%)  |  |
|  | 50 |           *---*       *                                      |  |   [===] Cash on Del (24%)  |  |
|  | 40 |     *---*               *---*                                |  |   [***] PayPal      (14%)  |  |
|  | 30 | *--*                         *---*                           |  |                            |  |
|  | 20 |                                   *                          |  | Total Volume: 16,910       |  |
|  |    +----------------------------------------                      |  | Settlement Latency: < 24h  |  |
|  |      01   05   09   13   17   21   25   29                        |  |                            |  |
|  +-------------------------------------------------------------------+  +----------------------------+  |
|                                                                                                         |
|  +---------------------------------------------------------------------------------------------------+  |
|  | REGIONAL PERFORMANCE BREAKDOWN (EGYPT GOVERNORATES)                                               |  |
|  | Territory       Orders      Gross Revenue     Net Revenue       AOV         Return Rate           |  |
|  | Cairo           7,450       $710,200          $645,100          $86.59      1.8% [Normal]         |  |
|  | Giza            4,210       $395,400          $358,000          $85.03      2.1% [Normal]         |  |
|  | Alexandria      3,120       $289,100          $259,850          $83.28      2.4% [Normal]         |  |
|  | Other Delta     2,130       $215,500          $166,000          $77.93      3.1% [Elevated]       |  |
|  +---------------------------------------------------------------------------------------------------+  |
+---------------------------------------------------------------------------------------------------------+
| Pipeline Status: HEALTHY | Last ETL Batch: 2026-10-09 04:12 UTC | Data Freshness: 100% Up to Date       |
+---------------------------------------------------------------------------------------------------------+
```

---

### 2.2 Screen 2: Product & Category Margin Performance

```text
+---------------------------------------------------------------------------------------------------------+
| [LOGO] PRODUCT INTELLIGENCE & MARGIN ANALYTICS           [Category: All v] [Sort: Margin Velocity v]    |
+---------------------------------------------------------------------------------------------------------+
|                                                                                                         |
|  +----------------------------------------------------+  +-------------------------------------------+  |
|  | TOP PERFORMING SKUS BY NET REVENUE                 |  | CATEGORY MARGIN VELOCITY                  |  |
|  | SKU / Title             Category       Net Revenue |  | Category         Gross Margin   Share %   |  |
|  | #1 Men Casual Jacket    Apparel        $142,500    |  | Electronics      44.2% [High]   38.5%     |  |
|  | #2 Pro Gaming Monitor   Electronics    $128,900    |  | Fashion/Apparel  58.1% [Prime]  31.2%     |  |
|  | #3 Wireless Earbuds     Electronics    $114,200    |  | Home & Kitchen   36.8% [Medium] 18.3%     |  |
|  | #4 Stainless Watch      Jewelry        $95,400     |  | Jewelry          62.5% [Prime]  12.0%     |  |
|  +----------------------------------------------------+  +-------------------------------------------+  |
|                                                                                                         |
|  +---------------------------------------------------------------------------------------------------+  |
|  | VENDOR CATALOG VS. SCRAPED MARKETPLACE PRICE VARIANCE TRACKER                                     |  |
|  | Product ID   Title                    Catalog Price   Market Scraped   Variance    Alert Status   |  |
|  | SKU-1049     Ultra HD Smart TV 55"    $450.00         $415.00          -$35.00     [PRICE BEAT]   |  |
|  | SKU-2081     Noise Cancelling Headset $89.00          $99.00           +$10.00     [PREMIUM OK]   |  |
|  | SKU-3402     Running Shoes V2         $65.00          $48.00           -$17.00     [MARGIN RISK]  |  |
|  | SKU-4911     Mechanical Keyboard      $72.00          $71.50           -$0.50      [PARITY]       |  |
|  +---------------------------------------------------------------------------------------------------+  |
+---------------------------------------------------------------------------------------------------------+
```

---

### 2.3 Screen 3: Customer Cohorts & Retention View

```text
+---------------------------------------------------------------------------------------------------------+
| [LOGO] CUSTOMER LIFECYCLE & RETENTION COHORTS             [Cohort Window: 90 Days v] [Segment: All v]   |
+---------------------------------------------------------------------------------------------------------+
|                                                                                                         |
|  +--------------------+  +--------------------+  +--------------------+  +--------------------+         |
|  | UNIQUE CUSTOMERS   |  | REPEAT BUYER RATE  |  | AVG PURCHASE FREQ  |  | CHURN RISK ACCOUNTS|         |
|  | 42,850             |  | 32.4%              |  | 2.8 Orders / Cust  |  | 412 Accounts       |         |
|  | [▲ +4.1% MoM]      |  | [Target: >= 28.0%] |  | [▲ +0.3 Orders]    |  | [Needs Campaign]   |         |
|  +--------------------+  +--------------------+  +--------------------+  +--------------------+         |
|                                                                                                         |
|  +---------------------------------------------------------------------------------------------------+  |
|  | 90-DAY RETENTION COHORT MATRIX (PURCHASE MONTH -> MONTHS LATER)                                   |  |
|  | Cohort Month   Customers    M0       M1       M2       M3       M4       M5       Status         |  |
|  | 2026-05        6,200        100%     28.4%    22.1%    19.8%    18.2%    17.5%    [Matured]      |  |
|  | 2026-06        6,850        100%     30.1%    24.2%    21.0%    19.4%    --       [Active]       |  |
|  | 2026-07        7,400        100%     31.5%    25.8%    22.4%    --       --       [Active]       |  |
|  | 2026-08        8,100        100%     33.2%    27.1%    --       --       --       [High Loyalty] |  |
|  | 2026-09        8,950        100%     34.8%    --       --       --       --       [Top Cohort]   |  |
|  +---------------------------------------------------------------------------------------------------+  |
+---------------------------------------------------------------------------------------------------------+
```

---

## 3. UI/UX Guidelines & Accessibility Standards

```mermaid
graph LR
    subgraph Palette ["Design System Tokens"]
        C1["Primary Navy: #0F172A<br><i>Deep background & headers</i>"]
        C2["Card Surface: #1E293B<br><i>Elevated contrast</i>"]
        C3["Success Green: #10B981<br><i>Positive KPIs & pass rates</i>"]
        C4["Warning Amber: #F59E0B<br><i>Price variances & alerts</i>"]
        C5["Danger Red: #EF4444<br><i>DLQ spikes & failures</i>"]
    end

    subgraph Typography ["Typography Hierarchy"]
        T1["Font Family: Inter / Roboto"]
        T2["H1 Title: 24px Bold"]
        T3["Metric Card: 32px Semibold"]
        T4["Body Text: 14px Regular"]
    end
```

### 3.1 Color Palette & Semantic Meaning

| Color Token | Hex Code | Semantic Role | Contrast Ratio vs Background |
| :--- | :--- | :--- | :--- |
| **Slate Navy** | `#0F172A` | Primary canvas background (Dark Mode) | N/A (Canvas) |
| **Card Surface** | `#1E293B` | Metric containers, data table panels | $1.3:1$ vs canvas |
| **Text Primary** | `#F8FAFC` | Main headings, KPI values, primary table rows | $13.5:1$ (**AAA**) |
| **Text Muted** | `#94A3B8` | Subtitles, labels, axis descriptors | $6.2:1$ (**AA**) |
| **Emerald Success**| `#10B981` | Revenue growth, data quality pass rate $\ge 99.5\%$ | $4.8:1$ (**AA**) |
| **Amber Warning** | `#F59E0B` | Scraped price variance, quarantine rate $> 1.0\%$ | $4.5:1$ (**AA**) |
| **Rose Danger** | `#EF4444` | Pipeline failure, critical margin loss, SLA miss | $5.1:1$ (**AA**) |

### 3.2 Typography Standards
- **Font Stack**: `Inter`, `-apple-system`, `BlinkMacSystemFont`, `"Segoe UI"`, `Roboto`, `sans-serif`.
- **Numeric Font Feature**: `font-variant-numeric: tabular-nums;` enforces monospaced numbers across financial tables to prevent column jittering during live re-renders.

### 3.3 Layout & Grid System
- **12-Column Responsive Grid**: Metric summary cards occupy 3 columns each ($3 \times 4 = 12$); charts occupy 8 columns; breakdown cards occupy 4 columns.
- **Card Padding**: Standardized $24\text{px}$ inner padding with $8\text{px}$ border radius (`rounded-lg`) and subtle drop shadow.

### 3.4 Accessibility (WCAG 2.1 AA Compliance)
- **Non-Color Dependence**: Every metric indicating status or trend supplements color with explicit textual or symbolic tags (e.g., `[▲ +12.4%]`, `[PRICE BEAT]`, `[MARGIN RISK]`).
- **Keyboard Navigability**: Interactive filter elements maintain visible `$2\text{px}$` focus rings with keyboard focus traversal order.
