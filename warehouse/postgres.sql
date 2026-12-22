CREATE TABLE IF NOT EXISTS dim_customer (customer_id text PRIMARY KEY);
CREATE TABLE IF NOT EXISTS dim_date (sale_date date PRIMARY KEY);
CREATE TABLE IF NOT EXISTS dim_region (region text PRIMARY KEY);
CREATE TABLE IF NOT EXISTS dim_category (category text PRIMARY KEY);
CREATE TABLE IF NOT EXISTS ingestion_batch (digest text PRIMARY KEY, loaded_at timestamptz DEFAULT now());
CREATE TABLE IF NOT EXISTS fact_sales (
 batch text REFERENCES ingestion_batch(digest), line_no bigint,
 customer_id text REFERENCES dim_customer(customer_id),
 sale_date date REFERENCES dim_date(sale_date),
 region text REFERENCES dim_region(region),
 category text REFERENCES dim_category(category),
 order_id text NOT NULL, amount numeric NOT NULL CHECK(amount>0),
 PRIMARY KEY(batch,line_no)
);
CREATE INDEX IF NOT EXISTS fact_customer_date ON fact_sales(customer_id,sale_date);
CREATE OR REPLACE VIEW monthly_kpis AS
SELECT date_trunc('month',sale_date)::date AS month, sum(amount) AS revenue,
 count(DISTINCT customer_id) AS customers,
 count(DISTINCT (customer_id,order_id)) AS orders
FROM fact_sales GROUP BY 1;
