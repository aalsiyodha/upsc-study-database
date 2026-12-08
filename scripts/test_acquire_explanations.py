import unittest
from acquire_explanations import match,choose
class Tests(unittest.TestCase):
    def setUp(self):
        self.q={"id":"q1","text":"Which of the following numbers is prime?","options":["4","5","6","8"],"answer":"B"}
        self.r=dict(self.q,explanation="Five has exactly two positive divisors.",source="a")
    def test_exact(self):self.assertEqual(match(self.q,[self.r])[1],"strict_match")
    def test_conflict(self):self.assertEqual(match(self.q,[dict(self.r,answer="A")])[1],"answer_conflict")
    def test_missing_passage(self):self.assertIsNone(match(dict(self.q,passage="A passage"),[self.r])[0])
    def test_math_change(self):self.assertIsNone(match(dict(self.q,options=["-4","5","6","8"]),[self.r])[0])
    def test_reordered(self):self.assertIsNone(match(self.q,[dict(self.r,options=["5","4","6","8"],answer="A")])[0])
    def test_multiple(self):
        r=choose(self.q,[self.r,dict(self.r,source="b",explanation="Detailed explanation. "*60)])
        self.assertEqual([x["type"] for x in r],["short","detailed"])
        self.assertEqual(len({x["explanation_id"] for x in r}),2)
if __name__=="__main__":unittest.main()
