"""Eligibility is a distribution policy, not answer verification.
Revalidate existing content conservatively; never invent or edit source material."""
import argparse, collections, json, pathlib, re, unicodedata
from rendering_audit import annotate
from b004_content_layout import valid, display, markdown, tabs

OBJECTIVE={"prelims-gs1","prelims-csat","capf-paper1"}
KEYS={"A","B","C","D"}
CONFLICT={"conflict","candidate_conflict"}
VISUAL=re.compile(r"\b(?:following|given|above|below|shown|accompanying)\s+(?:figure|diagram|graph|chart|map|table)\b|\b(?:figure|diagram|graph|chart|map|table)\s+(?:above|below|shown|given)\b",re.I)
PASSAGE=re.compile(r"\b(?:above|following|given|preceding|this)\s+passage\b|\b(?:based on|according to|in|from)\s+(?:the\s+)?passage\b",re.I)
PAIR_OPTIONS=re.compile(r"\b(?:which|select)\b.*\b(?:pair|pairs)\b",re.I|re.S)
PAIR_ROW=re.compile(r"^\s*(?:\d+|[IVX]+)[.)]\s+(.+)$",re.I)

def nonempty(x): return isinstance(x,str) and bool(x.strip())
def key(q): return isinstance(q.get("answer"),str) and q["answer"] in KEYS
def valid_options(q):
    o=q.get("options")
    return isinstance(o,list) and len(o)==4 and all(nonempty(x) for x in o) and len({re.sub(r"\s+", " ", unicodedata.normalize("NFC", x)).strip() for x in o})==4

def layout_evidence(q):
    t=display(q["text"])
    b=q.get("content_blocks")
    if b and valid(b) and any(x["type"]=="table" for x in b):
        return "existing_structured_table"
    if markdown(t) or tabs(t): return "explicit_table_delimiters"
    # Ordinary option-based pairs never required a separate table.
    if PAIR_OPTIONS.search(t) and len(t.splitlines())==1 and valid_options(q) and not VISUAL.search(t):
        if all(re.search(r"\s[-–—:]\s|\band\b",x,re.I) for x in q["options"]):
            return "self_contained_pair_options"
    # Explicit numbered pairs, each with both sides separated by a visible delimiter.
    rs=[m.group(1) for l in t.splitlines() if (m:=PAIR_ROW.match(l))]
    if len(rs)>=2 and all(re.search(r"\s[:|–—-]\s",r) and all(x.strip() for x in re.split(r"\s[:|–—-]\s",r,maxsplit=1)) for r in rs):
        return "explicit_numbered_pairs"
    return None

def normalize(q, explanation=None):
    r=dict(q)
    obj=q.get("paper") in OBJECTIVE or bool(q.get("options"))
    a=key(q)
    prev=q.get("eligibility_audit",{}).get("legacy") or {k:q.get(k) for k in ("practice_eligible","scoring_eligible","layout_review_required","content_structure_status","rendering")}
    reasons=[]
    if not nonempty(q.get("text")): reasons.append("missing_stem")
    if obj and not valid_options(q): reasons.append("incomplete_or_duplicate_options")
    if q.get("requires_review"): reasons.append("explicit_source_review_required")
    if q.get("image_reference"): reasons.append("visual_reference_requires_verification")
    if q.get("content_blocks") and not valid(q["content_blocks"]): reasons.append("invalid_content_blocks")
    if q.get("content_structure_status")=="curated_evidence_mismatch": reasons.append("curated_evidence_mismatch")
    if nonempty(q.get("text")):
        t=display(q["text"])
        if PASSAGE.search(t) and not any(nonempty(q.get(k)) for k in ("passage","shared_stem")) and not re.search(r"\b(?:read the following passage|passage)\s*:\s*\S.{150,}",t,re.S|re.I):
            reasons.append("passage_context_not_established")
        current=annotate(q)["rendering"]
        reasons.extend(x for x in current["issues"] if x!="existing_layout_review" and x!="image_reference_review")
        evidence=layout_evidence(q)
        if VISUAL.search(t) and evidence not in ("existing_structured_table","explicit_table_delimiters"):
            reasons.append("essential_table_or_visual_not_established")
        legacy=q.get("layout_review_required") or q.get("content_structure_status")=="layout_review_required" or "existing_layout_review" in q.get("rendering",{}).get("issues",[])
        if legacy and not evidence: reasons.append("legacy_layout_not_proven_complete")
        if legacy and evidence and not reasons:
            r["layout_review_required"]=False
            r["content_structure_status"]="structured" if evidence in ("existing_structured_table","explicit_table_delimiters") else "no_layout_signal"
            if evidence=="explicit_table_delimiters" and not r.get("content_blocks"):
                # Existing markup remains the authoritative representation.
                r["content_structure_status"]="no_layout_signal"
            r["rendering"]=annotate(r)["rendering"]
    else: evidence=None
    reasons=sorted(set(reasons))
    conflict=q.get("answer_check") in CONFLICT
    r["answer_available"]=a if obj else None
    r["answer_verification_status"]=(q.get("answer_check") or q.get("answer_status") or "unverified") if obj else "not_applicable"
    r["structural_integrity"]="review_required" if reasons else "complete_by_heuristic"
    r["practice_eligible"]=not reasons and a if obj else not reasons
    # Conflicts remain available for practice/review, but cannot decide marks.
    r["scoring_eligible"]=bool(obj and not reasons and a and not conflict)
    r["scoring_policy"]="not_applicable" if not obj else "excluded_structure" if reasons else "missing_answer" if not a else "conflicting_key" if conflict else "verified" if q.get("answer_check") in ("official","cross_source_agrees") else "provisional"
    r["eligibility_audit"]={"version":1,"legacy":prev,"structural_reasons":reasons,"layout_evidence":evidence,"practice_exclusion_reasons":reasons+([] if not obj or a else ["missing_answer"]),"scoring_exclusion_reasons":reasons+([] if not obj or a else ["missing_answer"])+(["conflicting_key"] if obj and conflict else [])}
    if explanation is not None:
        r["explanation_available"]=all(nonempty(explanation.get(k)) for k in ("short_explanation","detailed_explanation"))
    return r

def audit(rows, explanations=None):
    explanations=explanations or {}
    stats=collections.defaultdict(collections.Counter); details=[]; out=[]
    for q in rows:
        r=normalize(q, explanations.get(q["id"],{}));out.append(r)
        p=stats[q["paper"]];p["records"]+=1
        for f in ("practice_eligible","scoring_eligible"):
            p[f+"_before"]+=bool(q.get(f));p[f+"_after"]+=bool(r.get(f))
            p[f+"_recovered"]+=bool(r.get(f) and not q.get(f))
            p[f+"_newly_restricted"]+=bool(q.get(f) and not r.get(f))
        p["answers_available"]+=r["answer_available"] is True
        p["explanations_available"]+=r["explanation_available"]
        p["layout_cleared"]+=bool(q.get("layout_review_required") or "existing_layout_review" in q.get("rendering",{}).get("issues",[])) and not bool(r.get("layout_review_required") or "existing_layout_review" in r.get("rendering",{}).get("issues",[]))
        for reason in r["eligibility_audit"]["structural_reasons"]:p["restriction:"+reason]+=1
        if not r["practice_eligible"] or r!=q:
            details.append({"question_id":q["id"],"paper":q["paper"],"year":q.get("year"),"before":{k:q.get(k) for k in ("practice_eligible","scoring_eligible")},"after":{k:r.get(k) for k in ("practice_eligible","scoring_eligible","answer_available","explanation_available","scoring_policy")},"reasons":r["eligibility_audit"]["practice_exclusion_reasons"],"scoring_reasons":r["eligibility_audit"]["scoring_exclusion_reasons"],"layout_evidence":r["eligibility_audit"]["layout_evidence"]})
    return out,{"by_paper":{k:dict(v) for k,v in stats.items()},"records":len(out),"details":details,"limitations":"Heuristic structural revalidation; source-page and visual completeness not certified. CAPF only if present in input. Unverified scores are provisional."}

def main():
    p=argparse.ArgumentParser();p.add_argument("--folder",type=pathlib.Path,default=pathlib.Path("release"));a=p.parse_args()
    f=a.folder/"questions.jsonl";rs=[json.loads(l) for l in f.open() if l.strip()]
    out,report=audit(rs)
    # Candidate build has no explanation sidecar yet: do not claim absence from that stage.
    for r in out:r.pop("explanation_available",None)
    f.write_text("".join(json.dumps(r,ensure_ascii=False,separators=(",",":"))+"\n" for r in out))
    for name,flag in (("practice-questions.jsonl","practice_eligible"),("scoring-questions.jsonl","scoring_eligible")):
        (a.folder/name).write_text("".join(json.dumps(r,ensure_ascii=False)+"\n" for r in out if r[flag]))
    (a.folder/"eligibility-audit.json").write_text(json.dumps(report,ensure_ascii=False))
if __name__=="__main__":main()
