"""M13 RC2: explicit editorial resolution of the final three questions."""
import collections,json,hashlib
from pathlib import Path
from stable_release import validate,validate_extensions
from b004_map import scope
P=Path
def read(p):return json.loads(p.read_text())
def rows(p):return [json.loads(l) for l in p.read_text().splitlines() if l.strip()]
def dump(p,x):p.write_text(json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
def write(p,x):p.write_text(''.join(json.dumps(r,ensure_ascii=False,sort_keys=True)+'\n' for r in x))
m,qs,legacy,redirects,pairs,triples=validate(P('previous'));validate_extensions(P('previous'),m)
src=P('m13');out=P('m13-rc2');out.mkdir()
manifest=read(src/'overlay-manifest.json')
for f,meta in manifest['files'].items():assert hashlib.sha256((src/f).read_bytes()).hexdigest()==meta['sha256']
nodes={n['id']:n for n in read(src/'taxonomy.json')['nodes']}
links={(r['question_id'],r['concept_id']):r for r in rows(src/'candidate-mappings.jsonl')}
unmapped={r['question_id']:r for r in rows(src/'unmapped.jsonl')}
assert len(unmapped)==3
new=[
{'id':'cm.mains.gs1.geography.geospatial-technology-and-navigation','label':'Geospatial Technology and Navigation','parent_id':'cm.mains.gs1.geography','scope':'gs1','paper_number':None,'level':'topic','aliases':['satellite navigation','IRNSS','NavIC','GIS','remote sensing','geospatial technology']},
{'id':'cm.mains.gs2.polity-and-constitution.political-parties-and-party-system','label':'Political Parties and Party System','parent_id':'cm.mains.gs2.polity-and-constitution','scope':'gs2','paper_number':None,'level':'topic','aliases':['party system','political parties','party competition','coalition politics','party system transition']}
]
for n in new:
 assert n['id'] not in nodes and n['id'] not in legacy
 assert nodes[n['parent_id']]['scope']==n['scope'];nodes[n['id']]=n
decisions=[
('cse-2017-gs1-1-10','cm.mains.gs1.indian-society.caste-and-social-structure','Scheduled Tribes discrimination and legal protections as social empowerment; existing same-paper topic sufficient.','https://upscgrade.com/mains/2017/gs-paper-1/10-two-major-legal-initiatives-state-since'),
('cse-2018-gs1-1-4',new[0]['id'],'Original GS I paper asks the need and navigation applications of IRNSS; dedicated geospatial/navigation topic preserves original paper without GS III reassignment.','https://upscgrade.com/mains/2018/gs-paper-1'),
('cse-2016-gs2-1-3',new[1]['id'],'Party-system transition examines party competition and political change, not electoral administration alone.','https://upscgrade.com/mains/2016/gs-paper-2')
]
assert {i for i,c,r,u in decisions}==set(unmapped)
ledger=[]
for i,c,reason,url in decisions:
 q=qs[i];assert q['text']==unmapped[i]['text'] and scope(q)==nodes[c]['scope']
 rec={'question_id':i,'concept_id':c,'scope':scope(q),'paper_number':None,'method':'m13_rc2_editorial_resolution','status':'editorial_candidate','role':'primary','reason':reason,'paper_reference':url}
 links[i,c]=rec;ledger.append(rec)
target={i:q for i,q in qs.items() if scope(q) in ('gs1','gs2','gs3','gs4','opt.psir')}
idx=collections.defaultdict(set)
for c,n in nodes.items():
 seen=set();p=c
 while p:
  assert p in nodes and p not in seen;seen.add(p);a=nodes[p];assert a['scope']==n['scope']
  if a.get('paper_number') is not None:assert str(a['paper_number'])==str(n.get('paper_number'))
  p=a['parent_id']
for i,c in links:
 q=target[i];n=nodes[c];assert scope(q)==n['scope']
 if n['scope']=='opt.psir':assert str(q['paper_number'])==str(n['paper_number'])
 while c:
  n=nodes[c];assert scope(q)==n['scope']
  if n.get('paper_number') is not None:assert str(q['paper_number'])==str(n['paper_number'])
  idx[c].add(i);c=n['parent_id']
assert not set(nodes)&set(legacy)
mapped={i for i,c in links};assert mapped==set(target) and len(mapped)==1484
counts=collections.defaultdict(collections.Counter)
for i,q in target.items():
 s=scope(q);g=s+('.p'+str(q['paper_number']) if s=='opt.psir' else '')
 counts[g]['total']+=1;counts[g]['mapped']+=i in mapped
write(out/'candidate-mappings.jsonl',[links[k] for k in sorted(links)]);dump(out/'taxonomy.json',{'nodes':list(nodes.values())});dump(out/'topic-index.json',{c:sorted(ids) for c,ids in idx.items()})
write(out/'editorial-resolutions.jsonl',ledger);write(out/'approved-taxonomy-additions.jsonl',new)
write(out/'prior-consensus-resolutions.jsonl',rows(src/'consensus-resolutions.jsonl'))
report={'mapped':len(mapped),'total':len(target),'remaining':0,'links':len(links),'nodes':len(nodes),'new_topics':2,'editorial_resolutions':3,'by_paper':{k:dict(v) for k,v in sorted(counts.items())},'scope_violations':0,'stable_unchanged':True,'human_accuracy_validation':'not performed','consumer_integration':'not executed'}
dump(out/'report.json',report)
manifest.update(version='m13-rc2',source_run=48605610542,files={})
for f in sorted(out.iterdir()):manifest['files'][f.name]={'sha256':hashlib.sha256(f.read_bytes()).hexdigest(),'bytes':f.stat().st_size}
dump(out/'overlay-manifest.json',manifest)
print('CM_M13_RC2_REPORT',json.dumps(report))
