"""Generate portable many-to-many concept links; no runtime AI required."""
import json,re,pathlib,collections,unicodedata
from difflib import SequenceMatcher
import csv,hashlib
ROOT=pathlib.Path(__file__).resolve().parents[1]
T=json.loads((ROOT/'taxonomy/concepts.json').read_text())
N={n['id']:n for n in T['nodes']}
R=collections.defaultdict(list)
P=collections.defaultdict(list)
ALIASES=[(n['id'],re.compile(r'(?<!\w)'+re.escape(a.casefold())+r'(?!\w)'),a) for n in N.values() for a in n['aliases']]
STOP=set('the a an of in to and or is are was were with for on by as which what how why following india indian statement statements given above correct consider regarding about'.split())
for row in json.loads((ROOT/'taxonomy/reference-mappings.json').read_text()):
    if row['paper']=='PRELIMS':P[row['year']].append(row)
    else:R[(row['year'],'mains-'+row['paper'].lower(),row['number'])].append(row)
def tokens(s):
    return set(re.findall(r'\w+',unicodedata.normalize('NFKC',s).casefold()))
def reference_match(q):
    if q['paper']=='prelims-gs1':
        a=tokens(q['text'])-STOP
        scored=[]
        for row in P[q['year']]:
            b=tokens(row['summary'])-STOP
            if len(b)<3:continue
            overlap=len(a&b)
            if overlap>=3 and overlap/len(b)>=.8:scored.append((overlap/len(b),overlap,row))
        scored.sort(key=lambda x:(x[0],x[1]),reverse=True)
        if scored and (len(scored)==1 or scored[0][0]-scored[1][0]>=.15):return scored[0][2]
        return None
    candidates=[]
    for row in R.get((q['year'],q['paper'],str(q.get('number'))),[]):
        a,b=tokens(q['text']),tokens(row['summary'])
        if len(a&b)>=3 and len(a&b)/max(1,min(len(a),len(b)))>=.65 and (q.get('marks') is None or str(q['marks'])==str(row['marks'])):
            candidates.append(row)
    return candidates[0] if len(candidates)==1 else None
def root_of(id):
    while N[id]['parent_id']:id=N[id]['parent_id']
    return id
CROSSWALK={tuple(json.loads(k)):v for k,v in T.get('source_tag_crosswalk',{}).items()}
def match(q):
    # Stem only: options can be distractors.
    s=q['text'].casefold()
    found={}
    tags=q.get('topics') or []
    crosswalk=CROSSWALK.get((q['paper'],tags[0] if tags else '',tags[1] if len(tags)>1 else ''),[])
    for id in crosswalk:found[id]=('existing_topic_crosswalk',' | '.join(tags))
    if q['paper']=='prelims-csat':
        return [{'question_id':q['id'],'concept_id':id,'method':method,'evidence':evidence,'status':'candidate','taxonomy_version':T['version']} for id,(method,evidence) in sorted(found.items())]
    if q['paper']=='mains-optional':return []
    preferred=root_of(crosswalk[0]) if crosswalk else None
    for id,pattern,alias in ALIASES:
        if q['paper']=='prelims-gs1' and preferred and root_of(id)!=preferred:continue
        if id not in found and pattern.search(s):found[id]=('stem_alias',alias)
    # Constitutional article numbers are meaningful only in constitutional context.
    if re.search(r'\bconstitution(?:al)?\b',s) or (q.get('topics') or [''])[0]=='Indian Polity and Governance':
        for m in re.finditer(r'\barticles?\s+(\d+[a-z]?)\b',s):
            id='in.const.art.'+m.group(1)
            if id in N:found[id]=('explicit_article',m.group(0))
    row=reference_match(q)
    if row:
        for id in row['concept_ids']:
            if id in N:found[id]=(('reference_summary_text' if q['paper']=='prelims-gs1' else 'reference_number_marks_text'),row['summary'])
    # Label-based retrieval provides additional independently defined microtopic candidates.
    # Never use a broad subject label alone to manufacture granular coverage.
    if q['paper']=='prelims-gs1':
        stem=tokens(q['text'])-STOP
        context=tokens(' '.join(tags))-STOP
        for id,n in N.items():
            if n.get('level')!='microtopic' or id in found:continue
            if preferred and root_of(id)!=preferred:continue
            label=tokens(n['label'])-STOP
            if len(label)<2:continue
            common=label&stem
            if len(common)>=2 and len(common)/len(label)>=.8:
                found[id]=('concept_label_overlap',' '.join(sorted(common)))
        # Keep unlinked cases explicitly reviewable; no arbitrary nearest-topic fallback.
    return [{'question_id':q['id'],'concept_id':id,'method':method,'evidence':evidence,'status':'candidate','taxonomy_version':T['version']} for id,(method,evidence) in sorted(found.items())]
def main():
    out=ROOT/'release';out.mkdir(exist_ok=True)
    src=out/'questions.jsonl'
    if not src.exists():raise SystemExit('Run build_release.py first')
    links=[];counts=collections.defaultdict(set); related=collections.defaultdict(set)
    for e in T['edges']:related[e['source']].add(e['target'])
    paper_by_id={};direct=collections.defaultdict(set);methods=collections.Counter();gs_rows=[]
    for line in src.open():
        q=json.loads(line);paper_by_id[q['id']]=q['paper'];links.extend(match(q))
        if q['paper']=='prelims-gs1':gs_rows.append(q)
    for link in links:
        direct[link['concept_id']].add(link['question_id']);methods[link['method']]+=1
    graph=[]
    for n in N.values():
        item={'@id':'urn:upsc:concept:'+n['id'],'@type':'skos:Concept','skos:prefLabel':n['label'],'skos:altLabel':n['aliases']}
        if n['parent_id']:item['skos:broader']={'@id':'urn:upsc:concept:'+n['parent_id']}
        for e in T['edges']:
            if e['source']==n['id']:item.setdefault('skos:'+e['type'],[]).append({'@id':'urn:upsc:concept:'+e['target']})
        graph.append(item)
    (out/'concepts.jsonld').write_text(json.dumps({'@context':{'skos':'http://www.w3.org/2004/02/skos/core#'},'@graph':graph},ensure_ascii=False,indent=2)+'\n')
    linked=collections.defaultdict(set);topic=collections.defaultdict(set);micro=collections.defaultdict(set)
    for link in links:
        qid=link['question_id'];p=paper_by_id[qid];n=N[link['concept_id']]
        linked[p].add(qid)
        if n.get('level')=='topic' or n.get('level')=='microtopic':topic[p].add(qid)
        if n.get('level')=='microtopic':micro[p].add(qid)
    (out/'gs-microtopic-review.jsonl').write_text(''.join(json.dumps({'question_id':q['id'],'year':q['year'],'topics':q.get('topics',[]),'reason':'no_microtopic_candidate'},ensure_ascii=False)+'\n' for q in gs_rows if q['id'] not in micro['prelims-gs1']))
    totals=collections.Counter(paper_by_id.values())
    summary={'methods':dict(methods),'by_paper':{p:{'total':n,'any_link':len(linked[p]),'topic_or_microtopic':len(topic[p]),'microtopic':len(micro[p]),'microtopic_pct':round(100*len(micro[p])/n,2)} for p,n in sorted(totals.items())}}
    (out/'mapping-summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    print('PAPER_MAPPING_SUMMARY',json.dumps(summary))
    for link in links:
        id=link['concept_id'];qid=link['question_id']
        while id:
            counts[id].add(qid);id=N[id]['parent_id']
    with (out/'concept-coverage.csv').open('w',newline='') as fp:
        writer=csv.writer(fp);writer.writerow(['concept_id','label','paper','direct_count','including_descendants'])
        for id in sorted(N):
            for paper in sorted(set(paper_by_id.values())):
                writer.writerow([id,N[id]['label'],paper,sum(paper_by_id[q]==paper for q in direct[id]),sum(paper_by_id[q]==paper for q in counts[id])])
    (out/'concept-links.jsonl').write_text(''.join(json.dumps(l,ensure_ascii=False)+'\n' for l in links))
    (out/'concepts.json').write_text(json.dumps(T,ensure_ascii=False,indent=2)+'\n')
    (out/'concept-coverage.json').write_text(json.dumps({'status':'expanded_candidate','linked_questions':len({l['question_id'] for l in links}),'direct_links':len(links),'counts_including_descendants':{k:len(counts[k]) for k in sorted(N)}},indent=2)+'\n')
    print((out/'concept-coverage.json').read_text())
if __name__=='__main__':main()
