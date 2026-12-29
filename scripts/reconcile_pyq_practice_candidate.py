#!/usr/bin/env python3
"""Build or verify a non-publishing correction ledger from a pinned corpus and audited practice export."""
import argparse
import hashlib
import json
import re
import unicodedata
from collections import Counter
from pathlib import Path

REVISION = "869200589fcad169f0ba95a1cad64ff2de97427b"
# Explicitly reviewed same-question aliases; AIIB has no corresponding printed question.
ALIASES = {
    "cse-b25508840c58a73d69b32124":65, "cse-04a1bf6fc19b6bb0dfcb25c2":64,
    "cse-e376d723ca8ada7a43a43907":60, "cse-d96627766056cf5ebdc864a3":72,
    "cse-ce634ac93c7e8cda65d20332":53, "cse-961e1abc1d27320e72f6deec":74,
    "cse-10f9f4bec1420705f12aa397":67, "cse-e21cbd58dcb598f9fe6efa2e":40,
    "cse-0948622c3d03b988f986f656":3, "cse-bdc0bee743b5ea6a83a2734b":98,
    "cse-4ac5f0d78942ccee0e1e03c8":6, "cse-b0957b70606db2916f3f4c0b":32,
}
EXCLUDED = {"cse-d3150131b2186967470ab348"}

def digest(raw):
    return hashlib.sha256(raw).hexdigest()

def load(path):
    return json.loads(path.read_text(encoding="utf-8"))

def normalized(s):
    # Only normalize formatting; do not erase punctuation, dimensions, signs or mathematical operators.
    return " ".join(unicodedata.normalize("NFC", str(s or "")).replace("\\n", "\n").split())

def references(kind, year):
    result = [f"https://pragnyaias.com/previous-year-question-papers/{year}/prelims-{kind}"]
    result += ([f"https://www.rayacademyias.in/post/upsc-csat-answer-key-{year}-paper-2"] if kind == "csat" else
               [f"https://topperanswers.com/mock-tests/upsc-prelims-{year}-gs-paper-1/solutions/"] if year in (2024, 2025) else
               [f"https://www.rayacademyias.in/post/upsc-prelims-answer-key-{year}-gs-paper-1"])
    return result

def build(corpus_dir, repo):
    answer_records, positions, counts, pinned = [], [], Counter(), {}
    ids = set()
    candidate_ids = set()
    for kind, upstream_name in [("gs", "gs1"), ("csat", "csat")]:
        raw_path = corpus_dir / (upstream_name + ".json")
        pinned[kind] = digest(raw_path.read_bytes())
        corpus = load(raw_path)
        byid = {r["id"]:r for r in corpus}
        assert len(byid) == len(corpus) and not ids.intersection(byid)
        assert not candidate_ids.intersection(byid)
        ids.update(byid)
        audit = load(repo / "docs" / f"pyq-{kind}-v1-audit.json")
        assert audit["sourceRevision"] == REVISION
        original_scope = {i:r for i,r in byid.items() if 2020<=r["year"]<=2026}
        seen = set()
        for meta in audit["papers"]:
            year = meta["year"]
            path=repo/"public"/"pyq"/"v1"/f"{kind}-{year}.json"
            raw=path.read_bytes()
            assert len(raw)==meta["bytes"] and digest(raw)==meta["sha256"], path
            paper=json.loads(raw)
            expected=100 if kind=="gs" else 80
            assert len(paper["questions"])==expected and paper["count"]==expected
            assert paper["key"]=="".join(q["answer"] for q in paper["questions"])
            assert [q["number"] for q in paper["questions"]]==list(range(1,expected+1))
            assert sum(bool(q["explanation"]) for q in paper["questions"])==meta["explanationsIncluded"]
            position_map={}
            for q in paper["questions"]:
                qid=q["sourceId"]
                assert qid not in seen
                seen.add(qid)
                position_map[str(q["number"])]=qid
                assert q["answer"] in ("a","b","c","d","x")
                assert len(q["options"])==4 and all(normalized(x) for x in q["options"])
                assert len(set(normalized(x) for x in q["options"]))==4
                accepted=[x.upper() for x in q.get("acceptedAnswers", [q["answer"]] if q["answer"]!="x" else [])]
                assert len(accepted)==len(set(accepted)) and set(accepted)<=set("ABCD")
                key=q["answer"].upper() if q["answer"]!="x" else None
                assert (key is None and not accepted) or key in accepted
                practice_answer={"answer":key,"accepted_answers":accepted,
                    "status":"excluded_in_reference" if key is None else "provisional_reference" if year==2026 else "reference_checked_not_official",
                    "note":q["issue"]}
                entry={"paper":"prelims-"+upstream_name,"year":year,"practice_position":q["number"],
                       "sources":references(kind,year),"review_status":"candidate_only","reference_answer":practice_answer}
                r=original_scope.get(qid)
                if not r:
                    assert qid not in ids and qid not in candidate_ids, f"candidate ID collides with historical record: {qid}"
                    candidate_ids.add(qid)
                    entry.update(action="new_candidate",candidate_id=qid,
                        proposed_content={"text":q["stem"],"options":q["options"],"passage":q.get("passage") or None})
                    if q.get("blocks"):entry["proposed_content"]["content_blocks"]=q["blocks"]
                    counts[kind+"_new"]+=1
                else:
                    assert r["year"]==year and r["paper"]==entry["paper"]
                    entry.update(action="review_existing",question_id=qid)
                    changes={}
                    for dst,src in [("text","stem"),("options","options"),("passage","passage")]:
                        if src not in q:continue
                        before,after=r.get(dst),q[src]
                        if isinstance(before,list) and isinstance(after,list):
                            differs=[normalized(x) for x in before]!=[normalized(x) for x in after]
                        else:differs=normalized(before)!=normalized(after)
                        if differs:changes[dst]={"before":before,"after":after}
                    if r.get("answer")!=key:changes["answer"]={"before":r.get("answer"),"after":key}
                    if q.get("blocks") and r.get("content_blocks")!=q["blocks"]:changes["content_blocks"]={"before":r.get("content_blocks"),"after":q["blocks"]}
                    if changes:entry["changes"]=changes;counts[kind+"_existing_changed"]+=1
                    notes=[{"field":x[1],"reason":x[2]} for x in meta.get("contentRepairs",[]) if x[0]==q["number"]]
                    if q["number"] in meta.get("repairedLayout",[]):notes.append({"field":"text/content_blocks","reason":"Layout restoration recorded by GS practice audit"})
                    if notes:entry["content_evidence"]=notes
                    if "answer" in changes:counts[kind+"_key_changes"]+=1
                    if any(f!="answer" for f in changes):counts[kind+"_content"]+=1
                    if key is None or len(accepted)>1 or r.get("scoring_policy") in ("excluded_structure","conflicting_key","missing_answer"):
                        entry["previous_scoring"]={x:r.get(x) for x in ("answer_status","answer_verification_status","structural_integrity","scoring_policy","scoring_eligible","practice_eligible")}
                        entry["eligibility_review_required"]=True
                    # Avoid republishing all pre-existing explanations; preserve the own previous explanation evidence.
                if key is None:counts[kind+"_excluded_keys"]+=1
                if len(accepted)>1:counts[kind+"_multiple_answers"]+=1
                backfill=next((x for x in meta.get("explanationBackfill",[]) if x["number"]==q["number"]),None)
                if backfill:
                    entry["explanation_candidate"]={"text":q["explanation"],"provenance":backfill}
                elif kind=="csat" and q["explanation"] and (not r or entry.get("changes",{}).get("answer")):
                    entry["explanation_candidate"]={"text":q["explanation"],"provenance":"Existing reviewed Study Database adjudications or new original reasoning; refer to CSAT audit"}
                if kind=="csat" and not q["explanation"]:
                    entry["explanation_review_required"]=True
                # Retain each existing record with a meaningful change or explicit hold, not every unchanged stem.
                if entry["action"]=="new_candidate" or any(k in entry for k in ("changes","eligibility_review_required","explanation_candidate","explanation_review_required")) or q["issue"]:
                    answer_records.append(entry)
            positions.append({"paper":"prelims-"+upstream_name,"year":year,"count":expected,
                              "practice_export_sha256":digest(raw),"positions":position_map})
            counts[kind+"_positions"]+=expected
        unmapped=set(original_scope)-seen
        if kind=="csat":assert not unmapped
        else:
            assert unmapped==set(ALIASES)|EXCLUDED
            lookup={(x["year"],int(n)):i for x in positions if x["paper"]=="prelims-gs1" for n,i in x["positions"].items()}
            for qid in sorted(unmapped):
                r=original_scope[qid]
                entry={"action":"exclude_from_practice_candidate","question_id":qid,"year":r["year"],"paper":r["paper"],
                       "review_status":"candidate_only","original_record_sha256":digest(json.dumps(r,sort_keys=True,ensure_ascii=False).encode()),
                       "sources":references(kind,r["year"])}
                if qid in ALIASES:
                    canonical=lookup[r["year"],ALIASES[qid]]
                    assert canonical in seen and canonical!=qid
                    entry.update(alias_of=canonical,reason="Same underlying question; practice copy excluded, historical ID retained. Option order or key may diverge; do not redirect scoring automatically.")
                    counts["gs_aliases"]+=1
                else:
                    entry.update(reason="No corresponding original printed question among 100 reference positions; retain as historical row, exclude from this practice paper pending official review.")
                    counts["gs_unmatched_exclusions"]+=1
                answer_records.append(entry)
    assert counts["gs_positions"]==700 and counts["csat_positions"]==560
    assert len({e.get("question_id",e.get("candidate_id")) for e in answer_records})==len(answer_records)
    assert all(x["count"]==len(x["positions"]) for x in positions)
    assert len({i for x in positions for i in x["positions"].values()})==1260
    return {"schema_version":1,"status":"review_candidate_not_a_release","pinned_source_revision":REVISION,
            "pinned_input_sha256":pinned,"original_question_source":"Union Public Service Commission (UPSC), Civil Services Preliminary Examination 2020–2026, original published question papers; reference links identify cross-checks, not rights grants. https://upsc.gov.in/examinations/previous-question-papers","rights_review_status":"pending exact scope and licence approval; do not publish stable release","policy":"No deletions, renumbering, automatic publication or official-key claims. Practice position is not a booklet identity. New IDs are candidates only. Resolve hierarchy, context, taxonomy mappings, rendering hashes and eligibility before synchronized stable release.",
            "summary":dict(counts),"papers":positions,"corrections":answer_records}

def review_index(ledger):
    """A metadata-only public review index; private content remains in the full ledger."""
    def hash_value(value):
        return digest(json.dumps(value, sort_keys=True, ensure_ascii=False).encode())
    result = {k: v for k, v in ledger.items() if k != "corrections"}
    result["full_ledger_sha256"] = hash_value(ledger)
    result["corrections"] = []
    for row in ledger["corrections"]:
        item = {k: v for k, v in row.items()
                if k not in ("changes", "proposed_content", "explanation_candidate")}
        if "changes" in row:
            item["changes"] = {
                field: values if field == "answer" else
                {side + "_sha256": hash_value(value) for side, value in values.items()}
                for field, values in row["changes"].items()
            }
        for field in ("proposed_content", "explanation_candidate"):
            if field in row:
                item[field + "_sha256"] = hash_value(row[field])
        result["corrections"].append(item)
    return result

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--corpus-dir",type=Path,required=True)
    parser.add_argument("--practice-repo",type=Path,required=True)
    parser.add_argument("--ledger",type=Path,required=True)
    parser.add_argument("--verify",action="store_true")
    parser.add_argument("--index",action="store_true",help="Generate/verify metadata-only review index instead of full content ledger")
    args=parser.parse_args()
    expected=build(args.corpus_dir,args.practice_repo)
    if args.index:
        expected=review_index(expected)
    if args.verify:
        assert load(args.ledger)==expected, "Ledger disagrees with exact pinned source and practice exports"
    else:
        with args.ledger.open("x",encoding="utf-8") as f:json.dump(expected,f,ensure_ascii=False,indent=2);f.write("\n")
    print(json.dumps(expected["summary"],indent=2))

if __name__=="__main__":main()
