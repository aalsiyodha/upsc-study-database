"""Objective explanation acquisition. No changes to the public concept graph."""
import csv,io,json,re,hashlib,pathlib,collections,concurrent.futures,unicodedata
from urllib.request import urlopen,Request
from compare_objective_reference import canonical,similarity,option_alignment,BASE
P=pathlib.Path("input");O=pathlib.Path("explanation-review")
ORIGINAL="https://raw.githubusercontent.com/mous9270/upsc/3ae6b120849344bf4d9d6d07f1f9d249e7197c64/public/upscpyqs.csv"
def get(url):
    with urlopen(Request(url,headers={"User-Agent":"UPSC-Study-Database acquisition"}),timeout=45) as r:return r.read()
def hashstr(s):return hashlib.sha256(s.encode()).hexdigest()
def norm(s):return " ".join(unicodedata.normalize("NFKC",str(s or "")).split()).casefold()
def rows(p):return [json.loads(l) for l in p.read_text().splitlines() if l.strip()]
def write(p,rs):p.write_text("".join(json.dumps(r,ensure_ascii=False)+"\n" for r in rs))
def letter(s):return str(s or "").strip().upper() if str(s or "").strip().upper() in "ABCD" and len(str(s or "").strip())==1 else None
def source_csv(spec):
    sid,url,paper,year=spec
    try:
        b=get(url);h=hashlib.sha256(b).hexdigest();reader=csv.DictReader(io.StringIO(b.decode("utf-8-sig")));out=[]
        for r in reader:
            p=paper
            if not p:
                label=norm(r.get("Paper"))
                p="prelims-csat" if "csat" in label or re.search(r"paper\s*[-–]?\s*(?:2|ii)\b",label) else "prelims-gs1" if "gs" in label or "paper 1" in label else None
            try:y=int(year or r.get("Year"))
            except (ValueError,TypeError):continue
            t=r.get("Question") or "";opts=[r.get("Option "+c) or r.get("Option_"+c) or "" for c in "ABCD"]
            a=letter(r.get("Correct Answer") or r.get("Correct_Answer"));e=(r.get("Explanation") or "").strip()
            if p and t and a and len(set(map(norm,opts)))==4 and all(opts) and len(e)>=20:
                out.append(dict(paper=p,year=y,text=t,options=opts,answer=a,passage=r.get("Passage") or "",explanation=e,source=sid,url=url,sha256=h))
        return spec,out,None,reader.fieldnames
    except Exception as e:return spec,[],repr(e),[]
def match(q,pool):
    opts=q.get("options") or [];a=letter(q.get("answer"))
    if not a or len(opts)!=4 or len(set(map(norm,opts)))!=4:return None,"invalid_local"
    # Preserve signs, numerical values and option order for accepted evidence.
    qo=list(map(norm,opts));qt=norm(q["text"]);candidates=[]
    for r in pool:
        ro=list(map(norm,r["options"]))
        if sorted(qo)!=sorted(ro):continue
        s=similarity(canonical(q["text"]),canonical(r["text"]))
        if s<.97:continue
        if qt!=norm(r["text"]):continue
        if q.get("passage") or q.get("shared_stem") or re.search(r"\b(?:above|following|given)\s+passage\b",qt):
            if not r.get("passage") or norm(q.get("passage") or q.get("shared_stem"))!=norm(r["passage"]):continue
        if q.get("image_reference"):continue # visual identity not verified
        if ro[ord(r["answer"])-65]!=qo[ord(a)-65]:return None,"answer_conflict"
        # Letter references in explanation can become misleading if options reordered.
        if qo!=ro:continue
        candidates.append(r)
    unique={hashstr(norm(r["explanation"])):r for r in candidates}
    if len(unique)>1:return None,"ambiguous"
    return (next(iter(unique.values())),"strict_match") if unique else (None,"unmatched")
def choose(q,items):
    # No AI rewriting, no truncated solutions; length is a display heuristic only.
    dedup={hashstr(norm(x["explanation"])):x for x in items}
    ranked=sorted(dedup.values(),key=lambda x:(len(x["explanation"]),x["source"]))
    result=[]
    for i,r in enumerate(ranked):
        e=r["explanation"];kind="short" if len(e)<=500 else "detailed"
        result.append({"explanation_id":"exp-"+hashstr(q["id"]+"\0"+norm(e))[:24],"question_id":q["id"],"language":"en","type":kind,"answer":q["answer"],"explanation":e,"verification":"answer_matched","display_order":i+1})
    return result
def main():
    O.mkdir(exist_ok=True)
    qs=rows(P/"questions.jsonl");assert len(qs)==35756
    capf=P/"capf-candidate.jsonl"
    if capf.exists():qs+=rows(capf)
    target=[q for q in qs if q["paper"] in ("prelims-gs1","prelims-csat","capf-paper1")]
    assert len({q["id"] for q in target})==len(target)
    specs=[("mous9270",ORIGINAL,None,None)]
    for paper,folder,tag in [("prelims-gs1","gs","GS"),("prelims-csat","csat","CSAT")]:
        for y in sorted({q["year"] for q in target if q["paper"]==paper}):specs.append(("microthemes",BASE+f"PRELIMS/{folder}/UPSC_PYQ_{y}_{tag}.csv",paper,y))
    for y in sorted({q["year"] for q in target if q["paper"]=="capf-paper1"}):specs.append(("microthemes",BASE+f"output/capf/capf%20{y}/capf_{y}_GAI.csv","capf-paper1",y))
    pools=collections.defaultdict(list);inventory=[];stats=collections.Counter();coverage=collections.defaultdict(set);audit=[];published=[]
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
        for spec,rs,err,headers in ex.map(source_csv,specs):
            inventory.append({"source":spec[0],"url":spec[1],"eligible_rows":len(rs),"error":err,"headers":headers})
            for r in rs:pools[(r["source"],r["paper"],r["year"])].append(r)
    from explanation_source_adapters import acquire
    extra,adapter_report=acquire(sorted({q["year"] for q in target if q["paper"]=="prelims-csat"}))
    for r in extra:pools[(r["source"],r["paper"],r["year"])].append(r)
    providers=sorted({k[0] for k in pools})
    for q in target:
        matches=[]
        for sid in providers:
            r,status=match(q,pools[(sid,q["paper"],q["year"])])
            stats[(sid,q["paper"],status)]+=1
            if r:
                coverage[(sid,q["paper"])].add(q["id"]);matches.append(r)
                audit.append({"question_id":q["id"],"source":sid,"source_url":r["url"],"source_sha256":r["sha256"],"explanation_sha256":hashstr(r["explanation"]),"characters":len(r["explanation"]),"status":"answer_matched","reference_kind":r.get("reference_kind","explanation_available"),"rights_status":"MIT project and CLA; explanation-specific provenance review pending" if sid=="mous9270" else "reuse permission unconfirmed"})
        # Publication gate: neither source is pre-cleared for downstream notice-free redistribution.
        # Only non-content statistics are exported until source rights are reviewed.
    summary={"scope":dict(collections.Counter(q["paper"] for q in target)),"capf_staged":capf.exists(),"source_inventory":inventory,"adapter_report":adapter_report,"match_counts":[{"source":k[0],"paper":k[1],"status":k[2],"count":v} for k,v in sorted(stats.items())],"unique_matched_questions":len({x["question_id"] for x in audit if x["reference_kind"]=="explanation_available"}),"multi_source_questions":sum(v>1 for v in collections.Counter(x["question_id"] for x in audit).values()),"source_coverage":[{"source":k[0],"paper":k[1],"questions":len(v)} for k,v in sorted(coverage.items())],"short_candidates":sum(x["characters"]<=500 for x in audit),"detailed_candidates":sum(x["characters"]>500 for x in audit),"published_explanations":len(published),"rights_gate":"No copied explanations exported pending source-specific redistribution and downstream notice clearance; CAPF remains staged.","concept_mapping_changed":False}
    write(O/"match-audit.jsonl",audit);write(O/"explanations.jsonl",published)
    (O/"report.json").write_text(json.dumps(summary,indent=2));print(json.dumps({k:v for k,v in summary.items() if k!="source_inventory"},indent=2))
if __name__=="__main__":main()
