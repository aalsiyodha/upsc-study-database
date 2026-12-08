"""Build corrected GS release assets from immutable v1.0.2; no publication."""
import json,hashlib,shutil,os
from pathlib import Path
from stable_release import validate,compare,validate_extensions
from rendering_audit import annotate
from release_extensions import build_extensions
def rows(p):return [json.loads(l) for l in p.read_text().splitlines() if l.strip()]
def write(p,rs):p.write_text(''.join(json.dumps(r,ensure_ascii=False,separators=(',',':'))+'\n' for r in rs))
def dump(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
def digest(p):return {'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'bytes':p.stat().st_size}
src=Path('previous');out=Path('candidate');out.mkdir(exist_ok=False)
old=validate(src);validate_extensions(src,old[0]);m=dict(old[0]);qs=rows(src/'questions.jsonl');idx={q['id']:q for q in qs}
base=rows(Path('data/explanations/gs-gemini-candidates.jsonl'));rev=rows(Path('data/explanations/gs-flagged-review.jsonl'))
assert len(base)==len({r['question_id'] for r in base})==1643 and len(rev)==28
assert {r['question_id'] for r in base}=={q['id'] for q in qs if q['paper']=='prelims-gs1'}
by={r['question_id']:r for r in rev}
assert set(by)=={r['question_id'] for r in base if r['status']!='ok'}
# Explicit editorial corrections; do not label them official keys.
fix={
'7c131c7470db0aab9d9f3e50':{'options':['1, 2, 3','2, 1, 3','2, 3, 1','3, 2, 1']},
'947e18f13cffce0a9378a6f9':{'options':['1, 2, 3','2, 1, 3','2, 3, 1','3, 2, 1']},
'14f2b0bff086dc777efc5962':{'answer':None},
'29e6ad75e0d5ef248c5f3bdc':{'answer':'A'},
'49c46964413db1fc9ffff4e9':{'answer':'B'},
'71fb00fb6a5379d6383a1da6':{'answer':'B'},
'442ce9cd7bde9a46a0998754':{'answer':None},
'79148eb82f70022c8f91318f':{'answer':None},
'2ca0ca734e26e3a04abf424a':{'answer':None},
'2a87badc911c826948e7407a':{'answer':None},
}
for suffix,patch in fix.items():
 i='cse-'+suffix;q=idx[i];assert q['answer']==by[i]['answer']
 q.update(patch)
 if 'answer' in patch:
  q['answer_status']='unavailable' if q['answer'] is None else 'unverified'
  q['scoring_eligible']=False
  if 'answer_check' in q:q['answer_check']=None
  q['requires_review']=False
 if 'options' in patch:
  q.update(annotate(q))
# Editorial explanations remain clear about key limitations, but no separate review file needed.
ex=[]
for r in base:
 i=r['question_id'];q=idx[i];v=by.get(i,r)
 if i not in by:assert r['answer']==q['answer']
 short=v['short_explanation'];detail=v['detailed_explanation']
 if i.endswith(('7c131c7470db0aab9d9f3e50','947e18f13cffce0a9378a6f9')):
  detail='Demographic transition begins with high birth and death rates, moves through declining mortality with high fertility, and ends with low birth and death rates. The sequence is 2, 3, 1.'
 if i.endswith('49c46964413db1fc9ffff4e9'):detail='The basic structure doctrine was articulated in Kesavananda Bharati and is not defined in the Constitution. Articles 13, 32 and 226 provide mechanisms for judicial review. Therefore statement 2 is correct.'
 if i.endswith('71fb00fb6a5379d6383a1da6'):detail='The Enforcement Directorate operates under the Ministry of Finance, not Home Affairs. DRI enforces customs law under Finance, and the Directorate General of Systems and Data Management is under CBIC in Finance. On the displayed wording, rows II and III are correct.'
 if i.endswith('29e6ad75e0d5ef248c5f3bdc'):short='Controlled drug delivery is an established hydrogel application.';detail='Hydrogels are water-swollen polymer networks used for controlled drug release. Cooling and lubrication are also research applications; the editorial answer follows the reported single-use key.'
 if i.endswith('e706da8a2bc1084ce7fa5124'):short='Crop diversification, legumes and tensiometers are established eco-friendly agricultural practices.';detail='Crop diversification and legumes improve soil health; tensiometers reduce unnecessary irrigation. Vertical farming may save water and land but can require substantial energy for lighting and climate control. The stored answer selects the first three practices.'
 ex.append(dict(question_id=i,answer=q['answer'],short_explanation=short,detailed_explanation=detail,status='unscored' if q['answer'] is None else 'ok'))
write(out/'questions.jsonl',qs)
for name in ('taxonomy.json','question-mappings.jsonl','knowledge-graph.jsonl','papers.json'):shutil.copyfile(src/name,out/name)
m['dataset_revision']=os.environ['GITHUB_SHA'];m['distribution_status']='candidate';m['source_revision']=old[0]['dataset_revision'];m['dataset_version']='1.1.0'
for k in ('optional_resources','release_revision','build_run_id','compatibility'):m.pop(k,None)
m['resources']={n:digest(out/n) for n in m['resources']}
dump(out/'manifest.json',m);current=validate(out,m['dataset_revision'])
changes=compare(old,current)
assert not any(changes[k] for k in ('questions_added','questions_removed','question_identity_changes','concepts_added','concepts_removed_without_redirect','mappings_added','mappings_removed','graph_edges_added','graph_edges_removed'))
m['optional_resources']=build_extensions(out,current,old,src)
write(out/'explanations.jsonl',ex)
m['optional_resources']['explanations.jsonl']={**digest(out/'explanations.jsonl'),'schema_version':1,'dataset_revision':m['dataset_revision'],'corpus_sha256':m['resources']['questions.jsonl']['sha256'],'records':len(ex),'scope':'prelims-gs1','provenance':'AI-assisted editorial explanations; not official solutions'}
dump(out/'manifest.json',m)
assert len(ex)==len({r['question_id'] for r in ex})==1643
assert all(r['answer']==idx[r['question_id']]['answer'] for r in ex)
for name,info in {**m['resources'],**m['optional_resources']}.items():assert all(digest(out/name)[k]==info[k] for k in ('bytes','sha256'))
validate_extensions(out,m)
print('GS_RELEASE_CANDIDATE',json.dumps({'records':len(qs),'explanations':len(ex),'unscored':sum(r['answer'] is None for r in ex),'core_changes':changes['question_core_changes']}))
