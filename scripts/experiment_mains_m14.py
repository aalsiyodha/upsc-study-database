"""M14: additive hybrid retrieval overlay. Offline runtime; embedding model only at build time."""
import collections,json,hashlib,re,unicodedata
from pathlib import Path
import numpy as np
from sentence_transformers import SentenceTransformer
from stable_release import validate,validate_extensions
from b004_map import scope
P=Path
def read(p):return json.loads(p.read_text())
def rows(p):return [json.loads(l) for l in p.read_text().splitlines() if l.strip()]
def dump(p,x):p.write_text(json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n')
def write(p,x):p.write_text(''.join(json.dumps(r,ensure_ascii=False,sort_keys=True)+'\n' for r in x))
def norm(s):return ' '.join(re.findall(r'\w+',unicodedata.normalize('NFKC',str(s)).casefold()))
def has(s,a):return bool(re.search(r'(?<!\w)'+re.escape(norm(a))+r'(?!\w)',s))
def group(q):return scope(q)+('.p'+str(q['paper_number']) if scope(q)=='opt.psir' else '')
def ng(n):return n['scope']+('.p'+str(n['paper_number']) if n['scope']=='opt.psir' and n.get('paper_number') is not None else '')
m,qs,legacy,redirects,pairs,triples=validate(P('previous'));validate_extensions(P('previous'),m)
src=P('m13-rc2');out=P('m14');out.mkdir()
manifest=read(src/'overlay-manifest.json')
for f,meta in manifest['files'].items():assert hashlib.sha256((src/f).read_bytes()).hexdigest()==meta['sha256']
nodes={n['id']:n for n in read(src/'taxonomy.json')['nodes']}
links={(r['question_id'],r['concept_id']):r for r in rows(src/'candidate-mappings.jsonl')}
target={i:q for i,q in qs.items() if scope(q) in ('gs1','gs2','gs3','gs4','opt.psir')}
assert len(target)==1484 and {i for i,c in links}==set(target)
# Curated seed entities: exact mentions plus unambiguous aliases, not speculative associations.
# Ambiguous names (e.g. Chandragupta without numeral) are intentionally excluded.
seed={
'gs1':{
'gupta-period':('Gupta period',['gupta period','gupta empire','gupta dynasty','guptas','samudragupta','chandragupta ii','chandragupta 2','kumaragupta','skandagupta']),
'chola-period':('Chola period',['chola period','chola dynasty','chola empire','cholas','rajaraja chola','rajendra chola']),
'pallava-period':('Pallava period',['pallava','pallavas','pallava dynasty','pallavas of kanchi']),
'harappan-civilisation':('Harappan civilisation',['harappan','harappa','indus valley civilisation','indus valley civilization','mohenjo daro','dholavira']),
'mauryan-period':('Mauryan period',['maurya','mauryan','mauryas','ashoka','ashokan','chandragupta maurya']),
'mughal-period':('Mughal period',['mughal','mughals','akbar','aurangzeb','jahangir','shah jahan','babur']),
'1857-revolt':('Revolt of 1857',['1857 uprising','uprising of 1857','revolt of 1857','1857 revolt','mutiny of 1857']),
'gandhi':('Mahatma Gandhi',['mahatma gandhi','gandhiji','gandhi']),
'bose':('Subhas Chandra Bose',['subhas chandra bose','subhash chandra bose','netaji','indian national army']),
'phule':('Jotirao Phule',['jotirao phule','jyotirao phule','jyotiba phule','jotiba phule']),
'industrial-revolution':('Industrial Revolution',['industrial revolution','deindustrialisation','deindustrialization']),
'groundwater':('Groundwater',['groundwater','ground water','aquifer','aquifers']),
'monsoon':('Monsoon',['monsoon','monsoons']),
'glaciers':('Glaciers',['glacier','glaciers','glacial retreat']),
'navic':('NavIC / IRNSS',['navic','irnss','indian regional navigation satellite system']),
},
'gs2':{'federalism':('Federalism',['federalism','federal structure','centre state relations','center state relations']),'urban-local-bodies':('Urban local bodies',['urban local bodies','municipalities','municipal corporations']),'asean':('ASEAN',['asean','association of southeast asian nations']),'saarc':('SAARC',['saarc']),'political-parties':('Political parties',['political parties','party system','coalition politics'])},
'gs3':{'cyberdome':('CyberDome',['cyberdome','cyber dome']),'cybersecurity':('Cybersecurity',['cybersecurity','cyber security','cyber crime','cybercrime','internet crimes']),'irrigation':('Irrigation',['irrigation','drip irrigation','micro irrigation']),'food-security':('Food security',['food security','food grain distribution','public distribution system']),'artificial-intelligence':('Artificial intelligence',['artificial intelligence','machine learning']),'groundwater':('Groundwater',['groundwater','ground water','aquifer','aquifers'])},
'gs4':{'crisis-of-conscience':('Crisis of conscience',['crisis of conscience']),'integrity':('Integrity',['integrity']),'conflict-of-interest':('Conflict of interest',['conflict of interest'])},
'opt.psir.p1':{'rawls':('John Rawls',['rawls','rawlsian']),'gandhi':('Mahatma Gandhi',['gandhi','gandhian']),'federalism':('Federalism',['federalism','federal structure']),'marx':('Karl Marx',['karl marx','marxist','marxism'])},
'opt.psir.p2':{'gramsci':('Gramsci',['gramsci','gramscian']),'hegemony':('Hegemony',['hegemony','hegemonic']),'idealism':('Idealism',['idealism','idealist approach']),'asean':('ASEAN',['asean'])}}
texts={i:norm(q['text']) for i,q in target.items()}
entities={};entityhits={};reverse=collections.defaultdict(list)
for g,es in seed.items():
 for key,(label,aliases) in es.items():
  eid=g+':'+key;hits=sorted(i for i,q in target.items() if group(q)==g and any(has(texts[i],a) for a in aliases))
  entities[eid]={'id':eid,'group':g,'label':label,'aliases':aliases}
  entityhits[eid]=hits
  for i in hits:reverse[i].append(eid)
# Explicit same-paper editorial supporting relationship for CyberDome.
cyber=[i for i,q in target.items() if group(q)=='gs3' and has(texts[i],'cyberdome')]
assert cyber
added=[]
for i in cyber:
 c='cm.mains.gs3.science-and-technology.digital-technologies'
 assert c in nodes and ng(nodes[c])==group(target[i])
 if (i,c) not in links:
  r={'question_id':i,'concept_id':c,'scope':'gs3','paper_number':None,'method':'m14_editorial_multitopic','status':'editorial_candidate','role':'supporting','reason':'CyberDome is an applied digital technology and cyber-security initiative.'}
  links[i,c]=r;added.append(r)
idx=collections.defaultdict(set)
for i,c in links:
 q=target[i];assert ng(nodes[c])==group(q)
 while c:
  n=nodes[c];assert n['scope']==scope(q)
  if n.get('paper_number') is not None:assert str(q['paper_number'])==str(n['paper_number'])
  idx[c].add(i);c=n['parent_id']
# Browser-friendly inverted text index with original question IDs and paper partition.
post=collections.defaultdict(lambda:collections.defaultdict(set))
for i,q in target.items():
 for t in set(texts[i].split()):post[group(q)][t].add(i)
dump(out/'text-index.json',{g:{t:sorted(ids) for t,ids in terms.items()} for g,terms in post.items()})
dump(out/'search-documents.json',{i:{'group':group(q),'text':q['text'],'year':q.get('year'),'number':q.get('number'),'entity_ids':sorted(reverse[i])} for i,q in target.items()})
dump(out/'entities.json',entities);dump(out/'entity-index.json',entityhits);dump(out/'topic-index.json',{c:sorted(ids) for c,ids in idx.items()})
dump(out/'taxonomy.json',{'nodes':list(nodes.values())});write(out/'candidate-mappings.jsonl',[links[k] for k in sorted(links)])
# Build precomputed semantic neighbours, with no runtime model needed for entity/topic searches.
model=SentenceTransformer('sentence-transformers/all-MiniLM-L6-v2',device='cpu',trust_remote_code=False)
def encode(t):return model.encode(t,batch_size=48,normalize_embeddings=True,show_progress_bar=False,convert_to_numpy=True)
semantic={};related={}
for g in sorted(post):
 ids=sorted(i for i,q in target.items() if group(q)==g)
 v=encode([target[i]['text'] for i in ids])
 keys=[e for e,n in entities.items() if n['group']==g]+[c for c,n in nodes.items() if ng(n)==g and n['level'] in ('topic','microtopic')]
 if keys:
  labels=[entities[k]['label']+'; '+'; '.join(entities[k]['aliases']) if k in entities else nodes[k]['label']+'; '+'; '.join(nodes[k].get('aliases',[])) for k in keys]
  scores=encode(labels)@v.T
  for k,s in zip(keys,scores):
   direct=set(entityhits.get(k,idx.get(k,[])))
   semantic[k]=[{'question_id':ids[j],'similarity':round(float(s[j]),4)} for j in np.argsort(-s) if ids[j] not in direct and s[j]>=.43][:12]
 sims=v@v.T
 for j,i in enumerate(ids):
  related[i]=[{'question_id':ids[k],'similarity':round(float(sims[j,k]),4)} for k in np.argsort(-sims[j]) if k!=j and sims[j,k]>=.5][:8]
dump(out/'semantic-index.json',semantic);dump(out/'related-questions.json',related)
# Reference runtime: arbitrary exact text query, alias and taxonomy matching, optional
# precomputed semantic candidates. Semantic results never presented as direct matches.
def search(g,query):
 t=norm(query);direct=collections.defaultdict(set);sem={}
 for i,q in target.items():
  if group(q)==g and has(texts[i],t):direct[i].add('text')
 for e,n in entities.items():
  if n['group']==g and t in {norm(n['label']),*[norm(a) for a in n['aliases']]}:
   for i in entityhits[e]:direct[i].add('entity')
   for r in semantic.get(e,[]):sem[r['question_id']]=max(sem.get(r['question_id'],0),r['similarity'])
 for c,n in nodes.items():
  if ng(n)==g and t in {norm(n['label']),*[norm(a) for a in n.get('aliases',[])]}:
   for i in idx[c]:direct[i].add('taxonomy')
   for r in semantic.get(c,[]):sem[r['question_id']]=max(sem.get(r['question_id'],0),r['similarity'])
 return {'direct':[{'question_id':i,'reasons':sorted(v)} for i,v in sorted(direct.items())],'related':[{'question_id':i,'similarity':s} for i,s in sorted(sem.items(),key=lambda x:-x[1]) if i not in direct]}
tests=[]
for g,query in [('gs1','Gupta period'),('gs1','Chola period'),('gs1','1857 uprising'),('gs1','Pallava'),('gs1','Groundwater'),('gs3','CyberDome'),('gs3','Digital Technologies'),('gs3','Cyber Security'),('gs2','Federalism'),('gs4','Crisis of conscience'),('opt.psir.p1','Rawls'),('opt.psir.p2','Gramsci')]:
 r=search(g,query);ids=[x['question_id'] for k in ('direct','related') for x in r[k]]
 assert len(ids)==len(set(ids)) and all(group(target[i])==g for i in ids)
 tests.append({'group':g,'query':query,'direct':[{**x,'text':target[x['question_id']]['text']} for x in r['direct']],'related':[{**x,'text':target[x['question_id']]['text']} for x in r['related']]})
assert set(cyber)<=idx['cm.mains.gs3.science-and-technology.digital-technologies']
assert set(cyber)<=idx['cm.mains.gs3.internal-security.cyber-security']
for g,terms in post.items():
 assert all(group(target[i])==g for ids in terms.values() for i in ids)
for k,rs in semantic.items():
 g=entities[k]['group'] if k in entities else ng(nodes[k]);assert all(group(target[r['question_id']])==g for r in rs)
for i,rs in related.items():assert all(group(target[r['question_id']])==group(target[i]) for r in rs)
dump(out/'retrieval-tests.json',tests);write(out/'editorial-added.jsonl',added)
report={'questions':len(target),'relationships':len(links),'entity_count':len(entities),'entities_with_hits':sum(bool(x) for x in entityhits.values()),'entity_question_links':sum(map(len,entityhits.values())),'indexed_terms':sum(map(len,post.values())),'semantic_keys':len(semantic),'semantic_related_links':sum(map(len,related.values())),'editorial_links_added':len(added),'scope_violations':0,'tests':[{'group':r['group'],'query':r['query'],'direct':len(r['direct']),'related':len(r['related'])} for r in tests],'limitations':['Curated initial entity registry, not exhaustive NER','Semantic related hits are suggestions, not validated topic assignments','Arbitrary text search is lexical; semantic lookups precomputed for known entities/topics and questions','Study Lab integration not executed','No stable publication']}
dump(out/'report.json',report)
contract={'type':'concept-map-mains-hybrid-overlay','version':'m14-rc1','base_version':m.get('dataset_version'),'base_revision':m['dataset_revision'],'source_run':48606549527,'runtime':'static JSON; mandatory paper group filter; deduplicate by question_id; separate direct and related hits','files':{}}
for p in sorted(out.iterdir()):contract['files'][p.name]={'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'bytes':p.stat().st_size}
dump(out/'manifest.json',contract);print('CM_M14_REPORT',json.dumps(report))
