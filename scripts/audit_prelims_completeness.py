"""Inventory canonical Prelims sources; counts are not proof of booklet coverage."""
import argparse, collections, hashlib, json, pathlib, re, unicodedata
EXPECTED={"prelims-gs1":100,"prelims-csat":80}
def norm(x):
    return re.sub(r"\s+"," ",unicodedata.normalize("NFKC",str(x or "")).replace("\\n"," ")).strip().casefold()
def audit(root):
    report=[]
    for paper,expected in EXPECTED.items():
        rows=json.loads((root/"data/prelims"/(paper+".json")).read_text(encoding="utf-8"))
        for year in range(2013,2027):
            records=[q for q in rows if q.get("year")==year and q.get("paper")==paper]
            buckets=collections.defaultdict(list)
            for q in records:
                sig=json.dumps([norm(q.get("passage")),norm(q.get("text")),sorted(norm(x) for x in q.get("options") or [])],ensure_ascii=False)
                buckets[hashlib.sha256(sig.encode()).hexdigest()].append(q.get("id"))
            groups=[ids for ids in buckets.values() if len(ids)>1]
            unique=len(buckets)
            report.append(dict(paper=paper,year=year,expected=expected,records=len(records),distinct_normalized_content=unique,minimum_shortfall=max(0,expected-unique),excess_records=max(0,len(records)-expected),duplicate_content_candidates=groups,duplicate_ids=[i for i,n in collections.Counter(q.get("id") for q in records).items() if n>1],numbered_records=sum(type(q.get("number")) is int for q in records),status="needs_official_booklet_reconciliation"))
    return report
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--root",type=pathlib.Path,default=pathlib.Path("."))
    p.add_argument("--output",type=pathlib.Path,default=pathlib.Path("prelims-completeness.json"))
    args=p.parse_args()
    report=audit(args.root)
    args.output.write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
    for r in report:
        print(r["paper"],r["year"],r["records"],"of",r["expected"],"normalized distinct",r["distinct_normalized_content"],"shortfall estimate",r["minimum_shortfall"])
