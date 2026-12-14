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
