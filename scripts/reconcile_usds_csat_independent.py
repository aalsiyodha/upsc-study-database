"""USDS independent reconciliation: multiple source families, conservative exact repairs.
Candidate only. Never clear visual/shared-context defects from fuzzy matches.
"""
import collections,concurrent.futures as cf,copy,csv,difflib,hashlib,io,json,re,unicodedata,urllib.request,urllib.parse
from pathlib import Path
from bs4 import BeautifulSoup
from rendering_audit import annotate
from eligibility_policy import normalize
from assemble_csat_release import accepted
from compare_numbered_reference import paper
from stable_release import validate,validate_extensions,validated_csat_explanations
P=Path
def rows(p):return [json.loads(x) for x in p.read_text().splitlines() if x.strip()]
def write(p,rs):p.write_text(''.join(json.dumps(x,ensure_ascii=False,sort_keys=True)+'\n' for x in rs))
def norm(s):
 # NFC deliberately preserves mathematical superscripts and fractions.
 return re.sub(r'\s+',' ',unicodedata.normalize('NFC',str(s)).strip()).casefold()
def sim(a,b):return difflib.SequenceMatcher(None,norm(a),norm(b),autojunk=False).ratio()
def digest(s):return hashlib.sha256(s.encode()).hexdigest()
def get(url):
 with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0 USDS audit'}),timeout=35) as f:return f.read(20*1024*1024)
def valid(r):
 return isinstance(r.get('stem'),str) and len(r['stem'])>12 and isinstance(r.get('options'),list) and len(r['options'])==4 and all(isinstance(x,str) and x.strip() for x in r['options']) and len({norm(x) for x in r['options']})==4
def scrape_html(y,url):
 # Extract only numbered cards with four explicit letter-labelled options.
 soup=BeautifulSoup(get(url),'html.parser');found={}
 for h in soup.find_all(['h2','h3','h4','p','div']):
  t=h.get_text(' ',strip=True)
  m=re.match(r'^(?:Question\s+|Q\.?\s*)?(\d{1,2})[.):\-]\s*(.{15,})$',t,re.I)
  if not m or not 1<=int(m[1])<=80 or len(t)>1600:continue
  parent=h
  for _ in range(4):
   parent=parent.parent
   if parent is None:break
   txt=parent.get_text('\n',strip=True)
   if len(txt)>12000:break
   opts=re.findall(r'(?m)^\s*\(?([A-Da-d])\)[. ]*\s*(.+)$|^\s*([A-Da-d])[.]\s+(.+)$',txt)
   pairs=[((a or c).upper(),(b or d).strip()) for a,b,c,d in opts]
   if [a for a,b in pairs]!=list('ABCD'):continue
   q={'number':int(m[1]),'stem':m[2],'options':[b for a,b in pairs],'url':url,'family':urllib.parse.urlsplit(url).hostname,'answer':None}
   if valid(q):
    if q['number'] in found and norm(found[q['number']]['stem'])!=norm(q['stem']):found[q['number']]=None
    elif q['number'] not in found:found[q['number']]=q
   break
 return [x for x in found.values() if x]
def fetch_year(y):
 refs=[];errors=[]
 try:
  for r in paper(y,'csat'):
   if valid(r):refs.append(dict(r,family='cortexdesk.in'))
 except Exception as e:errors.append(['cortexdesk.in',str(e)])
 for template in ['https://habitatias.com/upsc/csat/year/{}/','https://www.firstprinciplesias.com/resources/prelims-pyqs/csat/{}','https://www.writeupsc.app/upsc-csat-pyq/{}']:
  url=template.format(y)
  try:refs.extend(scrape_html(y,url))
  except Exception as e:errors.append([url,str(e)])
 return y,refs,errors
def content_key(r):return (norm(r['stem']),tuple(map(norm,r['options'])))
def align(q,r):
 if not valid(r):return None
 opts=q.get('options') or []
 if len(opts)!=4:return None
 st=sim(q['text'],r['stem']);os=[sim(a,b) for a,b in zip(opts,r['options'])]
 # Same-slot ordered option agreement; never infer answer-letter permutation.
 if st<.75 or sum(x>=.82 for x in os)<3:return None
 return .65*st+.35*sum(os)/4
def candidate(q,refs,slot,all_year):
 # Number is a hint, not identity; unique competing match margin.
 scored=sorted([(s,r) for r in refs if r['number']==slot and (s:=align(q,r)) is not None],key=lambda x:-x[0])
 by=collections.defaultdict(list)
 for score,r in scored:by[content_key(r)].append((score,r))
 consensus=[v for v in by.values() if len({r['family'] for _,r in v})>=2]
 if len(consensus)!=1:return None
 group=consensus[0];r=group[0][1];score=align(q,r)
 # Check against every canonical record in the year; identical/near-identical
 # competitors are quarantined rather than assigned the wrong permanent ID.
 other=max((align(x,r) or 0 for x in all_year if x['id']!=q['id']),default=0)
 if score-other<.045:return None
 return r,[x for _,x in group],score
base=P('previous');m,original,*_=validate(base);validate_extensions(base,m)
root=P('repair-candidate');qs=rows(root/'questions.jsonl');idx={q['id']:q for q in qs}
ex=rows(root/'csat-explanations.jsonl');eidx={e['question_id']:e for e in ex}
pending=rows(root/'remaining.jsonl');holds={r['question_id']:r for p in P('data/explanations').glob('csat-*-holds.jsonl') for r in rows(p)}
notes={r['question_id']:r for p in P('data/explanations/review').glob('csat-*.jsonl') for r in rows(p) if r.get('question_id')}
years=sorted({r['year'] for r in pending});pools=collections.defaultdict(list)
for q in qs:
 if q['paper']=='prelims-csat':pools[q['year']].append(q)
with cf.ThreadPoolExecutor(max_workers=8) as pool: acquired=list(pool.map(fetch_year,years))
refs={y:r for y,r,e in acquired};evidence=[];remaining=pending
# Iterative rounds are deterministic; each pass can only promote independently
# matched and fully aligned self-contained questions. No raw third-party copies in logs.
for round_no in range(1,4):
 next_pending=[];progress=0
 for row in remaining:
  i=row['question_id'];q=idx[i];e=eidx[i];h=holds[i];n=notes[i];reason=h['reason'];y=row['year'];slot=row['number']
  a=accepted(h,n)
  match=candidate(q,refs.get(y,[]),slot,pools[y])
  if not match:next_pending.append(row);continue
  r,group,score=match
  audit={'question_id':i,'year':y,'number':slot,'round':round_no,'sources':[{'url':x['url'],'family':x['family'],'content_sha256':digest(json.dumps(content_key(x),ensure_ascii=False))} for x in group],'match_score':round(score,4),'decision':'held'}
  evidence.append(audit)
  # These are not redistribution-cleared sources. Use consensus only to confirm
  # existing content or the exact editorial/source patch already applied.
  if norm(q['text'])!=norm(r['stem']) or tuple(map(norm,q.get('options',[])))!=tuple(map(norm,r['options'])):
   audit['reason']='source text/option difference requires exact approved patch';next_pending.append(row);continue
  if q.get('passage') or q.get('shared_stem') or q.get('image_reference') or q.get('content_blocks') or re.search(r'passage|figure|diagram|graph|table|matrix|missing|truncat|omits|corrupt|flatten|ambig|disput|reorder|wrong|differs',reason,re.I):
   audit['reason']='source/context/semantic defect not independently cleared';next_pending.append(row);continue
  # An independent reference key must agree with the recorded key.
  keys={x.get('answer') for x in group if x.get('answer') in ('A','B','C','D')}
  if len(a)!=1 or keys!={a[0]} or q.get('answer')!=a[0]:
   audit['reason']='answer evidence not aligned';next_pending.append(row);continue
  fixed=normalize(annotate(q));fixed['explanation_available']=True
  if fixed['structural_integrity']!='complete_by_heuristic':
   audit['reason']='structural eligibility restriction';next_pending.append(row);continue
  q.update(fixed);e['status']='ok'
  for k in ('review_reasons','explanation_applies_to','official_accepted_answers'):e.pop(k,None)
  audit['decision']='independently_corroborated';progress+=1
 remaining=next_pending
 print('USDS_INDEPENDENT_PASS',round_no,'resolved',progress,'remaining',len(remaining))
 if not progress:break
assert set(idx)==set(original) and len(qs)==len(original)
assert all(q==original[q['id']] for q in qs if q['paper']!='prelims-csat')
validated_csat_explanations(ex,idx)
assert len(remaining)==sum(e['status']=='review_required' for e in ex)
write(root/'questions.jsonl',qs);write(root/'csat-explanations.jsonl',ex);write(root/'remaining.jsonl',remaining);write(root/'independent-evidence.jsonl',evidence)
report=json.loads((root/'report.json').read_text());report['independent_resolutions']=len(pending)-len(remaining);report['remaining']=len(remaining);report['status_counts']=dict(collections.Counter(e['status'] for e in ex));report['reference_inventory']=[{'year':y,'parsed':len(r),'families':sorted({x['family'] for x in r}),'errors':e} for y,r,e in acquired]
(root/'report.json').write_text(json.dumps(report,indent=2)+'\n')
print('USDS_FINAL_CANDIDATE',json.dumps(report))
