"""Consolidate audited answers, preserve conflicts and create consumer manifests."""
import json,hashlib,collections,pathlib
from build_release import OUT
def write(path,rows):
    path.write_text(''.join(json.dumps(q,ensure_ascii=False,separators=(',',':'))+'\n' for q in rows))
def main():
    src=OUT/'questions.jsonl'
    rows=[json.loads(l) for l in src.open()]
    evidence={q['question_id']:q for q in map(json.loads,(OUT/'independent-match-audit.jsonl').open())}
    numbered=collections.defaultdict(list)
    path=OUT/'numbered-reference-audit.jsonl'
    if path.exists():
        for e in map(json.loads,path.open()):numbered[e['question_id']].append(e)
    counts=collections.Counter();by_paper=collections.defaultdict(collections.Counter)
    for q in rows:
        e=evidence.get(q['id'])
        if e:
            q['independent_answer_evidence']=e
            if e['answer_comparison']=='conflict':
                q['answer_check']='conflict' if e['strict_raw_evidence'] else 'candidate_conflict'
                q['scoring_eligible']=False
            elif e['answer_comparison']=='agreement' and e['strict_raw_evidence'] and q.get('answer_check') not in ('conflict','official'):
                q['answer_check']='cross_source_agrees'
                q['scoring_eligible']=bool(q.get('answer') in ('A','B','C','D') and not q.get('requires_review') and not q.get('image_reference') and not q.get('passage') and not q.get('shared_stem'))
        refs=numbered.get(q['id'],[])
        if refs:
            q['numbered_reference_evidence']=refs
            if any(e['comparison']=='conflict' for e in refs):
                q['answer_check']='conflict' if any(e['comparison']=='conflict' and e['strict_raw_evidence'] for e in refs) else 'candidate_conflict'
                q['scoring_eligible']=False
            elif len(refs)==1 and refs[0]['strict_raw_evidence'] and refs[0]['comparison']=='agreement' and q.get('answer_check') not in ('conflict','candidate_conflict','official'):
                q['answer_check']='cross_source_agrees'
                q['scoring_eligible']=bool(q.get('answer') in ('A','B','C','D') and not q.get('requires_review') and not q.get('image_reference') and not q.get('passage') and not q.get('shared_stem'))
        p=by_paper[q['paper']];p['records']+=1
        if q.get('options'):
            p['answer_present']+=q.get('answer') in ('A','B','C','D')
            p['answer_missing']+=q.get('answer') not in ('A','B','C','D')
            p[q.get('answer_check','unverified')]+=1
            q['practice_eligible']=bool(q.get('answer') in ('A','B','C','D') and q.get('answer_check') not in ('conflict','candidate_conflict') and not q.get('requires_review') and not q.get('image_reference') and not q.get('shared_stem') and not (q['paper']=='prelims-csat' and not q.get('passage') and 'passage' in q['text'].lower()))
            p['practice_eligible']+=q['practice_eligible']
        else:q['practice_eligible']=False
        p['scoring_eligible']+=bool(q.get('scoring_eligible'))
        if q.get('answer_check'):counts[q['answer_check']]+=1
        counts['scoring_eligible']+=bool(q.get('scoring_eligible'))
    write(src,rows)
    write(OUT/'practice-questions.jsonl',[q for q in rows if q.get('practice_eligible')])
    (OUT/'paper-inventory.json').write_text(json.dumps(by_paper,indent=2)+'\n')
    print('PAPER_INVENTORY',json.dumps(by_paper))
    write(OUT/'scoring-questions.jsonl',[q for q in rows if q.get('scoring_eligible')])
    write(OUT/'answer-review.jsonl',[{'question_id':q['id'],'paper':q['paper'],'year':q['year'],'status':q.get('answer_check'),'evidence':q.get('independent_answer_evidence')} for q in rows if q.get('answer_check') in ('conflict','candidate_conflict')])
    manifest=json.loads((OUT/'manifest.json').read_text())
    manifest.update(sha256=hashlib.sha256(src.read_bytes()).hexdigest(),answer_reconciliation=dict(counts),status='integration_candidate',capf_staged=json.loads((OUT/'capf-coverage.json').read_text())['count'])
    manifest['limitations']=['CAPF staged separately; public redistribution and official question verification pending','literature and language papers deferred','cross-source agreement is not official verification','automated microtopic mappings require review','underlying content rights require review before public redistribution']
    (OUT/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    print('CONSOLIDATED_ANSWER_COUNTS',json.dumps(dict(counts)))
def index():
    files={}
    for p in sorted(OUT.iterdir()):
        if p.is_file() and p.name!='resources.json':
            files[p.name]={'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
    (OUT/'resources.json').write_text(json.dumps({'status':'integration_candidate','resources':files},indent=2)+'\n')
if __name__=='__main__':
    main();index()
