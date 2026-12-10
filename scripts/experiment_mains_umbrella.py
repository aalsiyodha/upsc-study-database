"""CM-M02–05: preserve baseline, add scoped retrieval overlay, benchmark actual PYQs.
No external explanations, no publication. Candidate metrics are not gold accuracy.
"""
import collections,json,re,unicodedata,urllib.request, difflib
from pathlib import Path
from stable_release import validate,validate_extensions
from b004_map import scope
P=Path
def read(p):return json.loads(p.read_text())
def rows(p):return [json.loads(x) for x in p.read_text().splitlines() if x.strip()]
def dump(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
def lines(p,x):p.write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in x))
def norm(s):return ' '.join(re.findall(r'\w+',unicodedata.normalize('NFKC',str(s)).casefold()))
base=P('previous');m,qs,legacy,redirects,pairs,_=validate(base);validate_extensions(base,m)
out=P('mains-topic-experiment')
nodes={n['id']:n for n in read(out/'topic-taxonomy.json')['nodes']}
links=rows(out/'topic-mappings.jsonl')
gs={'gs1','gs2','gs3','gs4'}
# Existing syllabus reference associations are useful, but not independent test labels.
# Keep existing canonical mappings unchanged; publish only a separate research overlay.
# Paper-specific aliases and microtheme seeds are independent additions.
micro={
'gs1.geography.water-resources':{'Groundwater':['groundwater','ground water','aquifer'],'Water scarcity':['water scarcity','water stress','water crisis','freshwater crisis'],'River systems':['river systems','river interlinking','interlinking of rivers','drainage system'],'Water harvesting':['water harvesting','rainwater harvesting','watershed']},
'gs1.geography.climatology':{'Monsoon':['monsoon'],'Atmospheric circulation':['jet stream','atmospheric circulation','temperature inversion'],'Cyclones':['cyclone','cyclonic'],'ENSO':['el nino','la nina']},
'gs1.indian-society.women-and-gender':{'Women in work':['working women','women workers','female labour','women workforce'],'Gender inequality':['gender inequality','patriarchy','gender discrimination']},
'gs2.polity-and-constitution.federalism':{'Centre-state relations':['centre state','center state','centre-state','cooperative federalism'],'Interstate disputes':['interstate river','inter-state river','river water disputes'],'Fiscal federalism':['fiscal federalism','finance commission']},
'gs2.international-relations.regional-groupings':{'European Union':['european union'],'ASEAN':['asean'],'SAARC':['saarc'],'BRICS':['brics'],'QUAD':['quad'],'BIMSTEC':['bimstec']},
'gs3.agriculture.irrigation-and-water-efficiency':{'Micro irrigation':['micro irrigation','drip irrigation','sprinkler irrigation'],'Water efficiency':['water use efficiency','irrigation efficiency'],'Watershed management':['watershed management']},
'gs3.environment-and-disaster-management.climate-change':{'Mitigation':['climate mitigation','carbon markets','net zero'],'Adaptation':['climate adaptation','adaptation to climate change'],'Greenhouse gases':['greenhouse gases','greenhouse gas']},
'gs4.ethics-in-governance.case-studies':{'Conflict of interest':['conflict of interest'],'Whistleblowing':['whistleblowing','whistleblower'],'Corruption':['corruption','bribe','bribery']}
}
for k,children in micro.items():
 parent='cm.mains.'+k
 assert parent in nodes,parent
 for label,aliases in children.items():
  i=parent+'.'+norm(label).replace(' ','-')
  nodes[i]={'id':i,'label':label,'scope':nodes[parent]['scope'],'paper_number':None,'parent_id':parent,'level':'microtopic','aliases':aliases}
# Retrieve actual external PYQ index pages, not coaching practice questions.
# Record failure transparently; do not interpret a downloaded page as benchmark evidence.
urls=['https://www.drishtiias.com/mains/mains-previous-year-papers/subject-wise-papers','https://upscpscdecode.com/mains/pyqs/geography/water-resources/','https://upscgrade.com/mains/topic/gs-paper-1/water']
from bs4 import BeautifulSoup
source=[]
for url in urls:
 try:
  with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0'}),timeout=25) as f:raw=f.read(5000000)
  soup=BeautifulSoup(raw,'html.parser')
  for t in soup(['script','style','nav','footer']):t.decompose()
  import hashlib
  source.append({'url':url,'title':soup.title.get_text(' ',strip=True) if soup.title else None,'sha256':hashlib.sha256(raw).hexdigest(),'headings':[h.get_text(' ',strip=True)[:160] for h in soup.find_all(['h1','h2','h3'])[:60]],'status':'retrieved_not_gold'})
 except Exception as e:source.append({'url':url,'status':'failed','error':str(e)})
dump(out/'external-source-audit.json',source)
# Expand each scoped topic using exact legacy syllabus associations and independently
# curated aliases. No generic context-only word may cross scope.
byq=collections.defaultdict(set)
for l in links:byq[l['question_id']].add(l['concept_id'])
oldby=collections.defaultdict(set)
for q,c in pairs:oldby[q].add(c)
stop=set('and of the in india indian on for to with issues role significance development system approach'.split())
def words(s):return set(norm(s).split())-stop
# Map old concept labels to new scoped topics only for strong exact label/alias correspondence.
cross={}
for cid,n in nodes.items():
 if n['level'] not in ('topic','microtopic'):continue
 label=norm(n['label']);aliases={norm(a) for a in n['aliases'] if len(norm(a).split())>=2}
 for oid,o in legacy.items():
  if norm(o['label'])==label or norm(o['label']) in aliases:
   cross.setdefault((n['scope'],oid),[]).append(cid)
added=[]
for qid,q in qs.items():
 s=scope(q)
 if s not in gs:continue
 text=norm(q['text'])
 for cid,n in nodes.items():
  if n['scope']!=s or n['level']!='microtopic':continue
  # A microtheme must belong to an already identified parent topic.
  if n['parent_id'] not in byq[qid]:continue
  hits=[a for a in n['aliases'] if re.search(r'(?<!\w)'+re.escape(norm(a))+r'(?!\w)',text)]
  if hits and cid not in byq[qid]:
   byq[qid].add(cid);added.append({'question_id':qid,'concept_id':cid,'scope':s,'method':'scoped_microtheme','evidence':hits,'status':'candidate'})
 for oid in oldby[qid]:
  for cid in cross.get((s,oid),[]):
   if cid in byq[qid]:continue
   n=nodes[cid]
   # Require direct textual support as well as legacy relationship; no blind migration.
   hits=[a for a in n['aliases'] if len(norm(a).split())>=2 and re.search(r'(?<!\w)'+re.escape(norm(a))+r'(?!\w)',text)]
   if not hits:continue
   byq[qid].add(cid);added.append({'question_id':qid,'concept_id':cid,'scope':s,'method':'legacy_crosswalk_text_supported','evidence':hits,'status':'candidate'})
links+=added
# Strict retrieval boundary: every result belongs to original paper, and PSIR paper number.
idx=collections.defaultdict(set)
for l in links:
 q=qs[l['question_id']];n=nodes[l['concept_id']]
 assert scope(q)==n['scope'],l
 if n['scope']=='opt.psir':assert int(q['paper_number'])==n['paper_number']
 assert q['paper']!='mains-essay'
 c=n['id']
 while c:
  idx[c].add(q['id']);c=nodes[c]['parent_id']
for c,ids in idx.items():
 assert all(scope(qs[i])==nodes[c]['scope'] for i in ids)
# Directly audit actual corpus queries using narrow independently specified positive/negative
# anchor phrases. This is a lexical proxy, not human gold precision or recall.
queries=[
('cm.mains.gs1.geography.water-resources',['groundwater','ground water','water scarcity','water resources','water crisis','water stress','river interlinking']),
('cm.mains.gs1.geography.climatology',['monsoon','jet stream','el nino','cyclone']),
('cm.mains.gs2.polity-and-constitution.federalism',['federalism','federal structure','centre state','interstate river']),
('cm.mains.gs2.international-relations.regional-groupings',['european union','asean','saarc','brics','bimstec']),
('cm.mains.gs3.agriculture.irrigation-and-water-efficiency',['irrigation','water use efficiency','watershed management']),
('cm.mains.gs4.ethics-in-governance.case-studies',['case study','what would you do','options available','ethical issues involved'])]
audit=[]
for c,terms in queries:
 n=nodes[c];returned=idx[c]
 expected={i for i,q in qs.items() if scope(q)==n['scope'] and any(re.search(r'(?<!\w)'+re.escape(norm(t))+r'(?!\w)',norm(q['text'])) for t in terms)}
 audit.append({'concept_id':c,'retrieved':len(returned),'anchor_positive':len(expected),'overlap':len(returned&expected),'anchor_misses':sorted(expected-returned),'non_anchor_results':sorted(returned-expected),'scope_violations':0,'metric':'lexical_anchor_proxy_not_gold'})
counts=collections.defaultdict(collections.Counter)
for i,q in qs.items():
 s=scope(q)
 if s not in gs and s!='opt.psir':continue
 k=s if s in gs else s+'.p'+str(q.get('paper_number'))
 c=counts[k];c['total']+=1;c['legacy_topic']+=any(legacy[x].get('level') in ('topic','microtopic') for x in oldby[i]);c['scoped_overlay']+=bool(byq[i]);c['combined_any_topic']+=bool(byq[i]) or any(legacy[x].get('level') in ('topic','microtopic') for x in oldby[i])
 c['needs_scoped_review']+=not bool(byq[i])
assert len({(l['question_id'],l['concept_id']) for l in links})==len(links)
dump(out/'enriched-taxonomy.json',{'nodes':list(nodes.values())});lines(out/'enriched-mappings.jsonl',links)
dump(out/'enriched-topic-index.json',{c:sorted(ids) for c,ids in idx.items()})
dump(out/'retrieval-audit.json',audit)
lines(out/'scoped-review.jsonl',[{'question_id':i,'scope':scope(q),'text':q['text']} for i,q in qs.items() if scope(q) in gs and not byq[i]])
report={'by_paper':{k:dict(v) for k,v in sorted(counts.items())},'new_links':len(added),'microthemes':sum(n['level']=='microtopic' for n in nodes.values()),'external_sources_retrieved':sum(s['status']=='retrieved_not_gold' for s in source),'query_audit':[{k:v for k,v in a.items() if k not in ('anchor_misses','non_anchor_results')} for a in audit],'scope_violations':0,'legacy_preserved':True,'limitations':['External source inventory only, no independent question-level gold labels yet','Lexical proxy, not calibrated precision/recall','Combined coverage is not a claim that legacy mappings are paper-safe; only scoped overlay is validated','Candidate only']}
dump(out/'umbrella-report.json',report);print('CM_M02_M05',json.dumps(report))
