"""Package MIT project reference explanations and original GS gap solutions for Gemini."""
import csv,io,json,hashlib,pathlib,collections,zipfile
from acquire_explanations import get,match,norm,letter,ORIGINAL
P=pathlib.Path("input"); O=pathlib.Path("gs-gemini-package")
def rows(p):return [json.loads(l) for l in p.read_text().splitlines() if l.strip()]
def main():
    O.mkdir(exist_ok=True)
    raw=get(ORIGINAL)
    assert hashlib.sha256(raw).hexdigest()=="b706613b6b51fd0102a0cc209faa1b614d03acbb8b4dcea69f6b198780701a38"
    pools=collections.defaultdict(list)
    for r in csv.DictReader(io.StringIO(raw.decode("utf-8-sig"))):
        label=norm(r["Paper"])
        if "csat" in label or "paper 2" in label or "paper ii" in label:continue
        if not ("gs" in label or "paper 1" in label):continue
        try:y=int(r["Year"])
        except ValueError:continue
        opts=[r.get("Option "+c,"") for c in "ABCD"];a=letter(r.get("Correct Answer"));e=(r.get("Explanation") or "").strip()
        if a and len(set(map(norm,opts)))==4 and len(e)>=20:
            pools[y].append(dict(text=r["Question"],options=opts,answer=a,explanation=e,passage=r.get("Passage") or ""))
    m=json.loads((P/"manifest.json").read_text())
    assert hashlib.sha256((P/"questions.jsonl").read_bytes()).hexdigest()==m["resources"]["questions.jsonl"]["sha256"]
    qs=[q for q in rows(P/"questions.jsonl") if q["paper"]=="prelims-gs1"]
    assert len(qs)==1643
    own=collections.defaultdict(list)
    for r in rows(pathlib.Path("data/explanations/gs-gap-original.jsonl")):own[r["question_id"]].append(r)
    out=[];counts=collections.Counter()
    for q in qs:
        r,status=match(q,pools[q["year"]]);refs=[]
        if r:refs.append(r["explanation"]);counts["mit_reference_questions"]+=1
        original=own[q["id"]]
        if original:
            assert all(x["answer"]==q.get("answer") for x in original)
            refs.extend(x["explanation"] for x in original);counts["original_reference_questions"]+=1
        if not refs:counts["missing_reference_questions"]+=1
        x={"question_id":q["id"],"question":q["text"],"options":q.get("options"),"answer":q.get("answer"),"reference_explanations":refs}
        for k in ("passage","shared_stem","content_blocks","image_reference"):
            if q.get(k):x[k]=q[k]
        out.append(x)
    (O/"gs-explanation-input.jsonl").write_text("".join(json.dumps(x,ensure_ascii=False)+"\n" for x in out))
    for i in range(0,len(out),150):
        (O/f"batch-{i//150+1:02d}.jsonl").write_text("".join(json.dumps(x,ensure_ascii=False)+"\n" for x in out[i:i+150]))
    license=get("https://raw.githubusercontent.com/mous9270/upsc/3ae6b120849344bf4d9d6d07f1f9d249e7197c64/LICENSE")
    (O/"THIRD_PARTY_NOTICES.md").write_bytes(b"Reference explanations: mous9270/upsc, pinned revision 3ae6b120849344bf4d9d6d07f1f9d249e7197c64. Project README explicitly describes the CSV and contributor originality requirement; MIT project license below. Individual third-party rights not independently audited. Preserve this notice with reused text.\n\n"+license)
    (O/"PROMPT.md").write_text("""Process each JSONL input record independently. Use the supplied reference explanations as evidence; validate against the question and options. Generate independently expressed concise (20–50 words) and detailed (80–150 words when useful) explanations, expanding only where needed. Do not simply paraphrase or reproduce source wording. Flag disagreement, missing context or unscored questions, preserving null answers. Do not change question IDs. Return downloadable JSONL with question_id, answer, short_explanation, detailed_explanation, status. Do not output question text or source branding. Process every row; report missing or disputed IDs. Use either the full file OR the numbered batches, not both.\n""")
    report={"total":len(out),**counts,"dataset_revision":m["dataset_revision"],"source_sha256":hashlib.sha256(raw).hexdigest()}
    (O/"report.json").write_text(json.dumps(report,indent=2));print(json.dumps(report))
    assert len({x["question_id"] for x in out})==1643
    assert counts["missing_reference_questions"]<=5, report
if __name__=="__main__":main()
