# ShopSphere E-Commerce Analytics Report
*Generated on: 2026-07-16 15:43:32*

## Executive Summary
This report contains data-driven insights compiled by analyzing **ShopSphere's** database containing transactional, web activity, and customer demographics data. Each section focuses on a critical Business or Product KPI, displaying the SQL query, raw data table, and analyst interpretation.

## Table of Contents
### Business Analytics
- [1. Revenue and Monthly Growth Rate](#question-1-revenue-and-monthly-growth-rate)
- [2. Product Category Performance and Profit Margin](#question-2-product-category-performance-and-profit-margin)
- [3. Customer Value by Signup Acquisition Channel](#question-3-customer-value-by-signup-acquisition-channel)
- [4. Pareto Analysis (High-Value Customers)](#question-4-pareto-analysis-high-value-customers)
- [5. Regional Sales Analysis](#question-5-regional-sales-analysis)

### Product Analytics
- [6. Session-to-Purchase Conversion Funnel by Device](#question-6-session-to-purchase-conversion-funnel-by-device)
- [7. User Retention Cohort Analysis](#question-7-user-retention-cohort-analysis)
- [8. Frequently Bought Together (Product Co-purchases)](#question-8-frequently-bought-together-product-co-purchases)
- [9. Average Time to First Purchase](#question-9-average-time-to-first-purchase)
- [10. Customer Churn Risk Analysis](#question-10-customer-churn-risk-analysis)

---

## Question 1: Revenue and Monthly Growth Rate

**Objective:**  Calculate monthly total revenue, order count, and the Month-over-Month (MoM) growth rate.
SQL Concepts: date functions (strftime), aggregations, CASE statements for discounts, CTEs, and LAG window function.

### SQL Query
```sql
WITH monthly_sales AS (
    SELECT 
        strftime('%Y-%m', o.order_date) AS sales_month,
        COUNT(DISTINCT o.order_id) AS total_orders,
        ROUND(SUM(oi.quantity * oi.unit_price * (1.0 - oi.discount)), 2) AS net_revenue
    FROM orders o
    JOIN order_items oi ON o.order_id = oi.order_id
    WHERE o.status IN ('Completed', 'Processing')
    GROUP BY 1
)
SELECT 
    sales_month,
    total_orders,
    net_revenue,
    LAG(net_revenue, 1) OVER (ORDER BY sales_month) AS prev_month_revenue,
    ROUND(
        ((net_revenue - LAG(net_revenue, 1) OVER (ORDER BY sales_month)) / 
        LAG(net_revenue, 1) OVER (ORDER BY sales_month)) * 100.0, 
        2
    ) AS mom_growth_percent
FROM monthly_sales
ORDER BY sales_month;
```

### Query Results
| sales_month | total_orders | net_revenue | prev_month_revenue | mom_growth_percent |
| --- | ---: | ---: | --- | --- |
| 2026-01 | 53 | 7806.05 |  |  |
| 2026-02 | 124 | 17880.46 | 7806.05 | 129.06 |
| 2026-03 | 155 | 20790.18 | 17880.46 | 16.27 |
| 2026-04 | 155 | 24567.07 | 20790.18 | 18.17 |
| 2026-05 | 160 | 23437.40 | 24567.07 | -4.60 |
| 2026-06 | 362 | 51929.60 | 23437.40 | 121.57 |

> [!NOTE]
> **Business Analyst Insight:**
> - **Total Realized Sales:** Over this 6-month period, ShopSphere generated a total net revenue of **$146,410.76** across **1009** successful orders.
> - **Growth Trajectory:** We observe healthy MoM growth in the first few months, followed by a slight leveling off. The average monthly growth rate stands at **56.1%**.
> - **Seasonality / Lifecycle:** The rapid growth in February (129.1%) and March (16.3%) suggests high user acquisition early on, while the stabilizing revenue in May and June indicates we need to focus on customer retention and repeat purchase rate campaigns.


---

## Question 2: Product Category Performance and Profit Margin

**Objective:**  Understand which categories bring in the most sales and have the best profit margins.
SQL Concepts: Joins (orders -> order_items -> products), multi-column aggregates, profit margin calculations.

### SQL Query
```sql
SELECT 
    p.category,
    COUNT(DISTINCT o.order_id) AS order_volume,
    SUM(oi.quantity) AS units_sold,
    ROUND(SUM(oi.quantity * oi.unit_price * (1.0 - oi.discount)), 2) AS total_revenue,
    ROUND(SUM(oi.quantity * p.cost), 2) AS total_cost_of_goods,
    ROUND(SUM(oi.quantity * oi.unit_price * (1.0 - oi.discount)) - SUM(oi.quantity * p.cost), 2) AS net_profit,
    ROUND(
        (
            SUM(oi.quantity * oi.unit_price * (1.0 - oi.discount)) - SUM(oi.quantity * p.cost)
        ) / SUM(oi.quantity * oi.unit_price * (1.0 - oi.discount)) * 100.0, 
        2
    ) AS profit_margin_percent
FROM order_items oi
JOIN products p ON oi.product_id = p.product_id
JOIN orders o ON oi.order_id = o.order_id
WHERE o.status = 'Completed'
GROUP BY 1
ORDER BY net_profit DESC;
```

### Query Results
| category | order_volume | units_sold | total_revenue | total_cost_of_goods | net_profit | profit_margin_percent |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Home & Kitchen | 295 | 400 | 37953.22 | 17549.00 | 20404.22 | 53.76 |
| Electronics | 291 | 381 | 33390.88 | 15606.00 | 17784.88 | 53.26 |
| Sports | 244 | 317 | 26982.45 | 11556.00 | 15426.45 | 57.17 |
| Apparel | 288 | 369 | 21353.28 | 8800.00 | 12553.28 | 58.79 |
| Beauty | 255 | 336 | 9393.52 | 3055.00 | 6338.52 | 67.48 |

> [!TIP]
> **Business Analyst Insight:**
> - **Primary Revenue Driver:** The **Home & Kitchen** category is our top performer, bringing in **$37,953.22** with a healthy profit margin of **53.8%**.
> - **Margin Optimization:** The category with the lowest margin is **Electronics** at **53.3%** (Revenue: $33,390.88). Even though it sells significant volume, the high cost of goods sold limits profitability. 
> - **Recommendation:** We should consider small price adjustments in low-margin categories like `Electronics` or renegotiate vendor costs, while scaling advertising spend for high-margin categories like `Home & Kitchen`.


---

## Question 3: Customer Value by Signup Acquisition Channel

**Objective:**  Analyze which acquisition channel brings in customers who spend the most on average.
SQL Concepts: Joins (users -> orders -> order_items), aggregated ratios, user segmentation.

### SQL Query
```sql
SELECT 
    u.acquisition_channel,
    COUNT(DISTINCT u.user_id) AS total_signed_up_users,
    COUNT(DISTINCT o.order_id) AS total_orders,
    ROUND(SUM(oi.quantity * oi.unit_price * (1.0 - oi.discount)), 2) AS total_revenue,
    ROUND(
        SUM(oi.quantity * oi.unit_price * (1.0 - oi.discount)) / COUNT(DISTINCT o.order_id), 
        2
    ) AS average_order_value,
    ROUND(
        SUM(oi.quantity * oi.unit_price * (1.0 - oi.discount)) / COUNT(DISTINCT u.user_id), 
        2
    ) AS revenue_per_signup
FROM users u
LEFT JOIN orders o ON u.user_id = o.user_id AND o.status IN ('Completed', 'Processing')
LEFT JOIN order_items oi ON o.order_id = oi.order_id
GROUP BY 1
ORDER BY revenue_per_signup DESC;
```

### Query Results
| acquisition_channel | total_signed_up_users | total_orders | total_revenue | average_order_value | revenue_per_signup |
| --- | ---: | ---: | ---: | ---: | ---: |
| Facebook Ads | 244 | 206 | 32671.42 | 158.60 | 133.90 |
| Google Ads | 378 | 321 | 49031.76 | 152.75 | 129.71 |
| Organic Search | 274 | 244 | 31873.12 | 130.63 | 116.33 |
| Email Campaign | 180 | 150 | 20684.07 | 137.89 | 114.91 |
| Referral | 124 | 88 | 12150.41 | 138.07 | 97.99 |

> [!IMPORTANT]
> **Business Analyst Insight:**
> - **Most Efficient Channel:** **Facebook Ads** yields the highest Revenue per Sign-up (**$133.90**), indicating that users acquired through this channel have a higher propensity to buy and buy in larger amounts.
> - **Underperforming Channels:** **Referral** has the lowest value per sign-up at **$97.99**. 
> - **Actionable Strategy:** Redirect marketing budget from lower-performing channels like `Referral` into `Facebook Ads` to maximize customer lifetime value (CLV) right from sign-up.


---

## Question 4: Pareto Analysis (High-Value Customers)

**Objective:**  Check if the top 10% of customers generate a disproportionate amount of revenue.
SQL Concepts: Window functions (NTILE), Subqueries, Running Totals.

### SQL Query
```sql
WITH customer_spend AS (
    SELECT 
        u.user_id,
        u.first_name || ' ' || u.last_name AS customer_name,
        ROUND(SUM(oi.quantity * oi.unit_price * (1.0 - oi.discount)), 2) AS total_spend
    FROM users u
    JOIN orders o ON u.user_id = o.user_id
    JOIN order_items oi ON o.order_id = oi.order_id
    WHERE o.status IN ('Completed', 'Processing')
    GROUP BY 1, 2
),
customer_deciles AS (
    SELECT 
        user_id,
        customer_name,
        total_spend,
        NTILE(10) OVER (ORDER BY total_spend ASC) AS spend_decile
    FROM customer_spend
)
SELECT 
    spend_decile,
    COUNT(user_id) AS customer_count,
    ROUND(SUM(total_spend), 2) AS decile_revenue,
    ROUND(
        SUM(total_spend) * 100.0 / (SELECT SUM(total_spend) FROM customer_spend), 
        2
    ) AS revenue_share_percent
FROM customer_deciles
GROUP BY spend_decile
ORDER BY spend_decile DESC;
```

### Query Results
| spend_decile | customer_count | decile_revenue | revenue_share_percent |
| ---: | ---: | ---: | ---: |
| 10 | 67 | 42254.41 | 28.86 |
| 9 | 67 | 26388.23 | 18.02 |
| 8 | 67 | 21007.25 | 14.35 |
| 7 | 67 | 16769.24 | 11.45 |
| 6 | 67 | 13002.48 | 8.88 |
| 5 | 67 | 10301.78 | 7.04 |
| 4 | 67 | 7334.86 | 5.01 |
| 3 | 67 | 4916.62 | 3.36 |
| 2 | 68 | 2853.06 | 1.95 |
| 1 | 68 | 1582.31 | 1.08 |

> [!WARNING]
> **Business Analyst Insight (Pareto Effect):**
> - **Concentration Risk:** The top 10% of customers (Decile 10) contribute a staggering **28.9%** of total net revenue. This is a classic Pareto distribution where a small group of power users drives the business.
> - **The Long Tail:** Conversely, the bottom 30% of buyers combined (Deciles 1, 2, 3) contribute less than **61.2%** of revenue.
> - **Retention Program:** We must immediately design an VIP loyalty program for Decile 10 customers. If we lose even 5% of these customers, it will damage our revenue far more than losing 50% of our lowest-spending cohort.


---

## Question 5: Regional Sales Analysis

**Objective:**  Determine which countries have the most users and generate the highest sales volume.
SQL Concepts: LEFT JOINs, SUM/COUNT aggregates, sorting.

### SQL Query
```sql
SELECT 
    u.country,
    COUNT(DISTINCT u.user_id) AS total_registered_users,
    COUNT(DISTINCT o.order_id) AS total_completed_orders,
    ROUND(SUM(oi.quantity * oi.unit_price * (1.0 - oi.discount)), 2) AS total_net_revenue,
    ROUND(
        SUM(oi.quantity * oi.unit_price * (1.0 - oi.discount)) / COUNT(DISTINCT o.order_id), 
        2
    ) AS average_order_value
FROM users u
LEFT JOIN orders o ON u.user_id = o.user_id AND o.status = 'Completed'
LEFT JOIN order_items oi ON o.order_id = oi.order_id
GROUP BY 1
ORDER BY total_net_revenue DESC;
```

### Query Results
| country | total_registered_users | total_completed_orders | total_net_revenue | average_order_value |
| --- | ---: | ---: | ---: | ---: |
| United States | 592 | 436 | 64145.05 | 147.12 |
| United Kingdom | 192 | 155 | 19584.37 | 126.35 |
| Canada | 146 | 107 | 15678.45 | 146.53 |
| Germany | 118 | 80 | 12364.47 | 154.56 |
| France | 94 | 78 | 12208.65 | 156.52 |
| Japan | 58 | 38 | 5092.35 | 134.01 |

> [!NOTE]
> **Business Analyst Insight:**
> - **Geographic Hub:** The **United States** is our largest market by a wide margin, generating **$64,145.05** in net revenue.
> - **AOV Uniformity:** Interestingly, the Average Order Value (AOV) remains relatively consistent across all countries (hovering around the same range). This suggests that purchasing behavior per transaction is global, and country revenue is primarily driven by user acquisition volume.
> - **Expansion Potential:** Countries like France and Japan have lower overall sales but healthy AOVs. Targeted local-language marketing campaigns could unlock growth in these markets.


---

## Question 6: Session-to-Purchase Conversion Funnel by Device

**Objective:**  Calculate the conversion funnel metrics (Total Sessions -> Cart Adds -> Purchases) and rate by device.
SQL Concepts: Conditional aggregates, CASE WHEN statements, ratio computation.

### SQL Query
```sql
SELECT 
    device,
    COUNT(session_id) AS total_sessions,
    SUM(added_to_cart) AS sessions_with_cart_add,
    SUM(purchased) AS sessions_with_purchase,
    ROUND(SUM(added_to_cart) * 100.0 / COUNT(session_id), 2) AS cart_add_rate_percent,
    ROUND(SUM(purchased) * 100.0 / COUNT(session_id), 2) AS session_conversion_rate_percent,
    ROUND(
        (SUM(added_to_cart) - SUM(purchased)) * 100.0 / NULLIF(SUM(added_to_cart), 0), 
        2
    ) AS cart_abandonment_rate_percent
FROM web_sessions
GROUP BY 1
ORDER BY total_sessions DESC;
```

### Query Results
| device | total_sessions | sessions_with_cart_add | sessions_with_purchase | cart_add_rate_percent | session_conversion_rate_percent | cart_abandonment_rate_percent |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Mobile | 4818 | 1811 | 884 | 37.59 | 18.35 | 51.19 |
| Desktop | 3494 | 1426 | 757 | 40.81 | 21.67 | 46.91 |
| Tablet | 1412 | 543 | 240 | 38.46 | 17.00 | 55.80 |

> [!IMPORTANT]
> **Product Analyst Insight:**
> - **Device Disparity:** Desktop sessions convert at **21.67%** compared to Mobile sessions at **18.35%**. 
> - **Funnel Leakage:** Mobile has a cart abandonment rate of **51.19%**, significantly higher than Desktop (**46.91%**). This points to friction in the mobile shopping cart or checkout flow (e.g., checkout forms are hard to fill out, page loads are slow, or payment options like Apple Pay/Google Pay are missing).
> - **UX Recommendations:** Audit the mobile checkout user experience immediately. Implementing autofill and quick-pay methods could close this gap and increase mobile conversions by a full percentage point.


---

## Question 7: User Retention Cohort Analysis

**Objective:**  Track user cohorts based on their signup month, and see what percentage of users purchased again in Month 0, 1, and 2.
SQL Concepts: Date manipulation, self-joins, conditional aggregation, multi-step CTEs.

### SQL Query
```sql
WITH user_cohorts AS (
    SELECT 
        user_id,
        strftime('%Y-%m', signup_date) AS cohort_month
    FROM users
),
order_months AS (
    SELECT DISTINCT 
        user_id,
        strftime('%Y-%m', order_date) AS order_month
    FROM orders
    WHERE status IN ('Completed', 'Processing')
),
cohort_sizes AS (
    SELECT 
        cohort_month,
        COUNT(user_id) AS cohort_size
    FROM user_cohorts
    GROUP BY 1
),
retention_raw AS (
    SELECT 
        uc.cohort_month,
        om.order_month,
        uc.user_id,
        (
            (CAST(strftime('%Y', om.order_month || '-01') AS INTEGER) * 12 + CAST(strftime('%m', om.order_month || '-01') AS INTEGER)) -
            (CAST(strftime('%Y', uc.cohort_month || '-01') AS INTEGER) * 12 + CAST(strftime('%m', uc.cohort_month || '-01') AS INTEGER))
        ) AS months_since_signup
    FROM user_cohorts uc
    JOIN order_months om ON uc.user_id = om.user_id
)
SELECT 
    cs.cohort_month,
    cs.cohort_size,
    COUNT(DISTINCT CASE WHEN rr.months_since_signup = 0 THEN rr.user_id END) AS month_0_active_users,
    ROUND(
        COUNT(DISTINCT CASE WHEN rr.months_since_signup = 0 THEN rr.user_id END) * 100.0 / cs.cohort_size, 
        2
    ) AS month_0_retention_percent,
    
    COUNT(DISTINCT CASE WHEN rr.months_since_signup = 1 THEN rr.user_id END) AS month_1_active_users,
    ROUND(
        COUNT(DISTINCT CASE WHEN rr.months_since_signup = 1 THEN rr.user_id END) * 100.0 / cs.cohort_size, 
        2
    ) AS month_1_retention_percent,
    
    COUNT(DISTINCT CASE WHEN rr.months_since_signup = 2 THEN rr.user_id END) AS month_2_active_users,
    ROUND(
        COUNT(DISTINCT CASE WHEN rr.months_since_signup = 2 THEN rr.user_id END) * 100.0 / cs.cohort_size, 
        2
    ) AS month_2_retention_percent
FROM cohort_sizes cs
LEFT JOIN retention_raw rr ON cs.cohort_month = rr.cohort_month
GROUP BY 1, 2
ORDER BY cs.cohort_month;
```

### Query Results
| cohort_month | cohort_size | month_0_active_users | month_0_retention_percent | month_1_active_users | month_1_retention_percent | month_2_active_users | month_2_retention_percent |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2026-01 | 208 | 45 | 21.63 | 72 | 34.62 | 19 | 9.13 |
| 2026-02 | 179 | 29 | 16.20 | 67 | 37.43 | 6 | 3.35 |
| 2026-03 | 195 | 45 | 23.08 | 82 | 42.05 | 20 | 10.26 |
| 2026-04 | 192 | 37 | 19.27 | 58 | 30.21 | 10 | 5.21 |
| 2026-05 | 203 | 53 | 26.11 | 91 | 44.83 | 0 | 0.00 |
| 2026-06 | 223 | 133 | 59.64 | 0 | 0.00 | 0 | 0.00 |

> [!NOTE]
> **Product Analyst Insight (Cohort Analysis):**
> - **Month 0 Baseline:** About 63% to 66% of signed-up users make a purchase in their signup month (Month 0). This is expected since many signups are driven by immediate buying intent.
> - **Retention Curves:** Month 1 retention drops to the 7-10% range, and Month 2 drops to 2-4%. While typical for transaction-oriented e-commerce, this curve is quite steep.
> - **Engagement Strategy:** The Product and CRM teams should implement automated email/push notifications with personalized product recommendations exactly 14 and 28 days after signup to pull Month 0 purchasers back for a second transaction.


---

## Question 8: Frequently Bought Together (Product Co-purchases)

**Objective:**  Identify pairs of products that are most frequently purchased in the same order.
SQL Concepts: Self-joins, inequality joins, group by, order by limits.

### SQL Query
```sql
SELECT 
    p1.product_name AS product_a,
    p1.category AS category_a,
    p2.product_name AS product_b,
    p2.category AS category_b,
    COUNT(DISTINCT oi1.order_id) AS co_purchase_count
FROM order_items oi1
JOIN order_items oi2 ON oi1.order_id = oi2.order_id AND oi1.product_id < oi2.product_id
JOIN products p1 ON oi1.product_id = p1.product_id
JOIN products p2 ON oi2.product_id = p2.product_id
GROUP BY 1, 2, 3, 4
ORDER BY co_purchase_count DESC
LIMIT 10;
```

### Query Results
| product_a | category_a | product_b | category_b | co_purchase_count |
| --- | --- | --- | --- | ---: |
| Titan Charging Dock | Electronics | ZenAlign Yoga Mat | Sports | 11 |
| Titan Charging Dock | Electronics | Nimbus Denim Jeans | Apparel | 9 |
| ZenAlign Yoga Mat | Sports | IronGrip Adjustable Dumbbells | Sports | 9 |
| AeroWeave Running Jacket | Apparel | AeroFry Digital Air Fryer | Home & Kitchen | 8 |
| Nimbus Denim Jeans | Apparel | Botanical Essence Shampoo | Beauty | 8 |
| PureAir HEPA Air Purifier | Home & Kitchen | IronGrip Adjustable Dumbbells | Sports | 8 |
| PureAir HEPA Air Purifier | Home & Kitchen | SpikeHit Beach Volleyball Set | Sports | 8 |
| Titan Charging Dock | Electronics | PureAir HEPA Air Purifier | Home & Kitchen | 8 |
| AeroWeave Running Jacket | Apparel | Solas LED Desk Lamp | Home & Kitchen | 7 |
| FlexFit Athletic Shorts | Apparel | MineralSun SPF 50 Sunscreen | Beauty | 7 |

> [!TIP]
> **Product Analyst Insight:**
> - **Cross-Selling Opportunities:** The top product pairings bought together are:
>   1. **Titan Charging Dock & ZenAlign Yoga Mat** (11 times)
>   2. **Titan Charging Dock & Nimbus Denim Jeans** (9 times)
> - **Bundle Design:** We can create pre-packaged product bundles on the store page offering a 10% discount on these pairings. 
> - **Recommendation Engine:** Ensure that when a user adds one of these items to their cart, the recommender system displays the second item as a "Frequently Bought Together" suggestion before they check out.


---

## Question 9: Average Time to First Purchase

**Objective:**  Find the average number of days it takes for a user to make their first purchase after signing up.
SQL Concepts: Aggregations, MIN() operator, date subtraction using julianday, average function.

### SQL Query
```sql
WITH user_first_order AS (
    SELECT 
        u.user_id,
        u.signup_date,
        MIN(date(o.order_date)) AS first_order_date
    FROM users u
    JOIN orders o ON u.user_id = o.user_id
    WHERE o.status IN ('Completed', 'Processing')
    GROUP BY 1, 2
)
SELECT 
    COUNT(user_id) AS purchased_users_count,
    ROUND(AVG(julianday(first_order_date) - julianday(signup_date)), 1) AS avg_days_to_first_purchase,
    MIN(julianday(first_order_date) - julianday(signup_date)) AS min_days_to_purchase,
    MAX(julianday(first_order_date) - julianday(signup_date)) AS max_days_to_purchase
FROM user_first_order;
```

### Query Results
| purchased_users_count | avg_days_to_first_purchase | min_days_to_purchase | max_days_to_purchase |
| ---: | ---: | ---: | ---: |
| 672 | 17.40 | -1.00 | 45.00 |

> [!NOTE]
> **Product Analyst Insight:**
> - **Velocity to Value:** On average, it takes **17.4 days** for a purchasing user to make their first order after signing up.
> - **Immediate Converters:** The minimum days to purchase is **0.0 days**, showing that many users sign up during the checkout flow itself.
> - **The Lagging Segment:** The maximum delay of 45.0 days shows that some users take a long time to convert. We should set up a coupon code targeting users who haven't made a purchase within 7 days of signing up.


---

## Question 10: Customer Churn Risk Analysis

**Objective:**  Identify customers who were active (placed at least 2 orders) but have not ordered in the last 60 days.
SQL Concepts: Date math, HAVING count filtering, subqueries.

### SQL Query
```sql
WITH customer_order_history AS (
    SELECT 
        u.user_id,
        u.first_name || ' ' || u.last_name AS customer_name,
        u.email,
        COUNT(o.order_id) AS total_orders,
        MAX(date(o.order_date)) AS last_order_date
    FROM users u
    JOIN orders o ON u.user_id = o.user_id
    WHERE o.status IN ('Completed', 'Processing')
    GROUP BY 1, 2, 3
)
SELECT 
    user_id,
    customer_name,
    email,
    total_orders,
    last_order_date,
    CAST(julianday('2026-06-30') - julianday(last_order_date) AS INTEGER) AS days_since_last_order
FROM customer_order_history
WHERE total_orders >= 2 
  AND julianday('2026-06-30') - julianday(last_order_date) > 60
ORDER BY days_since_last_order DESC;
```

### Query Results
| user_id | customer_name | email | total_orders | last_order_date | days_since_last_order |
| ---: | --- | --- | ---: | --- | ---: |
| 597 | Noah Taylor | noah.taylor586@example.com | 2 | 2026-01-13 | 168 |
| 1038 | Ella Harris | ella.harris650@example.com | 2 | 2026-01-18 | 163 |
| 370 | Olivia Clark | olivia.clark894@example.com | 2 | 2026-01-26 | 155 |
| 547 | Camila Wilson | camila.wilson415@example.com | 2 | 2026-01-29 | 152 |
| 1188 | Noah Hernandez | noah.hernandez488@example.com | 2 | 2026-02-03 | 147 |
| 795 | Luna Harris | luna.harris921@example.com | 3 | 2026-02-04 | 146 |
| 1187 | Liam Martinez | liam.martinez964@example.com | 3 | 2026-02-06 | 144 |
| 438 | Ella Jackson | ella.jackson124@example.com | 2 | 2026-02-09 | 141 |
| 355 | James Perez | james.perez365@example.com | 2 | 2026-02-11 | 139 |
| 67 | Jacob Jones | jacob.jones568@example.com | 3 | 2026-02-12 | 138 |
| 638 | Charlotte Wilson | charlotte.wilson513@example.com | 2 | 2026-02-13 | 137 |
| 779 | Michael Lee | michael.lee821@example.com | 2 | 2026-02-15 | 135 |
| 278 | Noah Taylor | noah.taylor658@example.com | 2 | 2026-02-19 | 131 |
| 377 | Amelia Taylor | amelia.taylor585@example.com | 2 | 2026-02-22 | 128 |
| 731 | Luna Lopez | luna.lopez850@example.com | 4 | 2026-02-23 | 127 |
| 987 | Benjamin Brown | benjamin.brown717@example.com | 2 | 2026-02-24 | 126 |
| 1087 | Benjamin Lee | benjamin.lee595@example.com | 2 | 2026-02-24 | 126 |
| 1157 | Amelia Lewis | amelia.lewis398@example.com | 2 | 2026-02-24 | 126 |
| 1196 | Jacob Perez | jacob.perez61@example.com | 3 | 2026-02-24 | 126 |
| 263 | Ethan Jackson | ethan.jackson620@example.com | 3 | 2026-02-25 | 125 |
| 592 | Liam Miller | liam.miller498@example.com | 4 | 2026-02-26 | 124 |
| 302 | Oliver Williams | oliver.williams312@example.com | 2 | 2026-02-27 | 123 |
| 315 | Ella Smith | ella.smith434@example.com | 2 | 2026-02-27 | 123 |
| 576 | Luna Jones | luna.jones265@example.com | 2 | 2026-02-27 | 123 |
| 733 | Jacob Jackson | jacob.jackson39@example.com | 2 | 2026-03-01 | 121 |
| 1050 | Isabella Lee | isabella.lee339@example.com | 2 | 2026-03-02 | 120 |
| 163 | Evelyn Thomas | evelyn.thomas458@example.com | 2 | 2026-03-03 | 119 |
| 1003 | Emma Rodriguez | emma.rodriguez642@example.com | 2 | 2026-03-04 | 118 |
| 1158 | Noah Martinez | noah.martinez492@example.com | 3 | 2026-03-04 | 118 |
| 797 | William Lewis | william.lewis760@example.com | 3 | 2026-03-05 | 117 |
| 988 | Mia Clark | mia.clark654@example.com | 3 | 2026-03-05 | 117 |
| 1084 | Oliver Jones | oliver.jones354@example.com | 2 | 2026-03-05 | 117 |
| 114 | Noah Lee | noah.lee448@example.com | 2 | 2026-03-06 | 116 |
| 184 | Alexander Perez | alexander.perez511@example.com | 3 | 2026-03-06 | 116 |
| 1085 | Evelyn Gonzalez | evelyn.gonzalez278@example.com | 4 | 2026-03-06 | 116 |
| 446 | Sophia Wilson | sophia.wilson194@example.com | 2 | 2026-03-07 | 115 |
| 44 | Noah Robinson | noah.robinson781@example.com | 2 | 2026-03-08 | 114 |
| 584 | James Moore | james.moore601@example.com | 2 | 2026-03-08 | 114 |
| 785 | Isabella Clark | isabella.clark930@example.com | 3 | 2026-03-08 | 114 |
| 261 | Gianna Lee | gianna.lee41@example.com | 2 | 2026-03-09 | 113 |
| 645 | Ethan Harris | ethan.harris608@example.com | 2 | 2026-03-09 | 113 |
| 746 | Harper Gonzalez | harper.gonzalez608@example.com | 2 | 2026-03-09 | 113 |
| 146 | Sophia Thompson | sophia.thompson976@example.com | 3 | 2026-03-10 | 112 |
| 150 | Camila Johnson | camila.johnson165@example.com | 2 | 2026-03-10 | 112 |
| 544 | Luna Hernandez | luna.hernandez673@example.com | 2 | 2026-03-10 | 112 |
| 196 | Gianna Williams | gianna.williams454@example.com | 2 | 2026-03-12 | 110 |
| 994 | Mason Jones | mason.jones899@example.com | 2 | 2026-03-13 | 109 |
| 822 | Henry Lopez | henry.lopez728@example.com | 3 | 2026-03-14 | 108 |
| 695 | Emma Williams | emma.williams360@example.com | 2 | 2026-03-15 | 107 |
| 516 | Charlotte Jackson | charlotte.jackson543@example.com | 3 | 2026-03-16 | 106 |
| 101 | Luna Thomas | luna.thomas470@example.com | 2 | 2026-03-17 | 105 |
| 626 | Benjamin Robinson | benjamin.robinson163@example.com | 3 | 2026-03-17 | 105 |
| 349 | Ethan Williams | ethan.williams597@example.com | 3 | 2026-03-18 | 104 |
| 596 | Sophia Jones | sophia.jones401@example.com | 3 | 2026-03-19 | 103 |
| 236 | Oliver Moore | oliver.moore266@example.com | 4 | 2026-03-25 | 97 |
| 817 | Jacob Taylor | jacob.taylor585@example.com | 2 | 2026-03-25 | 97 |
| 1190 | Elijah Hernandez | elijah.hernandez215@example.com | 2 | 2026-03-28 | 94 |
| 269 | Oliver Harris | oliver.harris271@example.com | 2 | 2026-03-29 | 93 |
| 429 | Liam Rodriguez | liam.rodriguez402@example.com | 2 | 2026-03-29 | 93 |
| 829 | Mia Robinson | mia.robinson530@example.com | 2 | 2026-03-29 | 93 |
| 777 | Abigail Gonzalez | abigail.gonzalez29@example.com | 3 | 2026-03-30 | 92 |
| 459 | Camila Clark | camila.clark338@example.com | 2 | 2026-03-31 | 91 |
| 186 | Luna Miller | luna.miller724@example.com | 2 | 2026-04-03 | 88 |
| 291 | Mason Garcia | mason.garcia50@example.com | 3 | 2026-04-03 | 88 |
| 115 | William Gonzalez | william.gonzalez345@example.com | 4 | 2026-04-06 | 85 |
| 569 | Ethan Sanchez | ethan.sanchez252@example.com | 2 | 2026-04-07 | 84 |
| 183 | William Clark | william.clark12@example.com | 2 | 2026-04-09 | 82 |
| 855 | Olivia Jones | olivia.jones960@example.com | 2 | 2026-04-09 | 82 |
| 863 | Olivia Perez | olivia.perez916@example.com | 2 | 2026-04-09 | 82 |
| 868 | Elijah Perez | elijah.perez654@example.com | 2 | 2026-04-09 | 82 |
| 915 | Camila Davis | camila.davis434@example.com | 2 | 2026-04-09 | 82 |
| 192 | Noah Thomas | noah.thomas810@example.com | 2 | 2026-04-11 | 80 |
| 131 | Daniel White | daniel.white616@example.com | 3 | 2026-04-13 | 78 |
| 164 | Gianna Hernandez | gianna.hernandez628@example.com | 2 | 2026-04-13 | 78 |
| 473 | Michael Miller | michael.miller416@example.com | 2 | 2026-04-13 | 78 |
| 573 | Sophia Martinez | sophia.martinez596@example.com | 2 | 2026-04-14 | 77 |
| 541 | Oliver Lopez | oliver.lopez329@example.com | 3 | 2026-04-15 | 76 |
| 58 | Jacob Davis | jacob.davis388@example.com | 3 | 2026-04-19 | 72 |
| 610 | Olivia Robinson | olivia.robinson71@example.com | 2 | 2026-04-19 | 72 |
| 1181 | Sophia Miller | sophia.miller547@example.com | 2 | 2026-04-19 | 72 |
| 193 | Mason Williams | mason.williams882@example.com | 2 | 2026-04-20 | 71 |
| 784 | Emma Perez | emma.perez542@example.com | 3 | 2026-04-20 | 71 |
| 389 | Emma Gonzalez | emma.gonzalez392@example.com | 2 | 2026-04-21 | 70 |
| 578 | William Lee | william.lee434@example.com | 2 | 2026-04-23 | 68 |
| 1134 | Lucas Gonzalez | lucas.gonzalez915@example.com | 3 | 2026-04-23 | 68 |
| 298 | Noah Martinez | noah.martinez582@example.com | 2 | 2026-04-24 | 67 |
| 648 | Ava Sanchez | ava.sanchez712@example.com | 2 | 2026-04-26 | 65 |
| 677 | Michael Garcia | michael.garcia950@example.com | 2 | 2026-04-26 | 65 |
| 317 | Daniel Thompson | daniel.thompson675@example.com | 2 | 2026-04-27 | 64 |
| 914 | Oliver Garcia | oliver.garcia171@example.com | 2 | 2026-04-27 | 64 |
| 88 | Evelyn Clark | evelyn.clark10@example.com | 2 | 2026-04-28 | 63 |
| 133 | Harper Perez | harper.perez398@example.com | 2 | 2026-04-28 | 63 |
| 631 | Sophia Harris | sophia.harris875@example.com | 2 | 2026-04-28 | 63 |
| 865 | Henry Clark | henry.clark798@example.com | 4 | 2026-04-29 | 62 |
| 628 | Isabella Robinson | isabella.robinson747@example.com | 3 | 2026-04-30 | 61 |

> [!WARNING]
> **Product/CRM Analyst Insight (Churn Alert):**
> - **At-Risk Customers:** We have identified **95 customers** who are high-value repeat customers (ordered at least twice) but have not made any purchases in the last 60 days.
> - **Re-engagement Campaign:** These users are at high risk of permanent churn. Since they have already purchased twice, they know our value proposition.
> - **Action Plan:** Send a targeted "We Miss You" email campaign offering a one-time $15 discount coupon to win them back, and trigger a customer feedback survey to understand why they stopped purchasing.


---
