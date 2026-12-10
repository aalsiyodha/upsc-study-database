"""M13 release-candidate hardening: validate all scoped links, quarantine unresolved labels, package additive overlay."""
import collections,hashlib,json
from pathlib import Path
from stable_release import validate,validate_extensions
from b004_map import scope
P=Path
def read(p):return json.loads(p.read_text())
def rows(p):return [json.loads(l) for l in p.read_text().splitlines() if l.strip()]
def dump(p,x):p.write_text(json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
def write(p,x):p.write_text(''.join(json.dumps(r,ensure_ascii=False,sort_keys=True)+'\n' for r in x))
m,qs,legacy,redirects,pairs,triples=validate(P('previous'));validate_extensions(P('previous'),m)
src=P('m12');out=P('m13');out.mkdir()
nodes={n['id']:n for n in read(src/'taxonomy.json')['nodes']}
links={(r['question_id'],r['concept_id']):r for r in rows(src/'candidate-mappings.jsonl')}
held=rows(src/'held-review.jsonl')
disputes={r['question_id']:r for r in rows(src/'model-disagreements.jsonl')}
target={i:q for i,q in qs.items() if scope(q) in ('gs1','gs2','gs3','gs4','opt.psir')}
def paper(q):return scope(q),str(q.get('paper_number')) if scope(q)=='opt.psir' else None
def ng(n):return n['scope'],str(n.get('paper_number')) if n['scope']=='opt.psir' else None
def ts(r):return set(([r['primary_topic_id']] if r['primary_topic_id'] else [])+r['supporting_topic_ids'])
def ancestor(c):
 while c and nodes[c]['level']!='topic':c=nodes[c]['parent_id']
 return c
# Resolve only shared substantive labels when two adjudicators disagree on primacy.
# No forced primary assignment; no invented taxonomy nodes.
resolved=[];pending=[];newnodes=[]
for h in held:
 i=h['question_id'];r=h['record'];q=target[i]
 for n in r['proposed_new_nodes']:newnodes.append({'question_id':i,'proposal':n,'status':'requires_review'})
 if i not in disputes or r['status']!='mapped' or r['confidence']=='low' or r['proposed_new_nodes']:
  pending.append(h);continue
 b=disputes[i]['blind']
 shared=ts(r)&ts(b)
 if b['status']!='mapped' or b['confidence']=='low' or not shared:
  pending.append(h);continue
 for c in sorted(shared):
  assert ng(nodes[c])==paper(q) and nodes[c]['level']=='topic'
  links.setdefault((i,c),{'question_id':i,'concept_id':c,'scope':scope(q),'paper_number':nodes[c].get('paper_number'),'method':'m13_shared_adjudicated_topic','status':'consensus_candidate','role':'supporting','confidence':'medium'})
 resolved.append({'question_id':i,'shared_topics':sorted(shared),'primary_disagreement_retained':True})
# Check taxonomy ancestry, ID disjointness and every mapping.
assert len(nodes)==len(read(src/'taxonomy.json')['nodes'])
assert not set(nodes)&set(legacy)
for c,n in nodes.items():
 seen=set();p=c
 while p:
  assert p in nodes and p not in seen;seen.add(p)
  a=nodes[p];assert a['scope']==n['scope']
  if a.get('paper_number') is not None:assert str(a['paper_number'])==str(n.get('paper_number'))
  p=a['parent_id']
idx=collections.defaultdict(set)
for (i,c),r in links.items():
 assert i in target and c in nodes and ng(nodes[c])==paper(target[i]),(i,c)
 assert r['question_id']==i and r['concept_id']==c
 assert nodes[c]['level'] in ('topic','microtopic')
 p=c
 while p:
  idx[p].add(i);p=nodes[p]['parent_id']
# Test retrieval using actual full corpus and every node's scope.
for c,ids in idx.items():
 for i in ids:
  assert scope(qs[i])==nodes[c]['scope']
  if nodes[c].get('paper_number') is not None:assert str(qs[i].get('paper_number'))==str(nodes[c]['paper_number'])
# Explicit negative tests on all actual GS4 records and all other excluded papers.
for i,q in qs.items():
 if scope(q)=='gs4':
  assert all(i not in ids for c,ids in idx.items() if nodes[c]['scope'] in ('gs1','gs2','gs3'))
 if i not in target:assert not any(i in ids for ids in idx.values())
mapped={i for i,c in links};counts=collections.defaultdict(collections.Counter)
for i,q in target.items():
 s,p=paper(q);d=counts[s+('.p'+p if p else '')];d['total']+=1;d['mapped']+=i in mapped;d['remaining']+=i not in mapped
remaining=[{'question_id':i,'scope':scope(q),'paper_number':q.get('paper_number'),'text':q['text']} for i,q in target.items() if i not in mapped]
write(out/'candidate-mappings.jsonl',[links[k] for k in sorted(links)]);dump(out/'taxonomy.json',{'nodes':list(nodes.values())});dump(out/'topic-index.json',{c:sorted(ids) for c,ids in idx.items()})
write(out/'unmapped.jsonl',remaining);write(out/'held-review.jsonl',pending);write(out/'consensus-resolutions.jsonl',resolved);write(out/'taxonomy-proposals.jsonl',newnodes)
# Additive overlay contract: stable assets untouched, explicit paper-specific consumer filtering.
contract={'type':'concept-map-mains-overlay','version':'m13-rc1','base_version':m.get('dataset_version'),'base_revision':m['dataset_revision'],'source_run':48604910979,'default_retrieval':'scope-and-paper-filtered-overlay-only','legacy_policy':'preserve stable mappings; do not union unscoped legacy links into default Mains retrieval','excluded':'Essay, Prelims and non-PSIR optionals unchanged','status':'research_release_candidate','files':{}}
for p in sorted(out.iterdir()):
 contract['files'][p.name]={'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'bytes':p.stat().st_size}
dump(out/'overlay-manifest.json',contract)
report={'by_paper':{k:dict(v) for k,v in sorted(counts.items())},'mapped':len(mapped),'total':len(target),'remaining':len(remaining),'links':len(links),'nodes':len(nodes),'shared_topic_resolutions':len(resolved),'held_for_review':len(pending),'taxonomy_proposals':len(newnodes),'scope_violations':0,'legacy_id_collisions':0,'stable_validation':'passed','consumer_integration':'not executed','independent_accuracy':'not human validated','stable_unchanged':True}
dump(out/'report.json',report);print('CM_M13_REPORT',json.dumps(report))
