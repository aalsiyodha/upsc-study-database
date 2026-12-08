import hashlib
import json
import pathlib
import tempfile
import unittest
from stable_release import prepare, validate, PAYLOADS

class TestRelease(unittest.TestCase):
    revision="a"*40
    def fixture(self, root):
        q={"id":"q","paper":"prelims-gs1","exam":"upsc-cse","year":2020,"text":"Example",
           "hierarchy":{"paper_id":"p","parent_question_id":"parent","context_ids":[]}}
        data={"questions.jsonl":json.dumps(q)+"\n",
              "taxonomy.json":json.dumps({"nodes":[{"id":"c","parent_id":None}],"redirects":{}}),
              "question-mappings.jsonl":json.dumps({"question_id":"q","concept_id":"c"})+"\n",
              "knowledge-graph.jsonl":"",
              "papers.json":json.dumps({"papers":[{"id":"p","question_ids":["q"]}],"parents":[{"id":"parent","child_ids":["q"]}],"contexts":[]})}
        root.mkdir()
        for n,s in data.items():(root/n).write_text(s,encoding="utf-8")
        resources={n:{"bytes":len((root/n).read_bytes()),"sha256":hashlib.sha256((root/n).read_bytes()).hexdigest()} for n in PAYLOADS}
        m={"dataset_revision":self.revision,"resources":resources,"records":1,"concepts":1,"mappings":1,"mapped_questions":1,"graph_edges":0,"papers":1}
        (root/"manifest.json").write_text(json.dumps(m))
        return root
    def approval(self):
        return {"approved":True,"dataset_revision":self.revision,"build_run_id":"123","reviewer":"maintainer","evidence":["source review"]}
    def release(self,p,previous=None,tag="v1.0.0",rights=None):
        prepare(p,previous,tag,"1.0.0",self.revision,"123",self.approval() if rights is None else rights,
                "## "+tag+"\n- Test release\n",False)
    def test_initial_and_patch(self):
        with tempfile.TemporaryDirectory() as d:
            r=pathlib.Path(d)
            old=self.fixture(r/"old")
            self.release(old)
            self.assertEqual(validate(old)[0]["distribution_status"],"stable")
            new=self.fixture(r/"new")
            self.release(new,old,"v1.0.1")
            self.assertEqual(validate(new)[0]["compatibility"]["previous_release"],"v1.0.0")
    def test_hash_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            p=self.fixture(pathlib.Path(d)/"candidate")
            (p/"questions.jsonl").write_text("tampered")
            with self.assertRaises(ValueError):self.release(p)
    def test_rights_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            p=self.fixture(pathlib.Path(d)/"candidate")
            with self.assertRaises(ValueError):self.release(p,rights={})
    def test_revision_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            p=self.fixture(pathlib.Path(d)/"candidate")
            with self.assertRaises(ValueError):validate(p,"b"*40)
    def test_existing_version_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            r=pathlib.Path(d)
            old=self.fixture(r/"old")
            self.release(old)
            with self.assertRaises(ValueError):self.release(self.fixture(r/"new"),old)
if __name__=="__main__":unittest.main()
