# SegmentIQ — Customer Intelligence & Predictive Analytics

**An end-to-end customer analytics portfolio project by Suraj Kumar.**

Turn transaction-level sales data into interpretable customer segments, retention insights and actionable campaign scenarios. SegmentIQ combines a Streamlit dashboard, Python machine learning and separate SQL/ETL workflows.

[**Launch interactive dashboard ↗**](https://segmentiq-customer-segmentation-yu55.onrender.com/) · [Browse source code](https://github.com/Surajkumar-hub-wq/SegmentIQ-Customer-Segmentation) · [Python test history](https://github.com/Surajkumar-hub-wq/SegmentIQ-Customer-Segmentation/actions)

![Python tests](https://github.com/Surajkumar-hub-wq/SegmentIQ-Customer-Segmentation/actions/workflows/test.yml/badge.svg)

**Stack:** Python · Pandas · NumPy · scikit-learn · Streamlit · SQL · SQLite · Docker

## Business problem

Retail and e-commerce teams need to understand which customers drive sales, which are becoming inactive, and where to prioritize marketing experiments. SegmentIQ transforms transactions into customer-level profiles so analysts can investigate these questions without manually constructing spreadsheets.

## Demo at a glance

The public Render dashboard includes a **synthetic dataset** of 1,200 customers and 6,704 transaction rows. The default RFM overview and Data studio were checked on the hosted dashboard on 22 December 2026.

| Metric | Synthetic demo result |
| --- | ---: |
| Customers | 1,200 |
| Valid transaction rows | 6,704 |
| Gross positive sales | ₹10,062,351.58 |
| Average order value (rounded) | ₹1,501 |
| Repeat purchase rate | 94.3% |

In the default RFM view, 267 Champions generate approximately 50.9% of gross sales, while 179 At risk customers represent a useful audience for a win-back experiment. These are illustrative findings from synthetic data, not actual client revenue, campaign outcomes or business impact.

### Try the dashboard

1. Open the [live demo](https://segmentiq-customer-segmentation-yu55.onrender.com/) and start with **Overview**.
2. Inspect the business KPIs, segment distribution and revenue trend. Explore date and region controls.
3. Switch to **Segments**, then select RFM scoring or K-means clustering.
4. Use **Customer explorer** to inspect customer histories and export filtered profiles.
5. Explore **Retention**, **ML laboratory** and **Predictive analytics** for cohort, clustering and temporal prediction workflows.
6. In **Data studio**, download the included sample CSV or upload your own anonymized dataset.

The hosted app may take a little time to respond after inactivity.

## Product capabilities

| Workspace | Implementation |
| --- | --- |
| Overview | Customer count, gross sales, AOV, repeat rate, revenue trends and segment comparison |
| Segments | Six rule-based RFM segments or configurable K-means clusters; suggested actions |
| Customer explorer | Search, sorting, customer drill-down and CSV export |
| Campaign planner | Editable conversion, order value and contact-cost assumptions for what-if analysis |
| Data studio | CSV validation, quality report, sample data and exports |
| Retention | Monthly first-observed purchase cohorts |
| ML laboratory | K-means, hierarchical clustering and DBSCAN comparison; silhouette, coverage, inertia and PCA |
| Predictive analytics | 30/60/90-day inactivity classification and future gross-sales estimation using random forests |
| Methodology | Scoring, transformation and interpretation notes |

## Architecture

```mermaid
flowchart LR
    A[Transaction CSV] --> B[Validation and normalization]
    B --> C[Customer RFM aggregation]
    C --> D[RFM scoring or K-means]
    D --> E[Streamlit analytics]
    B --> F[Cohort and temporal analytics]
    F --> E
    E --> G[CSV exports]
    A --> H[Separate batch ETL]
    H --> I[SQLite warehouse]
    I --> J[SQL KPI queries]
```

The live app reads CSV data directly. The SQLite warehouse is a separate CLI workflow, not the storage backend for the dashboard.

### Methods

- **RFM:** recency is days since last purchase relative to the selected end date plus one day; frequency counts distinct orders; monetary value sums positive sales. Tie-aware percentile scores drive six interpretable segment rules.
- **Clustering:** log-transform and standardize RFM features, then fit reproducible K-means. The ML laboratory compares additional algorithms and provides diagnostic metrics and PCA.
- **Prediction:** construct chronological customer snapshots and evaluate random forest classification/regression on a later holdout. Report ROC AUC, average precision and revenue MAE versus a median baseline. Predictions require sufficient historical and outcome coverage.
- **Engineering:** transactional SQLite ingestion with SHA-256 batch replay protection, indexed customer/date queries and SQL CTEs/window functions.

## Run locally

Python 3.12 recommended. From the repository root:

```bash
git clone https://github.com/Surajkumar-hub-wq/SegmentIQ-Customer-Segmentation.git
cd SegmentIQ-Customer-Segmentation
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

Open the local URL printed by Streamlit (typically http://localhost:8501).

### Data contract

Required columns: `customer_id`, `order_id`, `date`, and `amount` (or `quantity` + `unit_price`). Optional: `region`, `category`. Use ISO dates and anonymized data.

### SQL and ETL

```bash
python etl.py data/sample_transactions.csv --database segmentiq.db
```

Run [sql/advanced_kpis.sql](sql/advanced_kpis.sql) against the generated SQLite database for monthly revenue, previous-observed-month growth and cumulative sales. [sql/rfm.sql](sql/rfm.sql) provides a separate SQL reference query.

### Docker

```bash
docker build -t segmentiq .
docker run --rm -p 8501:8501 segmentiq
```

## Repository guide

| Path | Purpose |
| --- | --- |
| [app.py](app.py) | Streamlit workspace and visualizations |
| [segmentation.py](segmentation.py) | Validation, RFM, clustering and summaries |
| [advanced_analytics.py](advanced_analytics.py) | Retention, model benchmark and forecasting |
| [data/sample_transactions.csv](data/sample_transactions.csv) | Synthetic demo transactions |
| [etl.py](etl.py) · [sql/](sql/) | SQLite batch ingestion and SQL |
| [warehouse/](warehouse/) · [dags/](dags/) · [bi/](bi/) | Optional PostgreSQL, Airflow and DAX integration examples |
| [tests/](tests/) | Unit and Streamlit navigation tests |
| [.github/workflows/test.yml](.github/workflows/test.yml) | GitHub Actions test workflow |
| [Dockerfile](Dockerfile) | Container packaging |

### Optional warehouse and BI extensions

The repository includes a PostgreSQL dimensional schema/loader, an Airflow 3 daily DAG and six Power BI DAX measure definitions. These are implementation examples, not a verified deployed integration. No native Power BI PBIX report is supplied.

Install `requirements-warehouse.txt`, configure `DATABASE_URL` and run `python -m warehouse.load_postgres data/sample_transactions.csv`. For Airflow, mount the repository on workers, install the warehouse dependencies, configure `DATABASE_URL` and `SEGMENTIQ_SOURCE`; the DAG schedules daily at 02:00 UTC.

## Testing and verification

```bash
python -m unittest discover -s tests -v
```

Tests cover sample reconciliation, data quality, distinct orders, RFM and K-means, CSV formula escaping, core dashboard navigation, cohort calculation and temporal feature/label separation. GitHub Actions runs the suite on pushes and pull requests. Review the test badge and [workflow history](https://github.com/Surajkumar-hub-wq/SegmentIQ-Customer-Segmentation/actions) for the latest status.

### Reproducible temporal benchmark (synthetic sample)

The repository's `predict()` function was executed locally against the 6,704 packaged transactions using pandas 2.2.3 and scikit-learn 1.8.0. Training and test snapshots are separated chronologically; the same fictional customers can appear in both. The simulated dataset ends on 24 December 2026 (a generated date, not a real event date).

| Horizon | Holdout customers | ROC AUC | Average precision | Inactive prevalence | Revenue MAE (INR) | Median baseline MAE (INR) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 30 days | 1,197 | 0.848 | 0.964 | 82.7% | 739.38 | 440.17 |
| 60 days | 1,182 | 0.799 | 0.861 | 59.1% | 1,392.69 | 1,695.00 |
| 90 days | 1,156 | 0.685 | 0.669 | 41.8% | 2,251.33 | 2,781.87 |

The 60- and 90-day revenue models improved on the median baseline on this holdout; the 30-day model did not. The high 30-day inactivity prevalence matters when interpreting average precision. These are point estimates on one synthetic dataset, not real-world effectiveness, causal lift or a production validation.

Reproduce from the repository root:

```python
import pandas as pd
from advanced_analytics import predict

transactions = pd.read_csv("data/sample_transactions.csv", parse_dates=["date"])
for horizon in (30, 60, 90):
    metrics, _ = predict(transactions, horizon)
    print(horizon, metrics)
```

## Real-world validation: UCI Online Retail

The same RFM and temporal random-forest engine was evaluated on the public [Online Retail dataset](https://archive.ics.uci.edu/dataset/352/online%2Bretail) (Chen, 2015; DOI [10.24432/C5BW33](https://doi.org/10.24432/C5BW33), CC BY 4.0). This is an independent real UK retailer dataset, not the live demo or client work.

- 541,909 original invoice lines; 397,267 valid positive purchase lines from 4,337 identified customers, 18,491 distinct customer-order combinations.
- Excluded cancellations, nonpositive quantity/price, missing/invalid customer or transaction information, and the final potentially incomplete day. Exact duplicate lines are retained because no unique line ID is provided.
- Gross positive sales £8,727,058.62; repeat purchase rate 65.55%; K-means (k=4) sample silhouette 0.336.
- Observed period 2010-12-01 to 2011-12-08; GBP throughout this offline benchmark.

| Days | Holdout customers | ROC AUC | Average precision | Inactive prevalence | Revenue MAE | Median baseline MAE |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 30 | 4,067 | 0.707 | 0.793 | 65.9% | £253.85 | £265.05 |
| 60 | 3,721 | 0.720 | 0.689 | 51.9% | £440.69 | £506.66 |
| 90 | 3,370 | 0.720 | 0.600 | 43.1% | £625.30 | £791.98 |

Revenue MAE beats the training median baseline at all three horizons. Inactivity discrimination is moderate, not near-perfect; customers may overlap across train/test dates. A single historical retailer and one temporal holdout per horizon cannot establish broad generalization or causal marketing impact. No model was deployed on this external dataset. The Streamlit demo remains synthetic.

Reproduce: `pip install -r requirements.txt openpyxl==3.1.5`, then `python benchmark_online_retail.py`. Source download is ~23 MB. See [successful CI run](https://github.com/Surajkumar-hub-wq/SegmentIQ-Customer-Segmentation/actions/runs/51249608738), [recorded JSON](docs/online-retail-benchmark.json), and the [benchmark script](benchmark_online_retail.py). Original dataset attribution: Daqing Chen (2015), UCI Machine Learning Repository, CC BY 4.0.

## Limitations and responsible use

- The synthetic dashboard and separate historical UCI validation demonstrate the workflow; neither establishes real-world causal business impact or production effectiveness.
- Returns and nonpositive amounts are excluded; sales are gross positive values in INR, not net revenue or profit.
- RFM scores are relative to filtered data, and cohorts reflect first observed purchase, not necessarily first lifetime purchase.
- Inactivity means no purchase within the forecast horizon, not permanent churn. Forecast gross sales are not customer lifetime value. Campaign scenarios use assumptions, not trained conversion predictions.
- Uploaded CSV data is sent to the running server for analysis; the app does not persist uploads to a database. Do not upload confidential customer records.
- Batch replay protection prevents loading the identical file twice, not overlapping transactions across distinct files.
- The PostgreSQL, Airflow and Power BI examples require separate runtime configuration and validation.

## Author

**Suraj Kumar** · Applied AI & Data Science portfolio · IIT Jodhpur

[GitHub profile](https://github.com/Surajkumar-hub-wq) · [Live project](https://segmentiq-customer-segmentation-yu55.onrender.com/)
