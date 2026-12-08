import unittest
from content_integrity import date_options,duplicate,flags,source_fix
class IntegrityTests(unittest.TestCase):
    def test_date(self):
        q={"text":"What is the correct chronological sequence of the above events?","options":["1-2-2003","2-1-2003","3-2-2001","3-1-2002"]}
        self.assertEqual(date_options(q),["1-2-3","2-1-3","3-2-1","3-1-2"])
        self.assertIn("date_conversion",flags(q))
        q["text"]="When was the treaty signed?"
        self.assertIsNone(date_options(q))
    def test_duplicate(self):
        q={"text":"Which is correct? (a) Apple (b) Pear (c) Mango (d) Plum","options":["Apple","Pear","Mango","Plum"]}
        self.assertEqual(duplicate(q),"Which is correct?")
        q["options"][3]="Peach"
        self.assertIsNone(duplicate(q))
    def test_missing_entity(self):
        q={"text":"Eight students A, C, D, E, F, G and H sit around a circular table. B and D sit apart.","options":["1","2","3","4"],"answer":"A"}
        self.assertIn("missing_entity",flags(q))
        r=dict(q,text=q["text"].replace("A, C","A, B, C"))
        fix=source_fix(q,(.99,r),flags(q))
        self.assertEqual(fix[0]["text"],r["text"])
        r["answer"]="B"
        self.assertIsNone(source_fix(q,(.99,r),flags(q)))
    def test_missing_context(self):
        q={"text":"With reference to the above passage, which is correct?","options":["1","2","3","4"]}
        self.assertIn("context_loss",flags(q))
        q["passage"]="An existing passage."
        self.assertNotIn("context_loss",flags(q))
    def test_transcription(self):
        self.assertIn("transcription",flags({"text":"Question?","passage":"fewer than o hundred remain"}))
    def test_false_positive(self):
        self.assertEqual(flags({"text":"The distribution of powers between the Centre and States","options":["A","B","C","D"]}),[])
    def test_missing_statements(self):
        q={"text":"Which of the following must be true?","options":["I only","II only","Both I and II","Neither I nor II"]}
        self.assertIn("missing_statements",flags(q))
    def test_flattened(self):
        q={"text":"Consider the following pairs: Institution Founder 1. College Smith 2. Academy Jones Which is correct?","options":["1","2","Both","None"]}
        self.assertIn("flattened_table",flags(q))
if __name__=="__main__":unittest.main()
