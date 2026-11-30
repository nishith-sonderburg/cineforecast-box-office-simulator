import unittest
import numpy as np
import train

class Tests(unittest.TestCase):
    def setUp(self):
        self.rows=train.load_movies()
        self.bundle=train.build(self.rows)

    def test_predictions(self):
        p=train.predict(self.bundle["model"],self.rows)
        self.assertTrue(np.isfinite(p).all() and (p>=0).all())

    def test_split(self):
        c=self.bundle["counts"]
        self.assertEqual(c["all"],c["train"]+c["validation"]+c["test"])
        self.assertTrue(all(r["year"]>=2021 for r in self.bundle["holdout"]))

    def test_selection(self):
        chosen=next(r for r in self.bundle["comparison"] if r["selected"])
        self.assertEqual(chosen["validation"]["mae"],min(r["validation"]["mae"] for r in self.bundle["comparison"]))

    def test_reproducible(self):
        self.assertEqual(self.bundle,train.build(self.rows))

    def test_source_provenance(self):
        self.assertTrue(all(r["source_id"].startswith("Q") and
                            r["source_url"].startswith("https://www.wikidata.org/wiki/Q") for r in self.rows))
        self.assertEqual(len({r["source_id"] for r in self.rows}),len(self.rows))

    def test_coverage(self):
        self.assertTrue(0<=self.bundle["interval"]["coverage"]<=1)

if __name__=="__main__":
    unittest.main()
