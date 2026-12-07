"""V6 full-pool bilingual retrieval. No question-number assumption."""
import collections,itertools
from b004_hindi_match import key,nums,option_perm,ordered_options,code,statement_norm
def verify_parallel(pairs):
    import numpy as np
    from sentence_transformers import SentenceTransformer
    groups=collections.defaultdict(lambda:[[],[]]);out=[];review=[]
    for p in pairs:
        m=p.get('source_method')
        if m in ('english_card','hindi_card'):groups[p['year']][int(m=='hindi_card')].append(p)
        else:out.append(p)
    model=SentenceTransformer('sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2',revision='e8f8c211226b894fcb81acc59f3b34ba3efd5f42',device='cpu')
    model.max_seq_length=256
    def embed(xs):return model.encode(xs,batch_size=32,normalize_embeddings=True,show_progress_bar=False)
    perms=np.array(list(itertools.permutations(range(4))))
    for year,(es,hs) in sorted(groups.items()):
        if not es or not hs:continue
        en=embed([p['en'] for p in es]);hi=embed([p['hi'] for p in hs])
        eo=embed([o for p in es for o in p['eo']]).reshape(len(es),4,-1)
        ho=embed([o for p in hs for o in p['ho']]).reshape(len(hs),4,-1)
        stem=en@hi.T;score=np.full(stem.shape,-1.);evidence={}
        # Full dense pair scoring, including reverse competitors and all option permutations.
        for i,p in enumerate(es):
            for j,h in enumerate(hs):
                mat=eo[i]@ho[j].T
                det=option_perm(p['eo'],h['ho'])
                if det:
                    perm,method=det;avg=floor=gap=1.
                else:
                    # Do not allow contradictory recognized answer codes to be mapped by embeddings.
                    a=list(map(code,p['eo']));b=list(map(code,h['ho']))
                    v=mat[np.arange(4)[None,:],perms]
                    for k,row in enumerate(perms):
                        if any(a[l] is not None and b[row[l]] is not None and a[l]!=b[row[l]] for l in range(4)):v[k,:]=-2
                    means=v.mean(axis=1);order=np.argsort(-means);k=order[0]
                    perm=tuple(map(int,perms[k]));avg=float(means[k]);floor=float(v[k].min());gap=avg-float(means[order[1]]);method='semantic_permutation'
                score[i,j]=.7*float(stem[i,j])+.3*avg
                evidence[i,j]=(perm,method,avg,floor,gap)
        accepted=0
        for i,p in enumerate(es):
            order=np.argsort(-score[i]);j=int(order[0]);h=hs[j];v=float(score[i,j]);rev=np.argsort(-score[:,j])
            fm=v-float(score[i,order[1]]) if len(hs)>1 else 0.
            rm=v-float(score[rev[1],j]) if len(es)>1 else 0.
            perm,method,avg,floor,gap=evidence[i,j]
            numeric=nums(statement_norm(p['en']))==nums(statement_norm(h['hi']))
            ev={'method':'full_pool_mutual_nearest_v6_1','option_method':method,'stem_cosine':round(float(stem[i,j]),4),'option_mean':round(avg,4),'option_min':round(floor,4),'option_margin':round(gap,4),'forward_margin':round(fm,4),'reverse_margin':round(rm,4),'english_number':p['source_number'],'hindi_number':h['source_number'],'option_permutation':list(perm),'numeric_consistent':numeric}
            # No option reordering. Same source number is corroboration, never sufficient alone.
            identity=tuple(perm)==(0,1,2,3)
            strict=int(rev[0])==i and stem[i,j]>=.65 and fm>=.045 and rm>=.045 and floor>=.42 and gap>=.035 and numeric and identity
            corroborated=int(rev[0])==i and p['source_number']==h['source_number'] and stem[i,j]>=.72 and fm>=.045 and rm>=.045 and floor>=.48 and avg>=.60 and numeric and identity
            ev['same_source_number']=p['source_number']==h['source_number']
            ev['acceptance_path']='strict' if strict else 'parallel_number_corroborated' if corroborated else 'rejected'
            if strict or corroborated:
                out.append(dict(p,hi=h['hi'],ho=h['ho'],hindi_links=h['hindi_links'],bilingual_evidence=ev));accepted+=1
            else:review.append({'year':year,'reason':'bilingual_semantic_ambiguity','english_text':p['en'],'hindi_text':h['hi'],'english_options':p['eo'],'hindi_options':h['ho'],'evidence':ev})
        print('BILINGUAL_V6_YEAR',year,'english',len(es),'hindi',len(hs),'accepted',accepted,flush=True)
    return out,review
