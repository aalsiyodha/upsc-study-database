import unittest
from eligibility_policy import normalize
class Eligibility(unittest.TestCase):
    def q(self,**kw):
        return dict({"id":"q","paper":"prelims-gs1","text":"Which one of the following pairs is correctly matched?","options":["A - B","C - D","E - F","G - H"],"answer":"A","answer_check":"unverified","practice_eligible":False,"scoring_eligible":False,"layout_review_required":True,"requires_review":False},**{}) | kw
    def test_pairs(self):
        r=normalize(self.q());self.assertTrue(r["practice_eligible"]);self.assertTrue(r["scoring_eligible"]);self.assertFalse(r["layout_review_required"]);self.assertEqual(r["scoring_policy"],"provisional")
    def test_conflict(self):
        r=normalize(self.q(answer_check="conflict"));self.assertTrue(r["answer_available"]);self.assertTrue(r["practice_eligible"]);self.assertFalse(r["scoring_eligible"])
    def test_missing(self):
        r=normalize(self.q(answer=None));self.assertFalse(r["answer_available"]);self.assertFalse(r["practice_eligible"])
    def test_missing_table(self):
        r=normalize(self.q(text="Consider the following table: Which is correct?"));self.assertFalse(r["practice_eligible"])
    def test_visual(self):
        self.assertFalse(normalize(self.q(image_reference={"url":"x"}))["practice_eligible"])
    def test_explanation_independent(self):
        r=normalize(self.q(answer_check="conflict"),{"short_explanation":"s","detailed_explanation":"d"});self.assertTrue(r["explanation_available"])
    def test_passage(self):
        self.assertFalse(normalize(self.q(text="According to the passage, which is correct?",layout_review_required=False))["practice_eligible"])
    def test_idempotent(self):
        r=normalize(self.q());self.assertEqual(r,normalize(r))
