import os, sys, hashlib, io
from pathlib import Path
import pandas as pd
import psycopg
from segmentation import validate

def load(path):
    raw=Path(path).read_bytes()
    digest=hashlib.sha256(raw).hexdigest()
    t,report=validate(pd.read_csv(io.BytesIO(raw),dtype=str))
    with psycopg.connect(os.environ['DATABASE_URL']) as db:
        with db.cursor() as c:
            c.execute(Path(__file__).with_name('postgres.sql').read_text())
            c.execute('INSERT INTO ingestion_batch(digest) VALUES (%s) ON CONFLICT DO NOTHING RETURNING digest',(digest,))
            if c.fetchone() is None: return dict(report,status='already loaded')
            for table,col,values in [('dim_customer','customer_id',t.customer_id),('dim_date','sale_date',t.date.dt.date),('dim_region','region',t.region),('dim_category','category',t.category)]:
                c.executemany(f'INSERT INTO {table} ({col}) VALUES (%s) ON CONFLICT DO NOTHING',[(v,) for v in values.unique()])
            c.executemany('INSERT INTO fact_sales VALUES (%s,%s,%s,%s,%s,%s,%s,%s)',[(digest,i,r.customer_id,r.date.date(),r.region,r.category,r.order_id,float(r.amount)) for i,r in enumerate(t.itertuples(index=False))])
    return dict(report,status='loaded')

if __name__=='__main__':
    print(load(sys.argv[1]))
