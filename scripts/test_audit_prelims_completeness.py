import json, pathlib, tempfile, unittest
from audit_prelims_completeness import audit
class CompletenessTest(unittest.TestCase):
    def test_same_count_can_hide_duplicates_and_missing_paper(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=pathlib.Path(tmp); d=root/"data/prelims";d.mkdir(parents=True)
            row={"paper":"prelims-gs1","year":2013,"text":"A question","options":["a","b","c","d"]}
            (d/"prelims-gs1.json").write_text(json.dumps([dict(row,id=str(i)) for i in range(100)]))
            (d/"prelims-csat.json").write_text("[]")
            out=audit(root)
            self.assertEqual(len(out),28)
            self.assertEqual(out[0]["records"],100)
            self.assertEqual(out[0]["minimum_shortfall"],99)
            self.assertEqual(len(out[0]["duplicate_content_candidates"]),1)
            self.assertEqual(out[-1]["minimum_shortfall"],80)
