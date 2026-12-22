"""Transactional, idempotent batch ingestion into a local SQLite warehouse."""
import argparse, hashlib, sqlite3
import pandas as pd
from segmentation import validate

def load(source, database):
    raw=open(source,'rb').read()
    digest=hashlib.sha256(raw).hexdigest()
    t,report=validate(pd.read_csv(source,dtype=str))
    with sqlite3.connect(database) as db:
        db.execute("CREATE TABLE IF NOT EXISTS batches (digest TEXT PRIMARY KEY, rows INTEGER NOT NULL)")
        db.execute("CREATE TABLE IF NOT EXISTS fact_sales (batch TEXT, line INTEGER, customer_id TEXT, order_id TEXT, date TEXT, amount REAL CHECK(amount>0), region TEXT, category TEXT, PRIMARY KEY(batch,line))")
        db.execute("BEGIN IMMEDIATE")
        if db.execute("SELECT 1 FROM batches WHERE digest=?",(digest,)).fetchone():
            return dict(report,status='already loaded')
        db.executemany("INSERT INTO fact_sales VALUES (?,?,?,?,?,?,?,?)",[(digest,i,str(r.customer_id),str(r.order_id),r.date.isoformat(),float(r.amount),str(r.region),str(r.category)) for i,r in enumerate(t.itertuples(index=False))])
        db.execute("INSERT INTO batches VALUES (?,?)",(digest,len(t)))
        db.execute("CREATE INDEX IF NOT EXISTS ix_sales_customer_date ON fact_sales(customer_id,date)")
    return dict(report,status='loaded')

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('source')
    p.add_argument('--database',default='segmentiq.db')
    a=p.parse_args()
    print(load(a.source,a.database))
