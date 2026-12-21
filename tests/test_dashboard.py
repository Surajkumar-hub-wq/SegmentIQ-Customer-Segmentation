import unittest
from pathlib import Path
from streamlit.testing.v1 import AppTest
ROOT=Path(__file__).resolve().parents[1]

class DashboardTests(unittest.TestCase):
    def test_dashboard_navigation(self):
        app=AppTest.from_file(str(ROOT/"app.py"),default_timeout=45).run()
        self.assertEqual(len(app.exception),0)
        self.assertEqual(app.metric[0].value,"1,200")
        for page in ["Segments","Customer explorer","Campaign planner","Data studio","Methodology"]:
            app.radio[0].set_value(page).run()
            self.assertEqual(len(app.exception),0, f"Page failed: {page}")
        app.selectbox[0].set_value("K-means clustering").run()
        self.assertEqual(len(app.exception),0)

if __name__=="__main__": unittest.main()
