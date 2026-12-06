import json, pathlib, urllib.request, collections, hashlib
ROOT=pathlib.Path(__file__).resolve().parents[1]
URL="https://raw.githubusercontent.com/hashin/topperscopy/main/data/pyq.json"
def get(url):
    with urllib.request.urlopen(url,timeout=120) as r:return r.read()
raw=get(URL); data=json.loads(raw); rev=hashlib.sha256(raw).hexdigest()
out=ROOT/"data"/"mains";out.mkdir(parents=True,exist_ok=True)
counts={}; missing=0; catalog=[]
for s in data["subjects"]:
    if s.get("exam")!="cse" and not s.get("key","").startswith("cse-"):continue
    key=s["key"]; papers={(str(p["y"]),str(p["n"])):p for p in s.get("papers",[])}
    records={}
    for q in s.get("questions",[]):
        p=papers.get((str(q.get("y")),str(q.get("n"))),{})
        if not q.get("t") or not p.get("url"):missing+=1;continue
        # Only official question content, no coaching answers or explanations.
        kind={"cse-gs1":"mains-gs1","cse-gs2":"mains-gs2","cse-gs3":"mains-gs3","cse-gs4":"mains-gs4","cse-essay":"mains-essay"}.get(key,"mains-optional")
        ident=q.get("id") or hashlib.sha256(json.dumps([key,q],sort_keys=True).encode()).hexdigest()[:24]
        records[ident]={"id":ident,"year":int(q["y"]),"paper":kind,"subject":s.get("name"),"paper_number":q.get("n"),"number":str(q.get("q","")),"text":q["t"],"marks":q.get("m"),"word_limit":q.get("w"),"topics":[],"source":{"url":p["url"],"page":q.get("pg"),"transcription_source":URL,"revision":rev},"verification":"unverified","answer_status":"unavailable","requires_review":True,"shared_stem":s.get("stems",{}).get(str(q.get("stem",""))) if isinstance(s.get("stems"),dict) else None}
    if records:
        # Preserve question text only; upstream classifications are not licensed here.
        (out/(key+".json")).write_text(json.dumps(list(records.values()),ensure_ascii=False,indent=2)+"\n")
        counts[key]=len(records)
    catalog.extend({"subject":key,**p} for p in s.get("papers",[]))
assert sum(counts.values())>1000
(ROOT/"data"/"mains-coverage.json").write_text(json.dumps({"counts":counts,"total":sum(counts.values()),"missing":missing,"official_verified":0,"attribution":"UPSC; transcription via upsckata.com and hashin/topperscopy","redistribution_status":"official question text; no independent licence asserted"},indent=2)+"\n")
(ROOT/"data"/"mains-papers.json").write_text(json.dumps(catalog,indent=2)+"\n")
print(counts)
