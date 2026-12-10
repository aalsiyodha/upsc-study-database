"""M10 deterministic candidate consolidation. No publication or gold claims."""
import collections,json,hashlib,re
from pathlib import Path
from stable_release import validate,validate_extensions
from b004_map import scope
P=Path
def read(p):return json.loads(p.read_text())
def rows(p):return [json.loads(l) for l in p.read_text().splitlines() if l.strip()]
def dump(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
def write(p,x):p.write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in x))
m,qs,legacy,redirects,pairs,_=validate(P('previous'));validate_extensions(P('previous'),m)
out=P('m10');out.mkdir()
gs={'gs1','gs2','gs3','gs4'}
target={i:q for i,q in qs.items() if scope(q) in gs or scope(q)=='opt.psir'}
def group(q):return scope(q),str(q.get('paper_number')) if scope(q)=='opt.psir' else ''
def ng(n):return n['scope'],str(n.get('paper_number')) if n['scope']=='opt.psir' else ''
nodes={n['id']:n for n in read(P('m08/taxonomy.json'))['nodes']}
before=rows(P('m07/mappings.jsonl'))
base={(l['question_id'],l['concept_id']):l for l in before}
evidence=collections.defaultdict(dict)
for l in rows(P('m08/proposed-links.jsonl')):
 evidence[(l['question_id'],l['concept_id'])]['m08']=l
for track in ['external','legacy','psir','retrieval']:
 for l in rows(P('m09-'+track+'/proposals.jsonl')):
  evidence[(l['question_id'],l['concept_id'])][track]=l
# Keep PSIR new microtheme aliases separate from equivalent existing aliases.
micro_redirect={}
for n in rows(P('m09-psir/microthemes.jsonl')):
 assert n['parent_id'] in nodes and ng(n)==ng(nodes[n['parent_id']])
 equivalent=next((c for c,x in nodes.items() if x.get('parent_id')==n['parent_id'] and x['label'].casefold()==n['label'].casefold()),None)
 if equivalent:micro_redirect[n['id']]=equivalent
 else:nodes[n['id']]=n
for l in rows(P('m09-psir/microtheme-links.jsonl')):
 c=micro_redirect.get(l['concept_id'],l['concept_id'])
 evidence[(l['question_id'],c)]['psir_micro']=l
for i,c in list(base)+list(evidence):
 assert i in target and c in nodes and group(target[i])==ng(nodes[c]),(i,c)
# Retain baseline separately. Multi-method agreement is not independent gold.
# Do not automatically adopt standalone weak review proposals.
accepted=dict(base);review=[];conflicts=[];decisions=[]
byq=collections.defaultdict(set)
for i,c in base:byq[i].add(c)
rankings={r['question_id']:r for r in rows(P('m08/rankings.jsonl'))}
bycandidate=collections.defaultdict(list)
for (i,c),ev in evidence.items():
 if (i,c) in base:continue
 bycandidate[i].append((c,ev))
for i,entries in sorted(bycandidate.items()):
 for c,ev in sorted(entries):
  methods=set(ev)
  strong='m08' in methods and bool(methods-{'m08','psir_micro'})
  # M08 alone is an experimental candidate, not a verified mapping.
  status='corroborated_candidate' if strong else 'single_method_candidate' if 'm08' in methods else 'review_only'
  rec={'question_id':i,'concept_id':c,'scope':scope(target[i]),'paper_number':nodes[c].get('paper_number'),'status':status,'methods':sorted(methods),'evidence':ev}
  decisions.append(rec)
  if strong or 'm08' in methods:
   accepted[(i,c)]=rec
  else:review.append(rec)
 # Multiple proposed topics are flagged, not automatically deemed contradictory.
 distinct={c for c,ev in entries if nodes[c]['level']=='topic'}
 if len(distinct)>1:conflicts.append({'question_id':i,'topics':sorted(distinct),'reason':'multiple proposed topics; may be valid multi-label'})
# Add microtheme links only where parent is already in candidate index.
for rec in list(review):
 i,c=rec['question_id'],rec['concept_id']
 if 'psir_micro' in rec['methods'] and (i,nodes[c]['parent_id']) in accepted:
  rec['status']='parent_supported_microtheme_candidate'
  accepted[(i,c)]=rec
review=[r for r in review if (r['question_id'],r['concept_id']) not in accepted]
idx=collections.defaultdict(set)
for i,c in accepted:
 q=target[i];assert group(q)==ng(nodes[c])
 seen=set()
 while c:
  assert c not in seen;seen.add(c);n=nodes[c]
  assert scope(q)==n['scope']
  if n['scope']=='opt.psir' and n.get('paper_number') is not None:assert str(q['paper_number'])==str(n['paper_number'])
  idx[c].add(i);c=n['parent_id']
# Independently check actual retrieval index including parent nodes.
for c,ids in idx.items():
 n=nodes[c]
 for i in ids:
  q=target[i];assert scope(q)==n['scope']
  if n['scope']=='opt.psir' and n.get('paper_number') is not None:assert str(q['paper_number'])==str(n['paper_number'])
mapped={i for i,c in accepted};prior={i for i,c in base};allproposed={i for i,c in evidence}
counts=collections.defaultdict(collections.Counter)
for i,q in target.items():
 s,p=group(q);g=s+('.p'+p if p else '')
 d=counts[g];d['total']+=1;d['baseline_scoped']+=i in prior;d['candidate_scoped']+=i in mapped;d['remaining_scoped']+=i not in mapped;d['all_proposed_upper_bound']+=i in mapped or i in allproposed
blind=rows(P('m09-retrieval/blind-review-packet.jsonl'))
assert len(blind)==180 and len({x['question_id'] for x in blind})==180
# Preserve blind packet unchanged, separate predictions from adjudication labels.
write(out/'blind-review-packet.jsonl',blind)
pred=[]
for x in blind:
 i=x['question_id'];allowed={a['id'] for a in x['allowed_topics']}
 pred.append({'question_id':i,'candidate_topics':sorted(c for q,c in accepted if q==i and c in allowed),'ranked_topics':[r['concept_id'] for r in rankings[i]['ranked'] if r['concept_id'] in allowed],'gold_status':'not_adjudicated'})
write(out/'blind-predictions.jsonl',pred)
write(out/'candidate-mappings.jsonl',[accepted[k] for k in sorted(accepted)])
write(out/'decision-ledger.jsonl',decisions);write(out/'review-only.jsonl',review);write(out/'multi-topic-review.jsonl',conflicts)
dump(out/'taxonomy.json',{'nodes':list(nodes.values())});dump(out/'topic-index.json',{c:sorted(ids) for c,ids in idx.items()})
write(out/'unmapped.jsonl',[{'question_id':i,'scope':scope(q),'paper_number':q.get('paper_number'),'text':q['text']} for i,q in target.items() if i not in mapped])
report={'by_paper':{k:dict(v) for k,v in sorted(counts.items())},'baseline_links':len(base),'distinct_proposed_pairs':len(evidence),'proposal_observations':sum(len(v) for v in evidence.values()),'candidate_links':len(accepted),'new_candidate_questions':len(mapped-prior),'remaining_scoped':len(target)-len(mapped),'review_only_links':len(review),'multi_topic_review_questions':len(conflicts),'corroborated_candidates':sum(r['status']=='corroborated_candidate' for r in decisions),'microtheme_redirects':len(micro_redirect),'scope_violations':0,'blind_packet':len(blind),'independent_accuracy':None,'stable_unchanged':True,'limitations':['No independent gold labels; candidate coverage not verified precision or recall','Baseline links remain experimental','M08 candidates retained; M09-only proposals queued unless parent-supported microthemes','No production integration or release']}
dump(out/'report.json',report);print('CM_M10_REPORT',json.dumps(report))
