"""M12: verify adjudication inputs against original corpus and packet; candidate only."""
import collections,hashlib,json,zipfile
from pathlib import Path
from stable_release import validate,validate_extensions
from b004_map import scope
P=Path
def read(p):return json.loads(p.read_text())
def rows(p):return [json.loads(l) for l in p.read_text().splitlines() if l.strip()]
def dump(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
def write(p,x):p.write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in x))
m,qs,legacy,redirects,pairs,_=validate(P('previous'));validate_extensions(P('previous'),m)
src=P('m10');out=P('m12');out.mkdir()
nodes={n['id']:n for n in read(src/'taxonomy.json')['nodes']}
def paper(q):return scope(q),str(q.get('paper_number')) if scope(q)=='opt.psir' else None
def ng(n):return n['scope'],str(n.get('paper_number')) if n['scope']=='opt.psir' else None
def digest(q):return hashlib.sha256(json.dumps({'id':q['id'],'text':q['text'],'paper':q['paper'],'paper_number':q.get('paper_number')},ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()
def ancestor(c):
 while c and nodes[c]['level']!='topic':c=nodes[c]['parent_id']
 return c
def load(kind,packet):
 expected={r['question_id']:r for r in rows(P(packet))}
 data=rows(P('research/m11-results/'+kind+'/results.jsonl'));progress=read(P('research/m11-results/'+kind+'/progress.json'))
 assert len(data)==len(expected)==len({r['question_id'] for r in data})
 assert set(progress['completed_question_ids'])==set(expected) and progress['remaining_count']==0
 result={}
 for r in data:
  i=r['question_id'];q=qs[i];assert i in expected
  assert r['content_sha256']==expected[i]['content_sha256']==digest(q),(kind,i,'hash')
  assert (r['scope'],r['paper_number'])==paper(q)
  topics=([r['primary_topic_id']] if r['primary_topic_id'] else [])+r['supporting_topic_ids']
  ids=topics+r['microtheme_ids'];assert len(ids)==len(set(ids))
  for c in ids:
   assert c in nodes and ng(nodes[c])==paper(q),(i,c)
  assert all(nodes[c]['level']=='topic' for c in topics)
  assert all(nodes[c]['level']=='microtopic' and ancestor(c) in topics for c in r['microtheme_ids'])
  assert r['status'] in ('mapped','needs_review') and (r['status']!='mapped' or r['primary_topic_id'])
  assert r['confidence'] in ('high','medium','low')
  wanted=set(expected[i].get('review_topic_ids',[])+expected[i].get('conflicting_topic_ids',[]))
  decisions=r['review_decisions'];assert {d['concept_id'] for d in decisions}==wanted and len(decisions)==len(wanted)
  assert all(d['decision'] in ('accept','reject','uncertain') for d in decisions)
  for n in r['proposed_new_nodes']:
   assert n['parent_id'] in nodes and ng(nodes[n['parent_id']])==paper(q)
  result[i]=r
 return result
bulk=load('bulk','m11-bulk/work-items.jsonl');blind=load('blind','m11-blind/blind-review-180.jsonl')
overlap=set(bulk)&set(blind)
def topics(r):return set(([r['primary_topic_id']] if r['primary_topic_id'] else [])+r['supporting_topic_ids'])
disagreements=[{'question_id':i,'bulk':bulk[i],'blind':blind[i]} for i in sorted(overlap) if bulk[i]['primary_topic_id']!=blind[i]['primary_topic_id']]
disputed={r['question_id'] for r in disagreements}
pred={r['question_id']:r for r in rows(src/'blind-predictions.jsonl')}
assert set(pred)==set(blind)
metrics=collections.Counter()
for i,r in blind.items():
 expected=topics(r);actual=set(pred[i]['candidate_topics']);ranked=pred[i]['ranked_topics']
 metrics['questions']+=1;metrics['primary_in_index']+=r['primary_topic_id'] in actual;metrics['any_overlap']+=bool(expected&actual);metrics['predicted_topics']+=len(actual);metrics['reference_topics']+=len(expected);metrics['matching_topics']+=len(expected&actual);metrics['ranking_top1_agreement']+=bool(ranked and ranked[0]==r['primary_topic_id']);metrics['ranking_top5_contains_primary']+=r['primary_topic_id'] in ranked[:5]
links={(r['question_id'],r['concept_id']):r for r in rows(src/'candidate-mappings.jsonl')}
before={i for i,c in links};held=[];added=[];removed=[]
# Do not train on blind-only labels; preserve held-out evaluation.
for i,r in sorted(bulk.items()):
 if i in disputed or r['status']!='mapped' or r['confidence']=='low' or r['proposed_new_nodes']:
  held.append({'question_id':i,'reason':'model_disagreement_or_unresolved_or_taxonomy_proposal','record':r});continue
 ids=topics(r)|set(r['microtheme_ids'])
 # Explicit rejects may remove candidate-only scoped relationships, never stable legacy pairs.
 for d in r['review_decisions']:
  c=d['concept_id']
  if d['decision']=='reject' and c not in ids and (i,c) in links:removed.append(links.pop((i,c)))
 for c in sorted(ids):
  if (i,c) not in links:
   rec={'question_id':i,'concept_id':c,'scope':r['scope'],'paper_number':nodes[c].get('paper_number'),'method':'m11_external_llm','status':'llm_candidate','role':'primary' if c==r['primary_topic_id'] else 'supporting','confidence':r['confidence']}
   links[i,c]=rec;added.append(rec)
idx=collections.defaultdict(set)
for i,c in links:
 q=qs[i];assert ng(nodes[c])==paper(q)
 seen=set()
 while c:
  assert c not in seen;seen.add(c);n=nodes[c];assert n['scope']==scope(q)
  if n['scope']=='opt.psir' and n.get('paper_number') is not None:assert str(n['paper_number'])==str(q['paper_number'])
  idx[c].add(i);c=n['parent_id']
target={i:q for i,q in qs.items() if scope(q) in ('gs1','gs2','gs3','gs4','opt.psir')}
mapped={i for i,c in links};counts=collections.defaultdict(collections.Counter)
for i,q in target.items():
 s,p=paper(q);d=counts[s+('.p'+p if p else '')];d['total']+=1;d['before']+=i in before;d['candidate']+=i in mapped;d['remaining']+=i not in mapped
write(out/'candidate-mappings.jsonl',[links[k] for k in sorted(links)]);dump(out/'taxonomy.json',{'nodes':list(nodes.values())});dump(out/'topic-index.json',{c:sorted(ids) for c,ids in idx.items()})
write(out/'held-review.jsonl',held);write(out/'model-disagreements.jsonl',disagreements);write(out/'added.jsonl',added);write(out/'removed-candidate-links.jsonl',removed)
report={'bulk_validated':len(bulk),'blind_validated':len(blind),'overlap':len(overlap),'primary_agreement':len(overlap)-len(disagreements),'any_topic_agreement':sum(bool(topics(bulk[i])&topics(blind[i])) for i in overlap),'m10_vs_blind':dict(metrics),'by_paper':{k:dict(v) for k,v in counts.items()},'added_links':len(added),'removed_candidate_links':len(removed),'held_questions':len(held),'newly_mapped':len(mapped-before),'scope_violations':0,'stable_unchanged':True,'limitations':['LLM adjudication is not human gold','Blind-only labels excluded from training','New taxonomy nodes and disputes held for review','No stable publication']}
dump(out/'report.json',report);print('CM_M12_REPORT',json.dumps(report))
