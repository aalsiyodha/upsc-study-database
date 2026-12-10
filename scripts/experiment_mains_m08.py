"""M08: actual local transformer embeddings, paper-scoped candidate rankings.
No API key, no upstream publication. Similarity is not calibrated confidence.
"""
import collections,json,hashlib,os,re
from pathlib import Path
import numpy as np
from sentence_transformers import SentenceTransformer
from stable_release import validate,validate_extensions
from b004_map import scope
P=Path
def read(p):return json.loads(p.read_text())
def rows(p):return [json.loads(l) for l in p.read_text().splitlines() if l.strip()]
def dump(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
def write(p,x):p.write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in x))
base=P('previous');m,qs,legacy,redirects,pairs,_=validate(base);validate_extensions(base,m)
src=P('m07');ext=P('m06');out=P('m08');out.mkdir()
nodes={n['id']:n for n in read(src/'taxonomy.json')['nodes']}
old=rows(src/'mappings.jsonl');gs={'gs1','gs2','gs3','gs4'}
target={i:q for i,q in qs.items() if scope(q) in gs or scope(q)=='opt.psir'}
def group(q):return (scope(q),str(q.get('paper_number')) if scope(q)=='opt.psir' else '')
def ng(n):return (n['scope'],str(n.get('paper_number')) if n['scope']=='opt.psir' else '')
def labelpath(c):
 a=[]
 while c:
  n=nodes[c];a.append(n['label']);c=n['parent_id']
 return ' > '.join(reversed(a))
topics=collections.defaultdict(list)
for c,n in nodes.items():
 if n['level']=='topic':topics[ng(n)].append(c)
model_name='sentence-transformers/all-MiniLM-L6-v2'
model=SentenceTransformer(model_name,device='cpu',trust_remote_code=False)
def encode(text):return model.encode(text,batch_size=48,normalize_embeddings=True,show_progress_bar=False,convert_to_numpy=True)
evidence=collections.defaultdict(list)
for e in rows(ext/'external-question-evidence.jsonl'):
 if e['question_id'] in target:evidence[e['question_id']].append(e)
prior=collections.defaultdict(set)
for l in old:prior[l['question_id']].add(l['concept_id'])
def topic_ancestor(c):
 while c and nodes[c]['level']!='topic':c=nodes[c]['parent_id']
 return c
# Use external topic headings as separate corroboration, never add their text to question embeddings.
# Ignore very long question-like headings and generic navigation labels.
def heads(e,q):
 result=[]
 for h in e.get('heading_path',[]):
  h=h.strip()
  if len(h)<5 or len(h)>150 or h.lower() in q['text'].lower():continue
  if re.search(r'previous year|question paper|^upsc|^mains|^paper [i1234]+$|^gs [i1234]+$|^20\d\d$',h,re.I):continue
  if h.endswith('?'):continue
  result.append(h)
 return result
allheads=sorted({h for i,q in target.items() for e in evidence[i] for h in heads(e,q)})
hv=encode(allheads) if allheads else np.empty((0,384))
hidx={h:i for i,h in enumerate(allheads)}
outrows=[];added=[];review=[];counts=collections.defaultdict(collections.Counter);evaluation=[]
for g,cs in sorted(topics.items()):
 ids=sorted(i for i,q in target.items() if group(q)==g)
 if not ids:continue
 profiles=[labelpath(c)+'. '+ '; '.join(nodes[c].get('aliases',[])) for c in cs]
 tv=encode(profiles)
 qv=encode([target[i]['text'] for i in ids])
 sim=qv@tv.T
 # External headings can add bounded evidence, but cannot replace direct question score.
 hs=hv@tv.T if len(allheads) else np.empty((0,len(cs)))
 for j,i in enumerate(ids):
  q=target[i];v=sim[j];prior_topics={topic_ancestor(c) for c in prior[i]}-{None}
  support=collections.defaultdict(dict)
  for e in evidence[i]:
   for h in heads(e,q):
    hrow=hs[hidx[h]];rank=np.argsort(-hrow)
    k=int(rank[0]);s=float(hrow[k]);margin=s-float(hrow[rank[1]]) if len(rank)>1 else 1
    if s>=.48 and margin>=.06:
     fam=e['family'];prev=support[cs[k]].get(fam,{})
     if s>prev.get('score',0):support[cs[k]][fam]={'heading':h,'score':round(s,4),'url':e['url']}
  combined=np.array([float(v[k])+min(.08,.04*len(support[c]))+(.025 if c in prior_topics else 0) for k,c in enumerate(cs)])
  order=np.argsort(-combined);ranked=[]
  for k in order[:5]:
   c=cs[int(k)]
   ranked.append({'concept_id':c,'question_similarity':round(float(v[k]),4),'ranking_score':round(float(combined[k]),4),'external_support':support[c],'prior_topic':c in prior_topics})
  first=ranked[0];margin=first['ranking_score']-ranked[1]['ranking_score'] if len(ranked)>1 else 1
  # Conservative candidates only; no forced assignment for low scores or near ties.
  eligible=first['question_similarity']>=.36 and margin>=.055 and (bool(first['external_support']) or first['question_similarity']>=.52)
  rec={'question_id':i,'scope':g[0],'paper_number':g[1] or None,'prior_mapped':bool(prior[i]),'ranked':ranked,'margin':round(margin,4),'status':'proposed' if eligible else 'review'}
  outrows.append(rec)
  if eligible and first['concept_id'] not in prior[i]:
   added.append({'question_id':i,'concept_id':first['concept_id'],'scope':g[0],'paper_number':nodes[first['concept_id']].get('paper_number'),'method':'m08_transformer_embedding','status':'candidate','evidence':first,'margin':round(margin,4)})
  if not prior[i] and not eligible:review.append(rec)
  c=counts[g[0]+('.p'+g[1] if g[1] else '')];c['total']+=1;c['prior_scoped']+=bool(prior[i]);c['proposed_newly_scoped']+=not prior[i] and eligible;c['remaining_unmapped']+=not prior[i] and not eligible
  if prior_topics:
   evaluation.append({'question_id':i,'top1_prior_overlap':first['concept_id'] in prior_topics,'top5_prior_overlap':bool(prior_topics&{x['concept_id'] for x in ranked})})
links=old+added
assert len({(l['question_id'],l['concept_id']) for l in links})==len(links)
idx=collections.defaultdict(set)
for l in links:
 i=l['question_id'];c=l['concept_id'];q=target[i]
 assert group(q)==ng(nodes[c])
 seen=set()
 while c:
  assert c not in seen;seen.add(c);n=nodes[c]
  assert n['scope']==scope(q)
  if n['scope']=='opt.psir' and n.get('paper_number') is not None:assert str(n['paper_number'])==str(q['paper_number'])
  idx[c].add(i);c=n['parent_id']
assert len(outrows)==len(target)==1484
sample=sorted(added,key=lambda l:hashlib.sha256(l['question_id'].encode()).hexdigest())[:100]
write(out/'rankings.jsonl',outrows);write(out/'proposed-links.jsonl',added);write(out/'remaining-review.jsonl',review);write(out/'review-sample.jsonl',sample);write(out/'mappings.jsonl',links)
dump(out/'taxonomy.json',{'nodes':list(nodes.values())});dump(out/'topic-index.json',{k:sorted(v) for k,v in idx.items()})
report={'model':model_name,'by_paper':{k:dict(v) for k,v in sorted(counts.items())},'proposed_links':len(added),'newly_scoped_candidates':sum(c['proposed_newly_scoped'] for c in counts.values()),'remaining_unmapped':len(review),'scope_violations':0,'prior_overlap_proxy':{'n':len(evaluation),'top1':sum(r['top1_prior_overlap'] for r in evaluation),'top5':sum(r['top5_prior_overlap'] for r in evaluation)},'review_sample':len(sample),'limitations':['Embedding rankings are not verified semantic labels; thresholds are experimental','Prior overlap is not independent accuracy','No stable publication']}
dump(out/'report.json',report);print('CM_M08_REPORT',json.dumps(report))
