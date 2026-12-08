"""Production-oriented repair pass, prioritizing objective papers. No invented data."""
import collections,copy,csv,hashlib,io,json,pathlib,re
from concurrent.futures import ThreadPoolExecutor
from build_release import get
from rendering_audit import annotate
from b004_content_layout import valid,markdown,tabs
from sqr_repair import digest
ROOT=pathlib.Path("prior")
OUT=pathlib.Path("next-repair")
UPSTREAM="https://raw.githubusercontent.com/mous9270/upsc/3ae6b120849344bf4d9d6d07f1f9d249e7197c64/public/"
ORIGINAL="https://raw.githubusercontent.com/mous9270/upsc/main/public/upscpyqs.csv"
def read(p):return [json.loads(l) for l in p.read_text().splitlines() if l.strip()]
def write(p,rows):p.write_text("".join(json.dumps(r,ensure_ascii=False,separators=(",",":"))+"\n" for r in rows))
def sha(b):return hashlib.sha256(b).hexdigest()
def ws(s):return re.sub(r"\s+","",s)
def logical_lines(s):
    # Literal newline escape is interpreted only at obvious prose/numbered row boundaries.
    return re.sub(r"\\n(?=\s|[A-Z0-9])","\n",s).splitlines()
PAIR=re.compile(r"^\s*((?:[1-9]|I|II|III|IV|V|VI|VII|VIII|IX|X)[.)])\s+(.+?)\s*(?:\s*:\s*|\s+[-–]\s+|\t+|\s{3,})(.+?)\s*$")
CUE=re.compile(r"\b(?:following pairs|pairs of|pairs given|above pairs)\b",re.I)
def pairs(q):
    if valid(q.get("content_blocks")) or not CUE.search(q["text"]) or q.get("image_reference"):return None
    ls=logical_lines(q["text"]); rows=[]
    for i,line in enumerate(ls):
        m=PAIR.fullmatch(line)
        if m and all(x.strip() for x in m.groups()):
            rows.append((i,m))
    if len(rows)<2 or [i for i,_ in rows]!=list(range(rows[0][0],rows[-1][0]+1)):return None
    labels=[m[1][:-1] for _,m in rows]; n=len(rows)
    if labels!=[str(i) for i in range(1,n+1)] and labels!="I II III IV V VI VII VIII IX X".split()[:n]:return None
    a,b=rows[0][0],rows[-1][0]+1
    before="\n".join(ls[:a]);after="\n".join(ls[b:])
    if not before.strip() or not after.strip() or not re.search(r"\b(?:match|pairs|rows)\b",after,re.I):return None
    # Generic presentation column names, not asserted source wording. Keep the full stem
    # unmodified, including its original headings and every row delimiter.
    blocks=[{"type":"text","text":before},{"type":"table","headers":["Item","Paired description"],"rows":[[m[1]+" "+m[2],m[3]] for _,m in rows]},{"type":"text","text":after}]
    if not valid(blocks):return None
    return {"content_blocks":blocks},"explicit_numbered_pairs_layout"
def pipe_cells(l):
    l=l.strip()
    if not l.startswith("|") or not l.endswith("|") or r"\|" in l:return None
    return [x.strip() for x in l[1:-1].split("|")]
def sep(l):
    c=pipe_cells(l)
    return bool(c and all(re.fullmatch(r":?-{3,}:?",v) for v in c))
def repair_markdown(q):
    t=q["text"];ls=t.splitlines();new=[];i=0;fixes=[]
    while i<len(ls):
        h=pipe_cells(ls[i])
        if not h or len(h)<2 or i+1>=len(ls) or not sep(ls[i+1]):
            new.append(ls[i]);i+=1;continue
        s=pipe_cells(ls[i+1]); j=i+2; data=[]
        while j<len(ls):
            if not pipe_cells(ls[j]):break
            if j+1<len(ls) and sep(ls[j+1]):break
            if sep(ls[j]):break
            data.append(ls[j]);j+=1
        # Separator count can be repaired only when all actual cell counts agree.
        if data and all(len(pipe_cells(x))==len(h) for x in data):
            if len(s)!=len(h):
                if any(":" in x for x in s):return None
                fixes.append("separator_width")
                s=["---"]*len(h)
            if new and new[-1].strip().endswith("|"):
                new.append("");fixes.append("adjacent_tables")
            new.extend([ls[i],"| "+" | ".join(s)+" |"]+data if len(pipe_cells(ls[i+1]))!=len(h) else ls[i:j])
        elif not data:
            # Single-row source is a data vector, not a missing data row. Keep
            # source text, represent explicitly as one row with display labels.
            if len(s)==len(h) and len(ls)==2:
                blocks=[{"type":"table","headers":[""]*len(h),"rows":[h]}]
                return ({"content_blocks":blocks},"single_row_table_layout") if not valid(q.get("content_blocks")) else None
            new.extend(ls[i:j])
        else:new.extend(ls[i:j])
        i=j
    if not fixes:return None
    # Every non-separator line must survive exactly and in the same order.
    old_payload=[x for x in ls if x.strip() and not sep(x)]
    new_payload=[x for x in new if x.strip() and not sep(x)]
    if old_payload!=new_payload:return None
    text="\n".join(new)
    if t.endswith("\n"):text+="\n"
    blocks=markdown(text)
    if not blocks or not valid(blocks):return None
    return {"text":text,"content_blocks":blocks},"markdown_table_boundary_repair"
def duplicated_options(q):
    if not q["paper"].startswith("prelims") or len(q.get("options") or [])!=4 or valid(q.get("content_blocks")):return None
    ls=logical_lines(q["text"])
    if len(ls)<5:return None
    tail=ls[-4:]; values=[]
    for i,line in enumerate(tail):
        m=re.fullmatch(r"\s*(?:\("+chr(97+i)+r"\)|"+chr(97+i)+r"[.)])\s+(.+?)\s*",line,re.I)
        if not m:return None
        values.append(m[1])
    if [ws(x) for x in values]!=[ws(x) for x in q["options"]]:return None
    text="\n".join(ls[:-4]).strip()
    if not text:return None
    return {"text":text},"remove_exact_duplicate_choice_suffix"
def main():
    OUT.mkdir(exist_ok=True);(OUT/"assets").mkdir(exist_ok=True)
    qs=read(ROOT/"questions.jsonl"); prior=read(ROOT/"corrections.jsonl")
    report=json.loads((ROOT/"report.json").read_text())
    assert sha((ROOT/"questions.jsonl").read_bytes())==report["candidate_sha256"]
    assert len(qs)==35756==len({q["id"] for q in qs})
    # Recover existing original figures, not invented images. Match source CSV byte hash
    # and exact row contents before accepting a relative filename as provenance.
    imgs=[q for q in qs if q["paper"].startswith("prelims") and re.fullmatch(r"\d+\.png",str(q.get("image_reference") or "")) and q.get("source",{}).get("url")==ORIGINAL]
    assets={}; errors=[]; source_rows=set()
    try:
        raw=get(UPSTREAM+"upscpyqs.csv"); source_hash=sha(raw)
        for r in csv.DictReader(io.StringIO(raw.decode("utf-8-sig"))):
            source_rows.add((str(r.get("Year") or "").strip(),(r.get("Question") or "").strip(),tuple((r.get("Option "+c) or "").strip() for c in "ABCD"),(r.get("Image Url") or "").strip()))
        names=sorted({q["image_reference"] for q in imgs if q["source"].get("revision")==source_hash and (str(q["year"]),q["text"],tuple(q["options"]),q["image_reference"]) in source_rows})
        def fetch(name):
            try:
                b=get(UPSTREAM+name)
                if not b.startswith(b"\x89PNG\r\n\x1a\n") or len(b)<32 or len(b)>10_000_000:raise ValueError("invalid PNG")
                return name,b,None
            except Exception as e:return name,None,repr(e)
        with ThreadPoolExecutor(max_workers=6) as ex:
            for name,b,error in ex.map(fetch,names):
                if error:errors.append({"asset":name,"error":error});continue
                (OUT/"assets"/name).write_bytes(b)
                assets[name]={"url":UPSTREAM+name,"sha256":sha(b),"bytes":len(b),"path":"assets/"+name}
    except Exception as e:
        source_hash=None;errors.append({"source":UPSTREAM,"error":repr(e)})
    out=[]; patches=[]; counts=collections.Counter(); bypaper=collections.Counter()
    for old in qs:
        q=copy.deepcopy(old); changes={}; methods=[]
        # Prelims first in policy; apply lossless markup correction across all papers.
        if q["paper"].startswith("prelims"):
            for fn in (duplicated_options,pairs):
                result=fn(q)
                if result:
                    d,m=result;q.update(d);changes.update(d);methods.append(m)
        result=repair_markdown(q)
        if result:
            d,m=result;q.update(d);changes.update(d);methods.append(m)
        name=q.get("image_reference")
        if name in assets and q.get("source",{}).get("revision")==source_hash and (str(q["year"]),q["text"],tuple(q.get("options",[])),name) in source_rows:
            # Explicit portable URL and bundled asset evidence; do not turn on
            # practice/scoring until actual consumer rendering is validated.
            q["image_reference"]=assets[name]["url"];changes["image_reference"]=q["image_reference"];methods.append("source_image_reference_recovered")
        if changes:
            q=annotate(q)
            assert q.get("answer")==old.get("answer") and q.get("options")==old.get("options")
            assert all(q.get(k)==old.get(k) for k in old.keys()-set(changes)-{"rendering"})
            if "content_blocks" in changes:assert valid(q["content_blocks"])
            patches.append({"question_id":q["id"],"paper":q["paper"],"year":q["year"],"original_sha256":digest(old),"corrected_sha256":digest(q),"methods":methods,"original":{k:old.get(k) for k in changes},"changes":changes,"source":old.get("source"),"answer_preserved":True})
            counts.update(methods);bypaper[q["paper"]]+=1
        else:assert q==old
        out.append(q)
    assert [q["id"] for q in out]==[q["id"] for q in qs]
    assert all(q.get("answer")==o.get("answer") and q.get("practice_eligible")==o.get("practice_eligible") for q,o in zip(out,qs))
    write(OUT/"questions.jsonl",out);write(OUT/"additional-corrections.jsonl",patches);write(OUT/"corrections.jsonl",prior+patches)
    (OUT/"image-assets.json").write_text(json.dumps(assets,indent=2))
    result={"corpus":len(out),"previous_repairs":len(prior),"additional_records_changed":len(patches),"by_paper":dict(bypaper),"by_method":dict(counts),"prelims_records_changed":sum(v for k,v in bypaper.items() if k.startswith("prelims")),"unique_images_recovered":len(assets),"asset_errors":errors,"candidate_sha256":sha((OUT/"questions.jsonl").read_bytes()),"production_published":False,"limitations":["Pair layout is presentation normalization, not proof of original corruption","Image recovery does not restore practice eligibility or verify answers","No inferred missing numerical values, no OCR"]}
    (OUT/"report.json").write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
if __name__=="__main__":main()
