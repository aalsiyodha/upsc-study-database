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

 def test_typographic_alignment(self):
    p=pair(dict(question='Which is correct?',question_hi='कौन सही है?',options=['One','Two','Three','Four'],options_hi=['एक','दो','तीन','चार'],year=2024),2024,'https://example.org')
    q=dict(id='q',year=2024,paper='prelims-gs1',text='Which is correct ?',options=['One.','Two','Three','Four'])
    self.assertIsNotNone(align(q,p))
 def test_html(self):
    from b004_hindi_html import parse_page
    raw='<article><h3>Prelims 2024 · Q1</h3><p>Consider these statements:</p><ol><li>First statement</li><li>Second statement</li></ol><p>Which is correct?</p><ul><li>a One</li><li>b Two</li><li>c Three</li><li>d Four</li></ul><details><summary>Answer &amp; explanation</summary><p>Do not import</p></details></article>'
    x=parse_page(raw,2024,'en')[1]
    self.assertEqual(x['options'],['One','Two','Three','Four'])
    self.assertIn('1. First statement',x['text'])
    self.assertNotIn('Do not import',x['text'])
