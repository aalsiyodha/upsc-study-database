"""Frozen authored challenge set, not independent human gold or population accuracy."""
import json,collections
from b004_map import ROOT,rows,write,norm,lines
OUT=ROOT/'release'
def main():
    gold=json.loads((ROOT/'taxonomy/b004-benchmark.json').read_text())
    nodes={n['id']:n for n in json.loads((OUT/'b004-concepts.json').read_text())['nodes']}
    predictions={r['benchmark_index']:r for r in rows(OUT/'b004-benchmark-predictions.jsonl')}
    metrics=collections.defaultdict(collections.Counter);details=[]
    for i,g in enumerate(gold):
        expected=g['expected_label'];p=predictions.get(i,{})
        # Expected labels authored separately from retrieval; no source heading or upstream tags.
        candidates=[n['id'] for n in nodes.values() if g['scope'] in n.get('scopes',[]) and norm(n['label'])==norm(expected or '') and (not n.get('paper_number') or str(n['paper_number'])==str(g['question'].get('paper_number')))]
        if expected and not candidates:
            details.append({'index':i,'status':'taxonomy_gap','expected':expected});continue
        for method in ('lexical','semantic','hybrid'):
            ids=p.get(method,[])
            if method=='semantic':ids=[x['concept_id'] for x in ids]
            c=metrics[method]
            if expected:
                c['positive']+=1;c['hit_at_1']+=bool(ids and ids[0] in candidates);c['hit_at_5']+=bool(set(ids)&set(candidates))
            else:
                c['negative']+=1
                accepted=bool(p.get('lexical_selected')) if method=='lexical' else bool(p.get('agreement')) if method=='hybrid' else bool(p.get('semantic') and p['semantic'][0]['similarity']>=.50)
                c['false_accept']+=accepted
        details.append({'index':i,'expected':expected,'eligible_ids':candidates,'prediction':p})
    report={'status':'authored_challenge_not_independent_human_gold','fixtures':len(gold),'taxonomy_gaps':sum(x.get('status')=='taxonomy_gap' for x in details),'metrics':{k:dict(v) for k,v in metrics.items()},'limitations':['Small constructed challenge set, not representative corpus accuracy','No human adjudication; independent annotators still required','Negative acceptance policies differ by method']}
    write(OUT/'b004-benchmark-summary.json',report);write(OUT/'b004-benchmark-details.json',details)
    # Export blind annotation queue: deterministic year/subject stratified sample, no predictions.
    strata=collections.defaultdict(list)
    import hashlib
    for q in rows(OUT/'questions.jsonl'):
        from b004_map import scope
        strata[scope(q)].append(q)
    queue=[]
    for s,qs in sorted(strata.items()):
        for q in sorted(qs,key=lambda q:hashlib.sha256(('b004-blind-v1'+q['id']).encode()).hexdigest())[:12]:
            queue.append({'question_id':q['id'],'scope':s,'paper_number':q.get('paper_number'),'year':q['year'],'text':q['text'],'shared_stem':q.get('shared_stem'),'passage':q.get('passage'),'annotator_a':None,'annotator_b':None,'adjudicated_concepts':None})
    lines(OUT/'b004-blind-annotation-queue.jsonl',queue);print('B004_BENCHMARK',json.dumps(report),'BLIND_QUEUE',len(queue))
if __name__=='__main__':main()
