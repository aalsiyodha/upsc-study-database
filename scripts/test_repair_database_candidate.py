import unittest
from repair_database_candidate import apply,digest
class RepairTest(unittest.TestCase):
    def evidence(self,e):
        e=dict(e,independent_sources_reviewed=True)
        e["references"]=[{"url":url,"sha256":"b"*64,"reviewed_record_sha256":digest(e["after"])} for url in ("https://forumias.com/example","https://vajiramandravi.com/example")]
        return e
    def setUp(self):
        self.q={"id":"x","year":2024,"paper":"prelims-csat","text":"old","options":["a","b","c","d"],"answer":"A"}
        self.e=self.evidence({"approved":True,"reviewer":"test","operation":"replace","id":"x","before_sha256":digest(self.q),"after":dict(self.q,text="new")})
    def test_reviewed(self):
        self.assertEqual(apply([self.q],[self.e])[0]["text"],"new")
        self.assertEqual(self.q["text"],"old")
    def test_stale(self):
        with self.assertRaises(ValueError):apply([dict(self.q,text="different")],[self.e])
    def test_unreviewed(self):
        with self.assertRaises(ValueError):apply([self.q],[dict(self.e,approved=False)])
    def test_identity(self):
        with self.assertRaises(ValueError):apply([self.q],[self.evidence(dict(self.e,after=dict(self.q,id="y")))])
    def test_changed_options(self):
        with self.assertRaises(ValueError):apply([self.q],[self.evidence(dict(self.e,after=dict(self.q,options=["b","a","c","d"])))])
    def test_add(self):
        e=self.evidence(dict(self.e,operation="add",id="y",after=dict(self.q,id="y",answer=None)))
        self.assertEqual(len(apply([self.q],[e])),2)
    def test_two_reference_evidence(self):
        e=self.e
        self.assertEqual(apply([self.q],[e])[0]["text"],"new")
        with self.assertRaises(ValueError):apply([self.q],[dict(e,references=e["references"][:1])])
        with self.assertRaises(ValueError):apply([self.q],[dict(e,references=[e["references"][0],e["references"][0]])])
        with self.assertRaises(ValueError):apply([self.q],[dict(e,after=dict(e["after"],text="unreviewed change"))])
    def test_no_false_official_claim(self):
        e=self.evidence(dict(self.e,after=dict(self.e["after"],verification="official_checked")))
        with self.assertRaises(ValueError):apply([self.q],[e])
    def test_direct_upsc_excluded(self):
        e=dict(self.e,references=[],evidence_url="https://upsc.gov.in/example.pdf",evidence_sha256="a"*64)
        with self.assertRaises(ValueError):apply([self.q],[e])
        e=dict(self.e,references=[self.e["references"][0],dict(self.e["references"][1],url="https://upsc.gov.in/example.pdf")])
        with self.assertRaises(ValueError):apply([self.q],[e])

    def test_corroborated_answer_after_option_repair(self):
        e=self.evidence(dict(self.e,after=dict(self.q,options=["a","B","c","d"])))
        for r in e["references"]: r["answer_text"]="a"
        self.assertEqual(apply([self.q],[e])[0]["answer"],"A")
        e["references"][0]["answer_text"]="B"
        with self.assertRaises(ValueError): apply([self.q],[e])
    def test_case_sensitive_options(self):
        from repair_database_candidate import option_norm
        self.assertEqual(len(set(map(option_norm,["JuLY","jULy","jUly","jUlY"]))),4)
