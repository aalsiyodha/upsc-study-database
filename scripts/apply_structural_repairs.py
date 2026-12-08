"""Apply lossless repairs to a pinned corpus; persist exact reversible corrections."""
import collections,copy,hashlib,json,pathlib,re,html
from sqr_batches import corpus,detect,reconstruct,CODE
from b004_content_layout import markdown,tabs,valid,display
from rendering_audit import annotate
from sqr_repair import digest
OUT=pathlib.Path("repair-output")
def compact(s):return re.sub(r"\s+","",s)
def write(name,rows):
    OUT.mkdir(exist_ok=True)
    (OUT/name).write_text("".join(json.dumps(r,ensure_ascii=False,separators=(",",":"))+"\n" for r in rows))
def read(p):return [json.loads(s) for s in pathlib.Path(p).read_text().splitlines() if s.strip()]
def matching(q):
    p=reconstruct(q)
    if not p:return None
    # Actual choice labels are explicitly in the tail. No external answer key is
    # needed merely to recover their original ordering.
    original=q["options"]
    rows=p["rows"]; codes=p["options"]
    if not all(set(re.findall(r":\s*(\d+)",c))==set("1234") for c in codes):return None
    for i,(a,b) in enumerate(rows[:3],1):
        if not any(compact(original[i-1])==compact(a+str(i)+sep+b) for sep in (".",")")):return None
    # Exact round trip: only original whitespace and the explicit label delimiters
    # may differ. No words, punctuation, numbers or code ordering may disappear.
    tail=original[3]; starts=list(CODE.finditer(tail)); pre=tail[:starts[0].start()]
    a,b=rows[3]
    if not any(compact(pre)==compact(a+"4"+sep+b+"A"+end) for sep in (".",")") for end in (".",")")):return None
    if [m.group() for m in starts]!=codes:return None
    # The option slots previously held the left-hand labels A-D; now make
    # those labels explicit in the table. Preserve the original question stem.
    table={"type":"table","headers":["List I","List II"],"rows":[[chr(65+i)+". "+a,str(i+1)+". "+b] for i,(a,b) in enumerate(rows)]}
    # Use original descriptive column headers when explicitly present.
    m=re.search(r"(?is)\bList\s+I\s*\(([^)]+)\)\s*List\s+II\s*\(([^)]+)\)",q["text"])
    stem=q["text"]
    if m:
        table["headers"]=["List I ("+m[1]+")","List II ("+m[2]+")"]
        stem=(stem[:m.start()]+stem[m.end():]).strip()
    if not stem:return None
    blocks=[{"type":"text","text":stem},table]
    # Provide a Markdown fallback for consumers not yet using content_blocks.
    def cell(s):return s.replace("|",r"\|").replace("\n"," ")
    formatted=stem+"\n\n| "+" | ".join(map(cell,table["headers"]))+" |\n| --- | --- |\n"+"\n".join("| "+" | ".join(map(cell,row))+" |" for row in table["rows"])
    if not valid(blocks):return None
    # Every original row cell must be present in its original order.
    assert all(compact(a) in compact(table["rows"][i][0]) and compact(b) in compact(table["rows"][i][1]) for i,(a,b) in enumerate(rows))
    return {"text":formatted,"options":codes,"content_blocks":blocks},"explicit_lossless_matching_repair"
def explicit(q):
    # Existing valid structure is not a defect. Add missing blocks only from
    # explicit original delimiters, never infer a column from whitespace.
    if valid(q.get("content_blocks")):return None
    blocks=markdown(display(q["text"])) or tabs(display(q["text"]))
    if not blocks or not valid(blocks):return None
    return {"content_blocks":blocks},"explicit_source_table_repair"
def choose(q):
    return matching(q) or explicit(q)
def main():
    qs=corpus(); evidence=read("r2/reconciliation.jsonl")
    ids={r["question_id"] for r in evidence}; assert len(ids)==len(evidence)==846
    assert ids<={q["id"] for q in qs}
    patches=[];out=[];unresolved=[];counts=collections.Counter()
    for old in qs:
        q=copy.deepcopy(old)
        if q["id"] in ids:
            result=choose(old)
            if result:
                changes,method=result
                assert set(changes)<={"text","options","content_blocks"}
                q.update(changes)
                assert valid(q["content_blocks"])
                if "options" in changes:
                    assert len(q["options"])==4 and len(set(q["options"]))==4
                    assert not {"matching_option_boundary","embedded_answer_codes"}&set(detect(q))
                q=annotate(q)
                # Preserve all original metadata including the answer letter and eligibility.
                assert all(q.get(k)==old.get(k) for k in old.keys()-{"text","options","content_blocks","rendering"})
                patches.append({"question_id":q["id"],"original_sha256":digest(old),"corrected_sha256":digest(q),"method":method,"original":{k:old[k] for k in changes if k in old},"changes":changes,"source":old.get("source"),"answer_preserved":True})
                counts[method]+=1
            else:
                f=detect(q)
                status="layout_indicator_only" if set(f)=={"layout_candidate"} and valid(q.get("content_blocks")) else "needs_targeted_review"
                unresolved.append({"question_id":q["id"],"flags":f,"status":status})
                counts[status]+=1
        else:assert q==old
        out.append(q)
    assert len(out)==len(qs)==len({q["id"] for q in out})
    assert len(patches)+len(unresolved)==846
    assert sum(p["method"]=="explicit_lossless_matching_repair" for p in patches)==4,"known four matching defects must actually be repaired"
    write("corrections.jsonl",patches);write("unresolved.jsonl",unresolved);write("questions.jsonl",out)
    report={"corpus":len(out),"targeted":846,"repaired":len(patches),"remaining":len(unresolved),"counts":dict(counts),"question_ids_preserved":True,"answer_keys_preserved":True,"unchanged_non_targets":True,"candidate_sha256":hashlib.sha256((OUT/"questions.jsonl").read_bytes()).hexdigest(),"release_status":"repaired_candidate_not_published","limitations":["Lossless structure fixes only; missing source content needs separate recovery","Answer keys retained, not independently reverified","No PDF/OCR"]}
    (OUT/"report.json").write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps(report,indent=2))
if __name__=="__main__":main()
