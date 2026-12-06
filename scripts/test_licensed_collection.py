import unittest
from import_licensed_collection import convert
class CollectionTests(unittest.TestCase):
    def setUp(self):
        self.m={'collection_id':'sample-series','provider':'Example','title':'Example test','origin_kind':'licensed_test_series','rights':{'status':'private_use','permission_id':'permission-1','attribution':'Example'}}
        self.q={'provider_question_id':'1','paper':'prelims-gs1','year':2026,'text':'Example question','options':['a','b','c','d'],'answer':'A'}
    def test_staging(self):
        q=convert(self.m,[self.q],'x')[0];self.assertTrue(q['id'].startswith('licensed-'));self.assertFalse(q['scoring_eligible']);self.assertEqual(q['origin_kind'],'licensed_test_series')
    def test_permission_required(self):
        with self.assertRaises(ValueError):convert({**self.m,'rights':{}},[self.q],'x')
    def test_duplicate_id(self):
        with self.assertRaises(ValueError):convert(self.m,[self.q,self.q],'x')
if __name__=='__main__':unittest.main()
