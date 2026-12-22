# SegmentIQ 2.0 — Customer Intelligence & Predictive Analytics

An end-to-end Python analytics project for customer segmentation and decision support. The current source uses **Python, Streamlit, Pandas, NumPy and scikit-learn**. No hand-written JavaScript or frontend build is required.

## Live demo

**Python version:** ready for Streamlit Community Cloud deployment. Run it locally using the steps below. The previous [public dashboard prototype](https://segmentiq-suraj-customer-analytics.cocoaaloha512.chatgpt.site) remains accessible without login while the Python dashboard awaits its own deployment. That prototype is not the Python version.

## Run locally

Python 3.12 recommended. From the repository root:

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

Open the URL Streamlit prints (usually http://localhost:8501).

## What it does

- Validates uploaded CSVs and reports excluded invalid and nonpositive transactions.
- Computes RFM metrics using Pandas and tie-aware 1–5 percentile scoring.
- Fits reproducible scikit-learn K-means with log transformations, standardization and silhouette diagnostics.
- Visualizes revenue trends, customer segments, recency and spend, and repeat rates.
- Provides region/date filters, per-customer drill-down, CSV export and a campaign what-if planner.
- Includes 1,200 synthetic customers with 6,704 transaction rows and a SQL reference implementation.

## Architecture

```
app.py                     # Streamlit UI and interaction
segmentation.py            # Python data validation, RFM, clustering, metrics
data/sample_transactions.csv
sql/rfm.sql                # SQLite reference query
tests/test_segmentation.py # Analytics tests
tests/test_dashboard.py    # Streamlit AppTest UI navigation
.streamlit/config.toml
.github/workflows/test.yml # CI workflow
requirements.txt
```

## Automated testing

```bash
python -m unittest discover -s tests -v
```

## Host Python app

Deploy this repository on a Python-capable host, e.g. Streamlit Community Cloud. Select the main branch and entrypoint `app.py`. Install dependencies from `requirements.txt`. Configure the resulting app's public access and verify it in a signed-out session before sharing its URL.

## Data contract and limitations

CSV requires customer_id, order_id, date and amount (or quantity + unit_price), with optional region and category. Positive sales only; returns/refunds are excluded. Frequency counts distinct orders for each customer and monetary is gross positive sales. All values are interpreted as INR; no FX conversion. Uploaded data is sent to the running Streamlit server for analysis; the app does not save uploads to a database. Use anonymized sample data, not confidential personal/customer information. Clusters are descriptive. Predictive analytics separately estimates inactivity and future gross sales over a fixed horizon, not permanent churn or lifetime value. Campaign estimates use editable assumptions, not trained conversion models, and are not profit forecasts.

Built as a portfolio project by Suraj Kumar.

## Advanced analytics and engineering

- Retention: monthly first-observed-purchase cohorts, with unobserved future cells left blank.
- ML laboratory: K-means elbow diagnostics, hierarchical clustering, DBSCAN, silhouette, coverage and PCA projection.
- Predictive analytics: random forest inactivity classification and gross-sales regression with chronological holdout, ROC AUC, average precision and MAE against a median baseline.
- Batch warehouse: transactional SQLite ingestion, SHA-256 batch replay protection and indexed customer/date queries. Overlapping different files are not deduplicated; use disjoint batches.
- Advanced SQL: CTEs, LAG and cumulative revenue windows.
- Docker packaging and additional unit tests.

```bash
python etl.py data/sample_transactions.csv --database segmentiq.db
docker build -t segmentiq .
docker run --rm -p 8501:8501 segmentiq
```

The SQL file sql/advanced_kpis.sql runs against the SQLite warehouse. The Streamlit app still reads CSV directly; the warehouse is a separate CLI workflow. Optional PostgreSQL loader, Airflow DAG and DAX measure definitions are included; runtime integration and native Power BI report are not verified. Synthetic data remains the default; use an anonymized real dataset for meaningful validation. New features require CI and live deployment verification.

### PostgreSQL and orchestration
Install requirements-warehouse.txt, set DATABASE_URL to your PostgreSQL connection string and run python -m warehouse.load_postgres data/sample_transactions.csv. The loader initializes a dimensional schema and uses atomic batch replay protection. Airflow 3 workers need the repository on PYTHONPATH, warehouse dependencies, DATABASE_URL and SEGMENTIQ_SOURCE configured. The DAG runs daily at 02:00 UTC. Power BI users can import the warehouse tables and apply bi/measures.dax; no PBIX file is supplied.
