"""Offline hybrid question retrieval. Candidate relationships, never verified pedagogy."""
import collections,hashlib,json,os,re
from build_release import OUT,norm
from map_concepts import N,T,root_of,tokens,STOP
MODEL='sentence-transformers/all-MiniLM-L6-v2'
def read(p):return [json.loads(l) for l in p.open()]
def write(p,x):p.write_text(json.dumps(x,ensure_ascii=False,separators=(',',':'))+'\n')
def duplicate(a,b):
    if norm(a['text'])==norm(b['text']):return True
    x=tokens(a['text'])-STOP;y=tokens(b['text'])-STOP
    return len(x&y)>=8 and len(x&y)/max(1,len(x|y))>=.9
def main():
    import numpy as np
    from sentence_transformers import SentenceTransformer
    rows=[q for q in read(OUT/'questions.jsonl') if q['paper']=='prelims-gs1' and q.get('options')]
    capf=OUT/'capf-candidate.jsonl'
    staged=read(capf) if capf.exists() else []
    model=SentenceTransformer(MODEL,device='cpu')
    concepts=[n for n in N.values() if n.get('level')=='microtopic']
    def label(n):
        path=[n['label']];p=n['parent_id']
        while p:path.append(N[p]['label']);p=N[p]['parent_id']
        return ' > '.join(reversed(path))+'. '+', '.join(n['aliases'][:12])
    enc=model.encode([label(n) for n in concepts],normalize_embeddings=True,batch_size=64)
    allrows=rows+staged
    vec=model.encode([q['text'] for q in allrows],normalize_embeddings=True,batch_size=64)
    links=collections.defaultdict(set)
    for l in read(OUT/'concept-links.jsonl'):
        if N[l['concept_id']].get('level')=='microtopic':links[l['question_id']].add(l['concept_id'])
    capf_links=[];extra=[];review=[]
    for q,v in zip(allrows,vec):
        scores=enc@v
        if links[q['id']]:continue
        order=np.argsort(-scores,kind='stable')[:5]
        candidates=[{'concept_id':concepts[i]['id'],'similarity':round(float(scores[i]),5)} for i in order]
        # Independent stem-only retrieval, agreement with existing ranked candidates or explicit lexical evidence.
        a=candidates[0];margin=a['similarity']-candidates[1]['similarity']
        n=N[a['concept_id']];words=tokens(n['label'])-STOP;stem=tokens(q['text'])-STOP
        explicit=bool(len(words)>=2 and words<=stem)
        accepted=a['similarity']>=.45 and margin>=.045 and explicit
        if accepted:
            l={'question_id':q['id'],'concept_id':a['concept_id'],'method':'stem_semantic_lexical_agreement','status':'candidate','similarity':a['similarity'],'taxonomy_version':T['version'],'evidence':'stem label overlap and semantic margin'}
            links[q['id']].add(a['concept_id'])
            (capf_links if q['paper']=='capf-paper1' else extra).append(l)
        review.append({'question_id':q['id'],'paper':q['paper'],'candidates':candidates,'accepted':accepted})
    with (OUT/'concept-links.jsonl').open('a') as f:
        for l in extra:f.write(json.dumps(l)+'\n')
    write(OUT/'microtopic-extension-summary.json',{'status':'candidate','gs_added':len(extra),'gs_mapped':sum(bool(links[q['id']]) for q in rows),'gs_total':len(rows),'capf_mapped':len(capf_links),'capf_total':len(staged)})
    # CAPF review stays outside core consumer export.
    private=OUT.parent/'capf-review';private.mkdir(exist_ok=True)
    write(private/'microtopic-candidates.json',[x for x in review if x['paper']=='capf-paper1'])
    write(OUT/'microtopic-extension-review.json',[x for x in review if x['paper']=='prelims-gs1'])
    def graph(qs,vs):
        output={};cross=0
        for i,q in enumerate(qs):
            sim=vs@vs[i];order=np.argsort(-sim,kind='stable')[:min(150,len(qs))]
            edges=[]
            for j in order:
                b=qs[j]
                if i==j or duplicate(q,b) or float(sim[j])<.35:continue
                shared=sorted(links[q['id']]&links[b['id']])
                score=min(1,max(0,.85*float(sim[j])+.15*bool(shared)))
                edges.append({'question_id':b['id'],'score':round(score,5),'semantic_similarity':round(float(sim[j]),5),'shared_concepts':shared,'duplicate':False})
            edges.sort(key=lambda e:(-e['score'],e['question_id']))
            output[q['id']]=edges[:20]
            cross+=sum(qs[i]['paper']!=paper_by_id[e['question_id']] for e in edges[:20])
        return output,cross
    paper_by_id={q['id']:q['paper'] for q in allrows}
    revision=os.environ.get('GITHUB_SHA','local')
    result,cross=graph(rows,vec[:len(rows)])
    write(OUT/'question-relationships.json',{'schema_version':1,'dataset_revision':revision,'corpus_sha256':hashlib.sha256((OUT/'questions.jsonl').read_bytes()).hexdigest(),'model':MODEL,'status':'unreviewed_candidate','relationships':result})
    if staged:
        mixed,cross=graph(allrows,vec)
        write(private/'question-relationships.json',{'schema_version':1,'dataset_revision':revision,'status':'restricted_review_candidate','relationships':mixed})
    stats={'gs_questions':len(rows),'gs_with_neighbors':sum(bool(v) for v in result.values()),'gs_edges':sum(map(len,result.values())),'cross_exam_review_edges':cross,'capf_review_questions':len(staged),'microtopic_added':len(extra)}
    write(OUT/'relationship-summary.json',stats);print('RELATIONSHIP_SUMMARY',json.dumps(stats))
if __name__=='__main__':main()
