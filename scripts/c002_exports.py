"""Six-file candidate consumer contract; preserve internal evidence."""
import argparse, collections, hashlib, json, os, pathlib, shutil, tempfile
def read(p): return json.loads(p.read_text(encoding='utf-8'))
def rows(p):
    with p.open(encoding='utf-8') as f: return [json.loads(l) for l in f if l.strip()]
def dump(p,x): p.write_text(json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n',encoding='utf-8')
def lines(p,x): p.write_text(''.join(json.dumps(a,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n' for a in x),encoding='utf-8')
def require(ok,msg):
    if not ok: raise ValueError(msg)
def unique(rs,k):
    d={x[k]:x for x in rs};require(len(d)==len(rs),'duplicate '+k);return d
def build(src,out):
    qs=rows(src/'questions.jsonl'); qids=unique(qs,'id')
    require(bool(qs),'empty corpus')
    require(all(q.get('paper')!='capf-paper1' and q.get('exam')!='upsc-capf' for q in qs),'restricted CAPF present')
    data=read(src/'unified-concepts.json'); nodes=unique(data['nodes'],'id')
    redirects=read(src/'canonical-concept-redirects.json')['redirects']
    require(all(a in nodes and b in nodes and b not in redirects for a,b in redirects.items()),'invalid redirects')
    canon=lambda x:redirects.get(x,x)
    kept=[]
    for i,n in sorted(nodes.items()):
        if i in redirects: continue
        n=dict(n)
        if n.get('parent_id'): n['parent_id']=canon(n['parent_id']);require(n['parent_id'] in nodes and n['parent_id']!=i,'invalid parent')
        kept.append(n)
    ids={n['id'] for n in kept}
    links=rows(src/'canonical-concept-links.jsonl'); seen=set(); mappings=[]
    for l in links:
        q,c=l['question_id'],l['concept_id']; k=(q,c)
        require(q in qids and c in ids and k not in seen,'invalid or duplicate mapping')
        seen.add(k)
        evidence=l.get('evidence_links',[])
        mappings.append({'question_id':q,'concept_id':c,'status':'candidate','methods':sorted({e['method'] for e in evidence if e.get('method')})})
    graph=[]; es=set()
    for e in data.get('edges',[]):
        a,z=canon(e['source']),canon(e['target']);t=e['type'];k=(a,z,t)
        require(a in ids and z in ids,'dangling graph edge')
        if a!=z and k not in es: graph.append({'source':a,'target':z,'type':t,'status':'candidate'});es.add(k)
    hierarchy=read(src/'paper-hierarchy.json'); he=unique(rows(src/'question-hierarchy.jsonl'),'question_id')
    require(set(he)==set(qids),'hierarchy coverage mismatch')
    papers=unique(hierarchy['papers'],'id'); parents=unique(hierarchy['parents'],'id'); contexts=unique(hierarchy['contexts'],'id')
    for q,e in he.items():
        require(e['paper_id'] in papers and e['parent_question_id'] in parents and all(c in contexts for c in e.get('context_ids',[])),'dangling hierarchy')
        require(q in parents[e['parent_question_id']]['child_ids'] and q in papers[e['paper_id']]['question_ids'],'hierarchy membership mismatch')
    # Keep all question fields, including exact text, options, answers, provenance and eligibility.
    # Hierarchy reference embedded for easy consumption; original diagnostics remain in release/.
    out.mkdir(parents=True,exist_ok=True)
    lines(out/'questions.jsonl',(dict(q,hierarchy=he[q['id']]) for q in qs))
    dump(out/'taxonomy.json',{'version':'0.0.5','status':'candidate','nodes':kept,'redirects':redirects})
    lines(out/'question-mappings.jsonl',sorted(mappings,key=lambda x:(x['question_id'],x['concept_id'])))
    lines(out/'knowledge-graph.jsonl',sorted(graph,key=lambda x:(x['source'],x['target'],x['type'])))
    dump(out/'papers.json',hierarchy)
    resources={p.name:{'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'bytes':p.stat().st_size} for p in sorted(out.iterdir()) if p.is_file() and p.name!='manifest.json'}
    upstream=read(src/'manifest.json')
    manifest={'version':'0.0.5','status':'candidate_review_required','dataset_revision':os.environ.get('GITHUB_SHA',upstream.get('dataset_revision','local')),'source_revision':upstream.get('dataset_revision'),'records':len(qs),'concepts':len(kept),'mappings':len(mappings),'mapped_questions':len({m['question_id'] for m in mappings}),'graph_edges':len(graph),'papers':len(papers),'resources':resources,'rights':'See LICENSE.md and THIRD_PARTY_NOTICES.md; third-party rights apply; not publication clearance.','rendering_contract':{'version':1,'documentation':'RENDERING.md','metadata_field':'rendering'},'limitations':['Mappings and hierarchy are candidates, not independently verified','Hindi candidates and restricted CAPF excluded','Full source evidence and diagnostic outputs retained in internal release']}
    dump(out/'manifest.json',manifest)
    require(len(list(out.iterdir()))==6,'expected six resources')
    print('C002_EXPORT_OK',json.dumps(manifest,ensure_ascii=False))
    return manifest
def main():
    p=argparse.ArgumentParser();p.add_argument('--source',default='release');p.add_argument('--output',default='consumer');a=p.parse_args()
    dst=pathlib.Path(a.output)
    require(not dst.exists(),'output already exists')
    dst.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dst.parent) as t:
        tmp=pathlib.Path(t)/'package';build(pathlib.Path(a.source),tmp);tmp.rename(dst)
if __name__=='__main__':main()
