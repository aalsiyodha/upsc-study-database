import csv, json, hashlib, io, urllib.request, pathlib, re
from collections import Counter
ROOT=pathlib.Path(__file__).resolve().parents[1]
URL="https://raw.githubusercontent.com/mous9270/upsc/main/public/upscpyqs.csv"
def get(url):
    with urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"UPSC-Study-Database/1.0"}),timeout=90) as r: return r.read()
def run():
    raw=get(URL)
    license_text=get("https://raw.githubusercontent.com/mous9270/upsc/main/LICENSE").decode()
    if "MIT License" not in license_text or "Permission is hereby granted" not in license_text: raise ValueError("Upstream licence changed")
    rows=csv.DictReader(io.StringIO(raw.decode("utf-8-sig")))
    result={}; rejected=Counter()
    for r in rows:
        paper=(r.get("Paper") or "").strip().lower()
        if paper in ("gs paper 1","gs paper i","gs1","gs 1"): p="prelims-gs1"
        elif paper in ("gs paper 2","gs paper ii","csat","gs2","gs 2"): p="prelims-csat"
        else: rejected["unknown paper: "+paper]+=1; continue
        text=(r.get("Question") or "").strip()
        opts=[(r.get("Option "+x) or "").strip() for x in "ABCD"]
        year=(r.get("Year") or "").strip()
        if not text or not all(opts) or not re.fullmatch(r"\d{4}",year) or not 1950 <= int(year) <= 2026: rejected["incomplete"]+=1; continue
        passage=(r.get("Passage") or "").strip()
        image=(r.get("Image Url") or "").strip()
        key=hashlib.sha256(json.dumps([p,year,passage,text,opts],ensure_ascii=False).encode()).hexdigest()[:24]
        answer=(r.get("Correct Answer") or "").strip().upper()
        if answer not in "ABCD" or len(answer)!=1: answer=None
        result[key]={"id":"cse-"+key,"year":int(year),"paper":p,"text":text,"options":opts,"number":None,"answer":answer,"answer_status":"unverified" if answer else "unavailable","verification":"unverified","topics":[x for x in [(r.get("Subject") or "").strip(),(r.get("Topic") or "").strip()] if x],"passage":passage or None,"image_reference":image or None,"source":{"url":URL,"revision":hashlib.sha256(raw).hexdigest()},"requires_review":bool(image)}
    if len(result)<100: raise ValueError("Unexpectedly small dataset")
    out=ROOT/"data"/"prelims"; out.mkdir(parents=True,exist_ok=True)
    for p in ("prelims-gs1","prelims-csat"):
        records=sorted((r for r in result.values() if r["paper"]==p),key=lambda r:(r["year"],r["id"]))
        (out/(p+".json")).write_text(json.dumps(records,ensure_ascii=False,indent=2)+"\n")
    notices=ROOT/"licenses"; notices.mkdir(exist_ok=True); (notices/"mous9270-upsc.txt").write_text(license_text)
    coverage={"imported_questions":len(result),"by_paper_year":dict(sorted(Counter(f'{r["paper"]}:{r["year"]}' for r in result.values()).items())),"rejected":dict(rejected),"official_verified":0,"source_sha256":hashlib.sha256(raw).hexdigest(),"mains_status":"not imported","optional_status":"not imported"}
    (ROOT/"data"/"coverage.json").write_text(json.dumps(coverage,indent=2)+"\n")
    print(json.dumps(coverage,indent=2))
if __name__=="__main__": run()
