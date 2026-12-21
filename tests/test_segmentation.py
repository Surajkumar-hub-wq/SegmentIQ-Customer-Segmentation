import unittest
from pathlib import Path
import pandas as pd
from segmentation import validate,aggregate,rfm,cluster,summary,segment_summary,safe_csv

ROOT=Path(__file__).resolve().parents[1]

class SegmentationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.t,cls.report=validate(pd.read_csv(ROOT/"data/sample_transactions.csv",dtype=str))
        cls.c=aggregate(cls.t,cls.t.date.max())
    def test_sample_reconciliation(self):
        self.assertEqual(len(self.c),1200)
        self.assertEqual(len(self.t),6704)
        self.assertAlmostEqual(summary(self.c)["revenue"],10062351.58,places=2)
    def test_quality(self):
        t,q=validate(pd.DataFrame({"customer_id":["A","B","C",None],"order_id":["1","2","3","4"],"date":["2026-01-01","2026-02-30","2026-01-01","2026-01-01"],"amount":[10,10,-2,5]}))
        self.assertEqual(q,dict(input_rows=4,valid_rows=1,invalid_rows=2,nonpositive_rows=1))
    def test_distinct_orders(self):
        t,_=validate(pd.DataFrame({"customer_id":["A","A"],"order_id":["1","1"],"date":["2026-01-01","2026-01-01"],"amount":[10,20]}))
        c=aggregate(t,"2026-01-02")
        self.assertEqual(c.frequency.iloc[0],1);self.assertEqual(c.recency.iloc[0],2);self.assertEqual(c.monetary.iloc[0],30)
    def test_rfm_reconciliation(self):
        r=rfm(self.c);s=segment_summary(r)
        self.assertEqual(s.customers.sum(),1200);self.assertAlmostEqual(s.revenue.sum(),self.t.amount.sum(),places=2)
        self.assertTrue(r.rfm_score.str.match(r"^[1-5]{3}$").all())
    def test_cluster(self):
        r=cluster(self.c,4)
        self.assertEqual(r.clusters,4);self.assertEqual(len(r.customers),1200);self.assertTrue(-1<=r.silhouette<=1)
        self.assertEqual(cluster(self.c.iloc[:1],4).clusters,1)
    def test_csv_formula_escape(self):
        self.assertIn(b"'=1+1",safe_csv(pd.DataFrame({"id":["=1+1"]})))
    def test_empty(self):
        r=rfm(aggregate(self.t.iloc[:0],"2026-01-01"))
        self.assertTrue(r.empty);self.assertEqual(summary(r)["customers"],0)

if __name__=="__main__": unittest.main()
