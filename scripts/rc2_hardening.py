"""RC2 fast hardening against frozen RC1; no changes to canonical questions."""
import collections, hashlib, json, math, pathlib, shutil
R=pathlib.Path('release'); C=pathlib.Path('consumer'); O=pathlib.Path('hardening')
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def rows(p):return [json.loads(l) for l in p.read_text(encoding='utf-8').splitlines() if l.strip()]
def dump(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def lines(p,x):p.write_text(''.join(json.dumps(a,ensure_ascii=False)+'\n' for a in x),encoding='utf-8')
def main():
    O.mkdir(exist_ok=True)
    q={x['id']:x for x in rows(C/'questions.jsonl')}; old={x['id']:x for x in rows(R/'questions.jsonl')}
    assert q.keys()==old.keys() and all({k:v for k,v in x.items() if k!='hierarchy'}==old[i] for i,x in q.items())
    # P0: keep the original legacy contract, not a subtly incompatible renamed taxonomy.
    legacy=O/'legacy';legacy.mkdir(exist_ok=True)
    names=['questions.jsonl','practice-questions.jsonl','scoring-questions.jsonl','concepts.json','concept-links.jsonl','paper-inventory.json','manifest.json','resources.json']
    # Full original artifact is needed because its resources manifest indexes all files.
    for p in R.iterdir():
        if p.is_file():shutil.copy2(p,legacy/p.name)
    for n in names:assert (legacy/n).is_file(),n
    for n,v in read(legacy/'resources.json')['resources'].items():assert hashlib.sha256((legacy/n).read_bytes()).hexdigest()==v['sha256'],n
    for n,flag in [('practice-questions.jsonl','practice_eligible'),('scoring-questions.jsonl','scoring_eligible')]:
        rs=rows(legacy/n);assert {x['id'] for x in rs}=={i for i,x in q.items() if x.get(flag)}
        assert all(x==old[x['id']] for x in rs)
    dump(O/'p0-compatibility.json',{'status':'legacy_contract_preserved','legacy_files':len(list(legacy.iterdir())),'consumer_files':6,'runtime_application_test':'not_run'})
    # P1: conservative co-occurrence candidates; never assert prerequisite or equivalence.
    t=read(C/'taxonomy.json');nodes={x['id']:x for x in t['nodes']}
    by=collections.defaultdict(set)
    for l in rows(C/'question-mappings.jsonl'):
        c=l['concept_id']
        if nodes[c].get('level')=='microtopic':by[l['question_id']].add(c)
    freq=collections.Counter(c for cs in by.values() for c in cs); pairs=collections.defaultdict(list)
    def ancestor(a,b):
        while b:
            if a==b:return True
            b=nodes[b].get('parent_id')
        return False
    import itertools
    for i,cs in by.items():
        for a,b in itertools.combinations(sorted(cs),2):
            if not ancestor(a,b) and not ancestor(b,a):pairs[a,b].append(i)
    edges=[]
    for (a,b),ids in sorted(pairs.items()):
        if len(ids)<3:continue
        years={q[i]['year'] for i in ids}; strength=len(ids)/math.sqrt(freq[a]*freq[b])
        if len(years)<2 or strength<.15:continue
        edges.append({'source':a,'target':b,'type':'cooccurs_with','status':'unreviewed_candidate','support':len(ids),'years':sorted(years),'cosine':round(strength,4),'evidence_question_ids':sorted(ids)})
    lines(O/'p1-graph-candidates.jsonl',edges)
    # Reuse existing rankings for blind review; no model rerun or false accuracy claim.
    rankings={x['question_id']:x for x in rows(R/'b004-semantic-rankings.jsonl')}
    mapped={x['question_id'] for x in rows(C/'question-mappings.jsonl')}
    missing=[{'question_id':i,'paper':x['paper'],'year':x['year'],'semantic':rankings.get(i,{}).get('semantic',[]),'hybrid':rankings.get(i,{}).get('hybrid',[]),'status':'review_only'} for i,x in q.items() if i not in mapped]
    lines(O/'p1-unmapped-candidates.jsonl',missing)
    dump(O/'p1-summary.json',{'candidate_edges':len(edges),'unmapped':len(missing),'unmapped_with_rankings':sum(bool(x['semantic']) for x in missing),'accuracy':'not_established','canonical_links_changed':0})
    # P2: preserve original review evidence, group by stable ID, no speculative corrections.
    review=O/'review';review.mkdir(exist_ok=True)
    counts={}
    for n in ['content-layout-review.jsonl','answer-review.jsonl','hierarchy-review.jsonl']:
        rs=rows(R/n);counts[n]=len(rs);lines(review/n,rs)
    h=read(C/'papers.json');groups=[g for g in h['parents'] if g.get('structure_status') in ('marks_mismatch_review','ambiguous_parts')]
    dump(review/'group-review.json',groups);counts['group-review']=len(groups)
    dump(O/'p2-review-summary.json',{'counts':counts,'automatic_corrections':0,'status':'review_required'})
    print('RC2_HARDENING',json.dumps({'graph_candidates':len(edges),'unmapped':len(missing),'review':counts}))
if __name__=='__main__':main()
