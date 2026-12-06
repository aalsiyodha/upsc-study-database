import unittest
from b004_content_layout import classify,process,valid
class LayoutTests(unittest.TestCase):
    def q(self,text):return {'id':'x','text':text,'paper':'prelims-gs1','year':2024,'source':{'url':'https://example.org/source'},'options':['a','b','c','d'],'answer':'B','practice_eligible':True,'scoring_eligible':True}
    def test_unicode_markdown(self):
        b,s,e=classify(self.q('प्रश्न\n| दल | नेता |\n| --- | --- |\n| क | ख |\nअंत'),{})
        self.assertEqual(s,'structured');self.assertEqual(b[1]['rows'],[['क','ख']]);self.assertTrue(valid(b))
    def test_tabs(self):
        self.assertEqual(classify(self.q('Match the following:\nList I\tList II\nA\t1\nB\t2'),{})[1],'structured')
    def test_flattened(self):
        q=self.q('Consider the following pairs:\\nParty   Leader\\nA   B\\nC   D')
        o,r,_=process([q],{});self.assertEqual(o[0]['text'],q['text']);self.assertEqual(o[0]['answer'],'B');self.assertFalse(o[0]['practice_eligible']);self.assertEqual(len(r),1)
    def test_curated(self):
        q=self.q('Party Leader\\nA B');e={'source_text':q['text'],'content_blocks':[{'type':'table','headers':['Party','Leader'],'rows':[['A','B']]}]}
        self.assertEqual(classify(q,{'x':e})[1],'structured');e['source_text']='different';self.assertEqual(classify(q,{'x':e})[1],'curated_evidence_mismatch')
    def test_ragged(self):self.assertFalse(valid([{'type':'table','headers':['A','B'],'rows':[['a']]}]))
if __name__=='__main__':unittest.main()
