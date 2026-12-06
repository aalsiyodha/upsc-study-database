"""Cross-language retrieval on all cards in each year; abstain on ambiguity.
Scores are heuristic candidates, not calibrated probabilities."""
import collections,itertools,re
def verify_parallel(pairs):
    import numpy as np
    from sentence_transformers import SentenceTransformer
    from b004_hindi_html import enkey
    groups=collections.defaultdict(list);out=[];review=[]
    for p in pairs:
        if p.get('source_method')=='parallel_number_candidate':groups[p['year']].append(p)
        else:out.append(p)
    if not groups:return out,review
    model=SentenceTransformer('sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2',revision='e8f8c211226b894fcb81acc59f3b34ba3efd5f42',device='cpu')
    model.max_seq_length=128
    def embed(xs):return model.encode(xs,batch_size=64,normalize_embeddings=True,show_progress_bar=False)
    for year,rs in sorted(groups.items()):
        # Compare content across the entire shared-number pool, including shifted booklet sequences.
        # Full options complement stem similarity; no number bonus.
        en=embed([p['en'] for p in rs]);hi=embed([p['hi'] for p in rs])
        eo=embed([o for p in rs for o in p['eo']]).reshape(len(rs),4,-1)
        ho=embed([o for p in rs for o in p['ho']]).reshape(len(rs),4,-1)
        stem=en@hi.T
        perms=list(itertools.permutations(range(4)))
        score=np.full(stem.shape,-1.,dtype=float); evidence={}
        for i in range(len(rs)):
            for j in np.argsort(-stem[i])[:12]:
                mat=eo[i]@ho[j].T
                rank=sorted([(float(np.mean([mat[k,p[k]] for k in range(4)])),p) for p in perms],reverse=True)
                avg,perm=rank[0];gap=avg-rank[1][0];floor=min(float(mat[k,perm[k]]) for k in range(4))
                score[i,j]=.7*float(stem[i,j])+.3*avg
                evidence[i,j]=(perm,avg,gap,floor)
        accepted=0
        for i,p in enumerate(rs):
            order=np.argsort(-score[i]);j=int(order[0]);v=float(score[i,j]);margin=v-float(score[i,order[1]]) if len(rs)>1 else 0.
            reverse=np.argsort(-score[:,j]);rm=v-float(score[reverse[1],j]) if len(rs)>1 else 0.
            perm,avg,gap,floor=evidence[i,j]
            # Exact invariant options (numbers, Latin names) can support unique permutation.
            a=[enkey(x) for x in p['eo']];b=[enkey(x) for x in rs[j]['ho']]
            invariant=len(set(a))==4 and set(a)==set(b)
            if invariant:perm=tuple(b.index(x) for x in a);gap=1.;floor=1.
            # Preserve numeric tokens when present; don't confuse otherwise identical years/quantities.
            digits=lambda s:sorted(re.findall(r'\d+',s))
            numeric_ok=digits(p['en'])==digits(rs[j]['hi'])
            ev={'method':'multilingual_mutual_nearest_stem_and_option_permutation','stem_cosine':round(float(stem[i,j]),4),'option_mean':round(avg,4),'option_min':round(floor,4),'option_margin':round(gap,4),'forward_margin':round(margin,4),'reverse_margin':round(rm,4),'english_number':p['source_number'],'hindi_number':rs[j]['source_number'],'option_permutation':list(perm),'numeric_consistent':numeric_ok}
            if int(reverse[0])==i and stem[i,j]>=.65 and margin>=.045 and rm>=.045 and floor>=.42 and gap>=.035 and numeric_ok:
                out.append(dict(p,hi=rs[j]['hi'],ho=[rs[j]['ho'][k] for k in perm],bilingual_evidence=ev));accepted+=1
            else:review.append({'year':year,'source_number':p['source_number'],'reason':'bilingual_semantic_ambiguity','english_text':p['en'],'hindi_text':rs[j]['hi'],'english_options':p['eo'],'hindi_options':rs[j]['ho'],'evidence':ev})
        print('BILINGUAL_YEAR',year,'pool',len(rs),'accepted_candidates',accepted,flush=True)
    return out,review
