import unittest
from b004_hindi import pair,align
class HindiTest(unittest.TestCase):
 def test_reject_reordered_options(self):
    p=pair(dict(question='Which?',question_hi='कौन?',options=['A','B','C','D'],options_hi=['क','ख','ग','घ'],year=2024),2024,'https://example.org')
    q=dict(id='q',year=2024,paper='prelims-gs1',text='Which?',options=['D','B','A','C'])
    self.assertIsNone(align(q,p))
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

 def test_v6_codes(self):
    from b004_hindi_match import option_perm
    a=['1 only','2 only','Both 1 and 2','Neither 1 nor 2']
    b=['न तो १ न ही २','केवल २','१ और २ दोनों','केवल १']
    self.assertEqual(option_perm(a,b),((3,1,2,0),'deterministic_answer_code'))
    self.assertIsNone(option_perm(a,['केवल ३',*b[1:]]))
 def test_v6_fuzzy_and_negation(self):
    from b004_hindi_match import canonical_candidates
    t='Which of the following conservation organisations are responsible for the protection of endangered species?'
    q=dict(id='q',year=2024,paper='prelims-gs1',text=t,options=['A','B','C','D'])
    p=dict(year=2024,en=t.replace('organisations','organizations'),eo=q['options'])
    self.assertIsNotNone(canonical_candidates([q],p)[0])
    self.assertIsNone(canonical_candidates([q],dict(p,en=t.replace('are responsible','are not responsible')))[0])
    self.assertIsNone(canonical_candidates([q,dict(q,id='q2')],p)[0])
 def test_v6_unicode(self):
    from b004_hindi_match import key,nums
    self.assertNotEqual(key('दिन'),key('दान'))
    self.assertEqual(nums('वर्ष २०२४'),nums('year 2024'))
 def test_v6_numbering(self):
    from b004_hindi_match import key
    self.assertEqual(key('1. 1. Example'),key('1. Example'))

 def test_v61_roman(self):
    from b004_hindi_match import key,code,ordered_options
    self.assertEqual(key('1. I. First\n2. II. Second'),key('I. First\nII. Second'))
    self.assertEqual(code('I and II only'),code('केवल १ और २'))
    self.assertEqual(code('All the three'),code('तीनों'))
    self.assertIsNone(ordered_options(['A','B','C','D'],['B','A','C','D']))
 def test_v61_canonical_order(self):
    from b004_hindi_match import canonical_candidates
    q=dict(id='q',year=2025,paper='prelims-gs1',text='Which of these statements is correct?',options=['A','B','C','D'])
    self.assertIsNone(canonical_candidates([q],dict(year=2025,en=q['text'],eo=['B','A','C','D']))[0])
