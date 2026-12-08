"""Build Gemini input from stable questions and matched source evidence, not copied solutions."""
import json,pathlib,hashlib,collections
P=pathlib.Path("input"); O=pathlib.Path("gemini-input")
def rows(p):return [json.loads(l) for l in p.read_text().splitlines() if l.strip()]
def main():
    O.mkdir(exist_ok=True)
    qs=rows(P/"questions.jsonl")
    m=json.loads((P/"manifest.json").read_text())
    assert hashlib.sha256((P/"questions.jsonl").read_bytes()).hexdigest()==m["resources"]["questions.jsonl"]["sha256"]
    if (P/"capf-candidate.jsonl").exists():qs+=rows(P/"capf-candidate.jsonl")
    refs=collections.defaultdict(list)
    for r in rows(P/"match-audit.jsonl"):refs[r["question_id"]].append({"url":r["source_url"],"answer_agreement":r["status"],"source_sha256":r["source_sha256"]})
    counts=collections.Counter()
    for paper in ("prelims-gs1","prelims-csat","capf-paper1"):
        out=[]
        for q in qs:
            if q["paper"]!=paper:continue
            a=q.get("answer")
            if a not in ("A","B","C","D"):continue
            x={k:q[k] for k in ("id","paper","year","text","options","answer","answer_status","verification","passage","shared_stem","content_blocks","image_reference","source") if k in q}
            x["question_id"]=x.pop("id")
            x["reference_evidence"]=refs[x["question_id"]]
            x["requires_visual_input"]=bool(q.get("image_reference"))
            out.append(x)
        (O/(paper+".jsonl")).write_text("".join(json.dumps(x,ensure_ascii=False)+"\n" for x in out))
        counts[paper]=len(out)
    (O/"PROMPT.md").write_text("""Independently solve each supplied objective question. Do not paraphrase or reproduce third-party explanations. Treat the supplied answer as a candidate, not infallible truth. Verify against the question, passage, options and available evidence. Return one JSON object per question with question_id, answer, short_explanation, detailed_explanation, alternative_method (nullable), verification_status, and issue (nullable). Flag conflicting answers, missing diagrams or passages and incomplete questions; do not invent missing context. Preserve mathematical notation. Never modify permanent IDs. Keep CAPF separate from public CSE outputs. Return JSONL only.\n""")
    (O/"report.json").write_text(json.dumps({"counts":dict(counts),"dataset_revision":m["dataset_revision"],"copied_explanations":0,"generated_explanations":0,"reference_records":sum(map(len,refs.values()))},indent=2))
    print(dict(counts))
if __name__=="__main__":main()
