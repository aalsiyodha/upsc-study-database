"""Targeted recovery from the validated integrity candidate.
Never infer missing prose or diagram geometry. Source pages are review assets,
not automatically certified figure crops.
"""
import json,re,hashlib,pathlib,copy,collections,urllib.request,concurrent.futures
from content_integrity import read,write,sha
from b004_hierarchy import build
from rendering_audit import annotate
from sqr_repair import digest
import fitz
P=pathlib.Path("prior");O=pathlib.Path("recovered")
def get(url):
    req=urllib.request.Request(url,headers={"User-Agent":"Mozilla/5.0"})
    with urllib.request.urlopen(req,timeout=50) as r:return r.read()
def norm(t):return re.sub(r"\W+","",t.lower())
def main():
    O.mkdir(exist_ok=True);(O/"source-pages").mkdir(exist_ok=True)
    qs=read(P/"questions.jsonl");prior=read(P/"corrections.jsonl");review=read(P/"unresolved.jsonl")
    assert sha((P/"questions.jsonl").read_bytes())==json.loads((P/"report.json").read_text())["candidate_sha256"]
    targets={r["question_id"]:r for r in review};patches=[];remaining=[];assets=[];cleared=[]
    # Explicit, source-confirmed corrections from matched alternate records.
    false={"cse-a5181198b79358056d5d7f96","cse-086b0ccb3126969920bceb9d","cse-ee360f94f034f749a293f7e1","cse-f0752350a27dca9d6700f9d9","cse-a9cf7a18d1db98f0624cfca8"}
    urls={q["source"]["url"] for q in qs if q["id"] in targets and "visual_context" in targets[q["id"]]["flags"]}
    def download(url):
        try:
            b=get(url);assert b.startswith(b"%PDF");return url,b,None
        except Exception as e:return url,None,repr(e)
    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as ex:pdfs={u:(b,e) for u,b,e in ex.map(download,sorted(urls))}
    # Original transcription source may contain shared-stem records not imported by another provider.
    stems={};upstream_error=None
    url="https://raw.githubusercontent.com/hashin/topperscopy/main/data/pyq.json"
    try:
        raw=get(url);data=json.loads(raw)
        for s in data["subjects"]:
            if "literature-english" not in s.get("key",""):continue
            for q in s.get("questions",[]):
                st=s.get("stems",{});v=st.get(str(q.get("stem",""))) if isinstance(st,dict) else None
                if isinstance(v,str) and len(v)>300:stems[q.get("id")]=(v,sha(raw))
    except Exception as e:upstream_error=repr(e)
    for i,old in enumerate(qs):
        q=copy.deepcopy(old);qid=q["id"];r=targets.get(qid)
        if not r:continue
        ref=r.get("reference") or {};t=q["text"];changes={};evidence=[];method=None;resolved=False
        if qid in false:
            cleared.append({"question_id":qid,"reason":"Referenced passage or conclusions already present in stem"});continue
        if qid=="cse-71de0b99ff5439af2914e49a":
            rows=[["1. Sanskrit College at Benaras","William Jones"],["2. Calcutta Madrasa","Warren Hastings"],["3. Fort William College","Arthur Wellesley"]]
            if all(norm(" ".join(x)) in norm(ref.get("text","")) for x in rows) and ref.get("answer")==q.get("answer"):
                head="With reference to educational institutions during colonial rule in India, consider the following pairs:"
                tail="Which of the pairs given above is/are correct?"
                changes={"text":head+"\n\n| Institution | Founder |\n|---|---|\n"+"\n".join("| "+" | ".join(x)+" |" for x in rows)+"\n\n"+tail,"content_blocks":[{"type":"text","text":head},{"type":"table","headers":["Institution","Founder"],"rows":rows},{"type":"text","text":tail}]}
                method="reviewed_table_restoration";resolved=True
        if qid=="cse-430713bd340130d7043a191e" and "All chairs are tables." in ref.get("text","") and ref.get("answer")==q.get("answer") and t.count("chairs are tables.")==1:
            changes={"text":t.replace("chairs are tables.","All chairs are tables.")};method="source_confirmed_quantifier";resolved=True
        if qid=="cse-8e99eb6e3274692cac4685b1" and "Usage of water" in ref.get("text","") and ref.get("answer")==q.get("answer"):
            changes={"text":t.replace("Usage or water","Usage of water")};method="source_confirmed_transcription"
            if q["options"][1]=="2, 4 and 3" and ref["options"][1]=="2, 4 and 5":changes["options"]=q["options"][:1]+["2, 4 and 5"]+q["options"][2:]
        if method and ref.get("url"):evidence.append({"url":ref["url"],"sha256":ref.get("sha256")})
        if "context_loss" in r["flags"] and qid in stems:
            v,h=stems[qid];changes={"shared_stem":v};method="upstream_shared_passage_recovered";evidence=[{"url":url,"sha256":h}];resolved=True
        if "visual_context" in r["flags"]:
            src=q.get("source",{});b,e=pdfs.get(src.get("url"),(None,"no source"))
            if b:
                try:
                    doc=fitz.open(stream=b,filetype="pdf");pg=int(src["page"])
                    # Save both plausible page conventions; never assert correct diagram until inspected.
                    for j in sorted({pg-1,pg}):
                        if 0<=j<len(doc):
                            name=f"{qid}-page-{j+1}.png";f=O/"source-pages"/name
                            doc[j].get_pixmap(matrix=fitz.Matrix(2,2)).save(f)
                            assets.append({"question_id":qid,"path":"source-pages/"+name,"source_url":src["url"],"pdf_sha256":sha(b),"page":j+1,"sha256":sha(f.read_bytes()),"status":"needs_visual_crop_verification"})
                except Exception as e:assets.append({"question_id":qid,"error":repr(e)})
            else:assets.append({"question_id":qid,"error":e})
        if changes and any(q.get(k)!=v for k,v in changes.items()):
            q.update(changes);q=annotate(q);assert q.get("answer")==old.get("answer")
            assert q["id"]==old["id"];assert q.get("topics")==old.get("topics")
            patches.append({"question_id":qid,"year":q["year"],"paper":q["paper"],"methods":[method],"evidence":evidence,"original_sha256":digest(old),"corrected_sha256":digest(q),"original":{k:old.get(k) for k in changes},"changes":changes});qs[i]=q
        if not resolved:remaining.append(dict(r,record=q))
    p,g,e,c,_=build(qs)
    write(O/"questions.jsonl",qs);write(O/"corrections.jsonl",prior+patches);write(O/"additional-corrections.jsonl",patches);write(O/"unresolved.jsonl",remaining);write(O/"cleared-flags.jsonl",cleared)
    write(O/"question-hierarchy.jsonl",e)
    (O/"paper-hierarchy.json").write_text(json.dumps({"version":1,"status":"candidate","papers":list(p.values()),"parents":list(g.values()),"contexts":list(c.values())},ensure_ascii=False))
    (O/"source-page-manifest.json").write_text(json.dumps(assets,indent=2))
    report={"corpus":len(qs),"prior_corrections":len(prior),"new_corrections":len(patches),"cleared_false_positives":len(cleared),"remaining":len(remaining),"source_pages_recovered":sum("path" in a for a in assets),"shared_source_error":upstream_error,"methods":dict(collections.Counter(p["methods"][0] for p in patches)),"candidate_sha256":sha((O/"questions.jsonl").read_bytes()),"published":False}
    (O/"report.json").write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
if __name__=="__main__":main()
