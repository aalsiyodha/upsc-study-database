"""Prepare M11 external adjudication packets with blind labels isolated."""
import collections,hashlib,json
from pathlib import Path
from stable_release import validate,validate_extensions
from b004_map import scope
P=Path
def read(p):return json.loads(p.read_text())
def rows(p):return [json.loads(l) for l in p.read_text().splitlines() if l.strip()]
def dump(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
def write(p,x):p.write_text(''.join(json.dumps(r,ensure_ascii=False,separators=(',',':'))+'\n' for r in x))
m,qs,legacy,redirects,pairs,_=validate(P('previous'));validate_extensions(P('previous'),m)
src=P('m10');out=P('m11');out.mkdir()
blind=rows(src/'blind-review-packet.jsonl');unmapped=rows(src/'unmapped.jsonl');review=rows(src/'review-only.jsonl');conflicts=rows(src/'multi-topic-review.jsonl')
assert (len(blind),len(unmapped),len(review),len(conflicts))==(180,428,64,4)
blindids={r['question_id'] for r in blind};assert len(blindids)==180
nodes=read(src/'taxonomy.json')['nodes'];nd={n['id']:n for n in nodes}
def paper(q):return scope(q),str(q.get('paper_number')) if scope(q)=='opt.psir' else None
def ng(n):return n['scope'],str(n.get('paper_number')) if n['scope']=='opt.psir' else None
def sha(q):
 return hashlib.sha256(json.dumps({'id':q['id'],'text':q['text'],'paper':q['paper'],'paper_number':q.get('paper_number')},ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()
def question(i):
 q=qs[i];s,p=paper(q)
 return {'question_id':i,'content_sha256':sha(q),'scope':s,'paper_number':p,'year':q.get('year'),'number':q.get('number'),'marks':q.get('marks'),'text':q['text']}
def batches(folder,items,n=20):
 folder.mkdir(parents=True,exist_ok=True)
 for k in range(0,len(items),n):write(folder/f'batch-{k//n+1:03}.jsonl',items[k:k+n])
# Compact taxonomy shared once; no repeated allowed-topic lists per question.
tax=[{k:n.get(k) for k in ('id','label','parent_id','scope','paper_number','level','aliases')} for n in nodes]
bdir=out/'blind';bdir.mkdir();dump(bdir/'taxonomy.json',{'nodes':tax})
blindrows=[question(i) for i in sorted(blindids)]
write(bdir/'blind-review-180.jsonl',blindrows);batches(bdir/'batches',blindrows)
# Separate artifact; blind adjudicator never receives this file or any model predictions.
work=out/'classification';work.mkdir();dump(work/'taxonomy.json',{'nodes':tax})
unmappedids={r['question_id'] for r in unmapped}
reviewby=collections.defaultdict(list)
for r in review:reviewby[r['question_id']].append(r)
conflictby={r['question_id']:r for r in conflicts}
workids=unmappedids|set(reviewby)|set(conflictby)
allids=workids|blindids
ev=collections.defaultdict(list)
for e in rows(P('m06/external-question-evidence.jsonl')):
 if e['question_id'] not in workids:continue
 # Keep only concise heading evidence and source reference, deduped.
 for h in e.get('heading_path',[]):
  if not h or len(h)>150 or h.casefold() in qs[e['question_id']]['text'].casefold():continue
  item={'family':e['family'],'heading':h,'url':e['url'],'match_score':e['match_score']}
  if item not in ev[e['question_id']]:ev[e['question_id']].append(item)
existing=collections.defaultdict(list)
for r in rows(src/'candidate-mappings.jsonl'):
 if r['question_id'] in workids:existing[r['question_id']].append(r['concept_id'])
items=[]
for i in sorted(workids):
 r=question(i)
 r.update({'tasks':([ 'unmapped'] if i in unmappedids else [])+(['review'] if i in reviewby else [])+(['conflict'] if i in conflictby else []),'candidate_topic_ids':sorted(set(existing[i])),'review_topic_ids':sorted({x['concept_id'] for x in reviewby[i]}),'conflicting_topic_ids':conflictby.get(i,{}).get('topics',[]),'external_evidence':ev[i][:24]})
 for c in r['candidate_topic_ids']+r['review_topic_ids']+r['conflicting_topic_ids']:assert c in nd and ng(nd[c])==paper(qs[i])
 items.append(r)
write(work/'work-items.jsonl',items);batches(work/'batches',items)
write(work/'unmapped-428.jsonl',[question(i) for i in sorted(unmappedids)])
write(work/'review-64.jsonl',[{'question_id':r['question_id'],'concept_id':r['concept_id'],'methods':r['methods']} for r in review])
write(work/'conflicts-4.jsonl',conflicts)
write(work/'external-evidence.jsonl',[{'question_id':i,'evidence':ev[i][:24]} for i in sorted(workids)])
prompt="""# CM-M11 external classification — UPSC Study Database
You are a syllabus-based UPSC Mains question classifier, not an answer writer.
Read taxonomy.json once. Process batches sequentially (20 records each). Do not read all-items files as well as batches; they duplicate content. Do not browse the web unless evidence is genuinely needed; external headings are hints, not authoritative gold. Work on original question text. Do not modify input files or code.
HARD RULE: paper first, syllabus second, topic third. Assign only IDs in the exact question scope and PSIR paper_number. No GS4 ethics question in GS1/2/3 even if its setting mentions water, economics, agriculture, geopolitics. No mixing GS papers, Essay, Prelims or different optional papers. Classify what the question examines, not incidental words. Parent topic required; supporting topics only for substantive tested dimensions. Prefer one primary topic. Do not force a narrow mapping when evidence is insufficient.
BLIND MODE: if blind-review-180.jsonl exists, use only this folder's taxonomy and batches; do not access other packets, candidate predictions or external evidence. Independently label all 180; freeze output before comparison.
CLASSIFICATION MODE: if work-items.jsonl exists, use batches, not duplicate files. Review external headings and proposed IDs critically; classify independently. Existing IDs are candidates, not gold. Evaluate each review_topic_id and conflicting_topic_id as accept/reject/uncertain, with a short reason. A legitimate multi-topic question is not necessarily a conflict.
OUTPUT: append one JSON object per question to results.jsonl, UTF-8, no Markdown. Schema:
{"question_id":"exact ID","content_sha256":"exact input hash","scope":"exact input scope","paper_number":null,"primary_topic_id":"allowed topic ID or null","supporting_topic_ids":[],"microtheme_ids":[],"proposed_new_nodes":[{"parent_id":"allowed same-paper topic/subject ID","label":"concise syllabus-aligned label","level":"topic or microtopic","reason":"why existing nodes insufficient"}],"review_decisions":[{"concept_id":"input review/conflict ID","decision":"accept|reject|uncertain","reason":"brief"}],"status":"mapped|needs_review","confidence":"high|medium|low","reason":"one concise sentence"}
Copy paper_number from input (string or null). If proposing a new node, do not invent its permanent ID; use needs_review if no suitable existing primary topic. Existing microtheme IDs must descend from assigned primary/supporting topic. No duplicates. Do not fabricate evidence or claim independent verification. If uncertain, abstain.
After each batch, validate JSON, IDs, hashes, paper scope, and update progress.json (completed_question_ids, last_batch, remaining_count). On resumption, read existing results.jsonl first and skip completed IDs. Keep token use low: no essays, no repeated taxonomy, no full question text in output. At completion produce final_report.md with processed count, abstentions, proposed node count, and review decisions. Return results.jsonl, progress.json, final_report.md. Do not publish or modify repository.
"""
for folder,count in [(bdir,len(blindrows)),(work,len(items))]:
 (folder/'PROMPT.md').write_text(prompt)
 dump(folder/'progress.json',{'completed_question_ids':[],'last_batch':None,'remaining_count':count})
 dump(folder/'inventory.json',{'count':count,'input_run':48597920974,'base_version':m.get('dataset_version'),'base_revision':m['dataset_revision'],'sha256_algorithm':'canonical JSON of id,text,paper,paper_number; sorted keys, compact separators, UTF-8'})
# Control manifest stays separate, no blind predictions distributed.
report={'blind_questions':len(blindrows),'unmapped_questions':len(unmappedids),'review_relationships':len(review),'conflict_questions':len(conflicts),'unique_classification_questions':len(items),'blind_overlap_with_classification':len(blindids&workids),'total_unique_questions':len(allids),'classification_batches':(len(items)+19)//20,'blind_batches':9,'blind_predictions_excluded':True,'scope_validation':'passed'}
dump(out/'report.json',report);print('CM_M11_PACKET',json.dumps(report))
