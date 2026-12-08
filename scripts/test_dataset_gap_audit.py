import hashlib,json,pathlib,tempfile,unittest
from dataset_gap_audit import audit,write

class GapAuditTest(unittest.TestCase):
    def test_gap_only_batches_and_flags(self):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d); src=p/"in"; src.mkdir()
            q=dict(id="q",paper="prelims-gs1",text="Stem",options=["a","b","c","d"],answer="A",scoring_eligible=False,topics=["Geo"])
            write(src/"questions.jsonl",[q,{**q,"id":"missing","answer":None}])
            write(src/"question-mappings.jsonl",[dict(question_id="q"),dict(question_id="missing")])
            write(src/"explanations.jsonl",[dict(question_id="q",short_explanation="Short",detailed_explanation="Detail")])
            resources={n:{"sha256":hashlib.sha256((src/n).read_bytes()).hexdigest()} for n in ("questions.jsonl","question-mappings.jsonl","explanations.jsonl")}
            (src/"manifest.json").write_text(json.dumps({"resources":resources}))
            r=audit(src,p/"out",50)
            c=r["counts"]["prelims-gs1"]
            self.assertEqual(c["answer_missing"],1)
            self.assertEqual(c["explanation_missing"],1)
            self.assertEqual(c["valid_key_scoring_disabled"],1)
            self.assertEqual(r["batches"][0]["ids"],["missing"])
