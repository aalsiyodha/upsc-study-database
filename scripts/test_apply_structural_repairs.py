import unittest
from test_sqr_batches import SQR
from apply_structural_repairs import matching,explicit
class RepairTests(unittest.TestCase):
    def test_matching(self):
        q=SQR().fixture(); q["answer"]="B"
        changes,method=matching(q)
        self.assertEqual(method,"explicit_lossless_matching_repair")
        self.assertEqual(changes["content_blocks"][1]["rows"][3],["D. BIMSTEC Technology Transfer Facility","4. Thimphu"])
        self.assertEqual(changes["options"][1],"A: 3, B: 1, C: 2, D: 4")
        self.assertNotIn("answer",changes)
    def test_incomplete(self):
        q=SQR().fixture(); q["options"][1]="BIMSTEC Energy Centre"
        self.assertIsNone(matching(q))
    def test_table(self):
        q={"text":"Consider the table:\n| X | Y |\n| --- | --- |\n| 10 | 20 |"}
        changes,method=explicit(q)
        self.assertEqual(changes["content_blocks"][1]["rows"],[["10","20"]])
        self.assertNotIn("text",changes)
if __name__=="__main__":unittest.main()
