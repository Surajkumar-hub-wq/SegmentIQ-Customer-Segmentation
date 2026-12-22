-- SQLite warehouse: monthly revenue, month-over-month growth and cumulative sales.
WITH monthly AS (
 SELECT substr(date,1,7) AS month, SUM(amount) AS revenue,
 COUNT(DISTINCT customer_id) AS active_customers
 FROM fact_sales GROUP BY 1
), comparison AS (
 SELECT *, LAG(revenue) OVER (ORDER BY month) AS previous_observed_month,
 SUM(revenue) OVER (ORDER BY month ROWS UNBOUNDED PRECEDING) AS cumulative_revenue
 FROM monthly
)
SELECT *, 100.0*(revenue-previous_observed_month)/NULLIF(previous_observed_month,0) AS growth_pct
FROM comparison ORDER BY month;
