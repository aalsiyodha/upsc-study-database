"""Recover self-contained questions from two concordant numbered source cards.
A candidate repair only; do not silently override official evidence or clear visual/context flags.
"""
import collections,concurrent.futures as cf,copy,hashlib,json,re,unicodedata,urllib.request,urllib.parse,difflib
from pathlib import Path
from bs4 import BeautifulSoup
from assemble_csat_release import accepted
from eligibility_policy import normalize
from rendering_audit import annotate
from stable_release import validate,validate_extensions,validated_csat_explanations
P=Path
def rows(p):return [json.loads(x) for x in p.read_text().splitlines() if x.strip()]
def write(p,rs):p.write_text(''.join(json.dumps(x,ensure_ascii=False,sort_keys=True)+'\n' for x in rs))
def norm(s):return re.sub(r'\s+',' ',unicodedata.normalize('NFC',s).strip()).casefold()
def sim(a,b):return difflib.SequenceMatcher(None,norm(a),norm(b),autojunk=False).ratio()
def digest(s):return hashlib.sha256(s.encode()).hexdigest()
def key(r):return norm(r['text']),tuple(map(norm,r['options']))
def fetch(y,url):
 with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0 USDS audit'}),timeout=35) as f:raw=f.read(15*1024*1024+1)
 if len(raw)>15*1024*1024:raise ValueError('source too large')
 soup=BeautifulSoup(raw,'html.parser');found=collections.defaultdict(dict)
 # Actual pages use standalone Q44 / Question 44 markers, not Q44: stem.
 for node in soup.find_all(string=re.compile(r'^\s*(?:Q\.?\s*|Question\s+)([1-9]\d?)\s*(?:[·:.)-].*)?$',re.I)):
  n=re.match(r'^\s*(?:Q\.?\s*|Question\s+)([1-9]\d?)',str(node),re.I)
  slot=int(n[1])
  if slot>80:continue
  parent=node.parent
  for _ in range(7):
   if parent is None:break
   lines=[re.sub(r'\s+',' ',t.strip()) for t in parent.stripped_strings if t.strip()]
   text='\n'.join(lines)
   if len(text)>14000:break
   # Options commonly appear as list items with split letter spans.
   opts=[]
   for li in parent.find_all('li'):
    z=li.get_text(' ',strip=True);m=re.match(r'^\s*\(?([a-dA-D])\)\s*(.+)$|^\s*([a-dA-D])[.)]?\s+(.+)$',z)
    if m:opts.append(((m[1] or m[3]).upper(),(m[2] or m[4]).strip()))
   if [a for a,b in opts]!=list('ABCD'):
    opts=[]
    for line in lines:
     m=re.match(r'^\(?([a-dA-D])\)\s*(.+)$',line)
     if m:opts.append((m[1].upper(),m[2]))
   if [a for a,b in opts]==list('ABCD'):
    marker=re.search(r'(?:^|\n)(?:Q\.?\s*|Question\s+)'+str(slot)+r'\b[^\n]*\n',text,re.I)
    if not marker:break
    after=text[marker.end():]
    # Split before first exact option text, removing its label.
    pos=after.find(opts[0][1])
    if pos<0:break
    stem=after[:pos].strip()
    stem=re.sub(r'\s*\(?[Aa]\)?[.)]?\s*$','',stem).strip()
    if not 12<len(stem)<2500 or re.search(r'\n(?:Q\d+|Question \d+)\b',stem):break
    stem=re.sub(r'\n+',' ',stem)
    choices=[b for a,b in opts]
    if len({norm(x) for x in choices})!=4:break
    row={'number':slot,'text':stem,'options':choices,'url':url,'family':urllib.parse.urlsplit(url).hostname,'source_sha256':hashlib.sha256(raw).hexdigest()}
    found[slot][key(row)]=row
    break
   parent=parent.parent
 return [next(iter(v.values())) for v in found.values() if len(v)==1]
def load_year(y):
 out=[];errors=[]
 for u in ['https://www.firstprinciplesias.com/resources/prelims-pyqs/csat/'+str(y),'https://www.writeupsc.app/upsc-csat-pyq/'+str(y),'https://nexdapt.com/upsc/pyq/'+str(y)+'/csat','https://battleias.com/prelims-pyq/'+str(y)+'/csat/']:
  try:out.extend(fetch(y,u))
  except Exception as e:errors.append({'url':u,'error':str(e)})
 try:
  from compare_numbered_reference import paper
  for r in paper(y,'csat'):
   if isinstance(r.get('stem'),str) and isinstance(r.get('options'),list) and len(r['options'])==4:
    out.append({'number':r['number'],'text':r['stem'],'options':r['options'],'url':r['url'],'family':'cortexdesk.in','source_sha256':None})
 except Exception as e:errors.append({'url':'cortexdesk.in','error':str(e)})
 return y,out,errors
root=P('repair-candidate');base=P('previous');m,old,*_=validate(base);validate_extensions(base,m)
qs=rows(root/'questions.jsonl');idx={q['id']:q for q in qs};ex=rows(root/'csat-explanations.jsonl');ei={r['question_id']:r for r in ex}
pending=rows(root/'remaining.jsonl')
holds={r['question_id']:r for p in P('data/explanations').glob('csat-*-holds.jsonl') for r in rows(p)}
notes={r['question_id']:r for p in P('data/explanations/review').glob('csat-*.jsonl') for r in rows(p) if r.get('question_id')}
years=sorted({r['year'] for r in pending});pools=collections.defaultdict(list)
for q in qs:
 if q['paper']=='prelims-csat':pools[q['year']].append(q)
with cf.ThreadPoolExecutor(max_workers=8) as pool:acquired=list(pool.map(load_year,years))
refs={y:r for y,r,e in acquired};evidence=[];remaining=[]
def alignment(q,r):
 if len(q.get('options') or [])!=4:return 0
 st=sim(q['text'],r['text']);op=[sim(a,b) for a,b in zip(q['options'],r['options'])]
 # Unique ordered options and partial stem match protect missing-statement repairs.
 if st<.60 or sum(v>=.94 for v in op)<3:return 0
 return .55*st+.45*sum(op)/4
for row in pending:
 i=row['question_id'];q=idx[i];h=holds[i];n=notes[i];reason=h['reason'];y=row['year'];slot=row['number']
 # Dedicated shared context and figures are not eligible for this text lane.
 if q.get('passage') or q.get('shared_stem') or q.get('image_reference') or q.get('content_blocks') or q.get('content_structure_evidence') or re.search(r'passage|figure|diagram|graph|table|matrix|visual|ambig|disput|reorder|two options|multiple',reason,re.I):
  remaining.append(row);continue
 if not re.search(r'missing|omits|drops|lost|flatten|corrupt|truncat|transcri|restore|wrong|incorrect|replac|garbl|absent|option|formula|exponent|fraction',reason,re.I):
  remaining.append(row);continue
 by=collections.defaultdict(list)
 for r in refs[y]:
  if r['number']==slot and alignment(q,r)>=.75:by[key(r)].append(r)
 good=[g for g in by.values() if len({r['family'] for r in g})>=2]
 if len(good)!=1:remaining.append(row);continue
 group=good[0];r=group[0];score=alignment(q,r)
 if score-max((alignment(x,r) for x in pools[y] if x['id']!=i),default=0)<.06:remaining.append(row);continue
 a=accepted(h,n)
 if len(a)!=1:remaining.append(row);continue
 candidate=copy.deepcopy(q);candidate['text']=r['text'];candidate['options']=r['options']
 # Do not automatically change the existing answer or conflate official and editorial keys.
 if candidate.get('answer')!=a[0]:remaining.append(row);continue
 fixed=normalize(annotate(candidate));fixed['explanation_available']=True
 if fixed['structural_integrity']!='complete_by_heuristic':remaining.append(row);continue
 before=digest(json.dumps([q['text'],q['options']],ensure_ascii=False))
 q.update(fixed);e=ei[i];e['status']='ok'
 for k in ('review_reasons','explanation_applies_to','official_accepted_answers'):e.pop(k,None)
 evidence.append({'question_id':i,'year':y,'number':slot,'before_sha256':before,'after_sha256':digest(json.dumps([q['text'],q['options']],ensure_ascii=False)),'sources':[{'url':x['url'],'source_sha256':x['source_sha256']} for x in group],'decision':'two_host_candidate_repair','rights':'publication clearance pending'})
assert set(idx)==set(old) and len(qs)==len(old)
assert all(q==old[q['id']] for q in qs if q['paper']!='prelims-csat')
validated_csat_explanations(ex,idx)
assert len(remaining)==sum(e['status']=='review_required' for e in ex)
write(root/'questions.jsonl',qs);write(root/'csat-explanations.jsonl',ex);write(root/'remaining.jsonl',remaining);write(root/'numbered-recovery-evidence.jsonl',evidence)
report={'input_remaining':len(pending),'resolved':len(evidence),'remaining':len(remaining),'sources':[{'year':y,'parsed':len(r),'families':sorted({x['family'] for x in r}),'errors':e} for y,r,e in acquired],'limitations':'Two-host concordance is not proof of independent source lineage or rights clearance.'}
(root/'numbered-recovery-report.json').write_text(json.dumps(report,indent=2)+'\n')
print('USDS_NUMBERED_RECOVERY',json.dumps(report))
