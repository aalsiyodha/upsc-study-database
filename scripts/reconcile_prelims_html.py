"""Local reference comparison only; never overwrite canonical data or publish source text."""
import argparse, collections, hashlib, json, pathlib, re, time, unicodedata
from difflib import SequenceMatcher
from urllib.parse import urljoin, urlparse
from urllib.robotparser import RobotFileParser
import requests
from bs4 import BeautifulSoup

UA="StudyDatabaseResearch/1.0 (educational question inventory)"
def norm(s):
    return re.sub(r"\s+"," ",unicodedata.normalize("NFKC",str(s or "")).replace("\\n"," ")).strip().casefold()
def digest(s): return hashlib.sha256(s.encode("utf-8")).hexdigest()
class Fetcher:
    def __init__(self,cache):
        self.cache=cache; cache.mkdir(parents=True,exist_ok=True)
        self.session=requests.Session(); self.session.headers["User-Agent"]=UA
        self.robots={}
    def get(self,url):
        p=urlparse(url)
        if p.scheme!="https" or p.hostname not in {"habitatias.com","www.solvepyq.com","pyq-project.in"}: raise ValueError("Unapproved host")
        key=self.cache/(digest(url)+".html")
        if key.exists(): return BeautifulSoup(key.read_text(encoding="utf-8"),"html.parser")
        origin=p.scheme+"://"+p.netloc
        if origin not in self.robots:
            r=self.session.get(origin+"/robots.txt",timeout=25,allow_redirects=False)
            if r.status_code not in (200,404): raise ValueError("Robots policy unavailable")
            rp=RobotFileParser(); rp.parse(r.text.splitlines() if r.status_code==200 else [])
            self.robots[origin]=rp
        if not self.robots[origin].can_fetch(UA,url): raise ValueError("Robots policy disallows "+url)
        time.sleep(max(2,self.robots[origin].crawl_delay(UA) or 0))
        r=self.session.get(url,timeout=45,allow_redirects=False)
        r.raise_for_status()
        if r.status_code!=200: raise ValueError("Unexpected response")
        key.write_text(r.text,encoding="utf-8")
        return BeautifulSoup(r.text,"html.parser")
def lines(node):
    return [s.strip() for s in node.stripped_strings if s.strip()]
def blocks(soup,style):
    """Find numbered cards via smallest ancestor with four separately labelled options.
    Unrecognized layouts fail closed; never guess a missing option."""
    pattern=r"Q\s*(\d+)" if style=="habitat" else r"Question\s+(\d+)"
    records={}
    for marker in soup.find_all(string=re.compile(r"^\s*"+pattern+r"\s*$",re.I)):
        m=re.fullmatch(pattern,marker.strip(),re.I)
        if not m: continue
        n=int(m[1])
        for node in list(marker.parents)[:9]:
            ls=lines(node)
            starts=[i for i,x in enumerate(ls) if re.fullmatch(r"[ABCD]",x)]
            if len(starts)!=4 or [ls[i] for i in starts]!=list("ABCD"): continue
            try: start=next(i for i,x in enumerate(ls) if re.fullmatch(pattern,x,re.I))
            except StopIteration: continue
            if start>=starts[0]: continue
            opts=[]
            for j,i in enumerate(starts):
                tail=starts[j+1] if j<3 else len(ls)
                chunk=[]
                for x in ls[i+1:tail]:
                    if re.match(r"^(show answer|answer\b|explanation\b|flag question|open question|source page)",x,re.I):break
                    chunk.append(x)
                opts.append(" ".join(chunk))
            stem=ls[start+1:starts[0]]
            if style=="solve" and stem and stem[0].startswith("MCQ"):
                stem=stem[1:]
            if not stem or not all(opts):continue
            # Keep category/header contamination and visuals visible to reviewers.
            text="\n".join(stem)
            records[n]={"number":n,"text":text,"options":opts,"needs_review":True,"visual":bool(node.find(["img","svg","math","table"]))}
            break
    return records
def reference(fetch,year,paper,provider):
    if provider=="habitat":
        if paper!="prelims-csat":return {}
        url=f"https://habitatias.com/upsc/csat/year/{year}/"
        return blocks(fetch.get(url),"habitat")
    if year<2014:return {}
    suffix="gs-paper-i" if paper=="prelims-gs1" else "csat-paper-ii"
    url=f"https://www.solvepyq.com/upsc/papers/prelims-{year}-{suffix}"
    first=fetch.get(url); pages={url}
    for a in first.find_all("a",href=True):
        if re.fullmatch(r"\d+\s*[–-]\s*\d+",a.get_text(strip=True)):
            link=urljoin(url,a["href"])
            if urlparse(link).path==urlparse(url).path:pages.add(link)
    out={}
    for page in sorted(pages):
        for n,q in blocks(fetch.get(page),"solve").items():
            if n in out and out[n]!=q:raise ValueError("Conflicting repeated reference number")
            out[n]=q
    return out
def score(q,r):
    a,b=norm(q.get("text")),norm(r.get("text"))
    stem=SequenceMatcher(None,a,b,autojunk=False).ratio()
    opts=SequenceMatcher(None,"|".join(sorted(norm(x) for x in q.get("options") or [])),"|".join(sorted(norm(x) for x in r.get("options") or [])),autojunk=False).ratio()
    return round(.65*stem+.35*opts,4)
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--cache",type=pathlib.Path,required=True)
    p.add_argument("--output",type=pathlib.Path,default=pathlib.Path("prelims-reference-report.json"))
    p.add_argument("--year",type=int,choices=range(2013,2027),action="append")
    p.add_argument("--paper",choices=["prelims-gs1","prelims-csat"],action="append")
    p.add_argument("--authorized-reference-access",action="store_true")
    a=p.parse_args()
    if not a.authorized_reference_access:p.error("Confirm source terms permit automated reference access first")
    f=Fetcher(a.cache); report=[]
    for paper in a.paper or ["prelims-gs1","prelims-csat"]:
        rows=json.loads(pathlib.Path("data/prelims",paper+".json").read_text(encoding="utf-8"))
        for year in a.year or range(2013,2027):
            old=[q for q in rows if q.get("year")==year]
            expected=100 if paper=="prelims-gs1" else 80
            for provider in (["solve"] if paper=="prelims-gs1" else ["habitat","solve"]):
                try:
                    refs=reference(f,year,paper,provider)
                    complete=set(refs)==set(range(1,expected+1))
                    matches=[]
                    for n,r in sorted(refs.items()):
                        candidates=sorted(((score(q,r),q["id"]) for q in old),reverse=True)[:3]
                        matches.append({"number":n,"reference_fingerprint":digest(norm(r["text"])+"|"+str([norm(x) for x in r["options"]])),"candidates":candidates,"visual_review":r["visual"]})
                    report.append({"year":year,"paper":paper,"source":provider,"count":len(refs),"complete_number_sequence":complete,"missing_numbers":sorted(set(range(1,expected+1))-set(refs)),"matches":matches,"status":"manual_review_required"})
                except Exception as e:report.append({"year":year,"paper":paper,"source":provider,"error":str(e),"status":"blocked"})
                print(year,paper,provider,report[-1].get("count",report[-1].get("error")),flush=True)
                a.output.write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
if __name__=="__main__":main()
