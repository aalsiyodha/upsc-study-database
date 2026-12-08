"""Read-only SQR experiments on immutable stable corpus. All candidates require review."""
import argparse, collections, hashlib, json, pathlib, re
from rendering_audit import inspect
ROOT=pathlib.Path("release")
OUT=pathlib.Path("sqr")
MATCH=re.compile(r"match\s+(?:list|the following)|list\s*[I1]\b.*list\s*(?:II|2)\b",re.I|re.S)
CODE=re.compile(r"(?<!\w)A\s*:\s*[1-9]\d*\s*,?\s*B\s*:\s*[1-9]\d*\s*,?\s*C\s*:\s*[1-9]\d*\s*,?\s*D\s*:\s*[1-9]\d*",re.I)
ROW=re.compile(r"^(.+?)\s+([1-4])\s*[.)]\s*(.+)$",re.S)
def read(p):
    return [json.loads(s) for s in p.read_text().splitlines() if s.strip()]
def write(name,rows):
    OUT.mkdir(exist_ok=True)
    (OUT/name).write_text("".join(json.dumps(r,ensure_ascii=False)+"\n" for r in rows))
def corpus():
    m=json.loads((ROOT/"manifest.json").read_text())
    b=(ROOT/"questions.jsonl").read_bytes()
    assert hashlib.sha256(b).hexdigest()==m["resources"]["questions.jsonl"]["sha256"]
    assert len(b)==m["resources"]["questions.jsonl"]["bytes"]
    return read(ROOT/"questions.jsonl")
def detect(q):
    t=q["text"]; o=q.get("options") or []; joined="\n".join([t]+o)
    flags=set().union(*(inspect(s) for s in [t]+o))
    if MATCH.search(joined) and o:
        if sum(bool(CODE.search(x)) for x in o)!=len(o) or any(len(CODE.findall(x))>1 for x in o):
            flags.add("matching_option_boundary")
    if any(len(CODE.findall(x))>1 for x in o):flags.add("embedded_answer_codes")
    if o and (len(o)!=4 or len(set(o))!=4 or not all(x.strip() for x in o)):flags.add("invalid_options")
    if re.search(r"\b(?:matrix|matrices|frequency|class interval|table|distribution|following pairs)\b",t,re.I):
        flags.add("layout_candidate")
    return sorted(flags)
def reconstruct(q):
    o=q.get("options") or []
    if len(o)!=4 or not MATCH.search(q["text"]):return None
    codes=CODE.findall(o[-1])
    if len(codes)!=4:return None
    # Require explicit outer answer labels and exact matching row numbering.
    tail=o[-1]
    first=CODE.search(tail)
    prefix=tail[:first.start()]
    if not re.search(r"\bA[.)]\s*$",prefix):return None
    last=re.sub(r"\s+A[.)]\s*$","",prefix)
    rows=[]
    for i,s in enumerate(o[:3]+[last],1):
        m=ROW.fullmatch(s.strip())
        if not m or int(m[2])!=i:return None
        rows.append([m[1].strip(),m[3].strip()])
    # Verify codes are explicitly separated, not inferred from numerical pattern.
    matches=list(CODE.finditer(tail))
    for i in range(1,4):
        if not re.fullmatch(r"\s*"+chr(65+i)+r"[.)]\s*",tail[matches[i-1].end():matches[i].start()]):return None
    if tail[matches[-1].end():].strip():return None
    if len(set(codes))!=4:return None
    return {"question_id":q["id"],"rows":rows,"options":codes,"status":"review_required","method":"explicit_matching_boundaries","original_sha256":hashlib.sha256(json.dumps(q,sort_keys=True,ensure_ascii=False).encode()).hexdigest()}
def audit():
    qs=corpus(); rows=[]
    for q in qs:
        flags=detect(q)
        if flags:rows.append({"question_id":q["id"],"year":q["year"],"paper":q["paper"],"flags":flags,"practice_eligible":q.get("practice_eligible")})
    write("audit.jsonl",rows)
    print("SQR_AUDIT",len(qs),len(rows),dict(collections.Counter(f for r in rows for f in r["flags"])))
def recover(method):
    qs=corpus(); rows=[]
    for q in qs:
        flags=detect(q)
        if method in ("rules","options","hybrid"):
            c=reconstruct(q)
            if c:rows.append(c)
        elif method=="math" and any(f in flags for f in ("layout_candidate","unbalanced_math_environment","unclosed_math_delimiter","table_row_width","table_header_width")):
            rows.append({"question_id":q["id"],"flags":flags,"status":"review_required","method":"math_layout_triage"})
        elif method=="baseline" and q.get("rendering",{}).get("review_required"):
            rows.append({"question_id":q["id"],"status":"review_required","method":"existing_rendering_audit"})
    write(method+".jsonl",rows)
def validate():
    qs={q["id"]:q for q in corpus()}
    metrics={}
    for p in sorted(OUT.glob("*.jsonl")):
        if p.name=="audit.jsonl":continue
        rows=read(p)
        ids={r["question_id"] for r in rows if "question_id" in r}
        assert ids<=qs.keys(),p
        repairs=[r for r in rows if "options" in r]
        for r in repairs:
            assert r==reconstruct(qs[r["question_id"]])
            assert len(r["rows"])==len(r["options"])==4
        metrics[p.stem]={"records":len(rows),"unique_questions":len(ids),"proposed_repairs":len(repairs),"independently_verified_repairs":0}
    (OUT/"validation.json").write_text(json.dumps(metrics,indent=2))
def consolidate():
    qs=corpus(); auditrows=read(OUT/"audit.jsonl")
    metrics=json.loads((OUT/"validation.json").read_text())
    report={"corpus":len(qs),"flagged":len(auditrows),"flags":dict(collections.Counter(f for r in auditrows for f in r["flags"])),"by_paper_year":dict(collections.Counter(str(r["paper"])+":"+str(r["year"]) for r in auditrows)),"methods":metrics,"verified_repairs":0,"promotion_allowed":False,"limitations":["Heuristic flags are not confirmed defects","Recovery candidates require independent review; no precision/recall claim without gold labels","No automatic publication"]}
    (OUT/"final-report.json").write_text(json.dumps(report,indent=2))
    print(json.dumps(report,indent=2))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("stage",choices=["audit","recover","validate","consolidate"]);p.add_argument("--method");a=p.parse_args()
    if a.stage=="recover":recover(a.method)
    else:globals()[a.stage]()
