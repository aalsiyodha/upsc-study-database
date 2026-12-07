"""C003 independent structural audit of C002 against C001; C004 candidate readiness."""
import argparse, collections, hashlib, json, pathlib, time
def load(p): return json.loads(p.read_text(encoding='utf-8'))
def rows(p): return [json.loads(l) for l in p.read_text(encoding='utf-8').splitlines() if l.strip()]
def check(ok,msg):
    if not ok: raise ValueError(msg)
def index(rs,key):
    d={r[key]:r for r in rs};check(len(d)==len(rs),'duplicate '+key);return d
def write(p,x): p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def audit(src,dst,out):
    out.mkdir(parents=True,exist_ok=True)
    start=time.perf_counter()
    m=load(dst/'manifest.json'); expected={'questions.jsonl','taxonomy.json','question-mappings.jsonl','knowledge-graph.jsonl','papers.json','manifest.json'}
    check({p.name for p in dst.iterdir()}==expected,'consumer file set')
    check(set(m['resources'])==expected-{'manifest.json'},'manifest file set')
    for n,v in m['resources'].items():
        raw=(dst/n).read_bytes();check(len(raw)==v['bytes'] and hashlib.sha256(raw).hexdigest()==v['sha256'],'hash/size '+n)
    old=index(rows(src/'questions.jsonl'),'id');new=index(rows(dst/'questions.jsonl'),'id')
    check(old.keys()==new.keys(),'question identity drift')
    hier=index(rows(src/'question-hierarchy.jsonl'),'question_id')
    for i,q in new.items():
        check({k:v for k,v in q.items() if k!='hierarchy'}==old[i],'question mutation '+i)
        check(q['hierarchy']==hier[i],'hierarchy mutation '+i)
        check(q.get('paper')!='capf-paper1' and q.get('exam')!='upsc-capf','restricted corpus')
    t=load(dst/'taxonomy.json');nodes=index(t['nodes'],'id');orig=index(load(src/'unified-concepts.json')['nodes'],'id')
    redirects=t['redirects'];check(redirects==load(src/'canonical-concept-redirects.json')['redirects'],'redirect drift')
    check(set(nodes)==set(orig)-set(redirects),'taxonomy identity drift')
    for i,n in nodes.items():
        expected_node=dict(orig[i])
        if expected_node.get('parent_id'): expected_node['parent_id']=redirects.get(expected_node['parent_id'],expected_node['parent_id'])
        check(n==expected_node,'concept mutation '+i)
        seen=set();p=i
        while p:
            check(p in nodes and p not in seen,'taxonomy cycle or missing parent');seen.add(p);p=nodes[p].get('parent_id')
    links=rows(dst/'question-mappings.jsonl');pairs={(l['question_id'],l['concept_id']) for l in links}
    source_links=rows(src/'canonical-concept-links.jsonl')
    check(len(pairs)==len(links) and pairs=={(l['question_id'],l['concept_id']) for l in source_links},'mapping drift')
    check(all(q in new and c in nodes for q,c in pairs),'dangling mapping')
    graph=rows(dst/'knowledge-graph.jsonl');triples={(e['source'],e['target'],e['type']) for e in graph}
    canon=lambda i:redirects.get(i,i)
    expected_graph={(canon(e['source']),canon(e['target']),e['type']) for e in load(src/'unified-concepts.json')['edges'] if canon(e['source'])!=canon(e['target'])}
    check(len(triples)==len(graph) and triples==expected_graph,'graph drift')
    check(all(a in nodes and b in nodes for a,b,_ in triples),'dangling graph')
    check(load(dst/'papers.json')==load(src/'paper-hierarchy.json'),'paper hierarchy drift')
    mapped={q for q,c in pairs};micro={q for q,c in pairs if nodes[c].get('level')=='microtopic'}
    counts=collections.defaultdict(collections.Counter)
    for i,q in new.items():
        k='|'.join(map(str,(q.get('paper'),q.get('year'),q.get('subject') or '')))
        counts[k].update({'total':1,'mapped':int(i in mapped),'microtopic':int(i in micro),'scoring_eligible':int(bool(q.get('scoring_eligible')))})
    check(m['records']==len(new) and m['concepts']==len(nodes) and m['mappings']==len(links) and m['mapped_questions']==len(mapped) and m['graph_edges']==len(graph),'manifest count drift')
    report={'structural_status':'pass','records':len(new),'concepts':len(nodes),'links':len(links),'mapped':len(mapped),'microtopic_mapped':len(micro),'by_paper_year_subject':dict(sorted(counts.items())),'independent_accuracy_status':'not_established','audit_seconds':round(time.perf_counter()-start,3)}
    write(out/'c003-validation.json',report)
    # A reproducible blind review queue, without predicted labels; not gold annotations.
    buckets=collections.defaultdict(list)
    for i,q in new.items(): buckets[(q.get('paper'),str(q.get('subject') or ''))].append(i)
    sample=[]
    for k,ids in sorted(buckets.items(),key=lambda x:str(x[0])):
        for i in sorted(ids,key=lambda i:hashlib.sha256(('c003-v1:'+i).encode()).hexdigest())[:8]:
            q=new[i];sample.append({k:q[k] for k in ('id','paper','year','subject','text','options') if k in q})
    write(out/'c003-blind-review.json',sample)
    return report
def readiness(src,dst,out,base,main_contract):
    a=load(out/'c003-validation.json');check(a['structural_status']=='pass','C003 failed')
    m=load(dst/'manifest.json');sizes={p.name:p.stat().st_size for p in dst.iterdir()}
    oldfiles={p.name:p.stat().st_size for p in src.iterdir() if p.is_file()}
    before=index(rows(base/'questions.jsonl'),'id');after=index(rows(dst/'questions.jsonl'),'id')
    common=before.keys()&after.keys()
    changed=[i for i in sorted(common) if any(before[i].get(k)!=after[i].get(k) for k in ('text','options','answer'))]
    removed=sorted(before.keys()-after.keys());added=sorted(after.keys()-before.keys())
    baseline={'records':len(before),'added':len(added),'removed':len(removed),'changed_core_fields':len(changed),'removed_ids':removed,'changed_ids':changed}
    write(out/'c004-main-diff.json',baseline)
    report={'status':'candidate_only_manual_approval_required','structural_validation':'pass','main_baseline':{k:v for k,v in baseline.items() if not k.endswith('_ids')},'consumer_files':len(sizes),'consumer_bytes':sum(sizes.values()),'internal_files':len(oldfiles),'internal_bytes':sum(oldfiles.values()),'file_bytes':sizes,'compatibility':{'legacy_artifact_retained':True,'six_file_contract_is_opt_in':True,'legacy_required_files_missing_from_consumer':sorted(set(main_contract)-set(sizes)),'application_runtime_test':'not_run'},'blockers':['Independent human mapping accuracy not established','Review source rights before publication','Review main ID/core-field changes and unresolved hierarchy/layout/answer flags','Hindi candidates not promoted','No automatic main merge']}
    write(out/'c004-readiness.json',report)
    print('C004_READINESS',json.dumps(report))
def main():
    p=argparse.ArgumentParser();p.add_argument('--source',default='release');p.add_argument('--consumer',default='consumer');p.add_argument('--output',default='consolidation-report');p.add_argument('--baseline',default='baseline');p.add_argument('--stage',choices=['c003','c004'],required=True);a=p.parse_args()
    s,d,o,b=map(pathlib.Path,(a.source,a.consumer,a.output,a.baseline))
    if a.stage=='c003': print('C003_VALIDATION',json.dumps(audit(s,d,o)))
    else: readiness(s,d,o,b,['questions.jsonl','practice-questions.jsonl','scoring-questions.jsonl','concepts.json','concept-links.jsonl','paper-inventory.json','resources.json','manifest.json'])
if __name__=='__main__':main()
