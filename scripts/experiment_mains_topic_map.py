"""Mains-only Concept Map experiment: immutable base, strict paper scope.
Compare legacy coverage with an explicit syllabus tree and topic-level retrieval.
No publication, no Prelims edits, no Essay/optional mixing.
"""
import collections,hashlib,json,re,unicodedata,sys
from pathlib import Path
from stable_release import validate,validate_extensions
from b004_map import scope
P=Path
def norm(x):return ' '.join(re.findall(r'\w+',unicodedata.normalize('NFKC',str(x)).casefold()))
def slug(x):return norm(x).replace(' ','-')
def dump(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
def lines(p,x):p.write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in x))
base=P('previous');m,qs,oldnodes,redirects,oldpairs,_=validate(base);validate_extensions(base,m)
out=P('mains-topic-experiment');out.mkdir()
seed=json.loads(P('taxonomy/mains-paper-topics-v1.json').read_text())
optional=json.loads(P('taxonomy/b004-optionals-source.json').read_text())['papers']['PSIR']['nodes']
nodes={};patterns=collections.defaultdict(list)
def add(i,label,parent,paper,level,aliases=(),optional_paper=None):
 assert i not in nodes
 nodes[i]={'id':i,'label':label,'parent_id':parent,'level':level,'scope':paper,'paper_number':optional_paper,'aliases':list(aliases)}
def topic(root,subject,label,terms,paper,pn=None):
 i=root+'.'+slug(label)
 aliases=sorted(set(norm(t) for t in terms if len(norm(t))>=3))
 add(i,label,subject,paper,'topic',aliases,pn)
 patterns[(paper,pn)].append((i,[(a,re.compile(r'(?<!\w)'+re.escape(a)+r'(?!\w)')) for a in aliases]))
 return i
for paper,subjects in seed.items():
 root='cm.mains.'+paper
 add(root,paper.upper(),None,paper,'paper')
 for subject,topics in subjects.items():
  sid=root+'.'+slug(subject);add(sid,subject,root,paper,'subject')
  for label,terms in topics.items():topic(sid,sid,label,terms.split(';'),paper)
# Separate PSIR track, using existing syllabus reference headings, not GS topic names.
add('cm.opt.psir','Political Science and International Relations',None,'opt.psir','subject')
for p in (1,2):
 root='cm.opt.psir.p'+str(p);add(root,'Paper '+str(p),'cm.opt.psir','opt.psir','paper',optional_paper=p)
 for item in optional:
  if item['g']!=('Paper I' if p==1 else 'Paper II'):continue
  i=root+'.'+item['id'].split('.')[-1]
  aliases=sorted({norm(t) for t in item['kw'] if len(norm(t))>=4 and not norm(t).endswith(('positivis','hypothes','interpretat','participant observ'))})
  add(i,item['t'],root,'opt.psir','topic',aliases,p)
  patterns[('opt.psir',p)].append((i,[(a,re.compile(r'(?<!\w)'+re.escape(a)+r'(?!\w)')) for a in aliases]))
generic=set('constitution architecture poverty migration globalisation globalization federalism parliament judiciary elections accountability transparency education health diaspora diplomacy infrastructure inflation irrigation biodiversity pollution biotechnology ethics morality attitude aptitude behaviour behavior integrity empathy compassion corruption probity'.split())
def classify(q):
 s=scope(q)
 if s not in seed and s!='opt.psir':return []
 pn=None if s in seed else q.get('paper_number')
 try:pn=int(pn) if pn is not None else None
 except (TypeError,ValueError):return []
 text=norm(q['text'])
 found=[]
 for i,ps in patterns[(s,pn)]:
  hits=sorted({a for a,p in ps if p.search(text)},key=lambda a:(-len(a.split()),-len(a),a))
  if not hits:continue
  score=sum(3 if len(a.split())>=2 else 1 if a in generic else 2 for a in hits[:4])
  found.append((score,i,hits))
 found.sort(key=lambda x:(-x[0],x[1]))
 # GS4 case-study context cannot contribute to geography/economics categories.
 if s=='gs4' and (re.search(r'\bcase study\b|\bwhat would you do\b|\boptions available\b|\bethical issues involved\b',text) or len(text.split())>180):
  case='cm.mains.gs4.ethics-in-governance.case-studies'
  found=[(100,case,['case study structure'])]+[x for x in found if x[1]!=case]
 if not found:return []
 best=found[0][0]
 return [{'question_id':q['id'],'concept_id':i,'scope':s,'paper_number':pn,'role':'primary_candidate' if j==0 and (len(found)==1 or score>found[1][0]) else 'supporting_candidate','score':score,'evidence':hits,'status':'candidate'} for j,(score,i,hits) in enumerate(found[:4]) if score>=max(1,best*.45)]
old=collections.defaultdict(set)
for q,c in oldpairs:old[q].add(c)
counts=collections.defaultdict(collections.Counter);links=[];review=[];retrieval=collections.defaultdict(list)
for q in qs.values():
 s=scope(q)
 if s not in seed and s!='opt.psir':continue
 group=s if s!='opt.psir' else s+'.p'+str(q.get('paper_number'))
 c=counts[group];c['total']+=1
 c['legacy_any_link']+=bool(old[q['id']]);c['legacy_topic_link']+=any(oldnodes[i].get('level') in ('topic','microtopic') for i in old[q['id']])
 found=classify(q);links.extend(found)
 c['candidate_topic_link']+=bool(found);c['candidate_primary']+=any(l['role']=='primary_candidate' for l in found)
 c['candidate_newly_mapped']+=bool(found) and not any(oldnodes[i].get('level') in ('topic','microtopic') for i in old[q['id']])
 if not found:review.append({'question_id':q['id'],'scope':s,'paper_number':q.get('paper_number'),'reason':'no_topic_evidence'})
 for l in found:
  assert nodes[l['concept_id']]['scope']==s
  assert s!='opt.psir' or nodes[l['concept_id']]['paper_number']==l['paper_number']
  assert q['paper'] not in ('mains-essay','prelims-gs1','prelims-csat')
  i=l['concept_id']
  while i:
   retrieval[i].append(q['id']);i=nodes[i]['parent_id']
# Synthetic regression: direct topic queries are paper-specific; context in GS4 never leaks.
fixtures=[
 ('mains-gs1','Discuss the causes of groundwater depletion in India.','cm.mains.gs1.geography.water-resources'),
 ('mains-gs3','Discuss drip irrigation and water use efficiency.','cm.mains.gs3.agriculture.irrigation-and-water-efficiency'),
 ('mains-gs2','Examine interstate river water disputes in the context of federalism.','cm.mains.gs2.polity-and-constitution.federalism'),
 ('mains-gs4','Case study: As an officer you discover illegal groundwater extraction. What would you do?','cm.mains.gs4.ethics-in-governance.case-studies')]
for p,t,want in fixtures:
 q={'id':'test','paper':p,'text':t}
 assert want in {l['concept_id'] for l in classify(q)},(p,want)
for p in ('mains-essay','prelims-gs1','prelims-csat'):
 assert not classify({'id':'test','paper':p,'text':'groundwater federalism ethics'})
assert not classify({'id':'cse-2025-geography-1-1','paper':'mains-optional','text':'groundwater federalism ethics','paper_number':1})
# Existing reference mappings are a comparison set, not independent gold labels.
ref=json.loads(P('taxonomy/reference-mappings.json').read_text());by=collections.defaultdict(list)
for q in qs.values():
 if scope(q) in seed:by[(q['year'],q['paper'],str(q.get('number')))].append(q)
reference=[]
for r in ref:
 p='mains-'+r['paper'].lower()
 if r['paper'].lower() not in seed:continue
 hits=by[(r['year'],p,str(r['number']))]
 if len(hits)!=1:continue
 q=hits[0]
 a=set(norm(q['text']).split());b=set(norm(r['summary']).split())
 if len(a&b)<3 or len(a&b)/max(1,min(len(a),len(b)))<.65:continue
 reference.append({'question_id':q['id'],'legacy_reference_concepts':r['concept_ids'],'candidate_topics':[l['concept_id'] for l in classify(q)],'status':'comparison_only'})
pairs={(l['question_id'],l['concept_id']) for l in links};assert len(pairs)==len(links)
assert all(n['parent_id'] is None or n['parent_id'] in nodes for n in nodes.values())
dump(out/'topic-taxonomy.json',{'version':'cm-mains-research-v1','nodes':list(nodes.values())})
lines(out/'topic-mappings.jsonl',links);lines(out/'unmapped.jsonl',review);lines(out/'reference-comparison.jsonl',reference)
dump(out/'topic-question-index.json',{i:sorted(set(v)) for i,v in retrieval.items()})
report={'base':m.get('dataset_version'),'base_revision':m['dataset_revision'],'scope':'GS1-GS4 and separate PSIR papers only','by_paper':{k:dict(v) for k,v in sorted(counts.items())},'topics':sum(n['level']=='topic' for n in nodes.values()),'nodes':len(nodes),'links':len(links),'unmapped':len(review),'reference_comparison_rows':len(reference),'synthetic_scope_tests':'passed','stable_assets_unchanged':True,'limitations':['Candidate phrase mapping, not human-validated semantic precision or recall','External Drishti benchmarking not yet performed','Other optionals and Essay unchanged','No cross-paper retrieval expansion']}
dump(out/'report.json',report);print('CM_MAINS_REPORT',json.dumps(report))
