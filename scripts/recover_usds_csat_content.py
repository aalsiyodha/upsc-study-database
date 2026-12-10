"""Dedicated USDS source recovery: explicit passage groups, literal repairs and visual evidence.
Runs on a verified candidate. No stable publication. Never imports website solutions.
"""
import collections,concurrent.futures as cf,copy,hashlib,json,re,subprocess,unicodedata,urllib.parse,urllib.request
from pathlib import Path
from bs4 import BeautifulSoup
from assemble_csat_release import accepted
from eligibility_policy import normalize
from rendering_audit import annotate
from stable_release import validate,validate_extensions,validated_csat_explanations
P=Path
def rows(p):return [json.loads(x) for x in p.read_text().splitlines() if x.strip()]
def write(p,rs):p.write_text(''.join(json.dumps(x,ensure_ascii=False,sort_keys=True)+'\n' for x in rs))
def dump(p,x):p.write_text(json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
def sha(s):return hashlib.sha256(s.encode()).hexdigest()
def norm(s):return re.sub(r'\s+',' ',unicodedata.normalize('NFC',s).strip()).casefold()
def fetch(u):
 with urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0 USDS audit'}),timeout=35) as f:
  raw=f.read(20*1024*1024+1)
 if len(raw)>20*1024*1024:raise ValueError('source too large')
 soup=BeautifulSoup(raw,'html.parser')
 for x in soup(['script','style','nav','footer']):x.decompose()
 return re.sub(r'\s+',' ',soup.get_text(' ',strip=True)),hashlib.sha256(raw).hexdigest()
def cut(text,start,end):
 # Exact beginning and ending anchors must be present. Reject unrelated long captures.
 matches=re.findall(re.escape(start)+r'.{10,4500}?'+re.escape(end),text,re.I)
 unique={norm(s):s for s in matches}
 return next(iter(unique.values())) if len(unique)==1 else None
GROUPS=[
 (2011,[44,45,46,47],'A species that exerts an influence out of proportion','species live in these rocky intertidal ecosystems.',
 ['https://www.firstprinciplesias.com/resources/prelims-pyqs/csat/2011','https://battleias.com/prelims-pyq/2011/csat/','https://www.writeupsc.app/upsc-csat-pyq/2011','https://easemyprep.in/pyq/csat/reading-comprehension/2011/2011_11_A_44']),
 (2012,[36,37,38],'The need for Competition Law becomes more evident','position to attract FDI than one that has not.',
 ['https://www.firstprinciplesias.com/resources/prelims-pyqs/csat/2012','https://nexdapt.com/upsc/pyq/2012/csat','https://kslc.kurkalang.com/previous-year-papers/?memory_paper=261&memory_view=paper','https://easemyprep.in/pyq/csat/reading-comprehension/2012/2012_11_A_36']),
 (2014,[13,14],'While the overall parameters of climate change','maximum flexibility in the system to permit adaptations.',
 ['https://www.firstprinciplesias.com/resources/prelims-pyqs/csat/2014','https://www.writeupsc.app/upsc-csat-pyq/2014','https://lighthouseprep.in/upsc-prelims-question-papers/2014-csat-paper-2','https://battleias.com/prelims-pyq/2014/csat/'])
]
# Exact source-note-backed substitutions; one occurrence only. Passage edits are
# synchronized with the context graph; no blind global replacement.
RULES={
 (2011,60):('passage',r'\b12(?=\s+(?:persons|people|respondents|were|against))','1,226'),
 (2011,61):('passage',r'\b12(?=\s+(?:persons|people|respondents|were|against))','1,226'),
 (2011,62):('passage',r'\b12(?=\s+(?:persons|people|respondents|were|against))','1,226'),
 (2014,31):('options',r'\bprodders\b','producers'),
 (2015,4):('passage',r'\bpopulation of crore\b','population of 2.6 crore'),
 (2015,80):('text',r'(?<!\d)40% women','40% women'),
 (2016,48):('passage',r'\badditional percent\b','additional 17 percent'),
 (2016,62):('options',r'R²\s*/\s*S²','R² + S²'),
 (2017,6):('options',r'\boil countries\b','other countries'),
 (2018,24):('options',r'4\.\s*\(X\s*\+\s*Y\)','(X+Y)'),
 (2018,78):('passage',r'\b256 litres\b','255 litres'),
 (2018,79):('passage',r'\bParma National Park\b','Panna National Park'),
 (2018,80):('passage',r'\bParma National Park\b','Panna National Park'),
 (2019,30):('options',r'^10\s*km$','110 km'),
 (2020,78):('text',r'\bcubic millilitres\b','cubic millimetres'),
 (2021,26):('text',r'\bodd tents\b','odd terms'),
 (2021,52):('passage',r'\b6S percent\b','65 percent'),
 (2023,2):('passage',r'S-IS%','5–15%'),
 (2023,21):('passage',r'\b13 years\b','15 years'),
 (2023,31):('passage',r'\bSO per cent\b','50 per cent'),
 (2023,32):('passage',r'\bSO per cent\b','50 per cent'),
 (2023,64):('passage',r'\bright End of innovation\b','right kind of innovation'),
 (2023,75):('options',r'^DACE$','DACB')
}
base=P('previous');manifest,orig,*_=validate(base);validate_extensions(base,manifest)
root=P('repair-candidate');qs=rows(root/'questions.jsonl');idx={q['id']:q for q in qs}
ex=rows(root/'csat-explanations.jsonl');ei={r['question_id']:r for r in ex}
pending=rows(root/'remaining.jsonl');pi={r['question_id']:r for r in pending}
holds={r['question_id']:r for p in P('data/explanations').glob('csat-*-holds.jsonl') for r in rows(p)}
notes={r['question_id']:r for p in P('data/explanations/review').glob('csat-*.jsonl') for r in rows(p) if r.get('question_id')}
slotids={(h['year'],h['source_question_number']):i for i,h in holds.items()}
papers=json.loads((base/'papers.json').read_text())
ctx={c['id']:c for c in papers['contexts']}
evidence=[];resolved=set()
def sync_context(q,field,value):
 h=q['hierarchy'];cid='context-'+hashlib.sha256(json.dumps([h['paper_id'],field,value],ensure_ascii=False,separators=(',',':')).encode()).hexdigest()[:24]
 ctx.setdefault(cid,{'id':cid,'paper_id':h['paper_id'],'kind':field,'text':value})
 h['context_ids']=[c for c in h.get('context_ids',[]) if ctx[c]['kind']!=field]+[cid]
 q[field]=value
def apply(q,field,value):
 if field in ('passage','shared_stem'):sync_context(q,field,value)
 else:q[field]=value
def clear(i,kind):
 q=idx[i];h=holds[i];n=notes[i];a=accepted(h,n)
 if len(a)!=1 or q.get('answer')!=a[0]:return False
 if q.get('image_reference') or q.get('content_blocks') or q.get('content_structure_evidence'):return False
 fixed=normalize(annotate(q));fixed['explanation_available']=True
 if fixed['structural_integrity']!='complete_by_heuristic':return False
 q.update(fixed);r=ei[i];r['status']='ok'
 for k in ('review_reasons','explanation_applies_to','official_accepted_answers'):r.pop(k,None)
 resolved.add(i);return True
# Acquire named passages concurrently; require exact normalized agreement between
# independently hosted reproductions. Keep provenance and hash, not solution text.
urls=sorted({u for _,_,_,_,us in GROUPS for u in us})
def safe(u):
 try:return u,fetch(u),None
 except Exception as e:return u,None,str(e)
with cf.ThreadPoolExecutor(max_workers=8) as pool:source=dict((u,(v,e)) for u,v,e in pool.map(safe,urls))
for y,slots,start,end,us in GROUPS:
 groups=collections.defaultdict(list)
 for u in us:
  v,err=source[u]
  if v and (p:=cut(v[0],start,end)):groups[norm(p)].append((u,p,v[1]))
 consensus=[g for g in groups.values() if len({urllib.parse.urlsplit(x[0]).hostname for x in g})>=2]
 if len(consensus)!=1:
  evidence.append({'kind':'passage_group','year':y,'slots':slots,'decision':'held','reason':'no unique two-host exact passage consensus'});continue
 g=consensus[0];passage=g[0][1]
 ids=[slotids.get((y,s)) for s in slots]
 if any(i not in pi for i in ids):continue
 # All listed questions must have same known source problem; never replace other users of the old context.
 if any(not isinstance(idx[i].get('passage'),str) or idx[i].get('image_reference') for i in ids):continue
 for i in ids:
  q=idx[i];before=q['passage'];sync_context(q,'passage',passage)
  ok=clear(i,'passage_group')
  evidence.append({'question_id':i,'kind':'passage_group','before_sha256':sha(before),'after_sha256':sha(passage),'sources':[{'url':u,'sha256':d} for u,_,d in g],'decision':'resolved' if ok else 'repaired_still_restricted','rights':'exam text reproduction; publication clearance pending'})
for i,row in pi.items():
 if i in resolved:continue
 q=idx[i];h=holds[i];rule=RULES.get((row['year'],row['number']))
 if not rule:continue
 field,pattern,replacement=rule;old=q.get(field)
 if q.get('content_blocks') or q.get('content_structure_evidence'):continue
 if isinstance(old,str):
  new,n=re.subn(pattern,replacement,old)
 elif isinstance(old,list):
  vals=[re.subn(pattern,replacement,x) for x in old];new=[x for x,_ in vals];n=sum(c for _,c in vals)
 else:continue
 if n!=1 or new==old:continue
 # Exact source-note correction; only clear when no other issue in reason.
 apply(q,field,new);q.update(normalize(annotate(q)));q['explanation_available']=True
 # Token repair alone cannot establish the entire question; retain explicit review
 # unless separate corroboration is available from the independent experiment.
 evidence.append({'question_id':i,'kind':'literal_repair','field':field,'before_sha256':sha(json.dumps(old,ensure_ascii=False)),'after_sha256':sha(json.dumps(new,ensure_ascii=False)),'sources':[h.get('question_paper_url'),h.get('answer_key_url')],'decision':'repaired_pending_final_crosscheck'})
# Visual recovery: locate original image references and verify bytes, without
# replacing them with unverified crops or publishing external image files.
visuals=[]
def image_task(row):
 i=row['question_id'];q=idx[i];url=q.get('image_reference')
 if not isinstance(url,str) or not url.startswith('https://'):return {'question_id':i,'status':'source_crop_needed'}
 try:
  with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0 USDS'}),timeout=15) as f:raw=f.read(8*1024*1024+1);typ=f.headers.get_content_type()
  if len(raw)>8*1024*1024 or not typ.startswith('image/'):raise ValueError('not a bounded image')
  return {'question_id':i,'status':'image_retrieved_visual_identity_unverified','url':url,'sha256':hashlib.sha256(raw).hexdigest(),'bytes':len(raw)}
 except Exception as e:return {'question_id':i,'status':'image_unavailable','error':str(e)}
visual=[r for r in pending if re.search(r'figure|diagram|graph|image|visual|matrix|table',r.get('reason',''),re.I) or idx[r['question_id']].get('image_reference')]
with cf.ThreadPoolExecutor(max_workers=12) as pool:visuals=list(pool.map(image_task,visual))
remaining=[r for r in pending if r['question_id'] not in resolved]
# Recompute all references; keep pre-existing context IDs for unaffected records.
papers['contexts']=list(ctx.values())
assert set(idx)==set(orig) and len(qs)==len(orig)
assert all(q==orig[q['id']] for q in qs if q['paper']!='prelims-csat')
assert all(c in ctx for q in qs for c in q['hierarchy'].get('context_ids',[]))
for q in qs:
 for c in q['hierarchy'].get('context_ids',[]):
  assert ctx[c]['paper_id']==q['hierarchy']['paper_id']
  if q['id'] in resolved:assert q.get(ctx[c]['kind'])==ctx[c]['text']
validated_csat_explanations(ex,idx)
assert len(remaining)==sum(r['status']=='review_required' for r in ex)
write(root/'questions.jsonl',qs);write(root/'csat-explanations.jsonl',ex);write(root/'remaining.jsonl',remaining);dump(root/'papers.json',papers)
write(root/'dedicated-recovery-evidence.jsonl',evidence);write(root/'visual-recovery-inventory.jsonl',visuals)
report={'input_remaining':len(pending),'resolved':len(resolved),'remaining':len(remaining),'literal_repairs_pending_crosscheck':sum(r.get('kind')=='literal_repair' for r in evidence),'visual_inventory':dict(collections.Counter(r['status'] for r in visuals)),'sources_retrieved':sum(v is not None for v,e in source.values()),'source_errors':{u:e for u,(v,e) in source.items() if e},'status_counts':dict(collections.Counter(r['status'] for r in ex)),'limitations':'Candidate only. No automated visual identity clearance; full rights, independent answer and stable consumer validation remain pending.'}
dump(root/'dedicated-recovery-report.json',report)
print('USDS_DEDICATED_RECOVERY',json.dumps(report))
