"""Research-only comparison of hierarchical retrieval and NLI. Never auto-promote labels."""
import json,collections,hashlib,re,os
import numpy as np
from build_release import OUT,ROOT,get,norm
from map_concepts import N,T,root_of,tokens,STOP
from sentence_transformers import SentenceTransformer
from transformers import pipeline
def main():
    rows=[q for q in map(json.loads,(OUT/'questions.jsonl').open()) if q['paper']=='prelims-gs1']
    links=collections.defaultdict(set)
    for l in map(json.loads,(OUT/'concept-links.jsonl').open()):
        if N[l['concept_id']].get('level')=='microtopic':links[l['question_id']].add(l['concept_id'])
    nodes=list(N.values());ids=[n['id'] for n in nodes];pos={k:i for i,k in enumerate(ids)}
    leaf=[i for i,n in enumerate(nodes) if n.get('level')=='microtopic']
    def label(n):
        path=[n['label']];p=n['parent_id']
        while p:path.append(N[p]['label']);p=N[p]['parent_id']
        return ' > '.join(reversed(path))+'. '+', '.join(n['aliases'][:12])
    model=SentenceTransformer('sentence-transformers/all-MiniLM-L6-v2',device='cpu')
    labels=[label(n) for n in nodes]
    v=model.encode([q['text'] for q in rows],normalize_embeddings=True,batch_size=64)
    e=model.encode(labels,normalize_embeddings=True,batch_size=64)
    scores=v@e.T
    # Corpus-relative relevance thresholds, not upstream Gumbel implementation.
    threshold=np.quantile(scores,.95,axis=0)
    adjusted=scores-threshold
    prop=scores.copy()
    for i in sorted(range(len(nodes)),key=lambda i:len(label(nodes[i]).split(' > ')),reverse=True):
        p=nodes[i]['parent_id']
        if p:
            j=pos[p];prop[:,j]=np.maximum(prop[:,j],np.where(adjusted[:,i]>=0,prop[:,i],-1))
    hierarchy=adjusted.copy()
    for i in leaf:
        p=nodes[i]['parent_id']
        if p:hierarchy[:,i]+=.2*prop[:,pos[p]]
    # Multi-view retrieval: full stem and meaningful segments. Distractor options omitted.
    segments=[];owners=[]
    for i,q in enumerate(rows):
        for s in re.split(r'\n|(?<=[.!?])\s+',q['text']):
            if len(s.split())>=5:segments.append(s);owners.append(i)
    multi=scores.copy()
    if segments:
        sv=model.encode(segments,normalize_embeddings=True,batch_size=64)
        for i,s in zip(owners,sv@e.T):multi[i]=np.maximum(multi[i],.65*s+.35*scores[i])
    ledger={};ledger_status='unavailable';source_hash=None
    try:
        raw=get('https://raw.githubusercontent.com/abhinandan45pcs/microtheme_upsc/main/index.html')
        source_hash=hashlib.sha256(raw).hexdigest()
        text=raw.decode();start=text.index('const PRELIMS_DATA =')+len('const PRELIMS_DATA =')
        data,_=json.JSONDecoder().raw_decode(text[start:].lstrip())
        index=collections.defaultdict(set)
        for subject,qs in data['questions_by_subject'].items():
            for q in qs:index[(str(q['year']),norm(q['question']))].add((subject,q['microtheme']))
        # Exact same-year stem; only unambiguous reference labels.
        matches={q['id']:next(iter(index[(str(q['year']),norm(q['text']))])) for q in rows if len(index[(str(q['year']),norm(q['text']))])==1}
        pairs=sorted(set(matches.values()))
        if pairs:
            lv=model.encode([s+' > '+m for s,m in pairs],normalize_embeddings=True)
            ls=lv@e[leaf].T
            cross={}
            for pair,sc in zip(pairs,ls):
                order=np.argsort(-sc)[:2]
                if sc[order[0]]>=.50 and sc[order[0]]-sc[order[1]]>=.06:cross[pair]=ids[leaf[order[0]]]
            ledger={k:cross[x] for k,x in matches.items() if x in cross}
        ledger_status='exact_stem_reference_candidate'
        print('REFERENCE_COUNTS',len(matches),len(ledger))
    except Exception as ex:print('REFERENCE_UNAVAILABLE',type(ex).__name__,str(ex)[:150])
    # NLI validation only on unresolved questions, plus deterministic holdout sample.
    rng=np.random.default_rng(42)
    unresolved=[i for i,q in enumerate(rows) if not links[q['id']]]
    known=[i for i,q in enumerate(rows) if links[q['id']]]
    sample=sorted(set(unresolved+list(rng.choice(known,min(150,len(known)),replace=False))))
    dest=ROOT/'microtopic-experiment';dest.mkdir(exist_ok=True)
    (dest/'preflight.json').write_text(json.dumps({'rows':len(rows),'nodes':len(nodes),'microtopics':len(leaf),'sample':len(sample),'unresolved':len(unresolved),'reference_status':ledger_status}))
    print('NLI_PREFLIGHT',len(sample),flush=True)
    nli=pipeline('zero-shot-classification',model='cross-encoder/nli-deberta-v3-small',device=-1)
    report=[];stats=collections.defaultdict(collections.Counter)
    for i in sample:
        q=rows[i];ranks={}
        for name,mat in [('baseline',scores),('hierarchy',hierarchy),('multiview',multi)]:
            order=sorted(leaf,key=lambda j:float(mat[i,j]),reverse=True)[:5]
            ranks[name]=[ids[j] for j in order]
        candidates=list(dict.fromkeys(ranks['hierarchy'][:3]+ranks['multiview'][:3]))
        names={label(N[k]):k for k in candidates}
        result=nli(q['text'],list(names),hypothesis_template='Answering this exam question requires knowledge of {}.',multi_label=True)
        nr=[names[x] for x in result['labels']]
        ranks['nli']=nr
        conf=float(result['scores'][0]);margin=conf-float(result['scores'][1]) if len(nr)>1 else conf
        chosen=nr[0] if conf>=.8 and margin>=.1 and nr[0] in ranks['hierarchy'][:3] and nr[0] in ranks['multiview'][:3] else None
        gold=links[q['id']]
        external=ledger.get(q['id'])
        for name,rank in ranks.items():
            s=stats[name]
            if gold:s['existing_proxy_n']+=1;s['existing_proxy_top1']+=int(rank[0] in gold);s['existing_proxy_top5']+=int(bool(gold.intersection(rank[:5])))
            if external:s['external_proxy_n']+=1;s['external_proxy_top1']+=int(rank[0]==external);s['external_proxy_top5']+=int(external in rank[:5])
        report.append({'question_id':q['id'],'ranks':ranks,'nli_score':conf,'nli_margin':margin,'proposed_candidate':chosen,'previously_unmapped':not bool(gold)})
        if len(report)%25==0:
            (dest/'checkpoint.jsonl').write_text(''.join(json.dumps(x)+'\n' for x in report))
            print('PROGRESS',len(report),len(sample),flush=True)
    # Do not export the external source labels or text; aggregate reference agreement only.
    summary={'status':'research_only_not_gold_validated','total':len(rows),'unresolved':len(unresolved),'evaluated':len(report),'proposed_new':sum(x['previously_unmapped'] and bool(x['proposed_candidate']) for x in report),'reference_status':ledger_status,'reference_sha256':source_hash,'metrics':{k:dict(v) for k,v in stats.items()}}
    dest=ROOT/'microtopic-experiment';dest.mkdir(exist_ok=True)
    (dest/'summary.json').write_text(json.dumps(summary,indent=2))
    (dest/'candidates.jsonl').write_text(''.join(json.dumps(x)+'\n' for x in report))
    print('MICROTOPIC_EXPERIMENT',json.dumps(summary))
if __name__=='__main__':main()
