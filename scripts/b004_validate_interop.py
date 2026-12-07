"""Executable local interoperability profile validation; not official conformance certification."""
import json,uuid,collections
from rdflib import Graph,Namespace,RDF
from pyshacl import validate
from jsonschema import Draft202012Validator
from b004_map import ROOT,rows,write
OUT=ROOT/'release'
def main():
    report={}
    graph=Graph()
    for name in ('unified-concepts.jsonld','dcat.jsonld'):
        graph.parse(OUT/name,format='json-ld')
    ok,_,txt=validate(graph,shacl_graph=str(ROOT/'schema/b004-profile.shacl.ttl'),inference='none')
    report['shacl_local_profile']={'passed':bool(ok),'report':str(txt)}
    s=Namespace('http://www.w3.org/2004/02/skos/core#')
    concepts=set(graph.subjects(RDF.type,s.Concept))
    errors=[]
    for c in concepts:
        for p in graph.objects(c,s.broader):
            if c not in set(graph.objects(p,s.narrower)):errors.append('missing inverse '+str(c))
            if c==p:errors.append('self parent '+str(c))
    report['skos_inverse']={'passed':not errors,'errors':errors[:50]}
    case=json.loads((OUT/'case-profile.json').read_text())
    schema=json.loads((ROOT/'schema/b004-case-profile.schema.json').read_text())
    errs=list(Draft202012Validator(schema).iter_errors(case))
    ids={i['identifier'] for i in case['CFItems']};doc=case['CFDocument']['identifier']
    dangling=[a['identifier'] for a in case['CFAssociations'] if a['originNodeURI']['identifier'] not in ids or a['destinationNodeURI']['identifier'] not in ids]
    bad_docs=[i['identifier'] for i in case['CFItems'] if i['CFDocumentURI']['identifier']!=doc]
    report['case_local_profile']={'passed':not errs and not dangling and not bad_docs and len(ids)==len(case['CFItems']),'schema_errors':[e.message for e in errs[:20]],'dangling':dangling[:20],'bad_documents':bad_docs[:20]}
    qschema=json.loads((ROOT/'schema/question.schema.json').read_text());v=Draft202012Validator(qschema)
    failures=[]
    for q in rows(OUT/'questions.jsonl'):
        es=list(v.iter_errors(q))
        if es:failures.append({'id':q['id'],'errors':[e.message for e in es]})
    from b004_content_layout import valid
    invalid_layout=[q['id'] for q in rows(OUT/'questions.jsonl') if q.get('content_blocks') and not valid(q['content_blocks'])]
    report['content_layout']={'passed':not invalid_layout,'invalid':invalid_layout[:20]}
    report['question_schema']={'passed':not failures,'invalid':len(failures),'examples':failures[:20]}
    h=json.loads((OUT/'paper-hierarchy.json').read_text());qs={q['id'] for q in rows(OUT/'questions.jsonl')}
    child=[i for p in h['parents'] for i in p['child_ids']]
    report['hierarchy_partition']={'passed':set(child)==qs and len(child)==len(qs),'items':len(child)}
    report['status']='local_profile_checks_only';report['passed']=all(x['passed'] for x in report.values() if isinstance(x,dict))
    write(OUT/'interoperability-validation.json',report);print('INTEROP_VALIDATION',json.dumps(report))
    if not report['passed']:raise SystemExit('Interoperability validation failed')
if __name__=='__main__':main()
