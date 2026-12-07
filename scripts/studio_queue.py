"""Publish only flagged Prelims source records, not the entire corpus."""
import json,sys,pathlib,hashlib
root=pathlib.Path(sys.argv[1]);dest=pathlib.Path(sys.argv[2])
def read(p):return [json.loads(s) for s in p.read_text().splitlines() if s.strip()]
manifest=json.loads((root/'manifest.json').read_text())
assert manifest['dataset_revision']=='46868d93ff2b0ea8af52370e90a167d0642d522f'
assert hashlib.sha256((root/'questions.jsonl').read_bytes()).hexdigest()==manifest['sha256']
queue=[x for x in read(root/'content-layout-review.jsonl') if x['paper'] in ('prelims-gs1','prelims-csat')]
ids={x['question_id'] for x in queue}
qs=[{k:q[k] for k in ('id','year','paper','text','options','source') if k in q} for q in read(root/'questions.jsonl') if q['id'] in ids]
assert len(qs)==len(ids)==len(queue)==97
by={q['id']:q for q in qs}
assert all(hashlib.sha256(by[x['question_id']]['text'].encode()).hexdigest()==x['text_sha256'] for x in queue)
queue.sort(key=lambda x:(x['paper']!='prelims-gs1',-x['year'],x['question_id']))
dest.write_text(json.dumps({'dataset_revision':manifest['dataset_revision'],'questions':qs,'queue':queue},ensure_ascii=False))
print('STUDIO_QUEUE_READY',len(queue))
