"""Conservative source-backed repairs. Never promote, rekey, or silently change answers."""
import collections,copy,hashlib,json,pathlib,re,argparse
from sqr_batches import corpus,detect,reconstruct
from sqr_reconcile import strict
from b004_content_layout import markdown,tabs,valid
OUT=pathlib.Path("r3")
def read(p):return [json.loads(s) for s in pathlib.Path(p).read_text().splitlines() if s.strip()]
def save(name,rows):
    OUT.mkdir(exist_ok=True)
    (OUT/name).write_text("".join(json.dumps(x,ensure_ascii=False,separators=(",",":"))+"\n" for x in rows))
def digest(q):return hashlib.sha256(json.dumps(q,sort_keys=True,ensure_ascii=False).encode()).hexdigest()
def tokens(s):return re.findall(r"\w+|[^\w\s]",s,flags=re.UNICODE)
def compact(s):return re.sub(r"\s+","",s)
def same(a,b):return strict(a)==strict(b)
def safe_answer(q,r,options):
    # Do not replace answer metadata; require known matching answer letter for changed choices.
    return q.get("answer") in ("A","B","C","D") and str(r.get("answer") or "").strip().upper()==q["answer"] and len(options)==4 and len(set(options))==4 and all(x.strip() for x in options)
def layout_evidence(q,rec):
    """Recover explicit table delimiters only, preserving source text and options."""
    imp=rec["comparisons"]["imports"]; orig=rec["comparisons"]["originals"]
    if not imp.get("match") or imp.get("method")!="exact_id" or not orig.get("match") or not orig.get("historical_hash_matches"):return None
    a=imp["match"]["record"]; b=orig["match"]["record"]
    if not same(a["text"],b["text"]):return None
    # Permit whitespace-only differences, not changed punctuation, symbols or words.
    if compact(q["text"])!=compact(a["text"]):return None
    if any(not same(q.get(k),a.get(k)) for k in ("options","passage","shared_stem")):return None
    blocks=markdown(a["text"]) or tabs(a["text"])
    if not blocks or not valid(blocks) or same(q.get("content_blocks"),blocks):return None
    return {"content_blocks":blocks}, {"method":"explicit_original_delimiters","source_url":b.get("source_url"),"source_sha256":b.get("source_sha256"),"import_revision":a.get("import_revision")}
def matching_evidence(q,rec):
    """Reconstruct only explicit matching boundaries; require same independent codes and answer."""
    p=reconstruct(q)
    if not p:return None,"no_deterministic_candidate"
    matches=[]
    for name in ("micro","cortex"):
        h=rec["comparisons"][name].get("match")
        if not h or h["score"]<.90:continue
        r=h["record"]
        opts=r.get("options") or []
        if not safe_answer(q,r,opts):continue
        if [compact(x) for x in opts]!=[compact(x) for x in p["options"]]:continue
        # Every original row cell must occur in the independent stem, in full.
        if not all(compact(c) in compact(r["text"]) for row in p["rows"] for c in row):continue
        matches.append((name,r))
    if not matches:return None,"independent_matching_table_or_key_unconfirmed"
    # The independent record supplies complete stem; no invented labels or headers.
    name,r=matches[0]
    if q.get("passage") or q.get("shared_stem") or q.get("image_reference"):return None,"context_requires_review"
    if any(not same(x["text"],r["text"]) for _,x in matches):return None,"alternate_stem_conflict"
    # Preserve all non-whitespace tokens from original stem and table cells; allow labels to move.
    needed=collections.Counter(tokens(q["text"]))
    for row in p["rows"]:
        for c in row:needed.update(tokens(c))
    if needed-collections.Counter(tokens(r["text"])):return None,"stem_token_loss"
    blocks=markdown(r["text"]) or tabs(r["text"])
    if not blocks or not valid(blocks):
        # Explicit cells recovered losslessly, but headings must be present in original text.
        m=re.search(r"(?is)\bList\s+I\s*\(([^)]+)\)\s*List\s+II\s*\(([^)]+)\)",q["text"])
        if not m:return None,"headings_unconfirmed"
        blocks=[{"type":"text","text":q["text"][:m.start()].strip()},
                {"type":"table","headers":["List I ("+m[1]+")","List II ("+m[2]+")"],"rows":[[chr(65+i)+". "+a,str(i+1)+". "+b] for i,(a,b) in enumerate(p["rows"])]}]
    if not valid(blocks):return None,"invalid_blocks"
    return ({"text":r["text"],"options":p["options"],"content_blocks":blocks},{"method":"independent_matching_codes_and_rows","provider":name,"source_url":r.get("source_url"),"source_sha256":r.get("source_sha256")}),None
def review():
    qs={q["id"]:q for q in corpus()}; rows=read("r2/reconciliation.jsonl")
    assert len(rows)==846 and len({r["question_id"] for r in rows})==846
    out=[]
    for rec in rows:
        q=qs[rec["question_id"]]
        im=rec["comparisons"]["imports"]; h=im.get("match"); a=h["record"] if h else None
        differences=[]
        if a:
            for k in ("text","options","passage","shared_stem","content_blocks"):
                if not same(q.get(k),a.get(k)):
                    differences.append({"field":k,"whitespace_only":isinstance(q.get(k),str) and isinstance(a.get(k),str) and compact(q[k])==compact(a[k])})
        out.append({"question_id":q["id"],"classification":rec["classification"],"differences":differences,"source_candidates":len(rec["source_recovery_candidates"]),"flags":rec["flags"]})
    save("review.jsonl",out)
    print("R3_REVIEW",len(out),dict(collections.Counter(d["field"] for r in out for d in r["differences"])))
def repair():
    qs={q["id"]:q for q in corpus()}; rows=read("r2/reconciliation.jsonl"); patches=[]; unresolved=[]
    for rec in rows:
        q=qs[rec["question_id"]]; result,reason=matching_evidence(q,rec)
        if not result:result=layout_evidence(q,rec)
        if result:
            changes,evidence=result
            patches.append({"question_id":q["id"],"original_sha256":digest(q),"changes":changes,"evidence":evidence,"status":"candidate_verified_against_source_rules"})
        else:
            unresolved.append({"question_id":q["id"],"reason":reason or "no_lossless_source_repair","flags":rec["flags"],"source_candidates":len(rec["source_recovery_candidates"])})
    save("patches.jsonl",patches);save("unresolved.jsonl",unresolved)
    print("R3_REPAIRS",len(patches),"unresolved",len(unresolved))
def validate():
    qs=corpus(); by={q["id"]:q for q in qs}; patches=read(OUT/"patches.jsonl"); unresolved=read(OUT/"unresolved.jsonl")
    assert len(patches)+len(unresolved)==846
    assert len({r["question_id"] for r in patches+unresolved})==846
    recs={r["question_id"]:r for r in read("r2/reconciliation.jsonl")}
    out=[]; changed=[]
    pm={r["question_id"]:r for r in patches}
    for old in qs:
        q=copy.deepcopy(old); p=pm.get(q["id"])
        if p:
            assert digest(old)==p["original_sha256"]
            assert set(p["changes"])<={"text","options","content_blocks"}
            rec=recs[q["id"]]
            expected=matching_evidence(old,rec)[0] or layout_evidence(old,rec)
            assert expected==(p["changes"],p["evidence"])
            q.update(p["changes"])
            assert valid(q["content_blocks"])
            if q.get("options"):
                assert len(q["options"])==4 and len(set(q["options"]))==4
            if "options" in p["changes"]:
                assert "matching_option_boundary" not in detect(q)
                assert "embedded_answer_codes" not in detect(q)
            # Refresh rendering signal for changed text, without changing eligibility or keys.
            from rendering_audit import annotate
            q=annotate(q)
            assert all(q.get(k)==old.get(k) for k in old.keys()-{"text","options","content_blocks","rendering"})
            changed.append(q["id"])
        else:assert q==old
        out.append(q)
    assert len(out)==len(qs)==len({q["id"] for q in out})
    save("questions-candidate.jsonl",out)
    report={"corpus":len(out),"targets":846,"candidate_repairs":len(changed),"unresolved":len(unresolved),"methods":dict(collections.Counter(p["evidence"]["method"] for p in patches)),"preserved_ids":True,"preserved_answers":True,"unchanged_non_targets":True,"promotion_allowed":False,"limitations":["Only rule-validated, source-backed candidates; no official visual verification","No changes to production data or eligibility","No PDF/OCR; no manual answer inference","Candidate corpus is not a complete stable release package"]}
    (OUT/"validation.json").write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("stage",choices=["review","repair","validate"]);a=p.parse_args();globals()[a.stage]()
