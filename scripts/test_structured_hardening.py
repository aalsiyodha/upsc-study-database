import unittest
from reconcile_structured import fingerprint,assess,year_candidates,correct_value
from structured_acquire import parse
class Tests(unittest.TestCase):
    def q(self,text,**kw):return dict(id='q',year=2012,paper='prelims-gs1',text=text,options=['one','two','three','four'],answer='A',**kw)
    def test_annotation_review_only(self):
        q=self.q('Consider the following: (2012)\n1. A')
        r=self.q('Consider the following:\n1. A',source_id='other')
        exact,review=assess(q,{fingerprint(r):[r]})
        self.assertEqual(review[0]['status'],'corroborated_candidate');self.assertFalse(review[0]['apply'])
    def test_genuine_year_not_removed(self):
        self.assertEqual(list(year_candidates(self.q('Which event happened in 2012?'))),[])
        q=self.q('National Water Policy (2012) states')
        self.assertEqual(assess(q,{})[1][0]['status'],'unconfirmed_preserve')
    def test_context_blocks_match(self):
        self.assertNotEqual(fingerprint(self.q('Question',passage='A')),fingerprint(self.q('Question',passage='B')))
    def test_reordered_answer(self):
        q=self.q('Question');r={**q,'options':['two','one','three','four'],'answer':'B'}
        self.assertEqual(fingerprint(q),fingerprint(r));self.assertEqual(correct_value(q),correct_value(r))
    def test_csv(self):
        s={'id':'micro','sha':'x','adapter':'microthemes'}
        raw=b'Id,Year,Paper,Question,Option_A,Option_B,Option_C,Option_D,Correct_Answer,Subject,Topics,Tags\nCAPF-2013-1,2013,GAI,Question,one,two,three,four,A,Polity,Constitution,Law\n'
        rows,_=parse(s,'x.csv',raw);self.assertEqual(rows[0]['paper'],'capf-paper1')
if __name__=='__main__':unittest.main()
