"""Rank GS microtopics with a pretrained sentence encoder; never mark inferred links verified."""
import collections,json,os
from build_release import ROOT,OUT
from map_concepts import N,T,root_of,CROSSWALK
def main():
    import numpy as np
    from sentence_transformers import SentenceTransformer
    model_name='sentence-transformers/all-MiniLM-L6-v2'
    model=SentenceTransformer(model_name,device='cpu')
    nodes=[n for n in N.values() if n.get('level')=='microtopic']
    def description(n):
        path=[n['label']];p=n['parent_id']
        while p:
            path.append(N[p]['label']);p=N[p]['parent_id']
        return ' > '.join(reversed(path))+'. '+', '.join(n['aliases'][:12])
    enc=model.encode([description(n) for n in nodes],normalize_embeddings=True,batch_size=64,show_progress_bar=False)
    hints_file=ROOT/'reference-mapping-hints.tmp.json'
    hints={x['question_id']:x for x in json.loads(hints_file.read_text())} if hints_file.exists() else {}
    numbered_file=ROOT/'numbered-mapping-hints.tmp.json'
    if numbered_file.exists():
        for h in json.loads(numbered_file.read_text()):
            old=hints.get(h['question_id'],{})
            hints[h['question_id']]={'topic':old.get('topic','')+'; '+h.get('topic',''),'tags':old.get('tags',''),'subject':old.get('subject','') or h.get('subject','')}
    existing=[json.loads(l) for l in (OUT/'concept-links.jsonl').open()]
    linked=collections.defaultdict(set)
    for l in existing:linked[l['question_id']].add(l['concept_id'])
    rows=[q for q in map(json.loads,(OUT/'questions.jsonl').open()) if q['paper']=='prelims-gs1']
    queries=[]
    for q in rows:
        h=hints.get(q['id'],{})
        tags=q.get('topics') or []
        queries.append('Subject and topic: '+ ' > '.join(tags)+'. '+q['text'][:1500]+ ('; reference concepts: '+h.get('topic','')+'; '+h.get('tags','')[:500] if h else ''))
    vec=model.encode(queries,normalize_embeddings=True,batch_size=64,show_progress_bar=False)
    ranked=[];new=[];review=[];stats=collections.Counter()
    for q,v in zip(rows,vec):
        tags=q.get('topics') or []
        cw=CROSSWALK.get((q['paper'],tags[0] if tags else '',tags[1] if len(tags)>1 else ''),[])
        root=root_of(cw[0]) if cw else None
        scores=enc@v
        eligible=[i for i,n in enumerate(nodes) if not root or root_of(n['id'])==root]
        if not eligible:eligible=list(range(len(nodes)))
        order=sorted(eligible,key=lambda i:float(scores[i]),reverse=True)[:5]
        if not order:continue
        candidates=[{'concept_id':nodes[i]['id'],'similarity':round(float(scores[i]),5)} for i in order]
        had=any(N[i].get('level')=='microtopic' for i in linked[q['id']])
        best=candidates[0];margin=best['similarity']-(candidates[1]['similarity'] if len(candidates)>1 else 0)
        # Heuristic retrieval thresholds, not calibrated probabilities.
        accepted=not had and best['similarity']>=.42 and margin>=.035
        ranked.append({'question_id':q['id'],'model':model_name,'candidates':candidates,'had_microtopic':had,'accepted_candidate':accepted,'reference_hint_used':q['id'] in hints})
        stats['ranked']+=1
        if had:stats['existing_microtopic']+=1
        elif accepted:
            new.append({'question_id':q['id'],'concept_id':best['concept_id'],'method':'semantic_retrieval','status':'candidate','evidence':'subject-constrained sentence similarity','similarity':best['similarity'],'taxonomy_version':T['version']})
            stats['added_candidate']+=1
        else:
            review.append({'question_id':q['id'],'year':q['year'],'topics':tags,'reason':'semantic_candidates_need_review','candidates':candidates})
            stats['unresolved']+=1
    # Separate ranked suggestions from selected links. Preserve previous links.
    (OUT/'semantic-microtopic-candidates.jsonl').write_text(''.join(json.dumps(x)+'\n' for x in ranked))
    (OUT/'concept-links.jsonl').write_text(''.join(json.dumps(x)+'\n' for x in existing+new))
    (OUT/'semantic-microtopic-links.jsonl').write_text(''.join(json.dumps(x)+'\n' for x in new))
    (OUT/'gs-semantic-review.jsonl').write_text(''.join(json.dumps(x)+'\n' for x in review))
    stats['selected_microtopic_coverage']=stats['existing_microtopic']+stats['added_candidate']
    stats['total']=len(rows)
    (OUT/'semantic-mapping-summary.json').write_text(json.dumps({'model':model_name,'status':'unreviewed_candidate_retrieval','counts':dict(stats)},indent=2)+'\n')
    print('SEMANTIC_MAPPING_SUMMARY',json.dumps(dict(stats)))
if __name__=='__main__':main()
