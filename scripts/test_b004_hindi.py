import unittest
from b004_hindi import pair,align
class HindiTest(unittest.TestCase):
 def test_shuffle(self):
    p=pair(dict(question='Which?',question_hi='कौन?',options=['A','B','C','D'],options_hi=['क','ख','ग','घ'],year=2024),2024,'https://example.org')
    q=dict(id='q',year=2024,paper='prelims-gs1',text='Which?',options=['D','B','A','C'])
    self.assertEqual(align(q,p)['options'],['घ','ख','क','ग'])
    q['text']='Different?';self.assertIsNone(align(q,p))
 def test_missing(self):
    self.assertIsNone(pair({'question':'English'},2024,'https://example.org'))
