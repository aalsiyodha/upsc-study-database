"""Integrate reviewed-stage literature candidates without changing existing IDs."""
import json, pathlib, re, collections, hashlib, unicodedata
from b004_map import ROOT, rows, lines, write
def main():
    src=ROOT/'literature-review/optionalprovince-candidates.jsonl'
    qs=rows(src)
    if not qs:raise SystemExit('No literature candidates')
    out=ROOT/'data/mains';groups=collections.defaultdict(list);bad=[];seen=set()
    for q in qs:
        m=re.fullmatch(r'cse-(\d{4})-literature-([a-z]+)-([12])-([1-8][a-z0-9]*)',q['id'])
        if not m or q.get('exam')!='upsc-cse' or q.get('paper')!='mains-optional' or int(m[1])!=q['year'] or int(m[3])!=q['paper_number'] or m[4]!=q['number'] or m[2]=='kashmiri' or not q.get('text','').strip() or q.get('image_reference') or q['id'] in seen:
            bad.append(q['id']);continue
        seen.add(q['id']);groups[m[2]].append(q)
    if not groups:raise SystemExit('No eligible literature records')
    for lang,rs in groups.items():write(out/('cse-literature-'+lang+'.json'),rs)
    report={'status':'integrated_candidate_not_officially_verified','input':len(qs),'accepted':len(seen),'rejected':bad,'by_language':{k:len(v) for k,v in groups.items()},'source_sha256':hashlib.sha256(src.read_bytes()).hexdigest()}
    write(ROOT/'literature-review/integration-summary.json',report)
    print('LITERATURE_INTEGRATION',json.dumps(report))
if __name__=='__main__':main()
