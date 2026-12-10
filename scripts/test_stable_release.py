import hashlib
import json
import pathlib
import tempfile
import unittest
from stable_release import prepare, validate, validate_extensions, PAYLOADS, CSAT_EXPLANATIONS

class TestRelease(unittest.TestCase):
    revision="a"*40
    def fixture(self, root, *, csat=False):
        q={"id":"q","paper":"prelims-gs1","exam":"upsc-cse","year":2020,"text":"Example",
           "hierarchy":{"paper_id":"p","parent_question_id":"parent","context_ids":[]}}
        data={"questions.jsonl":json.dumps(q)+"\n",
              "taxonomy.json":json.dumps({"nodes":[{"id":"c","parent_id":None}],"redirects":{}}),
              "question-mappings.jsonl":json.dumps({"question_id":"q","concept_id":"c"})+"\n",
              "knowledge-graph.jsonl":"",
              "papers.json":json.dumps({"papers":[{"id":"p","paper":"prelims-gs1","question_ids":["q"]}],"parents":[{"id":"parent","child_ids":["q"]}],"contexts":[]})}
        if csat:
            for i, answer in (("csat-a", "A"), ("csat-unscored", None)):
                item = {**q, "id": i, "paper": "prelims-csat", "answer": answer,
                        "hierarchy": {"paper_id": "pc", "parent_question_id": "parent-" + i, "context_ids": []}}
                data["questions.jsonl"] += json.dumps(item) + "\n"
            papers = json.loads(data["papers.json"])
            papers["papers"].append({"id": "pc", "paper": "prelims-csat", "question_ids": ["csat-a", "csat-unscored"]})
            papers["parents"].extend({"id": "parent-" + i, "child_ids": [i]} for i in ("csat-a", "csat-unscored"))
            data["papers.json"] = json.dumps(papers)
        root.mkdir()
        for n,s in data.items():(root/n).write_text(s,encoding="utf-8")
        resources={n:{"bytes":len((root/n).read_bytes()),"sha256":hashlib.sha256((root/n).read_bytes()).hexdigest()} for n in PAYLOADS}
        m={"dataset_revision":self.revision,"resources":resources,"records":3 if csat else 1,"concepts":1,"mappings":1,"mapped_questions":1,"graph_edges":0,"papers":2 if csat else 1}
        (root/"manifest.json").write_text(json.dumps(m))
        return root
    def approval(self):
        return {"approved":True,"dataset_revision":self.revision,"build_run_id":"123","reviewer":"maintainer","evidence":["source review"]}
    def release(self,p,previous=None,tag="v1.0.0",rights=None,csat_explanations=None):
        prepare(p,previous,tag,"1.0.0",self.revision,"123",self.approval() if rights is None else rights,
                "## "+tag+"\n- Test release\n",False,csat_explanations=csat_explanations)
    def test_initial_and_patch(self):
        with tempfile.TemporaryDirectory() as d:
            r=pathlib.Path(d)
            old=self.fixture(r/"old")
            self.release(old)
            self.assertEqual(validate(old)[0]["distribution_status"],"stable")
            new=self.fixture(r/"new")
            self.release(new,old,"v1.0.1")
            self.assertEqual(validate(new)[0]["compatibility"]["previous_release"],"v1.0.0")
    def test_optional_resources(self):
        with tempfile.TemporaryDirectory() as d:
            p=self.fixture(pathlib.Path(d)/"candidate")
            self.release(p)
            m=validate(p)[0]
            self.assertEqual(set(m["optional_resources"]),{"identifiers.json","corrections.json","relationship-types.json"})
            for n,v in m["optional_resources"].items():
                self.assertEqual(hashlib.sha256((p/n).read_bytes()).hexdigest(),v["sha256"])
            self.assertEqual(json.loads((p/"identifiers.json").read_text())["papers"][0]["subject_id"],"upsc-cse:prelims-gs1")
    def test_correction_fields(self):
        from release_extensions import corrections
        a=({},{"q":{"answer":"A","scoring_eligible":True}},{},{},set(),set())
        b=({},{"q":{"answer":"B","scoring_eligible":False}},{},{},set(),set())
        self.assertEqual(corrections(a,b)[0]["changed_fields"],["answer","scoring_eligible"])
    def test_related_rejects_wrong_revision(self):
        from release_extensions import related_index
        with tempfile.TemporaryDirectory() as d:
            p=self.fixture(pathlib.Path(d)/"candidate")
            with self.assertRaises(ValueError):
                related_index({"dataset_revision":"b"*40},validate(p),p,{"sha256":"test"})
    def test_related_rejects_stale_source_hash(self):
        from release_extensions import related_index
        with tempfile.TemporaryDirectory() as d:
            p=self.fixture(pathlib.Path(d)/"candidate")
            with self.assertRaisesRegex(ValueError,"source hash mismatch"):
                related_index({"dataset_revision":self.revision,"corpus_sha256":"old"},validate(p),p,{"sha256":"new"})
    def test_hash_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            p=self.fixture(pathlib.Path(d)/"candidate")
            (p/"questions.jsonl").write_text("tampered")
            with self.assertRaises(ValueError):self.release(p)
    def test_rights_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            p=self.fixture(pathlib.Path(d)/"candidate")
            with self.assertRaises(ValueError):self.release(p,rights={})
    def test_revision_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            p=self.fixture(pathlib.Path(d)/"candidate")
            with self.assertRaises(ValueError):validate(p,"b"*40)
    def test_existing_version_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            r=pathlib.Path(d)
            old=self.fixture(r/"old")
            self.release(old)
            with self.assertRaises(ValueError):self.release(self.fixture(r/"new"),old)
    def test_optional_validation_rejects_missing_and_wrong_revision(self):
        from stable_release import validate_extensions
        for name in ("identifiers.json", "corrections.json", "relationship-types.json"):
            with self.subTest(name=name), tempfile.TemporaryDirectory() as d:
                p=self.fixture(pathlib.Path(d)/"candidate")
                self.release(p)
                m=validate(p)[0]
                m["optional_resources"][name]["dataset_revision"]="b"*40
                with self.assertRaisesRegex(ValueError,"revision/schema"):
                    validate_extensions(p,m)
                m["optional_resources"][name]["dataset_revision"]=self.revision
                (p/name).unlink()
                with self.assertRaisesRegex(ValueError,"inventory"):
                    validate_extensions(p,m)
    def test_optional_validation_rejects_tampered_payload(self):
        from stable_release import validate_extensions
        with tempfile.TemporaryDirectory() as d:
            p=self.fixture(pathlib.Path(d)/"candidate")
            self.release(p)
            m=validate(p)[0]
            (p/"corrections.json").write_text("{}")
            with self.assertRaisesRegex(ValueError,"hash mismatch"):
                validate_extensions(p,m)
    def test_distinct_release_and_build_revision(self):
        from stable_release import validate_extensions
        with tempfile.TemporaryDirectory() as d:
            p=self.fixture(pathlib.Path(d)/"candidate")
            prepare(p,None,"v1.0.1","1.0.0",self.revision,"123",self.approval(),
                    "## v1.0.1\n- Packaging patch\n",False,release_revision="b"*40)
            m=validate(p,self.revision)[0]
            self.assertEqual(m["release_revision"],"b"*40)
            self.assertEqual(m["dataset_revision"],self.revision)
            validate_extensions(p,m)
            self.assertTrue(all(v["dataset_revision"]==self.revision for v in m["optional_resources"].values()))
    def csat_source(self, root, rows):
        path = root / "editorial-csat.jsonl"
        path.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")
        return path

    def test_csat_optional_emission_preserves_legacy_gs_contract(self):
        with tempfile.TemporaryDirectory() as d:
            root = pathlib.Path(d)
            p = self.fixture(root / "candidate", csat=True)
            src = self.csat_source(root, [
                {"question_id": "csat-unscored", "answer": None, "explanation": "Original note"},
                {"question_id": "csat-a", "answer": "A", "explanation": "Worked reasoning", "reference_urls": []},
            ])
            self.release(p, csat_explanations=src)
            m = validate(p)[0]
            actual = [json.loads(line) for line in (p / CSAT_EXPLANATIONS).read_text().splitlines()]
            self.assertEqual(actual, [
                {"question_id": "csat-a", "answer": "A", "status": "ok", "explanation": "Worked reasoning"},
                {"question_id": "csat-unscored", "answer": None, "status": "unscored", "explanation": "Original note"},
            ])
            gs = {"question_id": "q", "answer": None, "status": "unscored",
                  "short_explanation": "Legacy short", "detailed_explanation": "Legacy detail"}
            raw = (json.dumps(gs) + "\n").encode()
            (p / "explanations.jsonl").write_bytes(raw)
            m["optional_resources"]["explanations.jsonl"] = {
                "schema_version": 1, "dataset_revision": self.revision, "bytes": len(raw),
                "sha256": hashlib.sha256(raw).hexdigest(), "records": 1,
                "corpus_sha256": m["resources"]["questions.jsonl"]["sha256"],
            }
            validate_extensions(p, m)
            m["optional_resources"][CSAT_EXPLANATIONS]["corpus_sha256"] = "bad-data"
            with self.assertRaisesRegex(ValueError, "CSAT explanation revision"):
                validate_extensions(p, m)

    def test_rejects_partial_wrong_paper_wrong_key_blank_and_legacy_fields(self):
        a = {"question_id": "csat-a", "answer": "A", "explanation": "Worked reasoning"}
        b = {"question_id": "csat-unscored", "answer": None, "explanation": "Original note"}
        for rows, error in (
            ([a], "coverage"), ([a, a], "duplicate"), ([a, {**b, "question_id": "q"}], "coverage"),
            ([{**a, "answer": "B"}, b], "invalid CSAT"),
            ([{**a, "explanation": "  "}, b], "invalid CSAT"),
            ([{**a, "short_explanation": "Legacy"}, b], "invalid CSAT"),
            ([a, {**b, "status": "ok"}], "invalid CSAT"),
        ):
            with self.subTest(rows=rows), tempfile.TemporaryDirectory() as d:
                root = pathlib.Path(d)
                p = self.fixture(root / "candidate", csat=True)
                with self.assertRaisesRegex(ValueError, error):
                    self.release(p, csat_explanations=self.csat_source(root, rows))
                self.assertFalse((p / CSAT_EXPLANATIONS).exists())

    def test_csat_review_fields_stay_separate_from_canonical_answer_and_gs(self):
        with tempfile.TemporaryDirectory() as d:
            root = pathlib.Path(d)
            p = self.fixture(root / "candidate", csat=True)
            canonical_before = (p / "questions.jsonl").read_bytes()
            rows = [
                {"question_id": "csat-a", "answer": "A", "status": "review_required",
                 "explanation": "Original work for the printed booklet",
                 "review_reasons": ["  Source choice order differs  "],
                 "explanation_applies_to": "official_booklet", "official_accepted_answers": ["B", "D"]},
                {"question_id": "csat-unscored", "answer": None, "status": "review_required",
                 "explanation": "Original note for item with no confirmed accepted key",
                 "review_reasons": ["Official disposition not verified"],
                 "explanation_applies_to": "official_booklet", "official_accepted_answers": []},
            ]
            self.release(p, csat_explanations=self.csat_source(root, rows))
            released = [json.loads(line) for line in (p / CSAT_EXPLANATIONS).read_text().splitlines()]
            self.assertEqual([q["answer"] for q in released], ["A", None])
            self.assertEqual([q["official_accepted_answers"] for q in released], [["B", "D"], []])
            self.assertEqual(released[0]["review_reasons"], ["Source choice order differs"])
            self.assertEqual((p / "questions.jsonl").read_bytes(), canonical_before)
            validate_extensions(p, validate(p)[0])

    def test_csat_review_metadata_is_required_and_never_changes_key_or_clean_shape(self):
        a = {"question_id": "csat-a", "answer": "A", "status": "review_required",
             "explanation": "Original note", "review_reasons": ["Official key differs"],
             "explanation_applies_to": "official_booklet", "official_accepted_answers": ["B"]}
        b = {"question_id": "csat-unscored", "answer": None, "explanation": "Clean note"}
        for changes, error in (
            ({"answer": "B"}, "invalid CSAT explanation"),
            ({"status": "ok"}, "invalid CSAT explanation"),
            ({"review_reasons": []}, "invalid CSAT review metadata"),
            ({"review_reasons": [" "]}, "invalid CSAT review metadata"),
            ({"review_reasons": "not an array"}, "invalid CSAT review metadata"),
            ({"explanation_applies_to": "canonical_snapshot"}, "invalid CSAT review metadata"),
            ({"official_accepted_answers": None}, "invalid CSAT review metadata"),
            ({"official_accepted_answers": ["B", "B"]}, "invalid CSAT review metadata"),
            ({"official_accepted_answers": ["E"]}, "invalid CSAT review metadata"),
            ({"official_accepted_answers": "B"}, "invalid CSAT review metadata"),
        ):
            with self.subTest(changes=changes), tempfile.TemporaryDirectory() as d:
                root = pathlib.Path(d)
                p = self.fixture(root / "candidate", csat=True)
                with self.assertRaisesRegex(ValueError, error):
                    self.release(p, csat_explanations=self.csat_source(root, [{**a, **changes}, b]))
                self.assertFalse((p / CSAT_EXPLANATIONS).exists())

    def test_candidate_rejects_stable_and_unlisted_assets(self):
        from stable_release import validate_candidate
        with tempfile.TemporaryDirectory() as d:
            p=self.fixture(pathlib.Path(d)/"candidate")
            validate_candidate(p,self.revision)
            (p/"unexpected.json").write_text("{}")
            with self.assertRaises(ValueError):validate_candidate(p,self.revision)
            (p/"unexpected.json").unlink()
            self.release(p)
            with self.assertRaises(ValueError):validate_candidate(p,self.revision)
    def test_explanations_preserved_only_for_unchanged_core(self):
        from release_extensions import digest
        from stable_release import validate_extensions
        with tempfile.TemporaryDirectory() as d:
            r=pathlib.Path(d)
            old=self.fixture(r/"old")
            self.release(old)
            ex=old/"explanations.jsonl"
            ex.write_text(json.dumps({"question_id":"q","answer":None,"status":"unscored","short_explanation":"Short","detailed_explanation":"Detailed"})+"\n")
            m=validate(old)[0]
            m["optional_resources"]["explanations.jsonl"]={**digest(ex),"schema_version":1,"dataset_revision":self.revision,"corpus_sha256":m["resources"]["questions.jsonl"]["sha256"],"records":1}
            (old/"manifest.json").write_text(json.dumps(m))
            validate_extensions(old,m)
            new=self.fixture(r/"new")
            self.release(new,old,"v1.0.1")
            self.assertEqual((new/"explanations.jsonl").read_bytes(),ex.read_bytes())
            bad=self.fixture(r/"bad")
            q=json.loads((bad/"questions.jsonl").read_text());q["text"]="Changed"
            (bad/"questions.jsonl").write_text(json.dumps(q)+"\n")
            m=json.loads((bad/"manifest.json").read_text());m["resources"]["questions.jsonl"]=digest(bad/"questions.jsonl")
            (bad/"manifest.json").write_text(json.dumps(m))
            with self.assertRaisesRegex(ValueError,"updated explanation asset required"):
                self.release(bad,old,"v1.0.1")
    def test_single_publication_contract(self):
        root=pathlib.Path(__file__).resolve().parents[1]/".github/workflows"
        for p in root.glob("*.yml"):
            if p.name!="stable-release.yml":
                for forbidden in ("gh release create", "gh release edit", "gh release upload", "STUDY_LAB_DISPATCH_TOKEN"):
                    self.assertNotIn(forbidden,p.read_text(),p.name)
        publisher=(root/"stable-release.yml").read_text()
        self.assertIn('.path==".github/workflows/build-release.yml"',publisher)
        self.assertIn("study-database-stable-release",publisher)
        self.assertIn("diff -qr candidate uploaded",publisher)
        self.assertIn("STUDY_LAB_DISPATCH_TOKEN",publisher)

    def test_mandatory_explanations_gate(self):
        with tempfile.TemporaryDirectory() as d:
            p=self.fixture(pathlib.Path(d)/"candidate",csat=True)
            with self.assertRaisesRegex(ValueError,"mandatory GS and CSAT"):
                prepare(p,None,"v1.0.1","1.0.0",self.revision,"123",self.approval(), "## v1.0.1\n- Test\n",False,require_explanations=True)

if __name__=="__main__":unittest.main()
