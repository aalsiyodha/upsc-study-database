"""Read-only release gap audit and compact AI handoff; never changes canonical records."""
import argparse, collections, hashlib, json, pathlib
KEYS = {"A", "B", "C", "D"}
PAPERS = {"prelims-gs1", "prelims-csat", "capf-paper1"}

def rows(path):
    with path.open(encoding="utf-8") as f:
        for line in f:
            if line.strip():
                yield json.loads(line)

def write(path, records):
    with path.open("w", encoding="utf-8") as f:
        for r in records:
            f.write(json.dumps(r, ensure_ascii=False, separators=(",", ":")) + "\n")

def audit(src, out, batch_size):
    manifest = json.loads((src / "manifest.json").read_text())
    for name in ("questions.jsonl", "question-mappings.jsonl", "explanations.jsonl"):
        spec = manifest.get("resources", {}).get(name) or manifest.get("optional_resources", {}).get(name)
        if name == "explanations.jsonl" and not spec:
            continue
        if not spec or hashlib.sha256((src/name).read_bytes()).hexdigest() != spec["sha256"]:
            raise ValueError("Resource hash mismatch: " + name)
    ex = {}
    if (src/"explanations.jsonl").exists():
        ex = {r["question_id"]:r for r in rows(src/"explanations.jsonl")}
    mapped = {r["question_id"] for r in rows(src/"question-mappings.jsonl")}
    out.mkdir(parents=True, exist_ok=True)
    stats = collections.defaultdict(collections.Counter)
    flags = collections.Counter()
    queues = collections.defaultdict(list)
    seen = set()
    gaps = []
    for q in rows(src/"questions.jsonl"):
        p = q.get("paper")
        if p not in PAPERS:
            continue
        i = q["id"]
        if i in seen:
            raise ValueError("Duplicate question ID: " + i)
        seen.add(i)
        c = stats[p]
        c["records"] += 1
        a = q.get("answer")
        has_key = isinstance(a,str) and a in KEYS
        e = ex.get(i,{})
        has_ex = all(isinstance(e.get(k),str) and e[k].strip() for k in ("short_explanation","detailed_explanation"))
        opts = q.get("options") or []
        structure = not isinstance(q.get("text"),str) or not q["text"].strip() or len(opts)!=4 or not all(isinstance(x,str) and x.strip() for x in opts) or len(set(str(x).strip().casefold() for x in opts))!=4
        missing = []
        for field, present in (("answer",has_key),("explanation",has_ex),("mapping",i in mapped),("topic",bool(q.get("topics")))):
            c[field+"_present" if present else field+"_missing"] += 1
            if not present: missing.append(field)
        for k in ("answer_check","answer_status","verification","scoring_eligible","practice_eligible","content_structure_status"):
            flags[(p,k,str(q.get(k)))] += 1
        blocked = has_key and q.get("scoring_eligible") is False
        disputed = q.get("answer_check") in ("conflict","candidate_conflict")
        if blocked: c["valid_key_scoring_disabled"] += 1
        if has_key and q.get("practice_eligible") is False: c["valid_key_practice_disabled"] += 1
        if disputed: c["explicit_conflict"] += 1
        if structure: c["structural_issue"] += 1
        if q.get("image_reference"): c["visual_review_required"] += 1
        if missing or blocked or disputed or structure:
            gaps.append(dict(question_id=i,paper=p,year=q.get("year"),missing=missing,scoring_disabled=blocked,practice_disabled=q.get("practice_eligible") is False,answer_check=q.get("answer_check"),structural_issue=structure))
        if missing or structure:
            r = dict(id=i,paper=p,year=q.get("year"),q=q.get("text"),o=opts,a=a,missing=missing,structural_issue=structure)
            for k in ("passage","shared_stem","content_blocks","image_reference"):
                if q.get(k): r[k]=q[k]
            queue = "answer" if not has_key else "explanation" if not has_ex else "mapping" if "mapping" in missing or "topic" in missing else "structure"
            queues[queue].append(r)
    write(out/"gap-index.jsonl",gaps)
    batches = []
    for name, items in sorted(queues.items()):
        for start in range(0,len(items),batch_size):
            fname = f"{name}-{start//batch_size+1:03d}.txt"
            batch = items[start:start+batch_size]
            write(out/fname,batch)
            batches.append(dict(file=fname,count=len(batch),ids=[r["id"] for r in batch]))
    report = dict(dataset_version=manifest.get("dataset_version"),dataset_revision=manifest.get("dataset_revision"),scope="published objective corpus only; staged CAPF not included unless present in release",counts={p:dict(c) for p,c in stats.items()},flags=[dict(paper=p,field=k,value=v,count=n) for (p,k,v),n in sorted(flags.items())],batches=batches)
    (out/"report.json").write_text(json.dumps(report,indent=2)+"\n")
    (out/"PROMPT.txt").write_text("Process only the supplied JSONL batch. Preserve id exactly. Solve missing answers independently, cite official keys where available; write original explanations for missing explanations; identify missing mappings and relevant cross-subject tags including Places in News. Never invent missing visual or passage context. Return one JSONL object per ID with only missing/corrected fields: id, answer, answer_status, short_explanation, detailed_explanation, topics, proposed_concepts, additional_tags, confidence (0-1), sources, issue. Omit fields not addressed; flag conflicts. No repeated question text. Return downloadable .txt containing JSONL.\n")
    print(json.dumps(report["counts"],indent=2))
    return report

if __name__ == "__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--input",type=pathlib.Path,default=pathlib.Path("input"))
    p.add_argument("--output",type=pathlib.Path,default=pathlib.Path("gap-audit"))
    p.add_argument("--batch-size",type=int,default=50)
    a=p.parse_args()
    if not 1<=a.batch_size<=100: p.error("batch size must be 1-100")
    audit(a.input,a.output,a.batch_size)
