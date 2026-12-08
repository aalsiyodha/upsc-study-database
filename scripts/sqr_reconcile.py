"""SQR-R2: source reconciliation, no PDF/OCR and no automatic publication."""
import argparse, collections, csv, hashlib, io, json, pathlib, re, unicodedata, urllib.parse, subprocess
from build_release import get
from compare_objective_reference import BASE as MICRO, canonical, similarity
from sqr_batches import corpus, detect, reconstruct
ROOT=pathlib.Path("r2")
FIELDS=("text","options","passage","shared_stem","content_blocks")
def save(name,rows):
    ROOT.mkdir(exist_ok=True)
    (ROOT/name).write_text("".join(json.dumps(r,ensure_ascii=False)+"\n" for r in rows))
def read(name):
    return [json.loads(x) for x in (ROOT/name).read_text().splitlines() if x.strip()]
def hashraw(b):return hashlib.sha256(b).hexdigest()
def strict(x):
    if isinstance(x,str):return re.sub(r"\s+"," ",unicodedata.normalize("NFC",x)).strip()
    if isinstance(x,list):return [strict(v) for v in x]
    if isinstance(x,dict):return {k:strict(v) for k,v in x.items()}
    return x
def diff(a,b):
    return [k for k in FIELDS if strict(a.get(k))!=strict(b.get(k))]
def scope(q):
    return (q.get("year"),q.get("paper"),canonical(q.get("subject") or "") if q.get("paper")=="mains-optional" else "",str(q.get("paper_number") or "") if q.get("paper")=="mains-optional" else "")
def key(q):
    return (scope(q),str(q.get("number") or ""))
def pool(rows):
    out=collections.defaultdict(list)
    for r in rows:out[scope(r)].append(r)
    return out
def match(q,rows):
    # Option contents are deliberately NOT required for identity; they may be corrupt.
    ranked=[]
    qt=canonical(q["text"])
    if not qt:return None
    for r in rows:
        rt=canonical(r.get("text",""))
        if not rt:continue
        score=similarity(qt,rt)
        if score>=.82:ranked.append((score,r))
    ranked.sort(key=lambda x:x[0],reverse=True)
    if not ranked:return None
    best,r=ranked[0]
    if len(ranked)>1 and best-ranked[1][0]<.06:return None
    if min(len(qt.split()),len(canonical(r["text"]).split()))<8 and best!=1:return None
    return {"score":round(best,5),"record":r}
def targets():
    qs=corpus()
    rows=[dict(q,sqr_flags=detect(q)) for q in qs if detect(q)]
    expected={r["question_id"] for r in read("original-audit.jsonl")}
    assert len(expected)==846 and {q["id"] for q in rows}==expected
    save("targets.jsonl",rows)
    print("R2_TARGETS",len(rows))
def imports():
    qs=read("targets.jsonl")
    m=json.loads(pathlib.Path("release/manifest.json").read_text())
    rev=m["dataset_revision"]
    # Read historical imported records from the exact build revision, not moving main.
    paths=subprocess.check_output(["git","ls-tree","-r","--name-only",rev,"data/prelims","data/mains"],text=True).splitlines()
    byid=collections.defaultdict(list); allrows=[]
    for path in paths:
        if not path.endswith(".json"):continue
        data=json.loads(subprocess.check_output(["git","show",rev+":"+path]))
        if not isinstance(data,list):continue
        for q in data:
            if not isinstance(q,dict) or not q.get("id") or not q.get("text"):continue
            r=dict(q,import_path=path,import_revision=rev)
            byid[q["id"]].append(r);allrows.append(r)
    pools=pool(allrows); out=[]
    for q in qs:
        hits=byid[q["id"]]
        hit={"score":1,"record":hits[0]} if len(hits)==1 and scope(hits[0])==scope(q) else match(q,pools[scope(q)])
        out.append({"question_id":q["id"],"match":hit,"method":"exact_id" if len(hits)==1 and hit and hit["record"]==hits[0] else "stem_candidate","differences":diff(q,hit["record"]) if hit else None})
    save("imports.jsonl",out)
    print("R2_IMPORTS",len(out),sum(x["match"] is not None for x in out))
def csvrows(raw,source):
    out=[]
    for r in csv.DictReader(io.StringIO(raw.decode("utf-8-sig"))):
        p=str(r.get("Paper","")).strip().lower()
        kind="prelims-gs1" if p in ("gs paper 1","gs paper i","gs1","gs 1") else "prelims-csat" if p in ("gs paper 2","gs paper ii","csat","gs2","gs 2") else None
        if not kind or not str(r.get("Year","")).strip().isdigit():continue
        out.append({"year":int(r["Year"]),"paper":kind,"text":r.get("Question",""),"options":[r.get("Option "+c,"") for c in "ABCD"],"passage":r.get("Passage") or None,"answer":r.get("Correct Answer"),"source_url":source,"source_sha256":hashraw(raw)})
    return out
def mainsrows(raw,source):
    rows=[]
    for s in json.loads(raw)["subjects"]:
        k=s.get("key","")
        if s.get("exam")!="cse" and not k.startswith("cse-"):continue
        paper={"cse-gs1":"mains-gs1","cse-gs2":"mains-gs2","cse-gs3":"mains-gs3","cse-gs4":"mains-gs4","cse-essay":"mains-essay"}.get(k,"mains-optional")
        for q in s.get("questions",[]):
            if not q.get("t") or not q.get("y"):continue
            rows.append({"id":q.get("id"),"year":int(q["y"]),"paper":paper,"subject":s.get("name"),"paper_number":q.get("n"),"number":str(q.get("q","")),"text":q["t"],"shared_stem":s.get("stems",{}).get(str(q.get("stem",""))) if isinstance(s.get("stems"),dict) else None,"source_url":source,"source_sha256":hashraw(raw)})
    return rows
def originals():
    qs=read("targets.jsonl"); imports_by={r["question_id"]:r for r in read("imports.jsonl")}
    sources=collections.defaultdict(list); failures=[]
    # Only structured source URLs, not paper PDF URLs.
    for q in qs:
        s=q.get("source") or {}
        if not isinstance(s,dict):continue
        url=s.get("transcription_source") or s.get("url")
        if url in ("https://raw.githubusercontent.com/mous9270/upsc/main/public/upscpyqs.csv","https://raw.githubusercontent.com/hashin/topperscopy/main/data/pyq.json"):
            sources[url].append(q)
    result={}
    for url,group in sources.items():
        try:
            raw=get(url); rows=csvrows(raw,url) if url.endswith(".csv") else mainsrows(raw,url)
            pools=pool(rows); ids=collections.defaultdict(list)
            for r in rows:
                if r.get("id"):ids[r["id"]].append(r)
            for q in group:
                imp=imports_by[q["id"]]["match"]
                base=imp["record"] if imp else q
                hits=ids.get(base["id"],[])
                h={"score":1,"record":hits[0]} if len(hits)==1 and scope(hits[0])==scope(base) else match(base,pools[scope(base)])
                expected=(base.get("source") or {}).get("revision")
                result[q["id"]]={"question_id":q["id"],"match":h,"historical_hash_matches":expected==hashraw(raw),"expected_source_hash":expected,"observed_source_hash":hashraw(raw),"differences_from_import":diff(base,h["record"]) if h else None,"differences_from_release":diff(q,h["record"]) if h else None}
        except Exception as e:
            failures.append({"source":url,"error":repr(e)})
    out=[result.get(q["id"],{"question_id":q["id"],"match":None,"reason":"unsupported_or_unavailable_original_source"}) for q in qs]
    save("originals.jsonl",out);save("original-errors.jsonl",failures)
    print("R2_ORIGINALS",len(out),sum(x["match"] is not None for x in out),failures)
def alternative_micro(qs):
    refs=[];errors=[]
    for p,y in sorted({(q["paper"],q["year"]) for q in qs if q["paper"] in ("prelims-gs1","prelims-csat")}):
        folder,tag=("gs","GS") if p=="prelims-gs1" else ("csat","CSAT")
        url=MICRO+f"PRELIMS/{folder}/UPSC_PYQ_{y}_{tag}.csv"
        try:
            raw=get(url);sha=hashraw(raw)
            for r in csv.DictReader(io.StringIO(raw.decode("utf-8-sig"))):
                refs.append({"year":y,"paper":p,"text":r.get("Question",""),"options":[r.get("Option_"+c,"") for c in "ABCD"],"answer":r.get("Correct_Answer"),"source_url":url,"source_sha256":sha})
        except Exception as e:errors.append({"source":url,"error":repr(e)})
    return refs,errors
def alternative_cortex(qs):
    refs=[];errors=[];cursor=None;seen=set()
    base="https://cortexdesk.in/api/open/questions"
    try:
        for i in range(200):
            params={"limit":100}
            if cursor:params["cursor"]=cursor
            url=base+"?"+urllib.parse.urlencode(params)
            raw=get(url); data=json.loads(raw)
            for r in data["questions"]:
                exam=str(r.get("exam","")).lower();bank=str(r.get("bank","")).lower()
                if not ("cse" in exam or "civil" in exam or "cse" in bank):continue
                opts=r.get("options")
                if not isinstance(opts,list) or len(opts)!=4 or not all(isinstance(x,str) for x in opts) or not r.get("year"):continue
                # Explicit bank/format labels only; unknown papers never silently inferred.
                label=" ".join(str(r.get(k,"")).lower() for k in ("bank","format","source","subject"))
                p="prelims-csat" if re.search(r"\bcsat\b|gs.?paper.?2",label) else "prelims-gs1" if re.search(r"\bprelim|\bgs.?1\b|gs.?paper.?1",label) else None
                if not p:continue
                refs.append({"year":int(r["year"]),"paper":p,"number":r.get("qno"),"text":r.get("stem",""),"options":opts,"answer":r.get("answer"),"passage":r.get("passage"),"source_url":base,"source_sha256":hashraw(raw),"source_key":r.get("key")})
            cursor=data.get("nextCursor")
            if not cursor:break
            if cursor in seen:raise ValueError("repeated cursor")
            seen.add(cursor)
        else:raise ValueError("page cap reached")
    except Exception as e:errors.append({"source":base,"error":repr(e)})
    return refs,errors
def alternatives(method):
    qs=read("targets.jsonl"); refs,errors=(alternative_micro if method=="micro" else alternative_cortex)(qs)
    pools=pool(refs)
    out=[]
    for q in qs:
        h=match(q,pools[scope(q)])
        out.append({"question_id":q["id"],"match":h,"differences":diff(q,h["record"]) if h else None})
    save(method+".jsonl",out);save(method+"-errors.jsonl",errors)
    print("R2_ALTERNATIVES",method,len(refs),sum(x["match"] is not None for x in out),len(errors))
def consolidate():
    qs=read("targets.jsonl"); tables={n:{r["question_id"]:r for r in read(n+".jsonl")} for n in ("imports","originals","micro","cortex")}
    out=[]; counts=collections.Counter()
    for q in qs:
        i=q["id"]; links={n:t[i] for n,t in tables.items()}
        im,orig=links["imports"],links["originals"]
        if im["match"] and im["method"]=="exact_id":
            if im["differences"]:status="release_differs_from_import"
            elif orig["match"] and orig.get("historical_hash_matches") and not orig["differences_from_import"]:status="source_structure_retained"
            else:status="import_matches_release_original_unconfirmed"
        else:status="import_identity_unconfirmed"
        proposal=reconstruct(q)
        candidates=[]
        for name in ("originals","micro","cortex"):
            h=links[name]["match"]
            if not h:continue
            r=h["record"]
            if h["score"]>=.9 and diff(q,r):
                candidates.append({"provider":name,"score":h["score"],"record":r,"status":"review_required"})
        counts[status]+=1
        if candidates:counts["with_source_recovery_candidates"]+=1
        if proposal:counts["deterministic_proposals"]+=1
        out.append({"question_id":i,"paper":q["paper"],"year":q["year"],"flags":q["sqr_flags"],"classification":status,"comparisons":links,"source_recovery_candidates":candidates,"deterministic_proposal":proposal,"approved":False})
    assert len(out)==846 and len({x["question_id"] for x in out})==846
    save("reconciliation.jsonl",out)
    report={"targets":len(qs),"counts":dict(counts),"coverage":{n:sum(r["match"] is not None for r in t.values()) for n,t in tables.items()},"source_errors":{n:read(n+"-errors.jsonl") for n in ("original","micro","cortex")},"verified_repairs":0,"promotion_allowed":False,"limitations":["Original live snapshots may differ from imported hashes","Fuzzy matches are candidates only; no answer changes","Alternate providers currently cover objective papers only; Mains/optional alternative coverage remains unresolved","No PDF or OCR"]}
    (ROOT/"final-report.json").write_text(json.dumps(report,indent=2)); print(json.dumps(report,indent=2))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("stage",choices=["targets","imports","originals","alternatives","consolidate"]);p.add_argument("--method",choices=["micro","cortex"]);a=p.parse_args()
    if a.stage=="alternatives":alternatives(a.method)
    else:globals()[a.stage]()
