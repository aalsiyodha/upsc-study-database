"""B004: conservative multi-label microtheme extension; no network or OCR."""
import argparse, collections, hashlib, json, math, pathlib, re, unicodedata
from functools import lru_cache
ROOT=pathlib.Path(__file__).resolve().parents[1]
VERSION='b004.4'
def read(p): return json.loads(p.read_text())
def rows(p): return [json.loads(l) for l in p.open()] if p.exists() else []
def write(p,x): p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
def lines(p,x): p.write_text(''.join(json.dumps(a,ensure_ascii=False)+'\n' for a in x))
def norm(s): return ' '.join(re.findall(r'\w+',unicodedata.normalize('NFKC',str(s)).casefold()))
STOP=set('the a an of in to and or is are was were with for on by as which what how why following india indian statement statements given above correct consider regarding about explain discuss examine describe critically briefly'.split())
def words(s): return set(norm(s).split())-STOP
def slug(s): return norm(s).replace(' ','-')
SUBJECTS={'Sociology':'sociology','PSIR':'psir','Anthropology':'anthropology','Geography':'geography','History':'history','Public Administration':'pubad','Law':'law','Economics':'economics','Medical Science':'medical','Philosophy':'philosophy','Chemistry':'chemistry','Mathematics':'mathematics'}
def scope(q):
    p=q['paper']
    if p=='mains-optional':
        m=re.match(r'cse-\d{4}-(.+?)-[12]-',q['id'])
        if m:return 'opt.'+m.group(1)
        subject=norm(q.get('subject',''))
        return 'opt.'+SUBJECTS.get(q.get('subject'), {'political science and international relations':'psir','animal husbandry and veterinary science':'ahvs','civil engineering':'civil-engg','electrical engineering':'elec-engg','mechanical engineering':'mech-engg','commerce and accountancy':'commerce'}.get(subject,slug(subject)))
    return {'prelims-gs1':'gs','prelims-csat':'csat','capf-paper1':'capf','mains-essay':'essay'}.get(p,p.removeprefix('mains-'))
def registry():
    source=read(ROOT/'taxonomy/b004-optionals-source.json')
    seed=read(ROOT/'taxonomy/b004-seeds.json')
    base=read(ROOT/'taxonomy/concepts.json')
    nodes={n['id']:dict(n) for n in base['nodes']}
    groups=collections.defaultdict(list)
    def add(id,label,parent,level,scopes,aliases=(),paper=None,provenance='independent_seed'):
        if id in nodes: raise ValueError('duplicate '+id)
        n=dict(id=id,label=label,parent_id=parent,level=level,aliases=sorted(set(aliases)),scopes=scopes,paper_number=paper,provenance=provenance)
        nodes[id]=n
        if level=='microtopic':
            for s in scopes:groups[s].append(n)
    for name,subject in SUBJECTS.items():
        root='b004.opt.'+subject
        add(root,name,None,'subject',['opt.'+subject])
        for p in (1,2):
            add(root+'.p'+str(p),'Paper '+str(p),root,'syllabus_region',['opt.'+subject],paper=p,provenance='topperscopy_syllabus')
        for item in source['papers'][name]['nodes']:
            p=1 if item['g']=='Paper I' else 2
            topic=root+'.'+item['id']
            add(topic,item['t'],root+'.p'+str(p),'topic',['opt.'+subject],paper=p,provenance='topperscopy_syllabus')
            for kw in item['kw']:
                # Short and incomplete morphological stems are deliberately excluded from exact evidence.
                term=norm(kw)
                if len(term)<4 or not term:continue
                ident=topic+'.'+hashlib.sha256(term.encode()).hexdigest()[:12]
                if ident not in nodes:add(ident,kw.strip(),topic,'microtopic',['opt.'+subject],[kw],p,'topperscopy_keyword_candidate')
    for subject,topics in seed['optionals'].items():
        root='b004.opt.'+subject
        add(root,subject.replace('-',' ').title(),None,'subject',['opt.'+subject])
        for i,item in enumerate(topics):
            label,terms=item.split('|')
            # Paper attribution is intentionally unset pending official syllabus audit.
            topic=root+'.'+slug(label)
            add(topic,label,root,'topic',['opt.'+subject])
            for term in terms.split(';'):
                add(topic+'.'+slug(term),term,topic,'microtopic',['opt.'+subject],[term])
    for group,topics in seed['general'].items():
        root='b004.'+group
        scopes=[group] if group in ('csat','essay','capf') else [group,'gs','capf']
        add(root,group.upper(),None,'subject',scopes)
        for item in topics:
            label,terms=item.split('|')
            topic=root+'.'+slug(label)
            add(topic,label,root,'topic',scopes)
            for term in terms.split(';'):
                add(topic+'.'+slug(term),term,topic,'microtopic',scopes,[term])
    # Literature source headings are topic evidence, not verified official syllabus nodes.
    for lang in ('assamese','bengali','bodo','dogri','english','gujarati','hindi','kannada','konkani','maithili','malayalam','manipuri','marathi','nepali','odia','punjabi','sanskrit','santhali','sindhi','tamil','telugu','urdu'):
        s='opt.literature-'+lang;root='b004.'+s
        add(root,lang.title()+' Literature',None,'subject',[s])
        for p in (1,2):
            add(root+'.p'+str(p),'Paper '+str(p),root,'syllabus_region',[s],paper=p)
        path=ROOT/'data/mains'/('cse-literature-'+lang+'.json')
        if path.exists():
            for q in read(path):
                label=q.get('source_topic_candidate','').strip()
                p=q['paper_number']
                if not label or len(label)>250:continue
                id=root+'.p'+str(p)+'.'+hashlib.sha256(label.encode()).hexdigest()[:16]
                if id not in nodes:add(id,label,root+'.p'+str(p),'microtopic',[s],[label],p,'source_heading_candidate')
    # Preserve all original IDs; scope existing GS concepts conservatively by the legacy pipeline only.
    for n in nodes.values():
        assert n['parent_id'] is None or n['parent_id'] in nodes
    return base,nodes,groups
def directive(text):
    pattern=r'\b(critically examine|critically evaluate|critically analyse|critically analyze|compare and contrast|distinguish between|discuss|examine|evaluate|analyse|analyze|explain|illustrate|justify|comment|enumerate|describe|derive|prove|calculate|solve|define|assess)\b'
    return list(dict.fromkeys(m.group(0).lower() for m in re.finditer(pattern,text,re.I)))
def prepare(nodes):
    out=[]
    for n in nodes:
        aliases={norm(x) for x in n['aliases'] if norm(x)}
        pats=[(a,re.compile(r'(?<!\w)'+re.escape(a)+r'(?!\w)')) for a in aliases]
        out.append((n,pats,words(n['label'])))
    df=collections.Counter(t for _,_,label in out for t in label)
    return (out,df)
def rank(q,prepared):
    text=norm(q['text']+' '+(q.get('shared_stem') or ''))
    w=words(text); result=[]
    if not prepared:return []
    prepared,df=prepared
    tf=collections.Counter(text.split())
    tags=norm(' '.join(q.get('topics') or []))
    for n,pats,label in prepared:
        if n['paper_number'] and str(q.get('paper_number'))!=str(n['paper_number']):continue
        if scope(q)=='csat' and q.get('passage') and '.comprehension.' not in n['id']:continue
        if scope(q)=='csat' and not q.get('passage') and '.comprehension.' in n['id'] and 'passage' not in text:continue
        exact=[a for a,p in pats if p.search(text)]
        overlap=len(w&label)
        score=(max((2+min(4,len(a.split())) for a in exact),default=0)+overlap/max(1,len(label)))
        lexical=(overlap/max(1,len(label))) if len(label)>=2 else 0
        bm25=sum(math.log(1+(len(prepared)-df[t]+.5)/(df[t]+.5))*(tf[t]*2.2)/(tf[t]+1.2*(.25+.75*len(label)/2)) for t in w&label)
        tag_match=bool(tags and any(a==tags or a in tags.split('  ') for a,_ in pats))
        if exact or lexical>=.5 or tag_match:
            result.append((n,score+min(bm25,8)/4+2*tag_match,exact,lexical))
    return sorted(result,key=lambda x:(-x[1],x[0]['id']))
def select(q,ranked):
    # Single common words are review candidates only. Never infer primary from ties.
    generic=set('work state power development society change system theory method model process structure form function role value law class order nature social public economic political national general different principle group study effect control time interest rate question right knowledge information culture education'.split())
    occurrences=collections.Counter(a for _,_,exact,_ in ranked for a in exact)
    accepted=[x for x in ranked if any(len(a.split())>=2 or (len(a)>=5 and a not in generic and occurrences[a]<=2) for a in x[2])]
    # Collapse identical normalized labels within this scope without changing permanent IDs.
    unique={}
    for x in accepted:unique.setdefault(norm(x[0]['label']),x)
    accepted=list(unique.values())
    if scope(q)=='csat' and q.get('passage'):
        accepted=[x for x in accepted if '.comprehension.' in x[0]['id']]
    primary=accepted[0][0]['id'] if accepted and (len(accepted)==1 or accepted[0][1]>accepted[1][1]) else None
    return [dict(question_id=q['id'],concept_id=n['id'],method='b004_lexical_hybrid',evidence='; '.join(sorted(exact)),status='candidate',taxonomy_version=VERSION,role='primary_candidate' if n['id']==primary else 'supporting_candidate',heuristic_score=score) for n,score,exact,_ in accepted[:8]]
def validate(qs,nodes,links):
    by={q['id']:q for q in qs}
    assert len(by)==len(qs)
    seen=set()
    for l in links:
        key=(l['question_id'],l['concept_id'])
        assert key not in seen and key[0] in by and key[1] in nodes
        seen.add(key)
        n=nodes[key[1]]
        if l['method'].startswith('b004_'):
            q=by[key[0]]
            assert scope(q) in n['scopes']
            assert not n['paper_number'] or str(q.get('paper_number'))==str(n['paper_number'])
            assert l['status']=='candidate'
def run(out, external=None, capf=None):
    out.mkdir(parents=True,exist_ok=True)
    base,nodes,groups=registry()
    prepared={s:prepare(ns) for s,ns in groups.items()}
    qs=rows(external or out/'questions.jsonl')
    if not qs:raise SystemExit('No questions supplied')
    legacy=[] if external else [l for l in rows(out/'concept-links.jsonl') if not l.get('method','').startswith('b004_')]
    legacy=list({(l['question_id'],l['concept_id']):l for l in legacy}.values())
    def process(qs):
        links=[];review=[];tags=[];counts=collections.defaultdict(collections.Counter);freq=collections.defaultdict(lambda:collections.Counter());pairs=collections.Counter()
        for q in qs:
            s=scope(q);c=counts[s];c['total']+=1
            ranked=rank(q,prepared.get(s,[])); selected=select(q,ranked)
            if s.startswith('opt.literature-') and q.get('source_topic_candidate'):
                label=q['source_topic_candidate'].strip()
                cid='b004.'+s+'.p'+str(q['paper_number'])+'.'+hashlib.sha256(label.encode()).hexdigest()[:16]
                if cid in nodes:
                    selected=[dict(question_id=q['id'],concept_id=cid,method='b004_source_heading',evidence=label,status='candidate',taxonomy_version=VERSION,role='primary_candidate')]
            links.extend(selected)
            c['selected']+=bool(selected);c['ranked']+=bool(ranked)
            c['multi_label']+=len(selected)>1
            c['primary_candidate']+=any(l['role']=='primary_candidate' for l in selected)
            if not selected:review.append(dict(question_id=q['id'],scope=s,reason='no_high_precision_phrase',candidates=[dict(concept_id=n['id'],score=score,lexical_overlap=overlap) for n,score,_,overlap in ranked[:5]]))
            tags.append(dict(question_id=q['id'],scope=s,directives=directive(q['text']) if not q.get('options') else [],has_math_notation=bool(re.search(r'[∫∑√∂∞≤≥±αβγλμ]|\\(?:frac|sqrt|begin|sum|int)\b',q['text'])),has_image=bool(q.get('image_reference')),has_shared_context=bool(q.get('passage') or q.get('shared_stem')),difficulty=None,difficulty_status='not_estimated'))
            ids=sorted({l['concept_id'] for l in selected})
            for i,a in enumerate(ids):
                freq[a][str(q['year'])]+=1
                for b in ids[i+1:]:pairs[(a,b)]+=1
        return links,review,tags,counts,freq,pairs
    links,review,tags,counts,freq,pairs=process(qs)
    merged=list({(l['question_id'],l['concept_id']):l for l in legacy+links}.values())
    validate(qs,nodes,merged)
    write(out/'b004-concepts.json',dict(version=VERSION,status='candidate',nodes=list(nodes.values()),edges=base['edges']))
    lines(out/'b004-links.jsonl',links);lines(out/'b004-review.jsonl',review);lines(out/'b004-question-tags.jsonl',tags)
    write(out/'b004-frequency.json',{k:dict(v) for k,v in freq.items()})
    write(out/'b004-cooccurrence.json',[dict(source=a,target=b,count=n) for (a,b),n in sorted(pairs.items()) if n>=2])
    # Cross-paper links are suggestions based on identical normalized labels; never collapse IDs.
    same=collections.defaultdict(list)
    for n in nodes.values():
        if n.get('level')=='microtopic' and len(norm(n['label']).split())>=2:same[norm(n['label'])].append(n)
    write(out/'b004-crosswalk.json',[dict(source=a['id'],target=b['id'],method='normalized_label',status='candidate') for ns in same.values() for i,a in enumerate(ns) for b in ns[i+1:] if set(a.get('scopes',[]))!=set(b.get('scopes',[]))])
    report=dict(version=VERSION,status='unreviewed_candidate',registry_nodes=len(nodes),new_nodes=sum(k.startswith('b004.') for k in nodes),by_scope={k:dict(v) for k,v in sorted(counts.items())},legacy_links=len(legacy),merged_links=len(merged),limitations=['Seed taxonomy is not complete official syllabus coverage','Phrase heuristics are not calibrated accuracy','Distinctive single-word evidence admitted as unreviewed candidate','Technical notation preserved, not semantically parsed'])
    if capf and capf.exists():
        cqs=rows(capf);cl,cr,ct,cc,cf,cp=process(cqs);validate(cqs,nodes,cl)
        private=out.parent/'capf-review';private.mkdir(exist_ok=True)
        lines(private/'b004-links.jsonl',cl);lines(private/'b004-review.jsonl',cr);lines(private/'b004-tags.jsonl',ct)
        report['capf_review']={k:dict(v) for k,v in cc.items()}
    write(out/'b004-summary.json',report)
    print('B004_SUMMARY',json.dumps(report))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--out',type=pathlib.Path,default=ROOT/'release');p.add_argument('--external',type=pathlib.Path);p.add_argument('--capf',type=pathlib.Path);a=p.parse_args();run(a.out,a.external,a.capf)
