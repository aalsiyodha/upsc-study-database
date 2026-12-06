import unittest
from populate_microthemes import candidate_match,format_tag,critical
class Tests(unittest.TestCase):
    def test_negation(self):
        q={'text':'Which of the following statements about the Indian Parliament is correct?','options':['a','b','c','d']}
        self.assertIsNone(candidate_match(q,{**q,'text':q['text'].replace('is correct','is not correct')}))
    def test_options(self):
        q={'text':'Which of the following statements about the Indian Parliament is correct?','options':['a','b','c','d']}
        self.assertEqual(candidate_match(q,{**q,'options':['d','a','b','c']}),1)
        self.assertIsNone(candidate_match(q,{**q,'options':['d','a','b','e']}))
    def test_format(self):
        self.assertEqual(format_tag({'text':'Consider the following statements','options':['a']}),'multiple_statements')
if __name__=='__main__':unittest.main()
