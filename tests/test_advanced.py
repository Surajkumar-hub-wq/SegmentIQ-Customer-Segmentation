import unittest
import pandas as pd
from advanced_analytics import cohorts, snapshot

class AdvancedTests(unittest.TestCase):
    def test_cohort(self):
        t=pd.DataFrame({'customer_id':['a','b','a'],'date':pd.to_datetime(['2025-01-01','2025-01-02','2025-02-01'])})
        self.assertAlmostEqual(cohorts(t).loc['2025-01',1],.5)

    def test_snapshot_excludes_future_features(self):
        t=pd.DataFrame({'customer_id':['a','a'],'order_id':['1','2'],'date':pd.to_datetime(['2025-01-01','2025-02-01']),'amount':[10.,20.],'region':['X','X']})
        c=snapshot(t,pd.Timestamp('2025-01-15'),30)
        self.assertEqual(c.iloc[0].monetary,10.)
        self.assertEqual(c.iloc[0].future_sales,20.)
