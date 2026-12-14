"""Preferred source routing for reference-first repair. No network fetch by default."""
import argparse, json, pathlib
from urllib.parse import urlsplit

PREFERRED=("forumias","vajiram")
CATALOG={
 "forumias":{"priority":1,"hosts":["forumias.com","blog.forumias.com"],"indexes":["https://forumias.com/blog/pyq/","https://forumias.com/blog/download-official-upsc-2026-answer-key-forumias/","https://forumias.com/blog/upsc-prelims-2024-csat-answer-key-with-detailed-explanation-and-typed-questions/"]},
 "vajiram":{"priority":1,"hosts":["vajiramandravi.com","vajiramias.sgp1.cdn.digitaloceanspaces.com","vajiramandravi.s3.us-east-1.amazonaws.com","vajiramandravi-test.s3.us-east-1.amazonaws.com"],"indexes":["https://vajiramandravi.com/upsc-previous-year-papers/","https://vajiramandravi.com/upsc-exam/upsc-prelims-csat-pyqs/","https://vajiramandravi.com/upsc-exam/topic-wise-upsc-prelims-questions/"]},
 "pyq-project":{"priority":2,"hosts":["pyq-project.in"],"indexes":[]},
 "habitat":{"priority":2,"hosts":["habitatias.com"],"indexes":[]},
 "solve":{"priority":2,"hosts":["solvepyq.com"],"indexes":[]}
}
def provider(url):
    host=(urlsplit(url).hostname or "").removeprefix("www.")
    for name,entry in CATALOG.items():
        if host in entry["hosts"]:return name
    return "other"
def priority(url):
    return CATALOG.get(provider(url),{}).get("priority",3)
def order(refs):
    return sorted(refs,key=lambda r:(priority(r["url"]),provider(r["url"]),r["url"]))
def plan(inventory):
    return {"source_policy":"ForumIAS and Vajiram & Ravi first; independent corroboration; direct UPSC PDF acquisition and verification disabled",
            "catalog":CATALOG,
            "papers":[{"year":r["year"],"paper":r["paper"],"minimum_shortfall":r["minimum_shortfall"],"excess_records":r["excess_records"],"preferred_sources":list(PREFERRED),"status":"reference_acquisition_pending"} for r in sorted(inventory,key=lambda r:(-r["minimum_shortfall"],-r["excess_records"],r["year"],r["paper"])) if r["minimum_shortfall"] or r["excess_records"] or r["duplicate_ids"]]}
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--report",type=pathlib.Path,default=pathlib.Path("repair-candidate/repair-report.json"))
    p.add_argument("--out",type=pathlib.Path,default=pathlib.Path("repair-candidate/reference-queue.json"))
    a=p.parse_args()
    r=json.loads(a.report.read_text(encoding="utf-8"))
    a.out.write_text(json.dumps(plan(r["candidate"]),indent=2)+"\n",encoding="utf-8")
if __name__=="__main__":main()
