import json, pathlib, tempfile, unittest
from c002_exports import build, dump, lines, read, rows
class ExportTests(unittest.TestCase):
    def fixture(self,p):
        q={'id':'q1','text':'Exact  text','options':['a','b','c','d'],'answer':'A','scoring_eligible':False,'paper':'prelims-gs1','source':'fixture'}
        lines(p/'questions.jsonl',[q])
        dump(p/'unified-concepts.json',{'nodes':[{'id':'root','parent_id':None},{'id':'a','parent_id':'root'},{'id':'b','parent_id':'root'}],'edges':[{'source':'b','target':'root','type':'related'}]})
        dump(p/'canonical-concept-redirects.json',{'redirects':{'b':'a'}})
        lines(p/'canonical-concept-links.jsonl',[{'question_id':'q1','concept_id':'a','evidence_links':[{'method':'lexical'}]}])
        dump(p/'paper-hierarchy.json',{'papers':[{'id':'p','question_ids':['q1']}],'parents':[{'id':'g','child_ids':['q1']}],'contexts':[]})
        lines(p/'question-hierarchy.jsonl',[{'question_id':'q1','paper_id':'p','parent_question_id':'g','context_ids':[]}])
        dump(p/'manifest.json',{'dataset_revision':'fixture'})
        return q
    def test_package(self):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d);q=self.fixture(p);o=p/'out';m=build(p,o)
            self.assertEqual(len(list(o.iterdir())),6)
            actual=rows(o/'questions.jsonl')[0];actual.pop('hierarchy');self.assertEqual(actual,q)
            self.assertEqual(m['mapped_questions'],1)
            self.assertEqual(rows(o/'knowledge-graph.jsonl')[0]['source'],'a')
            self.assertEqual(read(o/'taxonomy.json')['redirects'],{'b':'a'})
    def test_invalid_mapping(self):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d);self.fixture(p)
            lines(p/'canonical-concept-links.jsonl',[{'question_id':'missing','concept_id':'a'}])
            with self.assertRaises(ValueError): build(p,p/'out')
    def test_restricted_capf(self):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d);q=self.fixture(p);q['paper']='capf-paper1';lines(p/'questions.jsonl',[q])
            with self.assertRaises(ValueError): build(p,p/'out')
if __name__=='__main__':unittest.main()
