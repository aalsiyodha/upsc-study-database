"""Apply evidence-reviewed repairs to an isolated candidate; never publish."""
import argparse, collections, copy, hashlib, json, pathlib, re, sys, unicodedata
from audit_prelims_completeness import audit, norm
from urllib.parse import urlsplit
PAPERS={"prelims-gs1":100,"prelims-csat":80}
def digest(x):
    return hashlib.sha256(json.dumps(x,sort_keys=True,ensure_ascii=False,separators=(",",":")).encode()).hexdigest()
def read(p): return json.loads(p.read_text(encoding="utf-8"))
def write(p,x):
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
def direct_upsc(value):
    host=(urlsplit(value).hostname or "").lower().rstrip(".")
    return host=="upsc.gov.in" or host.endswith(".upsc.gov.in") or host=="upsconline.nic.in" or host.endswith(".upsconline.nic.in")
def evidence_ok(e):
    if e.get("approved") is not True or not e.get("reviewer"):
        return False
    # Direct UPSC acquisition and verification are disabled for this repair cycle.
    if direct_upsc(e.get("evidence_url","")):
        return False
    if e.get("independent_sources_reviewed") is not True:
        return False
    after_hash=digest(e.get("after"))
    hosts=set()
    for ref in e.get("references",[]):
        url=urlsplit(ref.get("url",""))
        if url.scheme!="https" or not url.hostname or direct_upsc(ref.get("url","")) or not re.fullmatch(r"[a-f0-9]{64}",ref.get("sha256","")):
            return False
        if ref.get("reviewed_record_sha256")!=after_hash:
            return False
        hosts.add(url.hostname.removeprefix("www."))
    return len(hosts)>=2
def option_norm(value):
    return re.sub(r"\s+", " ", unicodedata.normalize("NFC",str(value or ""))).strip()
def answer_corroborated(e, q):
    answer=q.get("answer")
    opts=q.get("options") or []
    if answer not in ("A","B","C","D") or len(opts)!=4:
        return False
    expected=option_norm(opts[ord(answer)-65])
    return bool(expected) and all(option_norm(r.get("answer_text"))==expected for r in e["references"])
def apply(rows, edits):
    result=copy.deepcopy(rows)
    ids=collections.Counter(q["id"] for q in result)
    for e in edits:
        if not evidence_ok(e):
            raise ValueError("Missing reviewed independent reference evidence; direct UPSC evidence disabled")
        after=e.get("after",{})
        if after.get("verification")=="official_checked" or after.get("answer_status")=="official":
            raise ValueError("Reference-only repairs cannot assert official verification")
        op=e["operation"]; ident=e["id"]
        if op=="add":
            q=copy.deepcopy(e["after"])
            if ids[ident] or q["id"]!=ident: raise ValueError("ID collision")
            if q.get("answer") is not None and not answer_corroborated(e,q): raise ValueError("New answer requires separate verification")
            result.append(q);ids[ident]+=1
        elif op=="replace":
            if ids[ident]!=1: raise ValueError("Ambiguous ID")
            i=next(i for i,q in enumerate(result) if q["id"]==ident)
            before=result[i]; after=copy.deepcopy(e["after"])
            if digest(before)!=e["before_sha256"]: raise ValueError("Stale before hash")
            if any(before.get(k)!=after.get(k) for k in ("id","paper","year")): raise ValueError("Identity changed")
            if before.get("answer")!=after.get("answer") or before.get("options")!=after.get("options"):
                if after.get("answer") is not None and not answer_corroborated(e,after): raise ValueError("Changed options/answer must be separately verified")
            result[i]=after
        else: raise ValueError("Unsupported operation; duplicate consolidation requires explicit alias migration")
        if not isinstance(q if op=="add" else after,dict): raise ValueError("Invalid record")
    return result
def main():
    p=argparse.ArgumentParser();p.add_argument("--root",type=pathlib.Path,default=pathlib.Path("."));p.add_argument("--out",type=pathlib.Path,default=pathlib.Path("repair-candidate"));p.add_argument("--manifest",type=pathlib.Path);a=p.parse_args()
    manifest=read(a.manifest) if a.manifest else []
    report={"baseline":audit(a.root),"mains":[],"issues":[],"applied":0}
    files=sorted(list((a.root/"data/prelims").glob("*.json"))+list((a.root/"data/mains").glob("*.json")))
    all_ids=collections.Counter(); used=set()
    for path in files:
        rows=read(path)
        if not isinstance(rows,list): continue
        rel=path.relative_to(a.root).as_posix()
        edits=[e for e in manifest if e["file"]==rel]
        used.update(i for i,e in enumerate(manifest) if e["file"]==rel)
        rows=apply(rows,edits);report["applied"]+=len(edits)
        write(a.out/rel,rows)
        for q in rows:
            if not isinstance(q,dict): report["issues"].append({"file":rel,"error":"non-record"});continue
            all_ids[q.get("id")]+=1
            if not all(q.get(k) for k in ("id","year","paper","text","source")): report["issues"].append({"id":q.get("id"),"error":"missing fields"})
            if q.get("paper") in PAPERS:
                opts=q.get("options") or []
                if len(opts)!=4 or len(set(map(option_norm,opts)))!=4 or not all(map(option_norm,opts)):report["issues"].append({"id":q.get("id"),"error":"invalid options"})
                if q.get("answer") not in (None,"A","B","C","D"):report["issues"].append({"id":q.get("id"),"error":"invalid answer"})
        if path.parent.name=="mains":
            counts=collections.Counter((str(q.get("paper")),str(q.get("year")),str(q.get("subject") or ""),str(q.get("paper_number") or "")) for q in rows if isinstance(q,dict))
            report["mains"].extend({"file":rel,"paper":k[0],"year":k[1],"subject":k[2],"paper_number":k[3],"records":v,"status":"reference structure reconciliation required"} for k,v in sorted(counts.items()))
    if len(used)!=len(manifest): raise ValueError("Unknown manifest file")
    report["duplicate_ids"]=[k for k,v in all_ids.items() if v>1]
    report["candidate"]=audit(a.out)
    report["unresolved_papers"]=[r for r in report["candidate"] if r["records"]!=r["expected"] or r["distinct_normalized_content"]!=r["expected"] or r["duplicate_ids"]]
    report["status"]="review_required"
    write(a.out/"repair-report.json",report)
    print(json.dumps({"applied":report["applied"],"unresolved_papers":len(report["unresolved_papers"]),"mains_groups":len(report["mains"]),"issues":len(report["issues"]),"status":report["status"]}))
if __name__=="__main__":main()
