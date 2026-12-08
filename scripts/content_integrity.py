"""Full corpus integrity maintenance, conservative source-backed repair."""
import collections,csv,io,json,pathlib,re,hashlib,copy
from concurrent.futures import ThreadPoolExecutor
from build_release import get
from compare_objective_reference import BASE,canonical,similarity
from rendering_audit import annotate
from b004_content_layout import valid,markdown
from sqr_repair import digest
from repair_prelims_priority import repair_markdown
ROOT=pathlib.Path("prior"); OUT=pathlib.Path("integrity")
def read(p):return [json.loads(x) for x in p.read_text().splitlines() if x.strip()]
def write(p,rows):p.write_text("".join(json.dumps(x,ensure_ascii=False)+"\n" for x in rows))
def norm(s):return re.sub(r"\s+"," ",str(s or "")).strip()
def compact(s):return re.sub(r"\s+","",str(s or ""))
def sha(b):return hashlib.sha256(b).hexdigest()
def objective(q):return q.get("paper") in ("prelims-gs1","prelims-csat")
def date_options(q):
    o=q.get("options") or []
    if len(o)!=4 or not re.search(r"chronolog|sequence|arrange.*order",q["text"],re.I):return None
    if not all(re.fullmatch(r"\s*[1-9][-–][1-9][-–]200[1-9]\s*",x) for x in o):return None
    result=[re.sub(r"200([1-9])$",r"\1",x.strip()) for x in o]
    if not all(sorted(re.findall(r"\d+",x))==["1","2","3"] for x in result):return None
    return result
def duplicate(q):
    t=q["text"]; opts=q.get("options") or []
    if len(opts)!=4 or valid(q.get("content_blocks")):return None
    # Inline as well as line-separated choices. Only exact reversible comparison.
    for m in re.finditer(r"(?<!\w)(?:\([aA]\)|[aA][.)])\s*",t):
        tail=t[m.start():]; parts=re.split(r"(?<!\w)(?:\(([a-dA-D])\)|([a-dA-D])[.)])\s*",tail)
        if len(parts)!=13 or parts[0].strip():continue
        labels=[(parts[i] or parts[i+1]).lower() for i in range(1,13,3)]
        vals=[parts[i].strip() for i in range(3,13,3)]
        if labels!=list("abcd"):continue
        # Allow a colon or whitespace between a paired label and value.
        clean=lambda s:re.sub(r"[\s:]+","",s)
        if list(map(clean,vals))!=list(map(clean,opts)):continue
        stem=t[:m.start()].rstrip()
        if stem:return stem
    return None
def flags(q):
    t=q["text"]; o=q.get("options") or []; s=t+"\n"+"\n".join(o); f=set()
    if date_options(q):f.add("date_conversion")
    if duplicate(q):f.add("duplicated_options")
    if o and (len(o)!=4 or len(set(map(norm,o)))!=4 or not all(map(norm,o))):f.add("invalid_options")
    if re.search(r"\b(?:eight|8)\s+(?:students|persons|people)\s+A,\s*C,\s*D",t,re.I) and re.search(r"\bB\b",t):f.add("missing_entity")
    if re.search(r"\b(?:both I and II|neither I nor II|I only|II only)\b"," ".join(o),re.I) and not re.search(r"(?:statement\s*[-–—:]?\s*(?:I|1)|(?:^|\s|\n)(?:I|1)[.)])",t,re.I):f.add("missing_statements")
    if re.search(r"\b(?:above|following|given|foregoing)\s+passage\b",t,re.I) and not (q.get("passage") or q.get("shared_stem")):f.add("context_loss")
    if re.search(r"\b(?:figure|diagram|graph|table)\s+(?:given|shown|provided)\s+(?:below|above)\b",t,re.I) and not (q.get("image_reference") or valid(q.get("content_blocks")) or "|" in t):f.add("visual_context")
    if re.search(r"\b(?:fewer than o hundred|droughts ana|harmful permissions|most or the rainfall|usage or water|than that or their)\b",str(q.get("passage") or "")+" "+t,re.I):f.add("transcription")
    if re.search(r"\b(?:following pairs|consider the following pairs)\b",t,re.I) and len(re.findall(r"\b[1-5][.)]\s+",t))>=2 and "\n" not in t and not valid(q.get("content_blocks")):f.add("flattened_table")
    if "\ufffd" in s or re.search(r"\d(?:E|e)[+-]\d{2,}\b",s):f.add("numerical_or_encoding_anomaly")
    if re.search(r"(?<!\d)\d{1,2}[-/]\d{1,2}[-/]20\d{2}(?!\d)"," ".join(o)) and re.search(r"sequence|chronolog|arrange",t,re.I):f.add("possible_date_conversion")
    if q.get("image_reference") and not re.match(r"https?://",str(q["image_reference"])):f.add("relative_image")
    return sorted(f)
def refs_for(p,y):
    folder,tag=("gs","GS") if p=="prelims-gs1" else ("csat","CSAT")
    url=BASE+f"PRELIMS/{folder}/UPSC_PYQ_{y}_{tag}.csv"
    try:
        raw=get(url);rows=[]
        for r in csv.DictReader(io.StringIO(raw.decode("utf-8-sig"))):
            t=r.get("Question","");o=[r.get("Option_"+c,"") for c in "ABCD"]
            if t and all(o):rows.append({"text":t,"options":o,"answer":r.get("Correct_Answer"),"passage":r.get("Passage") or r.get("passage"),"url":url,"sha256":sha(raw)})
        return (p,y),rows,None
    except Exception as e:return (p,y),[],repr(e)
def pick(q,refs):
    t=canonical(q["text"]); rank=[]
    for r in refs:
        s=similarity(t,canonical(r["text"]))
        if s>=.78:rank.append((s,r))
    rank.sort(key=lambda x:x[0],reverse=True)
    if not rank or (len(rank)>1 and rank[0][0]-rank[1][0]<.06):return None
    return rank[0]
def source_fix(q,ref,fs):
    if not ref:return None
    score,r=ref; o=q.get("options") or []
    if score<.90:return None
    # Exact answer option order protects original answer key; punctuation retained.
    if list(map(norm,o))!=list(map(norm,r["options"])):return None
    if q.get("answer") and str(r.get("answer") or "").strip().upper()!=q["answer"]:return None
    t=r["text"]
    if "missing_entity" in fs:
        proposed=re.sub(r"(\b(?:eight|8)\s+(?:students|persons|people)\s+A,\s*)C,",r"\1B, C,",q["text"],count=1,flags=re.I)
        if canonical(proposed)==canonical(t) and proposed!=q["text"]:return {"text":proposed},"source_confirmed_missing_entity"
    if "missing_statements" in fs and len(t)>len(q["text"])+15:
        # Require local stem tokens and explicit I/II in reference.
        old=collections.Counter(canonical(q["text"]).split());new=collections.Counter(canonical(t).split())
        if not old-new and re.search(r"\b(?:I|1)[.)]",t) and re.search(r"\b(?:II|2)[.)]",t):return {"text":t},"source_confirmed_missing_statements"
    if "context_loss" in fs and r.get("passage") and norm(t)==norm(q["text"]):return {"passage":r["passage"]},"source_confirmed_passage"
    return None
def main():
    OUT.mkdir(exist_ok=True)
    qs=read(ROOT/"questions.jsonl");prior=read(ROOT/"corrections.jsonl")
    assert sha((ROOT/"questions.jsonl").read_bytes())==json.loads((ROOT/"report.json").read_text())["candidate_sha256"]
    assert len(qs)==35756==len({q["id"] for q in qs})
    groups=sorted({(q["paper"],q["year"]) for q in qs if objective(q)})
    refs={};errors=[]
    with ThreadPoolExecutor(max_workers=6) as ex:
        for k,rows,e in ex.map(lambda k:refs_for(*k),groups):
            refs[k]=rows
            if e:errors.append({"paper_year":k,"error":e})
    patches=[]; review=[];out=[]; counts=collections.Counter();by=collections.Counter(); flagged=collections.Counter()
    for old in qs:
        q=copy.deepcopy(old); fs=flags(q);flagged.update(fs); changes={}; methods=[]; evidence=[]
        ref=pick(q,refs.get((q["paper"],q["year"]),[])) if fs and objective(q) else None
        date=date_options(q)
        if date and ref and [compact(x) for x in ref[1]["options"]]==[compact(x) for x in date] and ref[0]>=.90 and str(ref[1].get("answer") or "").strip().upper()==q.get("answer"):
            changes["options"]=date;methods.append("source_confirmed_date_conversion");evidence.append({"url":ref[1]["url"],"sha256":ref[1]["sha256"]})
        if q["id"]=="cse-f0752350a27dca9d6700f9d9" and q.get("answer")=="C" and q["text"].count("Conclusion-I: All cats are black.")==1:
            changes["text"]=q["text"].replace("Conclusion-I: All cats are black.","Conclusion-I: All dogs are black.")
            methods.append("reviewed_syllogism_transcription")
            evidence.append({"review":"2020 CSAT series A Q33; independently reported agreement across Minimalist IAS, Battle IAS and IndiaDigital Prep; official PDF not inspected"})
        dup=duplicate(q)
        if dup:
            changes["text"]=dup;methods.append("exact_duplicate_options_removed")
        if not changes:
            fix=source_fix(q,ref,fs)
            if fix:
                d,m=fix;changes.update(d);methods.append(m);evidence.append({"url":ref[1]["url"],"sha256":ref[1]["sha256"]})
        if not changes:
            result=repair_markdown(q)
            if result:
                d,m=result;changes.update(d);methods.append(m)
        if changes:
            q.update(changes);q=annotate(q)
            assert q.get("answer")==old.get("answer")
            assert all(q.get(k)==old.get(k) for k in old.keys()-set(changes)-{"rendering"})
            if "options" in changes:assert date_options(old)==q["options"] and len(set(q["options"]))==4
            patches.append({"question_id":q["id"],"year":q["year"],"paper":q["paper"],"methods":methods,"evidence":evidence,"original_sha256":digest(old),"corrected_sha256":digest(q),"original":{k:old.get(k) for k in changes},"changes":changes})
            counts.update(methods);by[q["paper"]]+=1
        remaining=flags(q)
        if remaining:review.append({"question_id":q["id"],"paper":q["paper"],"year":q["year"],"flags":remaining,"alternate_match_score":ref[0] if ref else None,"reference":ref[1] if ref else None,"record":q})
        out.append(q)
    assert [q["id"] for q in out]==[q["id"] for q in qs]
    assert all(q.get("answer")==o.get("answer") for q,o in zip(out,qs))
    write(OUT/"questions.jsonl",out);write(OUT/"additional-corrections.jsonl",patches);write(OUT/"corrections.jsonl",prior+patches);write(OUT/"unresolved.jsonl",review)
    report={"corpus":len(out),"previous_corrections":len(prior),"new_corrections":len(patches),"by_method":dict(counts),"by_paper":dict(by),"flags_before":dict(flagged),"remaining_candidates":len(review),"source_errors":errors,"candidate_sha256":sha((OUT/"questions.jsonl").read_bytes()),"production_published":False,"limitations":["Full corpus heuristic scan, independent alternative reference coverage limited to objective papers","Transcription, numerical and flattened-table candidates without sufficient evidence remain unresolved","No PDF/OCR or inferred missing content"]}
    (OUT/"report.json").write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
if __name__=="__main__":main()
