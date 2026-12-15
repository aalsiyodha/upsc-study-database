"""Acquire open reference JSON and reconcile every Prelims paper, without PDF/OCR.
Reference-only additions are quarantined until independent corroboration; no copying explanations.
"""
import collections, json, pathlib, re, time, urllib.request, urllib.parse
from difflib import SequenceMatcher
from repair_database_candidate import read,write,digest,option_norm
from audit_prelims_completeness import audit
BASE="https://cortexdesk.in/api/open/"
ROOT=pathlib.Path("repair-candidate")
def fetch(endpoint,params=None):
    url=BASE+endpoint+("?" + urllib.parse.urlencode(params) if params else "")
    key=ROOT/"open-reference-cache"/(digest(url)+".json")
    if key.exists(): return read(key)
    time.sleep(0.6)
    req=urllib.request.Request(url,headers={"Accept":"application/json","User-Agent":"StudyDatabaseResearch/1.0"})
    with urllib.request.urlopen(req,timeout=30) as r:
        if urllib.parse.urlsplit(r.geturl()).hostname!="cortexdesk.in":raise ValueError("Unexpected redirect")
        data=json.loads(r.read(20_000_000))
    write(key,data)
    return data
def normalize(s):
    return re.sub(r"\s+"," ",str(s or "").replace("\\n"," ")).strip().casefold()
def row_from(q):
    text=q.get("text") or q.get("stem") or q.get("questionText") or q.get("question")
    opts=q.get("options") or q.get("choices")
    if isinstance(opts,dict):opts=[opts.get(x) for x in "ABCD"]
    if isinstance(opts,list):opts=[x.get("text") if isinstance(x,dict) else x for x in opts]
    if not isinstance(text,str) or not text.strip() or not isinstance(opts,list) or len(opts)!=4 or not all(isinstance(x,str) and x.strip() for x in opts):return None
    if len(set(map(option_norm,opts)))!=4:return None
    return {"text":text,"options":opts,"passage":q.get("passage") or q.get("context") or None,"number":q.get("number") or q.get("questionNumber") or q.get("qno"),"source_id":q.get("id"),"answer":None,"visual_review":bool(q.get("image") or q.get("images") or q.get("imageUrl") or q.get("figure") or q.get("diagram"))}
def signature(q):
    return (normalize(q.get("text")),normalize(q.get("passage")),tuple(sorted(map(option_norm,q.get("options") or []))))
def compare(existing,refs):
    # Reserve exact matches first, then assign high-confidence variants one-to-one.
    index=collections.defaultdict(list)
    for q in existing:index[signature(q)].append(q["id"])
    matches=[];missing=[];used=set();pending=[];edges=[]
    for i,r in enumerate(refs):
        exact=[x for x in index.get(signature(r),[]) if x not in used]
        if exact:
            chosen=exact[0];used.add(chosen)
            matches.append({"reference_index":i,"ids":[chosen],"match":"exact","other_exact_ids":exact[1:]})
        else:pending.append((i,r))
    ranked={}
    for i,r in pending:
        candidates=[]
        for q in existing:
            if q["id"] in used:continue
            a=normalize(q["text"]);b=normalize(r["text"])
            st=SequenceMatcher(None,a,b,autojunk=False).ratio()
            op=SequenceMatcher(None,"|".join(sorted(map(option_norm,q.get("options") or []))),"|".join(sorted(map(option_norm,r["options"]))),autojunk=False).ratio()
            score=round(.7*st+.3*op,4)
            candidates.append((score,q["id"]))
        best=sorted(candidates,reverse=True)[:3];ranked[i]=best
        if best and best[0][0]>=.78:
            edges.append((best[0][0],i,best[0][1]))
    assigned=set()
    for score,i,qid in sorted(edges,reverse=True):
        if qid in used:continue
        used.add(qid);assigned.add(i)
        matches.append({"reference_index":i,"ids":[qid],"candidates":ranked[i],"match":"review_variant"})
    for i,r in pending:
        if i not in assigned:missing.append({"reference_index":i,"reference":r,"candidates":ranked[i],"status":"independent_corroboration_required"})
    return {"matches":matches,"missing_candidates":missing,"unmatched_existing_ids":[q["id"] for q in existing if q["id"] not in used]}
def main():
    result={"source":"https://cortexdesk.in/open","status":"review_required","papers":[],"errors":[]}
    try:
        papers=fetch("papers")["papers"]
        expected={(p["year"],p["exam"]):p for p in papers if p.get("bank")=="pyq" and p.get("exam") in ("cse_prelims_gs1","cse_prelims_csat") and 2013<=p.get("year",0)<=2026}
        result["advertised_papers"]=len(expected)
        # Documented paginated endpoint; only original PYQ metadata/content retained.
        groups=collections.defaultdict(list); cursor=None; seen=set()
        for page in range(160):
            params={"limit":100}
            if cursor is not None:params["cursor"]=cursor
            data=fetch("questions",params)
            batch=data.get("questions") or data.get("items") or data.get("data")
            if not isinstance(batch,list):raise ValueError("Unrecognized question response: "+str(list(data)))
            if page==0:result["sample_keys"]=list(batch[0]) if batch else []
            for q in batch:
                slug=q.get("paperSlug") or q.get("paper_slug") or q.get("paper")
                if isinstance(slug,dict):slug=slug.get("slug")
                key=next((k for k,p in expected.items() if p["slug"]==slug),None)
                if key is None and q.get("bank")=="pyq":key=(q.get("year"),q.get("exam"))
                if key not in expected:continue
                row=row_from(q)
                if row:groups[key].append(row)
            cursor=data.get("nextCursor") or data.get("next_cursor") or (data.get("pagination") or {}).get("nextCursor")
            if not cursor:break
            if str(cursor) in seen:raise ValueError("Repeated cursor")
            seen.add(str(cursor))
        else:raise ValueError("Pagination limit reached")
        for (year,exam),paper in sorted(expected.items()):
            name="prelims-gs1" if exam.endswith("gs1") else "prelims-csat"
            existing=[q for q in read(ROOT/"data/prelims"/(name+".json")) if q["year"]==year]
            refs=groups[(year,exam)]
            # Exact duplicate reference rows do not inflate coverage.
            refs=list({signature(q):q for q in refs}.values())
            entry={"year":year,"paper":name,"reference_count":len(refs),"expected":paper["questionCount"],"existing_count":len(existing)}
            if year==2026 and name=="prelims-csat" and len(refs)==80:
                # Persist recovered question records separately, not as released data.
                # No claim of independent verification or source redistribution rights.
                numbers=[q.get("number") for q in refs]
                if sorted(int(n) for n in numbers if n is not None)==list(range(1,81)):
                    staged=[]
                    for ref in sorted(refs,key=lambda q:int(q["number"])):
                        number=int(ref["number"])
                        ident="cse-"+digest({"year":2026,"paper":name,"reference_number":number,"reference":"cortexdesk"})[:24]
                        row={"id":ident,"year":2026,"paper":name,"number":None,"reference_number":number,"text":ref["text"],"options":ref["options"],"passage":ref["passage"],"answer":None,"answer_status":"unverified","verification":"unverified","topics":[],"image_reference":None,"requires_review":True,"practice_eligible":False,"scoring_eligible":False,"source":{"url":BASE+"questions","revision":digest(ref)}}
                        staged.append(row)
                    write(ROOT/"quarantine"/"prelims-csat-2026.json",staged)
                    result["quarantine_2026"]={"records":len(staged),"sha256":digest(staged),"reference_numbers_complete":True,"status":"independent_verification_and_rights_pending","scoring_eligible":0,"path":"quarantine/prelims-csat-2026.json"}
                else:
                    result["quarantine_2026"]={"status":"reference_numbers_not_complete","records":0}
            if len(refs)==paper["questionCount"]:entry.update(compare(existing,refs))
            else:entry["status"]="incomplete_reference_extraction"
            result["papers"].append(entry)
            write(ROOT/"open-reference-reconciliation.json",result)
    except Exception as e:result["errors"].append(str(e))
    write(ROOT/"open-reference-reconciliation.json",result)
    print(json.dumps({"reference_papers":len(result["papers"]),"complete_references":sum(p["reference_count"]==p["expected"] for p in result["papers"]),"missing_candidates":sum(len(p.get("missing_candidates",[])) for p in result["papers"]),"errors":result["errors"]}))
if __name__=="__main__":main()
