"""Additive stable-release resources. Core six-file contract is unchanged."""
import hashlib
import json
import math
import re
from collections import defaultdict

def digest(p):
    raw=p.read_bytes()
    return {"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}

def dump(p,x):
    p.write_text(json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(",",":"))+"\n",encoding="utf-8")

RELATION_TYPES={
    "related":{"direction":"symmetric","meaning":"Conceptual association, not equivalence or prerequisite"},
    "exactMatch":{"direction":"symmetric","meaning":"SKOS exact conceptual match"},
    "closeMatch":{"direction":"symmetric","meaning":"SKOS approximate conceptual match"},
    "broadMatch":{"direction":"source_to_broader_target","meaning":"SKOS broader mapping"},
    "narrowMatch":{"direction":"source_to_narrower_target","meaning":"SKOS narrower mapping"},
    "cooccurs_with":{"direction":"symmetric","meaning":"Observed shared question mapping evidence; not causation"},
    "broader":{"direction":"source_to_broader_target","meaning":"Hierarchy"},
    "narrower":{"direction":"source_to_narrower_target","meaning":"Inverse hierarchy"}
}

def identifiers(questions, papers, previous=None):
    # Use the existing hierarchy scopes, not a new slug of mutable display names.
    scopes=defaultdict(set)
    paper_rows=[]
    for p in sorted(papers["papers"],key=lambda p:p["id"]):
        scope=p.get("scope") or p["paper"]
        if not isinstance(scope,str) or not re.fullmatch(r"[a-z0-9][a-z0-9._-]*",scope):
            raise ValueError("invalid existing paper scope")
        exams={questions[q].get("exam","upsc-cse") for q in p["question_ids"]}
        if len(exams)!=1:raise ValueError("ambiguous exam for paper")
        exam=next(iter(exams))
        subject_id=exam+":"+scope
        paper_type_id=exam+":"+p["paper"]+":"+scope
        if p.get("paper_number") is not None:paper_type_id+=":"+str(p["paper_number"])
        scopes[subject_id].update(str(questions[q]["subject"]) for q in p["question_ids"] if questions[q].get("subject"))
        paper_rows.append({"paper_id":p["id"],"exam_id":exam,"subject_id":subject_id,"paper_type_id":paper_type_id,"year":p.get("year")})
    if previous:
        old={p["paper_id"]:p for p in previous["papers"]}
        for p in paper_rows:
            if p["paper_id"] in old and any(p[k]!=old[p["paper_id"]][k] for k in ("exam_id","subject_id","paper_type_id")):
                raise ValueError("canonical paper identifiers changed; migration required")
    return {"schema_version":1,"subjects":[{"id":i,"source_labels":sorted(v)} for i,v in sorted(scopes.items())],"papers":paper_rows}

def corrections(old,new):
    if old is None:return []
    oldq,newq=old[1],new[1]
    fields=("text","options","answer","answer_status","answer_check","verification","marks","practice_eligible","scoring_eligible","passage","shared_stem","content_blocks","image_reference","requires_review","layout_review_required","content_structure_status","rendering","answer_available","answer_verification_status","structural_integrity","scoring_policy","explanation_available")
    result=[]
    for i in sorted(oldq.keys() & newq.keys()):
        changed=[k for k in fields if oldq[i].get(k)!=newq[i].get(k) or (k in oldq[i])!=(k in newq[i])]
        if changed:
            # Prior immutable releases retain the actual old values; no duplicate source text.
            result.append({"question_id":i,"type":"record_correction","changed_fields":changed})
    result.extend({"question_id":i,"type":"removed"} for i in sorted(oldq.keys()-newq.keys()))
    result.extend({"question_id":i,"type":"added"} for i in sorted(newq.keys()-oldq.keys()))
    result.extend({"concept_id":i,"target_concept_id":new[3][i],"type":"concept_redirect"} for i in sorted(new[3]) if old[3].get(i)!=new[3][i])
    return result

def related_index(raw, current, folder, source_manifest):
    m,qs,nodes,redirects,pairs,_=current
    if raw.get("dataset_revision")!=m["dataset_revision"]:raise ValueError("related index revision mismatch")
    if raw.get("corpus_sha256")!=source_manifest.get("sha256"):raise ValueError("related index source hash mismatch")
    by=defaultdict(set)
    for q,c in pairs:by[q].add(c)
    result={}
    for q,edges in sorted(raw["relationships"].items()):
        if q not in qs or qs[q]["paper"]!="prelims-gs1":raise ValueError("out of scope related source")
        seen=set(); out=[]
        for e in edges:
            target=e["question_id"]
            if target==q or target in seen or target not in qs or qs[target]["paper"]!="prelims-gs1":raise ValueError("invalid related target")
            seen.add(target)
            score=e["score"];sim=e["semantic_similarity"]
            if not all(isinstance(x,(int,float)) and math.isfinite(x) for x in (score,sim)) or not 0<=score<=1 or not -1<=sim<=1 or e.get("duplicate") is not False:raise ValueError("invalid related score")
            shared=sorted(by[q]&by[target]&{redirects.get(c,c) for c in e.get("shared_concepts",[])})
            out.append({"question_id":target,"score":score,"semantic_similarity":sim,"shared_concepts":shared,"duplicate":False})
        if len(out)>20:raise ValueError("related index exceeds neighbor limit")
        result[q]=out
    return {"schema_version":1,"dataset_revision":m["dataset_revision"],"corpus_sha256":digest(folder/"questions.jsonl")["sha256"],"source_corpus_sha256":raw["corpus_sha256"],"scope":"prelims-gs1","model":raw["model"],"status":"unreviewed_candidate","relationships":result}

def build_extensions(folder,current,old,previous,related=None,source_manifest=None):
    m,qs,nodes,redirects,pairs,triples=current
    oldids=None
    if previous and (previous/"identifiers.json").exists():
        old_manifest=old[0]
        info=old_manifest.get("optional_resources",{}).get("identifiers.json")
        if info is None or any(digest(previous/"identifiers.json")[k]!=info[k] for k in ("bytes","sha256")):raise ValueError("previous identifier registry hash mismatch")
        oldids=json.loads((previous/"identifiers.json").read_text(encoding="utf-8"))
    elif old and "identifiers.json" in old[0].get("optional_resources",{}):
        raise ValueError("missing previous identifier registry")
    registry=identifiers(qs,json.loads((folder/"papers.json").read_text(encoding="utf-8")),oldids)
    revision=m["dataset_revision"]
    payloads={
      "identifiers.json":dict(registry,dataset_revision=revision),
      "corrections.json":{"schema_version":1,"dataset_revision":revision,"previous_revision":old[0]["dataset_revision"] if old else None,"changes":corrections(old,current)},
      "relationship-types.json":{"schema_version":1,"dataset_revision":revision,"types":RELATION_TYPES,"unregistered_observed_types":sorted({t for _,_,t in triples}-RELATION_TYPES.keys()),"score_policy":"Uncalibrated candidate scores; do not interpret as probabilities"},
    }
    if related is not None:payloads["question-relationships.json"]=related_index(related,current,folder,source_manifest)
    for name,data in payloads.items():dump(folder/name,data)
    return {name:dict(digest(folder/name),schema_version=1,dataset_revision=revision) for name in sorted(payloads)}
