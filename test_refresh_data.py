"""Offline tests for source normalization. All fixture numbers are artificial."""
import unittest
from refresh_data import normalize, query

def record(**changes):
    fields = {"film":"http://www.wikidata.org/entity/Q123","title":"Fixture film",
              "released":"2010-06-01T00:00:00Z","budget":"10000000","gross":"25000000",
              "genreLabel":"action film","ip":"false","budgetStatement":"fixture-budget",
              "grossStatement":"fixture-gross"}
    fields.update(changes)
    return {k:{"value":v} for k,v in fields.items()}

class ImportTests(unittest.TestCase):
    def test_units_and_source(self):
        row = normalize([record()], "fixture")[0]
        self.assertEqual((row["budget"],row["gross"]),("10","25"))
        self.assertEqual(row["source_id"],"Q123")
        self.assertEqual(row["year"],2010)
        self.assertEqual(row["month"],6)

    def test_conflicting_amounts(self):
        self.assertEqual(normalize([record(),record(gross="30000000")],"fixture"),[])

    def test_invalid_or_missing_amount(self):
        for gross in ("0","NaN","-1",""):
            self.assertEqual(normalize([record(gross=gross)],"fixture"),[])

    def test_missing_genre(self):
        self.assertEqual(normalize([record(genreLabel="unmapped")],"fixture"),[])

    def test_query_currencies(self):
        self.assertIn("wd:Q4917",query(2000,2004))
        self.assertIn("2004-01-01",query(2000,2004))

if __name__ == "__main__":
    unittest.main()
