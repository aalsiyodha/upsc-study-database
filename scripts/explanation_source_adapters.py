"""Adapters for factual answer corroboration and permitted reference evidence.
Provider identities are kept in a separate audit, not generated solution records.
No unrestricted copying of external explanation libraries.
"""
import re,json,hashlib,time,collections
from urllib.parse import urljoin,urlparse
from bs4 import BeautifulSoup
from acquire_explanations import get,norm,letter
def clean(s):return " ".join(str(s or "").split())
def api_rows():
    url="https://cortexdesk.in/api/open/questions?limit=100";seen=set()
    for _ in range(100):
        if url in seen:break
        seen.add(url); raw=get(url); d=json.loads(raw)
        rs=d if isinstance(d,list) else next((d[k] for k in ("questions","items","data","results") if isinstance(d.get(k),list)),[])
        for r in rs:
            if not isinstance(r,dict):continue
            yield r,url,hashlib.sha256(raw).hexdigest()
        if not isinstance(d,dict):break
        c=d.get("nextCursor") or d.get("next_cursor") or (d.get("pagination") or {}).get("nextCursor")
        if not c:break
        from urllib.parse import urlencode
        url="https://cortexdesk.in/api/open/questions?"+urlencode({"limit":100,"cursor":c})
        time.sleep(.5)
def labels(soup):
    return [clean(x) for x in soup.stripped_strings if clean(x)]
def page_records(url,kind,year,provider):
    raw=get(url);soup=BeautifulSoup(raw,"html.parser")
    # Only identify answer-bearing question blocks with four explicit choices.
    # Never treat question numbers as identity proof.
    for el in soup.find_all(["article","section","div"]):
        if el.find(["article","section"]):continue
        ls=labels(el)
        if len(ls)<6 or len(ls)>150:continue
        ans=[(i,re.search(r"^(?:answer\s*[:(]?\s*|correct answer\s*[:(]?\s*)([A-D])\b",v,re.I)) for i,v in enumerate(ls)]
        ans=[(i,m) for i,m in ans if m]
        if len(ans)!=1:continue
        i,m=ans[0];opts=[];starts=[]
        for j,v in enumerate(ls[:i]):
            z=re.match(r"^\(?([A-Da-d])\)?[.)\s:]+\s*(.+)$",v)
            if z:opts.append((z[1].upper(),z[2]));starts.append(j)
            elif v in "ABCD" and len(v)==1 and j+1<i:opts.append((v,ls[j+1]));starts.append(j)
        if [a for a,b in opts]!=list("ABCD"):continue
        stem=ls[:starts[0]]
        if not stem:continue
        # The longest pre-option text node is a candidate stem; strict matcher rejects incomplete stems.
        text=max(stem,key=len)
        if len(text)<25:continue
        yield {"paper":kind,"year":year,"text":text,"options":[b for a,b in opts],"answer":m[1].upper(),"source":provider,"url":url,"sha256":hashlib.sha256(raw).hexdigest(),"passage":"","explanation":"", "reference_kind":"answer_only"}
def normalized_api(r,url,h):
    t=r.get("question") or r.get("text") or r.get("stem");o=r.get("options");a=r.get("answer") or r.get("correctAnswer") or r.get("correct_answer")
    if isinstance(o,dict):o=[o.get(x) or o.get(x.lower()) for x in "ABCD"]
    if isinstance(o,list):o=[x.get("text") or x.get("value") if isinstance(x,dict) else x for x in o]
    p=norm(r.get("paper") or r.get("exam") or r.get("paperType"))
    try:y=int(r.get("year"))
    except (ValueError,TypeError):return None
    kind="prelims-csat" if "csat" in p or "paper 2" in p or "paper ii" in p else "prelims-gs1" if "gs" in p or "paper 1" in p else None
    if not kind or not isinstance(t,str) or not isinstance(o,list) or len(o)!=4 or not all(isinstance(x,str) for x in o) or not letter(a):return None
    return dict(paper=kind,year=y,text=t,options=o,answer=letter(a),passage=r.get("passage") or "",source="api01",url=url,sha256=h,explanation="",reference_kind="answer_only")
def acquire(years):
    rows=[];report=[]
    try:
        n=0
        for r,u,h in api_rows():
            x=normalized_api(r,u,h)
            if x:rows.append(x);n+=1
        report.append({"provider":"api01","records":n})
    except Exception as e:report.append({"provider":"api01","error":repr(e)})
    for y in years:
        for sid,url in [
            ("web01",f"https://battleias.com/prelims-pyq/{y}/csat/"),
            ("web02",f"https://www.habitatias.com/upsc/csat/year/{y}/"),
            ("web03",f"https://pyq-project.in/csat/year/{y}"),
        ]:
            try:
                found=list(page_records(url,"prelims-csat",y,sid));rows.extend(found);report.append({"provider":sid,"year":y,"records":len(found)})
            except Exception as e:report.append({"provider":sid,"year":y,"error":repr(e)})
            time.sleep(.5)
    # The app landing page does not expose a verified row schema. Record discovery
    # explicitly; do not invent an API endpoint or claim successful acquisition.
    try:
        raw=get("https://upsckata.com/pyq-pre-csat");report.append({"provider":"web04","status":"landing_page_retrieved_adapter_needs_schema","bytes":len(raw)})
    except Exception as e:report.append({"provider":"web04","error":repr(e)})
    return rows,report
