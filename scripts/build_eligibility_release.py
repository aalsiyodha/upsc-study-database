"""Immutable v1.1.0 -> v1.2.0 metadata-only migration."""
import os,json,pathlib,shutil
from stable_release import validate,validate_extensions,compare
from release_extensions import build_extensions,digest
from eligibility_policy import audit
P=pathlib.Path
src=P("previous");out=P("candidate");out.mkdir()
old=validate(src);validate_extensions(src,old[0])
assert old[0]["dataset_version"]=="1.1.0"
ex={r["question_id"]:r for r in map(json.loads,(src/"explanations.jsonl").open())}
qs,report=audit(old[1].values(),ex)
allowed={"answer_available","answer_verification_status","structural_integrity","practice_eligible","scoring_eligible","scoring_policy","eligibility_audit","explanation_available","layout_review_required","content_structure_status","rendering"}
for q in qs:
    prev=old[1][q["id"]]
    assert {k:v for k,v in q.items() if k not in allowed}=={k:v for k,v in prev.items() if k not in allowed}
    assert q["answer_available"] is not False or not q["scoring_eligible"]
    assert q["explanation_available"]==(q["id"] in ex)
(out/"questions.jsonl").write_text("".join(json.dumps(q,ensure_ascii=False,separators=(",",":"))+"\n" for q in qs))
for n in ("taxonomy.json","question-mappings.jsonl","knowledge-graph.jsonl","papers.json","explanations.jsonl","LICENSE.md","THIRD_PARTY_NOTICES.md"):
    shutil.copyfile(src/n,out/n)
m=dict(old[0]);m.update(dataset_revision=os.environ["GITHUB_SHA"],source_revision=old[0]["dataset_revision"],dataset_version="1.2.0",distribution_status="candidate")
m["resources"]={n:digest(out/n) for n in m["resources"]}
def dump(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+"\n")
dump(out/"manifest.json",m)
cur=validate(out,m["dataset_revision"]);changes=compare(old,cur)
assert not any(changes[k] for k in ("questions_added","questions_removed","question_identity_changes","question_core_changes","concepts_added","concepts_removed_without_redirect","mappings_added","mappings_removed","graph_edges_added","graph_edges_removed"))
m["optional_resources"]=build_extensions(out,cur,old,src)
info=dict(old[0]["optional_resources"]["explanations.jsonl"]);info.update(dataset_revision=m["dataset_revision"],corpus_sha256=m["resources"]["questions.jsonl"]["sha256"])
m["optional_resources"]["explanations.jsonl"]=info
if (src/"question-relationships.json").exists():
    rel=json.loads((src/"question-relationships.json").read_text());rel.update(dataset_revision=m["dataset_revision"],corpus_sha256=m["resources"]["questions.jsonl"]["sha256"])
    dump(out/"question-relationships.json",rel)
    m["optional_resources"]["question-relationships.json"]={**digest(out/"question-relationships.json"),"schema_version":1,"dataset_revision":m["dataset_revision"]}
report.update(schema_version=1,dataset_revision=m["dataset_revision"],source_version="1.1.0")
dump(out/"eligibility-audit.json",report)
m["optional_resources"]["eligibility-audit.json"]={**digest(out/"eligibility-audit.json"),"schema_version":1,"dataset_revision":m["dataset_revision"]}
m.update(release_revision=m["dataset_revision"],build_run_id=os.environ["GITHUB_RUN_ID"],compatibility={"previous_release":"v1.1.0","breaking":False,"changes":changes},distribution_status="stable",eligibility_contract_version=1)
dump(out/"manifest.json",m)
validate_extensions(out,validate(out,m["dataset_revision"])[0])
(out/"CHANGELOG.md").write_text("# Dataset v1.2.0\n\nSeparates answer availability, verification, structural integrity, practice and scoring. Unverified scores are provisional; disputed keys remain available but unscored. Clears legacy layout flags only with positive structural evidence. Existing content, IDs, mappings, graph and explanations preserved. See eligibility-audit.json for per-paper counts and reasons. No new third-party content or CAPF included.\n")
print(json.dumps(report["by_paper"],indent=2))
