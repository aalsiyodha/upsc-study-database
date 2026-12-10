import json
from pathlib import Path
import tempfile
import unittest

from apply_csat_source_corrections import apply_corrections


class ApplyReviewedCorrections(unittest.TestCase):
    def setUp(self):
        self.workspace = tempfile.TemporaryDirectory()
        self.addCleanup(self.workspace.cleanup)
        self.root = Path(self.workspace.name)
        self.corpus = self.root/"stable.jsonl"
        self.overlay = self.root/"overlay.jsonl"
        self.output = self.root/"candidate.jsonl"
        self.source = {"id":"id1","paper":"prelims-csat","year":2025,
                       "text":"Incomplete stem","options":["A","B","C","D"],
                       "answer":"C","practice_eligible":False,"scoring_eligible":False,
                       "release_status":"review_required","requires_review":True,
                       "hierarchy":{"question_id":"id1","order_status":"unknown"}}
        self.untouched = ' { "id":"id2","paper":"prelims-gs1" }\r\n'
        self.corpus.write_bytes((json.dumps(self.source)+"\n"+self.untouched).encode())
        self.patch = {"question_id":"id1","year":2025,"paper":"prelims-csat",
                      "source_booklet_series":"A","source_question_number":12,
                      "changes":{"text":{"before":"Incomplete stem","after":"Restored stem"},
                                 "options":{"before":["A","B","C","D"],"after":["A","B","C","D restored"]}},
                      "sources":["https://www.upsc.gov.in/source.pdf#page=3"],
                      "reason":"Restore a missing sentence and the clipped fourth option."}

    def write(self, *rows):
        self.overlay.write_text(''.join(json.dumps(q)+'\n' for q in rows), encoding="utf-8")

    def test_applies_only_exact_reviewed_fields_preserving_flags_and_original(self):
        self.write(self.patch)
        original = self.corpus.read_bytes()
        self.assertEqual(apply_corrections(self.corpus,self.overlay,self.output),1)
        parsed,rest = self.output.read_bytes().split(b'\n',1)
        self.assertEqual(json.loads(parsed),{**self.source,"text":"Restored stem","options":["A","B","C","D restored"]})
        self.assertEqual(rest,self.untouched.encode())
        self.assertEqual(self.corpus.read_bytes(),original)

    def test_untouched_after_stale_before_or_mismatched_year(self):
        for row,reason in [
            ({**self.patch,"changes":{"text":{"before":"restored","after":"New"}}},"exact before text mismatch"),
            ({**self.patch,"year":2024},"year/paper mismatch"),
        ]:
            with self.subTest(row=row):
                self.write(row)
                with self.assertRaisesRegex(ValueError, reason):
                    apply_corrections(self.corpus,self.overlay,self.output)
                self.assertFalse(self.output.exists())

    def test_rejects_duplicate_and_unknown_ids_atomically(self):
        self.write(self.patch,self.patch)
        with self.assertRaisesRegex(ValueError,"duplicate question_id"):
            apply_corrections(self.corpus,self.overlay,self.output)
        self.write(self.patch,{**self.patch,"question_id":"unknown"})
        with self.assertRaisesRegex(ValueError,"absent from corpus"):
            apply_corrections(self.corpus,self.overlay,self.output)
        self.assertFalse(self.output.exists())

    def test_rejects_nonapproved_fields_and_option_reordering(self):
        for changes,why in [
            ({"answer":{"before":"C","after":"D"}},"only text and ordered options"),
            ({"options":{"before":["A","B","C","D"],"after":["A","C","B","D"]}},"moved to another slot"),
            ({"options":{"before":["A","B","C","D"],"after":["A","B","C"," "]}},"four distinct"),
        ]:
            with self.subTest(changes=changes):
                self.write({**self.patch,"changes":changes})
                with self.assertRaisesRegex(ValueError,why):
                    apply_corrections(self.corpus,self.overlay,self.output)
        self.assertFalse(self.output.exists())

    def test_input_and_any_existing_file_cannot_be_replaced(self):
        self.write(self.patch)
        original=self.corpus.read_bytes()
        for path in (self.corpus,self.overlay):
            with self.assertRaisesRegex(ValueError,"output already exists"):
                apply_corrections(self.corpus,self.overlay,path)
        self.assertEqual(self.corpus.read_bytes(),original)
