# SegmentIQ — Customer Intelligence

A customer segmentation and decision-support dashboard for a retail analytics portfolio, built with JavaScript, HTML, CSS, Canvas and SQL. It computes results from transactions rather than showing static charts.

## Live dashboard

[Open SegmentIQ — Customer Intelligence](https://segmentiq-suraj-customer-analytics.cocoaaloha512.chatgpt.site)

The live dashboard is publicly accessible without signing in. Explore the synthetic demo data, change filters, and inspect customer segments directly in your browser.

## Quick start

Requires Node.js 20+ for tests and Python 3 for a local static server.

```bash
npm test
npm run serve
```

Open http://localhost:8080. No package installation or API key is needed.

## Features
- Historical sales, customer counts, order counts, repeat rate and average order value.
- RFM scoring with tie-aware 1–5 percentiles and six interpretable segments.
- K-means on log-transformed, standardized RFM features, selectable cluster count and sampled silhouette.
- Date and regional filters, chart views, customer search, detail and CSV exports.
- Campaign what-if planner; data import and transparent quality diagnostics.
- Seeded synthetic sample: 1,200 customers, 6,704 transaction rows.
- SQLite reference RFM query: `sql/rfm.sql`.

## CSV data contract
Required headers: `customer_id,order_id,date,amount` (alternatively quantity and unit_price).
Optional headers: region, category. ISO dates (YYYY-MM-DD) recommended. Positive sales only; invalid and nonpositive rows are reported and excluded. Customer frequency counts distinct orders; line amounts are summed. A dataset may be uploaded in Data Studio. The browser processes imports locally and forgets them when reloaded. Currency switches formatting only, not exchange rates.

## Architecture
`dist/core.mjs` implements parsing, preprocessing, customer aggregation, models, segment metrics, and safe CSV serialization. `dist/app.mjs` orchestrates views, interactive filters and charts; `dist/style.css` styles the dashboard. `tests/core.test.mjs` verifies analytical correctness and key edge cases. `data/sample_transactions.csv` is reproducible synthetic data.

## SQL reference
Use SQLite (3.25+) or the Python standard library to import the CSV into a table called `transactions` with column names as headers, then execute `sql/rfm.sql`. The query reproduces RFM scoring on the complete unfiltered dataset using CTEs, aggregates and window functions.

## Responsible use and limitations
Synthetic demonstration only; no claimed business impact. Uploaded data stays in browser memory; no live database, account authentication or persistence is implemented. K-means is descriptive, not a churn or conversion predictor. Campaign estimates depend on user assumptions and are not profit forecasts. Date and region changes recalculate relative scores. Refunds and returns are excluded, so sales figures represent gross positive sales, not net revenue. Large datasets are bounded by the browser's memory. 
