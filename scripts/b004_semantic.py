"""Subject/paper-constrained retrieval. No source labels in query; scores are not probabilities."""
import collections,json,os
import numpy as np
from sentence_transformers import SentenceTransformer
from b004_map import ROOT,rows,write,lines,scope,prepare,rank,select
OUT=ROOT/'release'
MODEL='sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2'
def eligible(q,n):
    return scope(q) in n.get('scopes',[]) and (not n.get('paper_number') or str(q.get('paper_number'))==str(n['paper_number'])) and n.get('level') in ('topic','microtopic')
def query(q):
    return q['text']+'\n'+str(q.get('shared_stem') or q.get('passage') or '')
def main():
    data=json.loads((OUT/'b004-concepts.json').read_text());nodes={n['id']:n for n in data['nodes']}
    qs=rows(OUT/'questions.jsonl');gold=json.loads((ROOT/'taxonomy/b004-benchmark.json').read_text())
    fixtures=[dict(x['question'],benchmark_index=i) for i,x in enumerate(gold)]
    model=SentenceTransformer(MODEL,device='cpu');model.max_seq_length=256
    scoped=collections.defaultdict(list)
    for n in nodes.values():
        if n.get('level') in ('topic','microtopic'):
            for s in n.get('scopes',[]):scoped[s].append(n)
    existing=collections.defaultdict(set)
    for l in rows(OUT/'concept-links.jsonl')+rows(OUT/'b004-links.jsonl'):
        if nodes[l['concept_id']].get('level') in ('topic','microtopic'):existing[l['question_id']].add(l['concept_id'])
    grouped=collections.defaultdict(list)
    for q in qs+fixtures:grouped[(scope(q),str(q.get('paper_number')))].append(q)
    rankings=[];selected=[];bench=[];stats=collections.defaultdict(collections.Counter)
    for (s,p),group in sorted(grouped.items()):
        ns=[n for n in scoped[s] if eligible(group[0],n)]
        if not ns:continue
        def description(n):
            parent=nodes.get(n['parent_id'],{})
            return n['label']+'; '+parent.get('label','')+'; '+', '.join(n.get('aliases',[])[:8])
        enc=model.encode([description(n) for n in ns],normalize_embeddings=True,batch_size=64,show_progress_bar=False)
        prepared=prepare([n for n in ns if n['level']=='microtopic'])
        for start in range(0,len(group),128):
            batch=group[start:start+128]
            vectors=model.encode([query(q) for q in batch],normalize_embeddings=True,batch_size=32,show_progress_bar=False)
            scores=vectors@enc.T
            for q,score in zip(batch,scores):
                sem=list(np.argsort(-score,kind='stable')[:10])
                lexical=rank(dict(q,topics=[]),prepared)
                lexids=[x[0]['id'] for x in lexical[:10]]
                # Reciprocal rank fusion: deterministic, equal rank weight, no score-scale mixing.
                rr=collections.Counter()
                for order in ([ns[i]['id'] for i in sem],lexids):
                    for j,cid in enumerate(order,1):rr[cid]+=1/(60+j)
                order=sorted(rr,key=lambda cid:(-rr[cid],cid))[:5]
                lookup={ns[i]['id']:float(score[i]) for i in sem}
                best=order[0] if order else None
                # Only agreement between methods may add a link, and only if no existing topic link.
                agreement=bool(best and best==ns[sem[0]]['id'] and best in lexids[:3] and lookup[best]>=.50 and (len(sem)==1 or score[sem[0]]-score[sem[1]]>=.025))
                rec={'question_id':q['id'],'scope':s,'semantic':[{'concept_id':ns[i]['id'],'similarity':round(float(score[i]),5)} for i in sem[:5]],'lexical':lexids[:5],'hybrid':order,'agreement':agreement}
                if 'benchmark_index' in q:
                    rec['benchmark_index']=q['benchmark_index'];rec['lexical_selected']=[l['concept_id'] for l in select(q,lexical)]
                    bench.append(rec);continue
                rankings.append(rec);stats[s]['ranked']+=1
                if agreement and not existing[q['id']]:
                    assert eligible(q,nodes[best])
                    selected.append({'question_id':q['id'],'concept_id':best,'method':'b004_semantic_agreement','status':'candidate','evidence':'stem-only semantic/lexical agreement','similarity':lookup[best],'taxonomy_version':data['version']})
                    stats[s]['added']+=1
        print('SEMANTIC_SCOPE',s,p,len(group),flush=True)
    lines(OUT/'b004-semantic-rankings.jsonl',rankings);lines(OUT/'b004-semantic-links.jsonl',selected);lines(OUT/'b004-benchmark-predictions.jsonl',bench)
    report={'model':MODEL,'model_revision':getattr(model[0].auto_model.config,'_commit_hash',None),'by_scope':{k:dict(v) for k,v in stats.items()},'ranked':len(rankings),'added':len(selected),'status':'unreviewed_candidates'}
    write(OUT/'b004-semantic-summary.json',report);print('B004_SEMANTIC',json.dumps(report))
if __name__=='__main__':main()
