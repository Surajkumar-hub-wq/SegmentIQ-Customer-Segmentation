"""Pure Python customer segmentation and validation engine."""
from __future__ import annotations
from dataclasses import dataclass
import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score
from sklearn.preprocessing import StandardScaler

STRATEGIES = {
    "Champions": "Reward loyalty and offer VIP access",
    "Loyal": "Cross-sell complementary products",
    "New": "Send onboarding and second-order offers",
    "At risk": "Run targeted win-back experiments",
    "Hibernating": "Test low-cost reactivation",
    "Promising": "Nurture with personalized bundles",
}
ALIASES = {
    "customerid": "customer_id", "customer": "customer_id", "clientid": "customer_id",
    "orderid": "order_id", "invoice": "order_id", "invoiceno": "order_id", "transactionid": "order_id",
    "date": "date", "orderdate": "date", "invoicedate": "date", "transactiondate": "date",
    "amount": "amount", "revenue": "amount", "sales": "amount", "total": "amount",
    "orderamount": "amount", "quantity": "quantity", "qty": "quantity",
    "unitprice": "unit_price", "price": "unit_price", "region": "region",
    "country": "region", "market": "region", "category": "category", "productcategory": "category",
}

def validate(frame: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Normalize column aliases; keep positive, finite, valid transaction lines."""
    cols = {c: ALIASES.get("".join(x for x in str(c).lower() if x.isalnum()), str(c)) for c in frame.columns}
    t = frame.rename(columns=cols).copy()
    if t.columns.duplicated().any():
        raise ValueError("Ambiguous duplicate columns. Supply one column per required field.")
    if not {"customer_id", "order_id", "date"}.issubset(t):
        raise ValueError("Required columns: customer_id, order_id, date, amount (or quantity and unit_price).")
    if "amount" not in t:
        if not {"quantity", "unit_price"}.issubset(t):
            raise ValueError("Provide amount or quantity + unit_price.")
        t["amount"] = pd.to_numeric(t["quantity"], errors="coerce") * pd.to_numeric(t["unit_price"], errors="coerce")
    for c in ("customer_id", "order_id"):
        t[c] = t[c].astype("string").str.strip()
    t["date"] = pd.to_datetime(t["date"], errors="coerce", utc=True).dt.tz_convert(None).dt.normalize()
    t["amount"] = pd.to_numeric(t["amount"], errors="coerce")
    invalid = t["customer_id"].isna() | t["order_id"].isna() | t["customer_id"].eq("") | t["order_id"].eq("") | t["date"].isna() | ~np.isfinite(t["amount"])
    invalid = invalid.fillna(True)
    nonpositive = (~invalid) & t["amount"].le(0)
    valid = t.loc[~invalid & ~nonpositive].copy()
    for c, default in [("region", "Unspecified"), ("category", "Other")]:
        if c not in valid:
            valid[c] = default
        valid[c] = valid[c].astype("string").fillna(default).str.strip().replace("", default)
    report = {"input_rows": len(t), "valid_rows": len(valid), "invalid_rows": int(invalid.sum()), "nonpositive_rows": int(nonpositive.sum())}
    if valid.empty:
        raise ValueError("No valid positive transactions remain.")
    return valid[["customer_id", "order_id", "date", "amount", "region", "category"]], report

def aggregate(transactions: pd.DataFrame, end_date) -> pd.DataFrame:
    """RFM: last transaction recency, distinct order count, gross positive sales."""
    ref = pd.Timestamp(end_date).normalize() + pd.Timedelta(days=1)
    if transactions.empty:
        return pd.DataFrame(columns=["customer_id","recency","frequency","monetary","region","last_purchase"])
    g = transactions.groupby("customer_id", sort=True)
    c = g.agg(last_purchase=("date", "max"), frequency=("order_id", "nunique"), monetary=("amount", "sum")).reset_index()
    c["recency"] = (ref - c["last_purchase"]).dt.days.clip(lower=0)
    reg = transactions.groupby(["customer_id","region"], as_index=False)["amount"].sum().sort_values(["customer_id","amount","region"], ascending=[True,False,True]).drop_duplicates("customer_id")
    return c.merge(reg[["customer_id","region"]], on="customer_id", how="left")

def scores(s: pd.Series, reverse=False) -> pd.Series:
    if s.empty:
        return s.astype(int)
    p = (s.rank(method="average") - .5) / len(s)
    if reverse:
        p = 1 - p
    return (np.floor(p*5)+1).clip(1,5).astype(int)

def rfm(customers: pd.DataFrame) -> pd.DataFrame:
    c = customers.copy()
    c["r"] = scores(c["recency"], True)
    c["f"] = scores(c["frequency"])
    c["m"] = scores(c["monetary"])
    r, f, m = c["r"], c["f"], c["m"]
    c["rfm_score"] = r.astype(str)+f.astype(str)+m.astype(str)
    c["segment"] = np.select([(r>=4)&(f>=4)&(m>=4),(r>=3)&(f>=4),(r>=4)&(f<=2),(r<=2)&((f>=3)|(m>=4)),r<=2],["Champions","Loyal","New","At risk","Hibernating"],default="Promising")
    c["strategy"] = c["segment"].map(STRATEGIES)
    return c

@dataclass
class ClusterResult:
    customers: pd.DataFrame
    silhouette: float | None
    iterations: int
    clusters: int

def cluster(customers: pd.DataFrame, k: int=4) -> ClusterResult:
    c = rfm(customers)
    if c.empty:
        return ClusterResult(c, None, 0, 0)
    z = StandardScaler().fit_transform(np.log1p(c[["recency","frequency","monetary"]].astype(float)))
    effective = max(1,min(int(k),len(c),len(np.unique(z,axis=0))))
    if effective == 1:
        c["segment"]="Cluster 1"
        c["strategy"]="Inspect customer behavior"
        return ClusterResult(c,None,0,1)
    km = KMeans(n_clusters=effective, random_state=42, n_init=10, max_iter=100)
    labels = km.fit_predict(z)
    c["_label"] = labels
    ranked = c.groupby("_label")["monetary"].mean().sort_values(ascending=False).index.tolist()
    c["segment"] = c["_label"].map({v:f"Cluster {i+1}" for i,v in enumerate(ranked)})
    c["strategy"] = np.where(c["segment"].eq("Cluster 1"), "Retain high-value customers", np.where(c["recency"]>c["recency"].median(),"Test win-back offers","Test personalized recommendations"))
    c = c.drop(columns="_label")
    actual = len(ranked)
    sil = float(silhouette_score(z,labels,sample_size=min(1000,len(c)),random_state=42)) if 1<actual<len(c) else None
    return ClusterResult(c,sil,int(km.n_iter_),actual)

def summary(c: pd.DataFrame) -> dict:
    n = len(c); orders=int(c["frequency"].sum()); revenue=float(c["monetary"].sum())
    return {"customers":n,"orders":orders,"revenue":revenue,"aov":revenue/orders if orders else 0.,"repeat_rate":float((c["frequency"]>1).mean()) if n else 0.}

def segment_summary(c: pd.DataFrame) -> pd.DataFrame:
    if c.empty:
        return pd.DataFrame(columns=["segment","customers","revenue","avg_recency","repeat_rate","orders","revenue_share","strategy"])
    s = c.groupby("segment").agg(customers=("customer_id","size"),revenue=("monetary","sum"),avg_recency=("recency","mean"),repeat_rate=("frequency",lambda x:(x>1).mean()),orders=("frequency","sum"),strategy=("strategy","first")).reset_index()
    s["revenue_share"]=s["revenue"]/s["revenue"].sum()
    return s.sort_values("revenue",ascending=False)

def safe_csv(frame:pd.DataFrame)->bytes:
    out=frame.copy()
    for col in out.select_dtypes(include=["object","string"]).columns:
        out[col]=out[col].map(lambda x: "'"+x if isinstance(x,str) and x.lstrip().startswith(("=","+","-","@")) else x)
    return out.to_csv(index=False).encode("utf-8")
