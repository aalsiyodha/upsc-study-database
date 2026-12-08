import unittest
from sqr_batches import detect,reconstruct
class SQR(unittest.TestCase):
    def fixture(self):
        return {"id":"bimstec-screenshot","text":"Match List I with List II and select the answer using the code given below the Lists: List I (BIMSTEC Centre/Establishment) List II (Location)","options":["BIMSTEC Cultural Industries Observatory 1. NOIDA","BIMSTEC Energy Centre 2. Bengaluru","BIMSTEC Centre for Weather and Climate 3. Colombo","BIMSTEC Technology Transfer Facility 4. Thimphu A. A: 3, B: 2, C: 1, D: 4 B. A: 3, B: 1, C: 2, D: 4 C. A: 4, B: 2, C: 1, D: 3 D. A: 4, B: 1, C: 2, D: 3"]}
    def test_bimstec(self):
        q=self.fixture()
        self.assertIn("matching_option_boundary",detect(q))
        r=reconstruct(q)
        self.assertEqual(r["rows"][3],["BIMSTEC Technology Transfer Facility","Thimphu"])
        self.assertEqual(len(r["options"]),4)
        self.assertEqual(r["status"],"review_required")
    def test_clean(self):
        q=self.fixture();q["options"]=reconstruct(q)["options"]
        self.assertNotIn("matching_option_boundary",detect(q))
        self.assertIsNone(reconstruct(q))
    def test_abstain(self):
        q=self.fixture();q["options"][1]="BIMSTEC Energy Centre 3. Bengaluru"
        self.assertIsNone(reconstruct(q))
if __name__=="__main__":unittest.main()
