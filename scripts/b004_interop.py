"""Unified taxonomy exports and interoperability profiles; not certification."""
import collections, hashlib, json, uuid, urllib.parse
from b004_map import ROOT,rows,write,lines,scope,norm
OUT=ROOT/'release'
BASE='https://aalsiyodha.github.io/upsc-study-database/'
def uri(i):return 'urn:upsc:concept:'+i
def main():
    data=json.loads((OUT/'b004-concepts.json').read_text());nodes={n['id']:n for n in data['nodes']}
    qs={q['id']:q for q in rows(OUT/'questions.jsonl')}
    links=list({(l['question_id'],l['concept_id']):l for l in rows(OUT/'concept-links.jsonl')+rows(OUT/'b004-links.jsonl')+rows(OUT/'b004-semantic-links.jsonl')}.values())
    assert all(l['question_id'] in qs and l['concept_id'] in nodes for l in links)
    children=collections.defaultdict(list)
    for n in nodes.values():
        if n['parent_id']:assert n['parent_id'] in nodes;children[n['parent_id']].append(n['id'])
    def root(i):
        seen=set()
        while nodes[i]['parent_id']:
            assert i not in seen;seen.add(i);i=nodes[i]['parent_id']
        return i
    roots={i:root(i) for i in nodes}
    graph=[];schemes={}
    for i,n in nodes.items():
        scheme='urn:upsc:scheme:'+roots[i]
        schemes.setdefault(scheme,{'@id':scheme,'@type':'skos:ConceptScheme','skos:prefLabel':nodes[roots[i]]['label'],'skos:hasTopConcept':{'@id':uri(roots[i])}})
        a={'@id':uri(i),'@type':'skos:Concept','skos:prefLabel':{'@value':n['label']},'skos:inScheme':{'@id':scheme},'skos:notation':i}
        aliases=sorted(set(n.get('aliases',[]))-{n['label']})
        if aliases:a['skos:altLabel']=[{'@value':x} for x in aliases]
        if n['parent_id']:a['skos:broader']={'@id':uri(n['parent_id'])}
        else:a['skos:topConceptOf']={'@id':scheme}
        if children[i]:a['skos:narrower']=[{'@id':uri(j)} for j in children[i]]
        graph.append(a)
    byid={a['@id']:a for a in graph}
    for e in data.get('edges',[]):
        if e.get('source') in nodes and e.get('target') in nodes and e.get('type') in ('related','exactMatch','closeMatch','broadMatch','narrowMatch'):
            byid[uri(e['source'])].setdefault('skos:'+e['type'],[]).append({'@id':uri(e['target'])})
    write(OUT/'unified-concepts.jsonld',{'@context':{'skos':'http://www.w3.org/2004/02/skos/core#'},'@graph':list(schemes.values())+graph})
    write(OUT/'unified-concepts.json',data);lines(OUT/'unified-concept-links.jsonl',links)
    counts=collections.defaultdict(collections.Counter);mapped=collections.defaultdict(set);micro=collections.defaultdict(set)
    for q in qs.values():counts[scope(q)]['total']+=1
    for l in links:
        qid=l['question_id'];s=scope(qs[qid]);mapped[s].add(qid)
        if nodes[l['concept_id']].get('level')=='microtopic':micro[s].add(qid)
    report={s:{'total':c['total'],'any_link':len(mapped[s]),'microtopic':len(micro[s])} for s,c in sorted(counts.items())}
    write(OUT/'unified-mapping-summary.json',report)
    # CASE-inspired package, not a validated CASE REST service or certified exchange.
    def guid(i):return str(uuid.uuid5(uuid.NAMESPACE_URL,uri(i)))
    docid=guid('document-b004')
    items=[{'identifier':guid(i),'uri':uri(i),'fullStatement':n['label'],'humanCodingScheme':i,'CFDocumentURI':{'identifier':docid,'uri':'urn:upsc:case:document'}} for i,n in nodes.items()]
    associations=[{'identifier':guid('association:'+i),'associationType':'isChildOf','originNodeURI':{'identifier':guid(i),'uri':uri(i)},'destinationNodeURI':{'identifier':guid(n['parent_id']),'uri':uri(n['parent_id'])}} for i,n in nodes.items() if n['parent_id']]
    write(OUT/'case-profile.json',{'profile_status':'CASE-inspired prototype; formal validation pending','CFDocument':{'identifier':docid,'uri':'urn:upsc:case:document','title':'UPSC candidate syllabus concepts'},'CFItems':items,'CFAssociations':associations})
    # DCAT 3 vocabulary metadata; artifacts are temporary, so no invented download URLs.
    distributions=[]
    for name,fmt in [('questions.jsonl','application/x-ndjson'),('unified-concepts.jsonld','application/ld+json'),('unified-concept-links.jsonl','application/x-ndjson'),('paper-hierarchy.json','application/json'),('case-profile.json','application/json')]:
        p=OUT/name
        distributions.append({'@id':'urn:upsc:distribution:'+name,'@type':'dcat:Distribution','dct:title':name,'dcat:mediaType':fmt,'dcat:byteSize':p.stat().st_size})
    write(OUT/'dcat.jsonld',{'@context':{'dcat':'http://www.w3.org/ns/dcat#','dct':'http://purl.org/dc/terms/'},'@id':'urn:upsc:dataset:b004','@type':'dcat:Dataset','dct:title':'UPSC Study Database candidate','dcat:version':'0.0.4','dct:description':'Candidate corpus; no official verification or permanent publication implied','dcat:landingPage':{'@id':'https://github.com/aalsiyodha/upsc-study-database'},'dcat:distribution':distributions})
    print('UNIFIED_MAPPING',json.dumps(report));print('INTEROPERABILITY_STRUCTURAL_OK',len(nodes),len(links))
if __name__=='__main__':main()
