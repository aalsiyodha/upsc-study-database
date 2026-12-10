"""USDS CSAT repair candidate: apply exact source patches and adjudicate key-only holds.
No publication. Historical base and companion remain immutable.
"""
import json,re,hashlib,collections
from pathlib import Path
from assemble_csat_release import accepted
from apply_csat_source_corrections import apply_corrections
from rendering_audit import annotate
from eligibility_policy import normalize
from stable_release import validate,validate_extensions
def rows(p):return [json.loads(l) for l in p.read_text().splitlines() if l.strip()]
def write(p,rs):p.write_text(''.join(json.dumps(r,ensure_ascii=False,sort_keys=True)+'\n' for r in rs))
def require(x,msg):
 if not x:raise ValueError(msg)
base=Path('previous');out=Path('repair-candidate');out.mkdir()
m,old,*_=validate(base);validate_extensions(base,m)
require(m['dataset_version']=='1.2.0','wrong base')
draft=Path('data/explanations')
holds={r['question_id']:r for p in draft.glob('csat-*-holds.jsonl') for r in rows(p)}
notes={r['question_id']:r for p in (draft/'review').glob('csat-*.jsonl') for r in rows(p) if r.get('question_id')}
require(len(holds)==328 and holds.keys()==notes.keys(),'review inventory mismatch')
patch=Path('data/corrections/csat-source-repairs-v1.2.0.jsonl')
apply_corrections(base/'questions.jsonl',patch,out/'patched.jsonl')
patched={r['question_id'] for r in rows(patch)}
qs=rows(out/'patched.jsonl');idx={q['id']:q for q in qs}
ex=rows(Path('companion/csat-explanations.jsonl'))
cm=json.loads(Path('companion/csat-explanations-manifest.json').read_text())
require(cm['base']['questions_sha256']==m['resources']['questions.jsonl']['sha256'],'companion base mismatch')
require(hashlib.sha256(Path('companion/csat-explanations.jsonl').read_bytes()).hexdigest()==cm['resources']['csat-explanations.jsonl']['sha256'],'companion hash mismatch')
require(len(ex)==len({r['question_id'] for r in ex})==1189,'companion IDs')
resolved=collections.Counter();pending=[]
# Explicit source-note slots whose issues are answer-only, official disposition,
# or a documented interpretation; no automated inference from keyword matching.
key_only={2011:[15,51],2012:[19,39],2013:[],2014:[51],2015:[33,53,70],2016:[9,11,63],2017:[12,39,40,68,70,71],2018:[6,56,57,59],2019:[16,17,31,32,53,60,69,78],2020:[7,9,53,58,69],2021:[5,19,29,36,79],2022:[5,10,11,19,21,46,58],2023:[4,45,55,58,60,67,68,69,72]}
multi={2011:list(range(73,81)),2012:list(range(74,81)),2013:list(range(75,81)),2014:[6],2021:[39]}
dropped={2014:list(range(70,76)),2015:[51]}
# Second pass: precisely documented one-token transcription corrections.
# Match only the stated slot and exact token, never globally across the corpus.
token_repairs={
 (2011,54): [('text',r'\bidentify\b','identical')],
 (2015,43): [('passage',r'\bany Ingested germs\b','Many ingested germs')],
 (2017,6): [('options',r'\boil countries\b','other countries')],
 (2018,78): [('passage',r'\b256 litres\b','255 litres')],
 (2018,79): [('passage',r'\bParma National Park\b','Panna National Park')],
 (2018,80): [('passage',r'\bParma National Park\b','Panna National Park')],
 (2020,78): [('text',r'\bcubic millilitres\b','cubic millimetres')],
 (2021,26): [('text',r'\bodd tents\b','odd terms')],
 (2023,64): [('passage',r'\bright End of innovation\b','right kind of innovation')],
 (2023,2): [('passage',r'S-IS%','5–15%')],
 (2023,31): [('passage',r'\bSO per cent\b','50 per cent')],
 (2023,32): [('passage',r'\bSO per cent\b','50 per cent')],
}
# Shared passage corrections cannot be cleared until papers.json context is synchronized.
# Only stem and option corrections can qualify in this pass.
additional_applied=set()
def repair_tokens(q,y,slot):
 rules=token_repairs.get((y,slot),[])
 if not rules:return False
 import copy
 candidate=copy.deepcopy(q)
 for field,pattern,replacement in rules:
  if field=='passage':return False
  val=candidate.get(field)
  if isinstance(val,str):
   v,n=re.subn(pattern,replacement,val,flags=re.I)
   if n!=1:return False
  elif isinstance(val,list):
   pairs=[re.subn(pattern,replacement,x,flags=re.I) for x in val]
   if sum(n for _,n in pairs)!=1:return False
   v=[x for x,_ in pairs]
  else:return False
  candidate[field]=v
 # Content blocks can contain stale text; defer rather than silently diverge.
 if candidate.get('content_blocks') or candidate.get('content_structure_evidence'):return False
 q.update(candidate);additional_applied.add(q['id']);return True
for e in ex:
 i=e['question_id'];q=idx[i];require(e['answer']==old[i].get('answer'),'old answer mismatch '+i)
 if i not in holds:
  if i in patched:q.update(normalize(annotate(q)));q['explanation_available']=True
  continue
 h,n=holds[i],notes[i];y=h['year'];slot=h['source_question_number'];a=accepted(h,n)
 # Source evidence is recorded, not independently authenticated in this build.
 q['answer_evidence']={'official_accepted_answers':a if a else None,'source_key_url':h.get('answer_key_url') or n.get('answer_key_url'),'source_paper_url':h.get('question_paper_url') or n.get('question_paper_url'),'source_booklet_series':h['source_booklet_series'],'source_question_number':slot,'verification':'recorded_source_evidence','editorial_answer':None,'official_disposition':'available' if a else 'unavailable'}
 kind=None
 if repair_tokens(q,y,slot) and len(a)==1 and a[0]==q['answer']:
  kind='exact_token_repair'
 # Previously prepared source repairs are only cleared if their stored key and
 # recorded official choice agree and no other defect is documented.
 elif i in patched and len(a)==1 and a[0]==q['answer'] and not re.search(r'\b(?:wrong key|stored key|corpus key|official key differs|ambiguous|diagram|figure|graph|passage|table|reorder|disputed|conflict)\b',h['reason'],re.I):
  kind='source_patch_aligned'
 if slot in key_only.get(y,[]) and len(a)==1:
  q['answer']=a[0];q['answer_status']='unverified';q['answer_check']='cross_source_agrees' if False else 'unverified';q['answer_evidence']['editorial_answer']=a[0];kind='key_only'
 elif slot in multi.get(y,[]) and len(a)>1:
  q['answer_evidence']['official_disposition']='multiple_accepted';kind='multiple_accepted'
 elif slot in dropped.get(y,[]):
  q['answer']=None;q['answer_status']='unavailable';q['answer_check']='unverified';q['answer_evidence']['official_disposition']='excluded' if y==2014 else 'dropped';q['answer_evidence']['official_accepted_answers']=[];kind='officially_unscored'
 # Text corrections need explicit explanation/key alignment; don't clear by membership alone.
 if kind:
  q.update(normalize(annotate(q)));q['explanation_available']=True
  if kind=='multiple_accepted':
   q['scoring_eligible']=False;q['scoring_policy']='conflicting_key'
   q['eligibility_audit']['scoring_exclusion_reasons'].append('legacy_single_answer_cannot_represent_multiple')
  if q['structural_integrity']=='review_required' and kind!='officially_unscored':
   pending.append({'question_id':i,'year':y,'number':slot,'reason':'Remaining structural eligibility restriction','original_reason':h['reason']})
   e['answer']=q['answer'];continue
  e['answer']=q['answer'];e['status']='unscored' if q['answer'] is None else 'ok'
  for k in ('review_reasons','explanation_applies_to','official_accepted_answers'):e.pop(k,None)
  resolved[kind]+=1
 else:
  if i in patched:q.update(normalize(annotate(q)));q['explanation_available']=True
  pending.append({'question_id':i,'year':y,'number':slot,'reason':h['reason'],'source_repair_applied':i in patched})
require(len(pending)+sum(resolved.values())==328,'review accounting')
require(set(idx)==set(old),'identity change')
write(out/'questions.jsonl',qs);write(out/'csat-explanations.jsonl',ex);write(out/'remaining.jsonl',pending)
(out/'patched.jsonl').unlink()
report={'base':'v1.2.0','records':len(qs),'explanations':len(ex),'source_repairs_applied':len(patched|additional_applied),'resolved':dict(resolved),'remaining':len(pending),'status_counts':dict(collections.Counter(e['status'] for e in ex)),'distribution':'internal candidate only','limitations':'Recorded key evidence not independently authenticated; source repairs and residual flags require final source/consumer validation.'}
(out/'report.json').write_text(json.dumps(report,indent=2)+'\n')
print('USDS_CSAT_REPAIR',json.dumps(report))
