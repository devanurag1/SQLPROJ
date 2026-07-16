-- ==============================================================================
-- SHOPSPHERE E-COMMERCE SQL ANALYTICS PROJECT
-- AUTHOR: Anurag (Medium-Level SQL Student)
-- ROLE: Business Analyst & Product Analyst
-- PURPOSE: Showcase standard & advanced SQL queries on a mock e-commerce database.
-- ==============================================================================

-- ==============================================================================
-- PART 1: BUSINESS ANALYST QUESTIONS
-- ==============================================================================

-- QUESTION 1: Revenue and Monthly Growth Rate
-- Objective: Calculate monthly total revenue, order count, and the Month-over-Month (MoM) growth rate.
-- SQL Concepts: date functions (strftime), aggregations, CASE statements for discounts, CTEs, and LAG window function.
-- Learner Note: I'm using a Common Table Expression (CTE) called 'monthly_sales' to calculate raw monthly totals first,
-- and then using the LAG() window function in the outer query to get the previous month's revenue to calculate the MoM growth percentage.
-- Note: In order_items, net revenue = quantity * unit_price * (1 - discount). We filter for 'Completed' or 'Processing' orders.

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
    -- Get revenue from the previous row (previous month)
    LAG(net_revenue, 1) OVER (ORDER BY sales_month) AS prev_month_revenue,
    -- Calculate MoM growth percentage
    ROUND(
        ((net_revenue - LAG(net_revenue, 1) OVER (ORDER BY sales_month)) / 
        LAG(net_revenue, 1) OVER (ORDER BY sales_month)) * 100.0, 
        2
    ) AS mom_growth_percent
FROM monthly_sales
ORDER BY sales_month;


-- QUESTION 2: Product Category Performance and Profit Margin
-- Objective: Understand which categories bring in the most sales and have the best profit margins.
-- SQL Concepts: Joins (orders -> order_items -> products), multi-column aggregates, profit margin calculations.
-- Learner Note: Profit margin is calculated as (Revenue - Cost) / Revenue. I must sum up the costs of the products sold
-- (quantity * cost) and compare it against net revenue.
-- I will filter by 'Completed' orders because returned or cancelled orders don't count towards realized margins.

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


-- QUESTION 3: Customer Value by Signup Acquisition Channel
-- Objective: Analyze which acquisition channel brings in customers who spend the most on average.
-- SQL Concepts: Joins (users -> orders -> order_items), aggregated ratios, user segmentation.
-- Learner Note: We are calculating the Average Order Value (AOV) per channel, the total spend, and the average customer value.
-- Some channels might have low volume but high-paying customers, which is a key insight for the marketing team.

SELECT 
    u.acquisition_channel,
    COUNT(DISTINCT u.user_id) AS total_signed_up_users,
    COUNT(DISTINCT o.order_id) AS total_orders,
    ROUND(SUM(oi.quantity * oi.unit_price * (1.0 - oi.discount)), 2) AS total_revenue,
    -- Average Order Value = Total revenue / Total orders
    ROUND(
        SUM(oi.quantity * oi.unit_price * (1.0 - oi.discount)) / COUNT(DISTINCT o.order_id), 
        2
    ) AS average_order_value,
    -- Revenue per Sign-up = Total revenue / Total users who signed up
    ROUND(
        SUM(oi.quantity * oi.unit_price * (1.0 - oi.discount)) / COUNT(DISTINCT u.user_id), 
        2
    ) AS revenue_per_signup
FROM users u
LEFT JOIN orders o ON u.user_id = o.user_id AND o.status IN ('Completed', 'Processing')
LEFT JOIN order_items oi ON o.order_id = oi.order_id
GROUP BY 1
ORDER BY revenue_per_signup DESC;


-- QUESTION 4: Pareto Analysis (High-Value Customers)
-- Objective: Check if the top 10% of customers generate a disproportionate amount of revenue.
-- SQL Concepts: Window functions (NTILE), Subqueries, Running Totals.
-- Learner Note: NTILE(10) splits all customers who made a purchase into 10 buckets based on their total spend.
-- Bucket 10 will contain the top 10% highest-spending users. We then summarize sales for each bucket to see the split.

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


-- QUESTION 5: Regional Sales Analysis
-- Objective: Determine which countries have the most users and generate the highest sales volume.
-- SQL Concepts: LEFT JOINs, SUM/COUNT aggregates, sorting.
-- Learner Note: We use LEFT JOIN so we don't ignore countries with zero orders, although in our generated data,
-- most countries have transactions. We'll sort by total revenue.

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


-- ==============================================================================
-- PART 2: PRODUCT ANALYST QUESTIONS
-- ==============================================================================

-- QUESTION 6: Session-to-Purchase Conversion Funnel by Device
-- Objective: Calculate the conversion funnel metrics (Total Sessions -> Cart Adds -> Purchases) and rate by device.
-- SQL Concepts: Conditional aggregates, CASE WHEN statements, ratio computation.
-- Learner Note: We look at the web_sessions table. A session has added_to_cart=1 if they added items to their cart,
-- and purchased=1 if they bought items. We divide cart adds by total sessions to get cart add rate, and purchases
-- by total sessions to get session conversion rate.

SELECT 
    device,
    COUNT(session_id) AS total_sessions,
    SUM(added_to_cart) AS sessions_with_cart_add,
    SUM(purchased) AS sessions_with_purchase,
    -- Cart Add Rate
    ROUND(SUM(added_to_cart) * 100.0 / COUNT(session_id), 2) AS cart_add_rate_percent,
    -- Session-to-Purchase Conversion Rate
    ROUND(SUM(purchased) * 100.0 / COUNT(session_id), 2) AS session_conversion_rate_percent,
    -- Cart Abandonment Rate (of those who added to cart, how many did NOT purchase)
    ROUND(
        (SUM(added_to_cart) - SUM(purchased)) * 100.0 / NULLIF(SUM(added_to_cart), 0), 
        2
    ) AS cart_abandonment_rate_percent
FROM web_sessions
GROUP BY 1
ORDER BY total_sessions DESC;


-- QUESTION 7: User Retention Cohort Analysis
-- Objective: Track user cohorts based on their signup month, and see what percentage of users purchased again in Month 0, 1, and 2.
-- SQL Concepts: Date manipulation, self-joins, conditional aggregation, multi-step CTEs.
-- Learner Note: This is one of the hardest queries I've written!
-- Step 1: Find the signup cohort (month) for every user.
-- Step 2: Join users to their orders to find the difference in months between order date and signup date.
-- Step 3: Pivot this data using CASE statements to count how many users purchased in Month 0, Month 1, and Month 2.

WITH user_cohorts AS (
    -- Get cohort month for each user
    SELECT 
        user_id,
        strftime('%Y-%m', signup_date) AS cohort_month
    FROM users
),
order_months AS (
    -- Get unique months each user made a purchase
    SELECT DISTINCT 
        user_id,
        strftime('%Y-%m', order_date) AS order_month
    FROM orders
    WHERE status IN ('Completed', 'Processing')
),
cohort_sizes AS (
    -- Calculate total users in each cohort
    SELECT 
        cohort_month,
        COUNT(user_id) AS cohort_size
    FROM user_cohorts
    GROUP BY 1
),
retention_raw AS (
    -- Find how many months after signup each purchase occurred
    -- SQLite's date math can be done by parsing dates and calculating month differences.
    -- We can use strftime('%Y', order_month)*12 + strftime('%m', order_month) 
    -- minus strftime('%Y', cohort_month)*12 + strftime('%m', cohort_month)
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
    -- Month 0 (Purchased in the same month as signup)
    COUNT(DISTINCT CASE WHEN rr.months_since_signup = 0 THEN rr.user_id END) AS month_0_active_users,
    ROUND(
        COUNT(DISTINCT CASE WHEN rr.months_since_signup = 0 THEN rr.user_id END) * 100.0 / cs.cohort_size, 
        2
    ) AS month_0_retention_percent,
    
    -- Month 1 (Purchased 1 month after signup)
    COUNT(DISTINCT CASE WHEN rr.months_since_signup = 1 THEN rr.user_id END) AS month_1_active_users,
    ROUND(
        COUNT(DISTINCT CASE WHEN rr.months_since_signup = 1 THEN rr.user_id END) * 100.0 / cs.cohort_size, 
        2
    ) AS month_1_retention_percent,
    
    -- Month 2 (Purchased 2 months after signup)
    COUNT(DISTINCT CASE WHEN rr.months_since_signup = 2 THEN rr.user_id END) AS month_2_active_users,
    ROUND(
        COUNT(DISTINCT CASE WHEN rr.months_since_signup = 2 THEN rr.user_id END) * 100.0 / cs.cohort_size, 
        2
    ) AS month_2_retention_percent
FROM cohort_sizes cs
LEFT JOIN retention_raw rr ON cs.cohort_month = rr.cohort_month
GROUP BY 1, 2
ORDER BY cs.cohort_month;


-- QUESTION 8: Frequently Bought Together (Product Co-purchases)
-- Objective: Identify pairs of products that are most frequently purchased in the same order.
-- SQL Concepts: Self-joins, inequality joins, group by, order by limits.
-- Learner Note: To prevent duplicate pairs (e.g. Product A + Product B and Product B + Product A) and pairing a product with itself,
-- we use the join condition: oi1.product_id < oi2.product_id. This is a very neat trick!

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


-- QUESTION 9: Average Time to First Purchase
-- Objective: Find the average number of days it takes for a user to make their first purchase after signing up.
-- SQL Concepts: Aggregations, MIN() operator, date subtraction using julianday, average function.
-- Learner Note: In SQLite, you can't just subtract dates. You have to convert them to Julian Days using the julianday() function
-- and then subtract. We use MIN(o.order_date) to find only the first order for each user.

WITH user_first_order AS (
    SELECT 
        u.user_id,
        u.signup_date,
        -- Get the earliest order date for this user (only date part)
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


-- QUESTION 10: Customer Churn Risk Analysis
-- Objective: Identify customers who were active (placed at least 2 orders) but have not ordered in the last 60 days.
-- SQL Concepts: Date math, HAVING count filtering, subqueries.
-- Learner Note: Since our dataset spans up to 2026-06-30, we'll treat 2026-06-30 as the "current date" for churn calculations.
-- We look for users whose latest order date is older than 60 days before 2026-06-30.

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
    -- Calculate days since last order relative to the end of the simulation period (2026-06-30)
    CAST(julianday('2026-06-30') - julianday(last_order_date) AS INTEGER) AS days_since_last_order
FROM customer_order_history
WHERE total_orders >= 2 
  AND julianday('2026-06-30') - julianday(last_order_date) > 60
ORDER BY days_since_last_order DESC;
