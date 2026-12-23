"""Offline benchmark for UCI Online Retail (Chen, 2015), CC BY 4.0."""
import argparse
import hashlib
import io
import json
import urllib.request
import zipfile
from pathlib import Path

import pandas as pd
import sklearn

from segmentation import validate, aggregate, rfm, summary, cluster
from advanced_analytics import predict, snapshot

URL = "https://archive.ics.uci.edu/static/public/352/online+retail.zip"

def run(path=None):
    raw = Path(path).read_bytes() if path else urllib.request.urlopen(URL, timeout=120).read()
    if path and str(path).lower().endswith(".xlsx"):
        workbook = raw
    else:
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            name = next(n for n in z.namelist() if n.lower().endswith(".xlsx"))
            workbook = z.read(name)
    df = pd.read_excel(io.BytesIO(workbook), engine="openpyxl")
    # Last observed calendar day may be incomplete, and cancellation lines are not purchases.
    end = pd.to_datetime(df["InvoiceDate"]).max().normalize()
    eligible = df.loc[
        ~df["InvoiceNo"].astype(str).str.upper().str.startswith("C")
        & df["Quantity"].gt(0) & df["UnitPrice"].gt(0)
        & pd.to_datetime(df["InvoiceDate"]).lt(end)
    ].copy()
    t, quality = validate(eligible)
    c = rfm(aggregate(t, end - pd.Timedelta(days=1)))
    s = summary(c)
    assert len(t) == quality["valid_rows"] and c["customer_id"].is_unique
    assert abs(s["revenue"] - t["amount"].sum()) < 0.01
    assert c["segment"].notna().all()
    results = []
    for days in (30, 60, 90):
        metrics, _ = predict(t, days)
        h = pd.Timedelta(days=days)
        cutoff = t.date.max()
        train = snapshot(t, cutoff - 2*h, days)
        test = snapshot(t, cutoff - h, days)
        results.append({"horizon_days": days, "train_cutoff": str((cutoff-2*h).date()),
                        "test_cutoff": str((cutoff-h).date()), "train_customers": len(train),
                        "test_customers": len(test), **{k: float(v) for k,v in metrics.items()}})
    return {"dataset": "UCI Online Retail", "doi": "10.24432/C5BW33", "currency": "GBP",
            "workbook_sha256": hashlib.sha256(workbook).hexdigest(),
            "input_rows": len(df), "eligible_before_validation": len(eligible),
            "quality": quality, "first_date": str(t.date.min().date()),
            "last_date": str(t.date.max().date()), "summary": s,
            "kmeans_k4_silhouette": cluster(c, 4).silhouette,
            "pandas": pd.__version__, "sklearn": sklearn.__version__, "temporal_results": results}

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", help="Local UCI zip or xlsx (optional)")
    parser.add_argument("--output", default="online-retail-benchmark.json")
    args = parser.parse_args()
    result = json.dumps(run(args.source), indent=2, allow_nan=False)
    Path(args.output).write_text(result + "\n", encoding="utf-8")
    print(result)
