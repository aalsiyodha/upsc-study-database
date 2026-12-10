"""CM-M06: external question-level benchmark, scoped candidate enrichment.
No upstream publishing or imported coaching answers. Source labels are evidence, not gold.
"""
import collections, concurrent.futures as cf, difflib, hashlib,json,re,unicodedata,urllib.request,urllib.parse
from pathlib import Path
from bs4 import BeautifulSoup
from stable_release import validate,validate_extensions
from b004_map import scope
P=Path
def norm(x):return ' '.join(re.findall(r'\w+',unicodedata.normalize('NFKC',str(x)).casefold()))
def read(p):return json.loads(p.read_text())
def rows(p):return [json.loads(x) for x in p.read_text().splitlines() if x.strip()]
def dump(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
def lines(p,x):p.write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in x))
base=P('previous');m,qs,legacy,redirects,pairs,_=validate(base);validate_extensions(base,m)
out=P('mains-topic-experiment')
nodes={n['id']:n for n in read(out/'enriched-taxonomy.json')['nodes']}
links=rows(out/'enriched-mappings.jsonl')
gs={'gs1','gs2','gs3','gs4'}
target={i:q for i,q in qs.items() if scope(q) in gs or scope(q)=='opt.psir'}
def group(q):return scope(q) if scope(q) in gs else 'opt.psir.p'+str(q.get('paper_number'))
roots=[
('drishti','https://www.drishtiias.com/mains/mains-previous-year-papers/subject-wise-papers'),
('leanprep','https://leanprep.in/upsc-mains-pyq/topic'),
('minimalist','https://www.minimalistias.com/pyqs/mains'),
('maargx','https://maargxupsc.com/upsc-mains-pyqs/'),
('microthemes','https://www.upsciassyllabus.com/'),
('unlockias','https://www.unlockias.in/upsc-mains-pyq/download'),
('forum','https://forumias.com/psir/pyq-vault/'),
('topperscopy','https://topperscopy.hashin.me/pyq/psir/'),
('psircompass','https://psircompass.com/psir-pyqs')]
def fetch(url):
 with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0 USDS research'}),timeout=22) as f:raw=f.read(12*1024*1024+1)
 if len(raw)>12*1024*1024:raise ValueError('oversized')
 soup=BeautifulSoup(raw,'html.parser')
 for x in soup(['script','style','nav','footer','header']):x.decompose()
 return soup,hashlib.sha256(raw).hexdigest()
def discover(item):
 fam,url=item
 try:
  soup,d=fetch(url);links=set()
  for a in soup.find_all('a',href=True):
   u=urllib.parse.urljoin(url,a['href']);p=urllib.parse.urlsplit(u)
   if p.hostname!=urllib.parse.urlsplit(url).hostname or p.query or p.fragment or p.path.endswith('.pdf'):continue
   if u==url:continue
   if re.search(r'pyq|previous-year|subject-wise|topic-wise|mains-questions',p.path,re.I) and len(p.path.split('/'))<=9:links.add(u)
  return fam,url,sorted(links)[:32],None
 except Exception as e:return fam,url,[],str(e)
with cf.ThreadPoolExecutor(max_workers=8) as pool:discovery=list(pool.map(discover,roots))
tasks=sorted({(f,u) for f,root,ls,e in discovery for u in [root]+ls})
# Exact contiguous token matching anchors question identity, not number alone.
# Inverted index of rare 5-grams avoids quadratic fuzzy comparisons.
def grams(s,n=5):
 a=s.split();return {' '.join(a[i:i+n]) for i in range(len(a)-n+1)}
texts={i:norm(q['text']) for i,q in target.items()}
inv=collections.defaultdict(set)
for i,t in texts.items():
 for g in grams(t):inv[g].add(i)
def matches(t):
 t=norm(t)
 if not 18<=len(t)<=3500:return []
 hits=collections.Counter(i for g in grams(t) for i in inv.get(g,()) if len(inv[g])<=4)
 cand=[]
 for i,n in hits.most_common(6):
  q=texts[i]
  if n<max(1,min(len(grams(q)),len(grams(t)))*.4):continue
  if q in t and len(q)>=40:s=1.0
  else:s=difflib.SequenceMatcher(None,q,t,autojunk=False).ratio()
  if s>=.88:cand.append((s,i))
 cand.sort(reverse=True)
 return cand[:1] if cand and (len(cand)==1 or cand[0][0]-cand[1][0]>=.05) else []
def page(task):
 fam,url=task
 try:
  soup,d=fetch(url);stack={};result=[];seen=set()
  title=soup.title.get_text(' ',strip=True) if soup.title else ''
  # Retain heading context only; never export source question/answer text.
  for el in soup.find_all(['h1','h2','h3','h4','h5','p','li','td','summary']):
   s=el.get_text(' ',strip=True)
   if not s:continue
   if el.name.startswith('h'):
    level=int(el.name[1]);stack={k:v for k,v in stack.items() if k<level};stack[level]=s[:200]
   for score,i in matches(s):
    heads=list(stack.values());key=(i,tuple(heads))
    if key in seen:continue
    seen.add(key)
    result.append({'question_id':i,'family':fam,'url':url,'source_sha256':d,'heading_path':heads,'title':title[:200],'match_score':round(score,4)})
  return {'family':fam,'url':url,'matches':result,'status':'ok'}
 except Exception as e:return {'family':fam,'url':url,'matches':[],'status':'failed','error':str(e)}
with cf.ThreadPoolExecutor(max_workers=12) as pool:pages=list(pool.map(page,tasks))
evidence=[r for p in pages for r in p['matches']]
lines(out/'external-question-evidence.jsonl',evidence)
dump(out/'external-page-inventory.json',[{k:v for k,v in p.items() if k!='matches'}|{'matches':len(p['matches'])} for p in pages])
# Explicit scoped topic labels; accept heading evidence only if the label or a
# multiword alias identifies a unique topic in that original paper.
byq=collections.defaultdict(set)
for l in links:byq[l['question_id']].add(l['concept_id'])
evby=collections.defaultdict(list)
for e in evidence:evby[e['question_id']].append(e)
def heading_candidates(e,q):
 s=scope(q);pn=int(q['paper_number']) if s=='opt.psir' else None
 result=set()
 for c,n in nodes.items():
  if n['scope']!=s or n.get('paper_number')!=pn or n['level'] not in ('topic','microtopic'):continue
  labels={norm(n['label'])}|{norm(a) for a in n.get('aliases',[]) if len(norm(a).split())>=2}
  if any(norm(h) in labels for h in e['heading_path']):result.add(c)
 return result
added=[];disagree=[]
for i,q in target.items():
 votes=collections.defaultdict(set)
 for e in evby[i]:
  for c in heading_candidates(e,q):votes[c].add(e['family'])
 supported={c for c,f in votes.items() if len(f)>=2}
 for c in sorted(supported-byq[i]):
  byq[i].add(c);added.append({'question_id':i,'concept_id':c,'scope':scope(q),'paper_number':nodes[c].get('paper_number'),'method':'external_heading_consensus','evidence':sorted(votes[c]),'status':'candidate'})
 if votes and not supported:disagree.append({'question_id':i,'scope':scope(q),'candidate_votes':{c:sorted(f) for c,f in votes.items()},'reason':'single_source_or_disagreement'})
links+=added
# Audit original links independently; shared legacy nodes without explicit scope
# are not declared safe solely because they are already in the database.
audit=[];oldby=collections.defaultdict(set)
for i,c in pairs:
 if i not in target:continue
 oldby[i].add(c);q=target[i];s=scope(q);n=legacy[c]
 scopes=set(n.get('scopes') or ([n['scope']] if n.get('scope') else []))
 pn=n.get('paper_number')
 state='explicit_scope_ok' if s in scopes and (s!='opt.psir' or pn is not None and str(pn)==str(q.get('paper_number'))) else 'scope_conflict' if scopes and s not in scopes or s=='opt.psir' and pn is not None and str(pn)!=str(q.get('paper_number')) else 'scope_unproven'
 audit.append({'question_id':i,'concept_id':c,'scope':s,'state':state})
lines(out/'legacy-scope-audit.jsonl',audit)
# Exact existing syllabus-topic candidates are preserved separately, not blindly
# imported into paper-specific index. Expand useful microthemes with direct
# evidence from parent-mapped questions, never by generic contextual words.
for c,n in list(nodes.items()):
 if n['level']!='topic':continue
 for a in n.get('aliases',[]):
  a=norm(a)
  if len(a.split())<2 or len(a)<10:continue
  hits=[i for i,q in target.items() if c in byq[i] and re.search(r'(?<!\w)'+re.escape(a)+r'(?!\w)',texts[i])]
  if len(hits)<2:continue
  cid=c+'.micro-'+hashlib.sha256(a.encode()).hexdigest()[:12]
  if any(x.get('parent_id')==c and norm(x['label'])==a for x in nodes.values()):continue
  nodes[cid]={'id':cid,'label':a,'parent_id':c,'scope':n['scope'],'paper_number':n.get('paper_number'),'level':'microtopic','aliases':[a]}
  for i in hits:
   byq[i].add(cid);links.append({'question_id':i,'concept_id':cid,'scope':scope(target[i]),'paper_number':n.get('paper_number'),'method':'parent_scoped_repeated_phrase','evidence':[a],'status':'candidate'})
idx=collections.defaultdict(set)
for l in links:
 i=l['question_id'];q=target[i];n=nodes[l['concept_id']]
 assert scope(q)==n['scope']
 if scope(q)=='opt.psir':assert str(q['paper_number'])==str(n['paper_number'])
 c=n['id'];visited=set()
 while c:
  assert c not in visited;visited.add(c)
  assert nodes[c]['scope']==scope(q)
  if scope(q)=='opt.psir' and nodes[c].get('paper_number') is not None:assert str(nodes[c]['paper_number'])==str(q['paper_number'])
  idx[c].add(i);c=nodes[c]['parent_id']
assert len({(l['question_id'],l['concept_id']) for l in links})==len(links)
review=[]
counts=collections.defaultdict(collections.Counter)
for i,q in target.items():
 c=counts[group(q)];c['total']+=1;c['external_matched']+=bool(evby[i]);c['scoped_mapped']+=bool(byq[i])
 oldtopic=any(legacy[x].get('level') in ('topic','microtopic') for x in oldby[i])
 c['combined_mapped']+=bool(byq[i]) or oldtopic
 if not byq[i]:review.append({'question_id':i,'scope':scope(q),'paper_number':q.get('paper_number'),'year':q['year'],'text':q['text'],'legacy_concepts':sorted(oldby[i]),'external_evidence':evby[i],'reason':'no_scoped_topic'})
# Source-disjoint evaluation proxy: compare source heading labels against mapping
# excluding any new consensus links that used that source, and show denominator.
baseline=collections.defaultdict(set)
for l in rows(out/'enriched-mappings.jsonl'):baseline[l['question_id']].add(l['concept_id'])
evals=collections.defaultdict(collections.Counter)
for e in evidence:
 i=e['question_id'];expected=heading_candidates(e,target[i])
 if not expected:continue
 c=evals[e['family']];c['comparable']+=1;c['expected_labels']+=len(expected);c['baseline_overlap']+=len(expected&baseline[i]);c['baseline_labels']+=len(baseline[i])
dump(out/'m06-taxonomy.json',{'nodes':list(nodes.values())})
lines(out/'m06-mappings.jsonl',links);dump(out/'m06-topic-index.json',{k:sorted(v) for k,v in idx.items()})
lines(out/'m06-review.jsonl',review);lines(out/'m06-disagreements.jsonl',disagree)
report={'by_paper':{k:dict(v) for k,v in sorted(counts.items())},'source_pages':len(pages),'source_pages_ok':sum(p['status']=='ok' for p in pages),'external_unique_matched':len(evby),'source_unique_matches':{f:len({e['question_id'] for e in evidence if e['family']==f}) for f,_ in roots},'external_consensus_links':len(added),'legacy_audit':dict(collections.Counter(x['state'] for x in audit)),'microthemes':sum(n['level']=='microtopic' for n in nodes.values()),'mapping_links':len(links),'scope_violations':0,'source_label_proxy':{k:dict(v) for k,v in evals.items()},'unmapped_scoped':len(review),'limitations':['External labels are not human-adjudicated gold; shared lineage possible','Unproven legacy links kept out of scoped retrieval overlay','Exact heading consensus can miss semantic matches','No stable publication or production integration']}
dump(out/'m06-report.json',report);print('CM_M06_REPORT',json.dumps(report))
