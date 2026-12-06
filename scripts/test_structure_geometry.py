import unittest
from structure_geometry import blocks,compatible,stitch,ordered_columns
class GeometryTests(unittest.TestCase):
    def test_labels(self):
        self.assertEqual([x.get('label') for x in blocks('Intro\nI. first\nII. second\n1. relation')],[None,'I','II','1'])
    def test_columns(self):
        a,b=ordered_columns([(5,100,20,110,'left'),(320,50,350,60,'right')],600,800)
        self.assertEqual([a[0][4],b[0][4]],['left','right'])
    def test_stitch(self):
        a=dict(owner='q1',segment=1,anchors=[.1,.4],open_end=True,rows=[['H','V'],['1','A']])
        b=dict(owner='q1',segment=2,anchors=[.11,.4],open_start=True,rows=[['H','V'],['2','B']])
        self.assertEqual(stitch(a,b)['rows'],[['H','V'],['1','A'],['2','B']])
        self.assertIsNone(stitch(a,dict(b,owner='q2')))
        self.assertIsNone(stitch(a,dict(b,new_question=True)))
        self.assertIsNone(stitch(a,dict(b,anchors=[.1,.8])))
if __name__=='__main__':unittest.main()
