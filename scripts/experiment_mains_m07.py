"""M07: align existing external classification evidence to scoped Concept Map topics.
Candidate only: curated crosswalk + token similarity + question evidence.
"""
import collections, json, re, unicodedata, math, hashlib
from pathlib import Path
from stable_release import validate,validate_extensions
from b004_map import scope
P=Path
def read(p):return json.loads(p.read_text())
def rows(p):return [json.loads(l) for l in p.read_text().splitlines() if l.strip()]
def dump(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
def write(p,x):p.write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in x))
def norm(s):return ' '.join(re.findall(r'\w+',unicodedata.normalize('NFKC',str(s)).casefold()))
STOP=set('the a an of in on to and or for with by is are india indian paper gs mains upsc question questions previous year topic topics discuss examine critically explain role issues importance significance'.split())
def tokens(s):return set(norm(s).split())-STOP
def phrase(p,t):return bool(p and re.search(r'(?<!\w)'+re.escape(p)+r'(?!\w)',t))
base=P('previous');m,qs,legacy,redirects,pairs,_=validate(base);validate_extensions(base,m)
src=P('m06');out=P('m07');out.mkdir()
assert read(src/'m06-report.json')['external_unique_matched']==1484
nodes={n['id']:n for n in read(src/'m06-taxonomy.json')['nodes']}
links=rows(src/'m06-mappings.jsonl');evidence=rows(src/'external-question-evidence.jsonl')
gs={'gs1','gs2','gs3','gs4'}
target={i:q for i,q in qs.items() if scope(q) in gs or scope(q)=='opt.psir'}
def group(q):return (scope(q),str(q.get('paper_number')) if scope(q)=='opt.psir' else None)
def ng(n):return (n['scope'],str(n.get('paper_number')) if n['scope']=='opt.psir' else None)
bygroup=collections.defaultdict(list)
for c,n in nodes.items():
 if n['level']=='topic':bygroup[ng(n)].append(c)
# Explicit topic synonym families, never a cross-paper alias.
synonyms={
'water resources':['freshwater resources','water availability','water scarcity','groundwater resources','groundwater depletion','water stress','water management'],
'climatology':['climate and weather','atmospheric phenomena','monsoon climate'],
'geomorphology':['landforms','physical geography landforms'],
'regional groupings':['regional organisations','regional organizations','regional and global groupings','regional integration'],
'federalism':['centre state relations','centre state relationship','federal structure','centre state disputes'],
'irrigation and water efficiency':['irrigation systems','irrigation methods','water use efficiency','micro irrigation'],
'case studies':['ethics case studies','case study'],
'constitution':['constitutional provisions','indian constitution'],
}
profiles={}
for c,n in nodes.items():
 if n['level']!='topic':continue
 label=norm(n['label']);aliases={norm(a) for a in n.get('aliases',[]) if len(norm(a))>=4}
 profiles[c]={label}|aliases|{norm(a) for a in synonyms.get(label,[])}
# Heading alignment, excluding generic headings and question text masquerading as headings.
def heading_score(c,h):
 h=norm(h);w=tokens(h)
 if not w or len(h)>180:return 0
 if h in profiles[c]:return 1.0
 best=0
 for a in profiles[c]:
  z=tokens(a)
  if not z or len(z)<2:continue
  common=len(w&z)
  if common<2:continue
  best=max(best,2*common/(len(w)+len(z)))
 return best
def align_heading(q,h):
 scores=sorted([(heading_score(c,h),c) for c in bygroup[group(q)]],reverse=True)
 if not scores or scores[0][0]<.72:return None
 if len(scores)>1 and scores[0][0]-scores[1][0]<.10:return None
 return scores[0]
def text_support(c,t):
 hits=sorted({a for a in profiles[c] if phrase(a,t) and (len(tokens(a))>=2 or len(a)>=6)})
 return hits
evby=collections.defaultdict(list)
for e in evidence:
 if e['question_id'] in target:evby[e['question_id']].append(e)
oldby=collections.defaultdict(set)
for i,c in pairs:
 if i in target:oldby[i].add(c)
mapped=collections.defaultdict(set)
for l in links:mapped[l['question_id']].add(l['concept_id'])
added=[];review=[];alignment=[];audit=[]
for i,q in target.items():
 t=norm(q['text']);votes=collections.defaultdict(dict)
 for e in evby[i]:
  for h in e.get('heading_path',[]):
   if norm(h)==t or len(tokens(h))>22:continue
   a=align_heading(q,h)
   if a:
    score,c=a
    prev=votes[c].get(e['family'],{})
    if score>prev.get('score',0):votes[c][e['family']]={'score':score,'heading':h,'url':e['url']}
 legacyvotes=collections.defaultdict(list)
 for oid in oldby[i]:
  n=legacy[oid];s=scope(q);ss=set(n.get('scopes') or ([n['scope']] if n.get('scope') else []));pn=n.get('paper_number')
  conflict=(bool(ss) and s not in ss) or (s=='opt.psir' and pn is not None and str(pn)!=str(q.get('paper_number')))
  a=None if conflict else align_heading(q,n['label'])
  if a and text_support(a[1],t):legacyvotes[a[1]].append(oid)
  audit.append({'question_id':i,'legacy_concept_id':oid,'state':'conflict' if conflict else 'scoped_crosswalk_supported' if a and text_support(a[1],t) else 'explicit_scope_only' if s in ss and (s!='opt.psir' or str(pn)==str(q.get('paper_number'))) else 'unproven','candidate_topic':a[1] if a else None})
 ranked=[]
 for c in bygroup[group(q)]:
  direct=text_support(c,t);v=votes[c];old=legacyvotes[c]
  # External evidence must be supported by question content or a separate legacy crosswalk.
  # A lone fuzzy heading never qualifies. Case-study context stays in GS4.
  if not direct and not old:continue
  if not (len(v)>=2 or (v and old) or (v and any(len(tokens(a))>=2 for a in direct))):continue
  score=2*len(v)+min(2,len(old))+min(3,len(direct))
  ranked.append((score,c,direct,v,old))
 ranked.sort(key=lambda x:(-x[0],x[1]))
 for score,c,direct,v,old in ranked[:3]:
  if c in mapped[i]:continue
  mapped[i].add(c);added.append({'question_id':i,'concept_id':c,'scope':scope(q),'paper_number':nodes[c].get('paper_number'),'method':'m07_scoped_heading_alignment','evidence':{'external':v,'text_phrases':direct,'legacy_concepts':old},'status':'candidate','score':score})
 if votes:alignment.append({'question_id':i,'votes':{c:v for c,v in votes.items()}})
 if not mapped[i]:review.append({'question_id':i,'scope':scope(q),'paper_number':q.get('paper_number'),'text':q['text'],'external_candidates':{c:v for c,v in votes.items()},'legacy_concepts':sorted(oldby[i])})
links+=added
idx=collections.defaultdict(set)
for l in links:
 i=l['question_id'];c=l['concept_id'];q=target[i];n=nodes[c]
 assert group(q)==ng(n),(i,c)
 seen=set()
 while c:
  assert c not in seen;seen.add(c);n=nodes[c]
  assert scope(q)==n['scope']
  if n['scope']=='opt.psir' and n.get('paper_number') is not None:assert str(q['paper_number'])==str(n['paper_number'])
  idx[c].add(i);c=n['parent_id']
assert len({(l['question_id'],l['concept_id']) for l in links})==len(links)
before={l['question_id'] for l in rows(src/'m06-mappings.jsonl')}
counts=collections.defaultdict(collections.Counter)
for i,q in target.items():
 s,p=group(q);g=s if p is None else s+'.p'+p
 c=counts[g];c['total']+=1;c['before_scoped']+=i in before;c['after_scoped']+=bool(mapped[i]);c['newly_scoped']+=i not in before and bool(mapped[i])
# Independent review sample, deterministic by permanent ID; no claimed gold metric.
sample=sorted(added,key=lambda l:hashlib.sha256(l['question_id'].encode()).hexdigest())[:80]
write(out/'review-sample.jsonl',sample)
write(out/'legacy-scope-audit.jsonl',audit);write(out/'heading-alignment.jsonl',alignment);write(out/'unmapped.jsonl',review);write(out/'mappings.jsonl',links);write(out/'added.jsonl',added)
dump(out/'taxonomy.json',{'nodes':list(nodes.values())});dump(out/'topic-index.json',{k:sorted(v) for k,v in idx.items()})
report={'input_run':48547750013,'by_paper':{k:dict(v) for k,v in sorted(counts.items())},'added_links':len(added),'newly_scoped_questions':sum(i not in before and bool(mapped[i]) for i in target),'remaining_scoped':len(review),'legacy_audit':dict(collections.Counter(a['state'] for a in audit)),'scope_violations':0,'review_sample':len(sample),'limitations':['Lexical semantic proxy with curated synonym families; no embedding model or human gold evaluation','External labels may share source lineage','No stable publication; legacy corpus untouched']}
dump(out/'report.json',report);print('CM_M07_REPORT',json.dumps(report))
