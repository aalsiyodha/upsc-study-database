"""Import authorized test-series JSONL into a local, non-public staging area.
Usage: python scripts/import_licensed_collection.py manifest.json questions.jsonl
Permission IDs refer to separately retained agreements, not a claim that permission was independently verified.
"""
import argparse, hashlib, json, pathlib, re
from structured_acquire import ROOT,lines,dump
PAPERS={'prelims-gs1','prelims-csat','mains-gs1','mains-gs2','mains-gs3','mains-gs4','mains-essay','mains-optional','mains-language','capf-paper1'}
def convert(manifest,rows,source_hash):
    cid=manifest.get('collection_id','');rights=manifest.get('rights',{})
    if not re.fullmatch(r'[a-z0-9][a-z0-9._-]{2,79}',cid):raise ValueError('Invalid collection ID')
    if manifest.get('origin_kind')!='licensed_test_series' or not manifest.get('provider') or not manifest.get('title'):raise ValueError('Collection identity required')
    if rights.get('status') not in ('private_use','licensed_redistribution') or not rights.get('permission_id') or not rights.get('attribution'):raise ValueError('Explicit permission record and attribution required')
    seen=set();out=[]
    for q in rows:
        pid=str(q.get('provider_question_id') or '').strip()
        if not pid or pid in seen:raise ValueError('Missing or duplicate provider question ID')
        seen.add(pid)
        if q.get('paper') not in PAPERS or not isinstance(q.get('year'),int) or not isinstance(q.get('text'),str) or not q['text'].strip():raise ValueError('Invalid question')
        opts=q.get('options',[])
        if q['paper'].startswith(('prelims','capf')) and (not isinstance(opts,list) or len(opts)!=4 or any(not isinstance(o,str) or not o.strip() for o in opts) or len(set(o.strip().casefold() for o in opts))!=4):raise ValueError('Invalid options')
        if q.get('answer') not in (None,'A','B','C','D'):raise ValueError('Invalid answer')
        out.append({**q,'id':'licensed-'+hashlib.sha256((cid+'\0'+pid).encode()).hexdigest()[:32],'origin_kind':'licensed_test_series','collection_id':cid,'rights':rights,'verification':'unverified','answer_status':'unverified' if q.get('answer') else 'unavailable','answer_check':'unverified','scoring_eligible':False,'source':{'url':'urn:collection:'+cid,'revision':source_hash,'record_id':pid},'publication_status':'local_staging_only'})
    return out
def main():
    ap=argparse.ArgumentParser();ap.add_argument('manifest',type=pathlib.Path);ap.add_argument('questions',type=pathlib.Path);a=ap.parse_args()
    manifest=json.loads(a.manifest.read_text());raw=a.questions.read_bytes()
    rows=convert(manifest,[json.loads(l) for l in raw.decode('utf-8-sig').splitlines() if l.strip()],hashlib.sha256(raw).hexdigest())
    out=ROOT/'private-imports'/manifest['collection_id'];out.mkdir(parents=True,exist_ok=True)
    lines(out/'questions.jsonl',rows);dump(out/'manifest.json',manifest)
    print('STAGED',len(rows),'local only')
if __name__=='__main__':main()
