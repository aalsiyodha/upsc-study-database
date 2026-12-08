"""Apply audited patch ledger without changing identities, answers or mappings.
The release patch build starts from immutable v1.0.1; future full builds
reapply the tracked ledger before export. Conflicts fail closed.
"""
import hashlib,json,pathlib,os,shutil,argparse
from rendering_audit import annotate
from stable_release import validate,validate_extensions
P=pathlib.Path
LEDGER_SHA="325e3db8a02043412bb96393ad4e98ebc755ff4648777ad8d5fc8d458ae1a642"
CANDIDATE_SHA="26bfda7f1ebca5a1ae4e5489995abd88dc08c35e7a34ff09428f53611135123d"
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rows(p):return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]
def write(p,records):p.write_text("".join(json.dumps(r,ensure_ascii=False,sort_keys=True,separators=(",",":"))+"\n" for r in records),encoding="utf-8")
def dump(p,o):p.write_text(json.dumps(o,ensure_ascii=False,sort_keys=True,indent=2)+"\n",encoding="utf-8")
def apply(records,ledger,verified=None):
    idx={q["id"]:q for q in records};assert len(idx)==len(records)
    seen=set();changed=[]
    for p in ledger:
        i=p["question_id"];assert i not in seen and i in idx,i;seen.add(i)
        q=idx[i];old=dict(q)
        assert set(p["changes"])<={"text","options","content_blocks","image_reference"},i
        for k,v in p["changes"].items():
            assert q.get(k)==v or q.get(k)==p["original"].get(k),f"patch conflict {i} {k}"
            if verified is not None:assert verified[i].get(k)==v,(i,k)
            q[k]=v
        if verified is not None:assert q.get("answer")==verified[i].get("answer"),i
        if old!=q:
            q=annotate(q)
            assert all(q.get(k)==old.get(k) for k in old.keys()-set(p["changes"])-{"rendering"}),i
            assert q.get("answer")==old.get("answer"),i
            idx[i]=q;changed.append(i)
    return [idx[q["id"]] for q in records],changed
def main():
    a=argparse.ArgumentParser();a.add_argument("--patch-build",action="store_true");a.add_argument("--ledger",type=P,default=P("data/corrections/v1.0.2.jsonl"));a=a.parse_args()
    if not a.patch_build:
        assert a.ledger.is_file(),"durable correction ledger missing"
        assert sha(a.ledger)==LEDGER_SHA,"ledger checksum mismatch"
        p=P("release/questions.jsonl");qs,changed=apply(rows(p),rows(a.ledger));write(p,qs);print("REAPPLIED_CORRECTIONS",len(changed));return
    prior=P("previous");recovered=P("recovered");out=P("consumer")
    old=validate(prior);validate_extensions(prior,old[0])
    assert old[0]["dataset_version"]=="1.0.1"
    assert sha(recovered/"corrections.jsonl")==LEDGER_SHA
    assert sha(recovered/"questions.jsonl")==CANDIDATE_SHA
    ledger=rows(recovered/"corrections.jsonl");assert len(ledger)==146
    verified={q["id"]:q for q in rows(recovered/"questions.jsonl")}
    assert len(verified)==35756 and set(verified)==set(old[1])
    qs,changed=apply(rows(prior/"questions.jsonl"),ledger,verified)
    assert len(changed)==146,(len(changed),len(ledger))
    out.mkdir(exist_ok=False)
    for f in ("taxonomy.json","question-mappings.jsonl","knowledge-graph.jsonl","papers.json"):shutil.copyfile(prior/f,out/f)
    write(out/"questions.jsonl",qs)
    m=dict(old[0]);m.pop("optional_resources",None);m.pop("release_revision",None);m.pop("compatibility",None);m.pop("build_run_id",None)
    m.update(dataset_revision=os.environ["GITHUB_SHA"],source_revision=old[0]["dataset_revision"],distribution_status="candidate",status="candidate_review_required")
    m["resources"]={f:{"sha256":sha(out/f),"bytes":(out/f).stat().st_size} for f in ("questions.jsonl","taxonomy.json","question-mappings.jsonl","knowledge-graph.jsonl","papers.json")}
    dump(out/"manifest.json",m);validate(out,os.environ["GITHUB_SHA"])
    a.ledger.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(recovered/"corrections.jsonl",a.ledger)
    dump(P("patch-build-report.json"),{"changed":len(changed),"ids":changed,"source_run":48076689848,"source_artifact":16174798776,"ledger_sha256":LEDGER_SHA,"remaining_review":39,"publication":"candidate","new_optional_passages_or_diagrams_published":False})
    print("PATCH_BUILD_VALIDATED",len(changed))
if __name__=="__main__":main()
