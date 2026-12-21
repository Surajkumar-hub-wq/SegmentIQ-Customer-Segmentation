-- SQLite: run after importing data/sample_transactions.csv as transactions.
-- Positive sales only; recency is measured at max transaction date + one day.
WITH valid AS (
 SELECT customer_id, order_id, date AS txn_date, CAST(amount AS REAL) AS amount
 FROM transactions
 WHERE customer_id <> '' AND order_id <> '' AND date(date) IS NOT NULL
   AND CAST(amount AS REAL) > 0
), metrics AS (
 SELECT customer_id,
   CAST(julianday((SELECT MAX(txn_date) FROM valid), '+1 day') - julianday(MAX(txn_date)) AS INTEGER) AS recency,
   COUNT(DISTINCT order_id) AS frequency, SUM(amount) AS monetary
 FROM valid GROUP BY customer_id
), ranked AS (
 SELECT *,
   (RANK() OVER (ORDER BY recency)-1+COUNT(*) OVER (PARTITION BY recency)/2.0)/COUNT(*) OVER () AS rp,
   (RANK() OVER (ORDER BY frequency)-1+COUNT(*) OVER (PARTITION BY frequency)/2.0)/COUNT(*) OVER () AS fp,
   (RANK() OVER (ORDER BY monetary)-1+COUNT(*) OVER (PARTITION BY monetary)/2.0)/COUNT(*) OVER () AS mp
 FROM metrics
), scored AS (
 SELECT *, MIN(5,1+CAST((1-rp)*5 AS INTEGER)) AS r,
   MIN(5,1+CAST(fp*5 AS INTEGER)) AS f, MIN(5,1+CAST(mp*5 AS INTEGER)) AS m
 FROM ranked
)
SELECT customer_id,recency,frequency,ROUND(monetary,2) AS monetary,r,f,m,
 CASE WHEN r>=4 AND f>=4 AND m>=4 THEN 'Champions'
 WHEN r>=3 AND f>=4 THEN 'Loyal'
 WHEN r>=4 AND f<=2 THEN 'New'
 WHEN r<=2 AND (f>=3 OR m>=4) THEN 'At risk'
 WHEN r<=2 THEN 'Hibernating'
 ELSE 'Promising' END AS segment
FROM scored ORDER BY monetary DESC;
