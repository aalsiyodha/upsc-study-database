import unittest
from repair_database_candidate import apply,digest
class RepairTest(unittest.TestCase):
    def setUp(self):
        self.q={"id":"x","year":2024,"paper":"prelims-csat","text":"old","options":["a","b","c","d"],"answer":"A"}
        self.e={"approved":True,"evidence_sha256":"a"*64,"evidence_url":"https://upsc.gov.in/example.pdf","reviewer":"test","operation":"replace","id":"x","before_sha256":digest(self.q),"after":dict(self.q,text="new")}
    def test_reviewed(self):
        self.assertEqual(apply([self.q],[self.e])[0]["text"],"new")
        self.assertEqual(self.q["text"],"old")
    def test_stale(self):
        with self.assertRaises(ValueError):apply([dict(self.q,text="different")],[self.e])
    def test_unreviewed(self):
        with self.assertRaises(ValueError):apply([self.q],[dict(self.e,approved=False)])
    def test_identity(self):
        with self.assertRaises(ValueError):apply([self.q],[dict(self.e,after=dict(self.q,id="y"))])
    def test_changed_options(self):
        with self.assertRaises(ValueError):apply([self.q],[dict(self.e,after=dict(self.q,options=["b","a","c","d"]))])
    def test_add(self):
        e=dict(self.e,operation="add",id="y",after=dict(self.q,id="y",answer=None))
        self.assertEqual(len(apply([self.q],[e])),2)

    def test_two_reference_evidence(self):
        e=dict(self.e,evidence_url="",independent_sources_reviewed=True)
        h=digest(e["after"])
        e["references"]=[{"url":url,"sha256":"b"*64,"reviewed_record_sha256":h} for url in ("https://forumias.com/example","https://vajiramandravi.com/example")]
        self.assertEqual(apply([self.q],[e])[0]["text"],"new")
        with self.assertRaises(ValueError):apply([self.q],[dict(e,references=e["references"][:1])])
        with self.assertRaises(ValueError):apply([self.q],[dict(e,references=[e["references"][0],e["references"][0]])])
        with self.assertRaises(ValueError):apply([self.q],[dict(e,after=dict(e["after"],text="unreviewed change"))])
    def test_no_false_official_claim(self):
        e=dict(self.e,evidence_url="",independent_sources_reviewed=True,after=dict(self.e["after"],verification="official_checked"))
        e["references"]=[{"url":url,"sha256":"c"*64,"reviewed_record_sha256":digest(e["after"])} for url in ("https://forumias.com/example","https://vajiramandravi.com/example")]
        with self.assertRaises(ValueError):apply([self.q],[e])
