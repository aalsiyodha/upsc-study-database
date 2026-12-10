"""Independent M09 parallel tracks. Pinned M06/M07 inputs; no mutation of base.
All output is reviewable candidate evidence, not verified labels.
"""
import collections,json,re,sys,unicodedata,math,hashlib
from pathlib import Path
from stable_release import validate,validate_extensions
from b004_map import scope
P=Path
def read(p):return json.loads(p.read_text())
def rows(p):return [json.loads(l) for l in p.read_text().splitlines() if l.strip()]
def dump(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
def write(p,x):p.write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in x))
def norm(s):return ' '.join(re.findall(r'\w+',unicodedata.normalize('NFKC',str(s)).casefold()))
stop=set('the a an and or of in on for to with by is are as from india indian upsc gs paper mains question questions discuss explain examine critically analyse analysis role importance significance'.split())
def words(s):return set(norm(s).split())-stop
def phrase(p,t):return bool(p and re.search(r'(?<!\w)'+re.escape(norm(p))+r'(?!\w)',t))
track=sys.argv[1];out=P('parallel-'+track);out.mkdir()
base=P('previous');m,qs,legacy,redirects,pairs,_=validate(base);validate_extensions(base,m)
gs={'gs1','gs2','gs3','gs4'}
target={i:q for i,q in qs.items() if scope(q) in gs or scope(q)=='opt.psir'}
nodes={n['id']:n for n in read(P('m07/taxonomy.json'))['nodes']}
prior=collections.defaultdict(set)
for l in rows(P('m07/mappings.jsonl')):prior[l['question_id']].add(l['concept_id'])
ev=collections.defaultdict(list)
for e in rows(P('m06/external-question-evidence.jsonl')):
 if e['question_id'] in target:ev[e['question_id']].append(e)
def group(q):return scope(q),str(q.get('paper_number')) if scope(q)=='opt.psir' else ''
def ng(n):return n['scope'],str(n.get('paper_number')) if n['scope']=='opt.psir' else ''
def path(c):
 a=[]
 while c:a.append(nodes[c]['label']);c=nodes[c]['parent_id']
 return ' > '.join(reversed(a))
topics=collections.defaultdict(list)
for c,n in nodes.items():
 if n['level']=='topic':topics[ng(n)].append(c)
profiles={c:{norm(nodes[c]['label'])}|{norm(a) for a in nodes[c].get('aliases',[]) if len(norm(a))>=4} for cs in topics.values() for c in cs}
def lexical(c,text):
 t=norm(text)
 return [a for a in profiles[c] if phrase(a,t) and (len(words(a))>=2 or len(a)>=6)]
def sim(a,b):
 a,b=words(a),words(b)
 return 2*len(a&b)/max(1,len(a)+len(b))
def rank_label(g,label):
 scored=sorted([(max((sim(label,a) for a in profiles[c]),default=0),c) for c in topics[g]],reverse=True)
 return scored
proposals=[];reports={}
if track=='external':
 # Build a source-heading -> syllabus-topic crosswalk from OTHER questions only.
 # Group by source, heading and paper. Split by question identity to prevent leakage.
 buckets=collections.defaultdict(set)
 for i,q in target.items():
  for e in ev[i]:
   for h in e.get('heading_path',[]):
    h=norm(h)
    if not 2<=len(words(h))<=14 or phrase(h,norm(q['text'])):continue
    buckets[(group(q),e['family'],h)].add(i)
 cross=[]
 for (g,f,h),ids in sorted(buckets.items()):
  if len(ids)<3:continue
  train={i for i in ids if int(hashlib.sha256(i.encode()).hexdigest(),16)%5!=0}
  test=ids-train;counts=collections.Counter()
  for i in train:
   for c in prior[i]:
    if nodes[c]['level']=='topic' and ng(nodes[c])==g:counts[c]+=1
  if not counts:continue
  c,n=counts.most_common(1)[0];den=len(train)
  if n<3 or n/max(1,den)<.6:continue
  cross.append({'source':f,'heading':h,'group':g,'concept_id':c,'train_n':den,'train_support':n,'test_n':len(test),'test_prior_overlap':sum(c in prior[i] for i in test)})
  for i in test:
   if c not in prior[i]:
    proposals.append({'question_id':i,'concept_id':c,'evidence':{'source':f,'heading':h,'train_support':n,'train_n':den},'status':'review'})
 write(out/'crosswalk.jsonl',cross)
 reports={'crosswalks':len(cross),'heldout_observations':sum(x['test_n'] for x in cross),'heldout_prior_overlap':sum(x['test_prior_overlap'] for x in cross),'note':'Held-out agreement with prior mappings, not independent gold; no forced acceptance.'}
elif track=='legacy':
 # Compare legacy topic labels to scoped labels; retain explicit scope conflicts and abstentions.
 audit=[];seen=set()
 for i,c in sorted(pairs):
  if i not in target:continue
  q=target[i];n=legacy[c];g=group(q);ss=set(n.get('scopes') or ([n['scope']] if n.get('scope') else []))
  conflict=bool(ss and g[0] not in ss) or (g[0]=='opt.psir' and n.get('paper_number') is not None and str(n['paper_number'])!=g[1])
  rank=rank_label(g,n['label'])
  score,k=rank[0];margin=score-rank[1][0] if len(rank)>1 else score
  support=lexical(k,q['text'])
  state='conflict' if conflict else 'supported' if score>=.75 and margin>=.12 and support else 'unproven'
  audit.append({'question_id':i,'legacy_id':c,'state':state,'candidate':k,'similarity':score,'text_support':support})
  if state=='supported' and k not in prior[i] and (i,k) not in seen:
   seen.add((i,k));proposals.append({'question_id':i,'concept_id':k,'evidence':audit[-1],'status':'review'})
 write(out/'legacy-audit.jsonl',audit)
 reports={'audit':dict(collections.Counter(x['state'] for x in audit))}
elif track=='psir':
 # Split coarse PSIR topics into explicit syllabus-oriented microthemes.
 # No GS topic IDs enter PSIR rankings.
 seeds={
 'theory':['political theory','normative theory','empirical approach','political obligation'],
 'state':['liberal state','marxist state','pluralist state','feminist state','postcolonial state'],
 'justice':['rawls','distributive justice','social justice','libertarian justice'],
 'equality':['equality of opportunity','affirmative action','equality of outcome'],
 'rights':['human rights','natural rights','civil rights','political rights'],
 'democracy':['deliberative democracy','participatory democracy','representative democracy'],
 'power':['hegemony','legitimacy','authority','political power'],
 'ideologies':['liberalism','socialism','marxism','fascism','feminism','multiculturalism'],
 'comparative':['comparative politics','political economy','political sociology','institutional approach'],
 'globalisation':['globalisation','globalization','global governance'],
 'regionalisation':['regional integration','regional organisations','european union','asean','saarc'],
 'nuclear':['nuclear deterrence','nuclear doctrine','nuclear non proliferation','disarmament'],
 }
 micro=[];matched=[]
 for c,n in sorted(nodes.items()):
  if n['scope']!='opt.psir' or n['level']!='topic':continue
  key=c.split('.')[-1];aliases=seeds.get(key,[])
  for a in aliases:
   cid=c+'.m09-'+hashlib.sha256(a.encode()).hexdigest()[:10]
   micro.append({'id':cid,'label':a,'parent_id':c,'scope':'opt.psir','paper_number':n['paper_number'],'level':'microtopic','aliases':[a]})
   nodes[cid]=micro[-1]
   for i,q in target.items():
    if group(q)!=ng(n) or not phrase(a,norm(q['text'])):continue
    if c in prior[i]:
     matched.append({'question_id':i,'concept_id':cid,'parent_topic':c,'evidence':a,'status':'review'})
    else:
     proposals.append({'question_id':i,'concept_id':c,'evidence':{'microtheme_phrase':a},'status':'review'})
 write(out/'microthemes.jsonl',micro);write(out/'microtheme-links.jsonl',matched)
 reports={'microthemes':len(micro),'microtheme_links':len(matched),'note':'Explicit phrase evidence; no claim of full syllabus coverage.'}
elif track=='retrieval':
 # Audit actual index, not just assignment pairs; paper filters also tested on parent nodes.
 index=read(P('m07/topic-index.json'));violations=[]
 for c,ids in index.items():
  n=nodes[c]
  for i in ids:
   q=target[i]
   if scope(q)!=n['scope'] or (n['scope']=='opt.psir' and n.get('paper_number') is not None and str(n['paper_number'])!=str(q['paper_number'])):violations.append({'concept_id':c,'question_id':i})
 queries=[
 ('cm.mains.gs1.geography.water-resources',['groundwater','ground water','water scarcity','water stress','freshwater']),
 ('cm.mains.gs1.geography.cryosphere',['glacier','glaciers','glacial retreat']),
 ('cm.mains.gs1.geography.climatology',['monsoon','jet stream','cyclone']),
 ('cm.mains.gs2.polity-and-constitution.federalism',['federalism','federal structure','centre state']),
 ('cm.mains.gs2.international-relations.regional-groupings',['asean','saarc','brics','bimstec']),
 ('cm.mains.gs3.agriculture.irrigation-and-water-efficiency',['irrigation','drip irrigation']),
 ('cm.mains.gs4.ethics-in-governance.case-studies',['what would you do','ethical issues involved','options available'])]
 checks=[]
 for c,anchors in queries:
  ids=set(index.get(c,[]));expected={i for i,q in target.items() if group(q)==ng(nodes[c]) and any(phrase(a,norm(q['text'])) for a in anchors)}
  checks.append({'concept_id':c,'retrieved':len(ids),'anchor_positive':len(expected),'overlap':len(ids&expected),'review_missing':sorted(expected-ids),'review_extra':sorted(ids-expected)})
  for i in sorted(expected-ids):proposals.append({'question_id':i,'concept_id':c,'evidence':'anchor-miss','status':'review'})
 write(out/'retrieval-audit.jsonl',checks);write(out/'violations.jsonl',violations)
 # Stratified review packet with raw original question and candidate topics, no answers.
 sample=[]
 for g in sorted(topics):
  ids=[i for i,q in target.items() if group(q)==g]
  for mapped in (True,False):
   ranked=sorted((i for i in ids if bool(prior[i])==mapped),key=lambda i:hashlib.sha256(('m09-review:'+i).encode()).hexdigest())[:15]
   for i in ranked:sample.append({'question_id':i,'scope':g[0],'paper_number':g[1],'text':target[i]['text'],'allowed_topics':[{'id':c,'label':path(c)} for c in topics[g]],'prior_mapped':mapped})
 write(out/'blind-review-packet.jsonl',sample)
 reports={'scope_violations':len(violations),'query_checks':len(checks),'review_packet':len(sample),'note':'Anchor checks are not semantic gold. Blind review packet requires external adjudication.'}
 assert not violations
else:raise ValueError(track)
# Strict candidate checks and unique permanent question/topic keys.
unique={}
for r in proposals:
 i,c=r['question_id'],r['concept_id'];assert group(target[i])==ng(nodes[c]),r
 unique.setdefault((i,c),r)
proposals=list(unique.values())
write(out/'proposals.jsonl',proposals)
report={'track':track,'proposals':len(proposals),'unmapped_candidate_questions':len({r['question_id'] for r in proposals if not prior[r['question_id']]}),'scope_violations':0,'details':reports,'stable_unchanged':True}
dump(out/'report.json',report);print('CM_M09_REPORT',json.dumps(report))
