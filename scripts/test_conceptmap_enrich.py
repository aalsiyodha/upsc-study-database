import unittest
from conceptmap_enrich import enrich

class TestEnrichment(unittest.TestCase):
    def setUp(self):
        self.data={'nodes':[{'id':i,'level':'microtopic','parent_id':None} for i in ('a','b','alias')],'edges':[]}
        self.q={str(i):{'text':'stem '+str(i),'year':2020+i%2,'paper':'prelims-gs1'} for i in range(3)}
        self.links=[{'question_id':i,'concept_id':c} for i in self.q for c in ('alias','b')]
    def run_graph(self):
        return enrich(self.data,self.q,self.links,{'alias':'a'})
    def test_evidence_and_idempotence(self):
        e=self.run_graph()
        self.assertEqual(len(e),1)
        self.assertEqual((e[0]['source'],e[0]['target'],e[0]['support']),('a','b',3))
        self.assertEqual(e[0]['evidence_question_ids'],['0','1','2'])
        self.assertEqual(e[0]['status'],'unreviewed_candidate')
        self.data['edges']=e
        self.assertEqual(self.run_graph(),[])
    def test_duplicates(self):
        self.q['2']['text']=self.q['0']['text']
        self.assertEqual(self.run_graph(),[])
    def test_ancestor(self):
        self.data['nodes'][1]['parent_id']='a'
        self.assertEqual(self.run_graph(),[])
    def test_restricted(self):
        self.q['2']['paper']='capf-paper1'
        self.assertEqual(self.run_graph(),[])
    def test_no_cross_record_cooccurrence(self):
        self.links=[l for l in self.links if l['concept_id']=='alias']
        for i,q in list(self.q.items()):
            self.q['copy'+i]=dict(q)
            self.links.append({'question_id':'copy'+i,'concept_id':'b'})
        self.assertEqual(self.run_graph(),[])
if __name__=='__main__':unittest.main()
