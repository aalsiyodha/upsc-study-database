import unittest
from b004_map import registry,prepare,rank,select,scope,directive
class B004(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base,cls.nodes,cls.groups=registry()
    def test_subjects(self):
        self.assertEqual(25,len([s for s in self.groups if s.startswith('opt.') and not s.startswith('opt.literature-')]))
        self.assertTrue(all(n['id'] in self.nodes for n in self.base['nodes']))
    def test_scope(self):
        q=dict(id='cse-2026-sociology-1-1a',paper='mains-optional',paper_number=1,text='Discuss historical materialism and social mobility.')
        links=select(q,rank(q,prepare(self.groups[scope(q)])))
        self.assertGreaterEqual(len(links),2)
        self.assertTrue(all(self.nodes[l['concept_id']]['paper_number']==1 for l in links))
    def test_no_distractors(self):
        q=dict(id='x',paper='prelims-csat',text='Find the speed and distance.',options=['historical materialism'])
        self.assertEqual(scope(q),'csat')
        self.assertTrue(all('csat' in l['concept_id'] for l in select(q,rank(q,prepare(self.groups['csat'])))))
    def test_directive(self):
        self.assertEqual(directive('Critically examine and evaluate.'),['critically examine','evaluate'])
    def test_unknown(self):
        q=dict(id='x',paper='mains-gs2',text='xyzzy qwerty')
        self.assertEqual(select(q,rank(q,prepare(self.groups['gs2']))),[])
if __name__=='__main__':unittest.main()
