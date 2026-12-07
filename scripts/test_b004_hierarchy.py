import unittest
from b004_hierarchy import build
class Structure(unittest.TestCase):
    def test_group(self):
        qs=[dict(id='cse-2026-sociology-1-1'+x,paper='mains-optional',year=2026,paper_number=1,number='1',marks=10,text='example') for x in 'abcde']
        p,g,e,c,r=build(qs)
        self.assertEqual((len(p),len(g),len(e)),(1,1,5))
        self.assertEqual(next(iter(g.values()))['marks_sum'],50)
        self.assertEqual([x['subpart'] for x in e],list('abcde'))
    def test_unknown(self):
        qs=[dict(id=str(x),paper='prelims-csat',year=2026,text='example',passage='common') for x in range(2)]
        p,g,e,c,r=build(qs)
        self.assertEqual((len(g),len(c)),(2,1))
if __name__=='__main__':unittest.main()
