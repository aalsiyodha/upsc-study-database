"""Reconstruct normalized adjudications, verifying exact metadata and semantic checksums."""
import base64,hashlib,json,zlib
from pathlib import Path
P=Path
def canonical(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()
def digest(x):return hashlib.sha256(canonical(x)).hexdigest()
raw=zlib.decompress(base64.b64decode(P('research/m11-results/normalized-adjudications.b64').read_text().strip(),validate=True))
assert hashlib.sha256(raw).hexdigest()=='f974e83369233960c9f32c269208ecc2ab977b4eb30781d639bcf05afa04263e'
obj=json.loads(raw);assert obj['version']==1
ids=sorted(n['id'] for n in json.loads(P('m10/taxonomy.json').read_text())['nodes'])
assert digest(ids)==obj['taxonomy_id_sha256']
for kind,packet in [('bulk','m11-bulk/work-items.jsonl'),('blind','m11-blind/blind-review-180.jsonl')]:
 spec=obj['packets'][kind];expected=sorted([json.loads(l) for l in P(packet).read_text().splitlines() if l.strip()],key=lambda r:r['question_id'])
 assert len(expected)==spec['count']==len(spec['records'])
 meta=[[r[a] for a in ('question_id','content_sha256','scope','paper_number')] for r in expected]
 assert digest(meta)==spec['metadata_sha256']
 result=[]
 for j,(e,x) in enumerate(zip(expected,spec['records'])):
  p,s,m,status,confidence,dec=x
  r={a:e[a] for a in ('question_id','content_sha256','scope','paper_number')}
  r.update(primary_topic_id=ids[p] if p!=-1 else None,supporting_topic_ids=[ids[i] for i in s],microtheme_ids=[ids[i] for i in m],status=['mapped','needs_review'][status],confidence=['high','medium','low'][confidence],proposed_new_nodes=spec['new_nodes'].get(str(j),[]),review_decisions=[{'concept_id':ids[i],'decision':['accept','reject','uncertain'][d]} for i,d in dec])
  result.append(r)
 assert digest(result)==spec['normalized_semantic_sha256']
 d=P('research/m11-results')/kind;d.mkdir(parents=True,exist_ok=True)
 (d/'results.jsonl').write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in result))
 (d/'progress.json').write_text(json.dumps({'completed_question_ids':[r['question_id'] for r in result],'remaining_count':0}))
 print('M12_INPUT_VERIFIED',kind,len(result),spec['normalized_semantic_sha256'],spec['raw_zip_sha256'])
