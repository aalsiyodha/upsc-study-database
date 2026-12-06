"""Local candidate tagging and missing-question triage; no answer-key edits or OCR."""
import collections, json, re, unicodedata, hashlib
from difflib import SequenceMatcher
from structured_acquire import ROOT,OUT,lines,dump
from reconcile_structured import fingerprint,scope,context,options,year_candidates,source_ref
from map_concepts import N,T,match,root_of
def normalized(s):
    s=unicodedata.normalize('NFC',str(s or '')).casefold()
    return re.sub(r'\s+',' ',s.replace('’',"'").replace('‘',"'").replace('“','"').replace('”','"')).strip()
def tokens(s):return set(re.findall(r'\w+|[+−=<>%]',normalized(s)))
def sim(a,b):
    x,y=tokens(a),tokens(b);j=len(x&y)/max(1,len(x|y))
    if j<.55:return j
    return .5*j+.5*SequenceMatcher(None,normalized(a),normalized(b),autojunk=False).ratio()
def critical(s):
    return collections.Counter(re.findall(r'\b(?:not|only|except|incorrect|never|none|false|without|least|most)\b|\d+(?:\.\d+)?|[%+−=<>]',normalized(s)))
def clean_descriptive(s):
    return re.sub(r'\s*\(\s*answer in \d+ words\s*\)\s*$','',s,flags=re.I).strip()
def candidate_match(r,base):
    # Strong text and option alignment first. Shared passage differences are never silently dropped.
    if r.get('options'):
        if options(r)!=options(base):return None
        if context(r)!=context(base):return None
    a,b=r['text'],base['text']
    if not r.get('options'):a,b=clean_descriptive(a),clean_descriptive(b)
    if critical(a)!=critical(b):return None
    score=sim(a,b)
    if normalized(a)==normalized(b):return 1.
    if min(len(tokens(a)),len(tokens(b)))<8:return None
    return score if score>=.91 else None
def labelkey(s):return ' '.join(re.findall(r'\w+',normalized(s)))
def aliases_index():
    index=collections.defaultdict(set)
    for ident,n in N.items():
        for label in [n['label'],*n.get('aliases',[])]:
            k=labelkey(label)
            if len(k)>=4:index[k].add(ident)
    return index
def tag_links(q,labels,index):
    out=[]
    for label in labels:
        ids=index.get(labelkey(label),set())
        if len(ids)!=1:continue
        ident=next(iter(ids))
        if N[ident].get('level') not in ('topic','microtopic'):continue
        out.append(ident)
    return sorted(set(out))
def format_tag(q):
    s=q['text'].casefold()
    if not q.get('options'):return 'descriptive'
    if q.get('passage') or re.search(r'\b(?:given|following|above) passage\b',s):return 'passage_based'
    if re.search(r'\bassertion\b.*\breason\b',s,re.S):return 'assertion_reason'
    if re.search(r'\bmatch (?:list|the following)|\b(?:pairs|pair) (?:given|mentioned)\b',s):return 'matching'
    if re.search(r'\bchronological order\b|\bcorrect sequence\b',s):return 'sequence'
    if re.search(r'\b(?:following|above) statements\b|\bstatements given\b',s):return 'multiple_statements'
    return 'single_choice'
def main():
    base=[]
    for p in sorted((ROOT/'data').glob('*/*.json')):
        if p.parent.name in ('prelims','mains','capf'):base.extend(q for q in json.loads(p.read_text()) if isinstance(q,dict) and all(q.get(k) for k in ('id','paper','year','text')))
    byid={q['id']:q for q in base};pools=collections.defaultdict(list);optionpools=collections.defaultdict(list)
    for q in base:
        pools[scope(q)].append(q)
        if q.get('options'):optionpools[(scope(q),options(q))].append(q)
    refs=[json.loads(l) for l in (OUT/'normalized-source-records.jsonl').open()]
    existing=collections.defaultdict(list)
    for x in map(json.loads,(OUT/'source-tag-candidates.jsonl').open()):existing[x['question_id']].append(x)
    unmatched=list(map(json.loads,(OUT/'unmatched-candidates.jsonl').open()))
    stats=collections.Counter();new=[];variants=[];ambiguous=[];grouped=collections.defaultdict(list)
    for r in unmatched:
        if r['paper']=='capf-paper1' and not pools.get(scope(r)):
            grouped[fingerprint(r)].append(r);continue
        pool=optionpools.get((scope(r),options(r)),[]) if r.get('options') else pools.get(scope(r),[])
        hits=[]
        for q in pool:
            score=candidate_match(r,q)
            if score is not None:hits.append((score,q))
        hits.sort(key=lambda x:x[0],reverse=True)
        if hits and (len(hits)==1 or hits[0][0]-hits[1][0]>=.04):
            score,q=hits[0];variants.append({'question_id':q['id'],'source':source_ref(r),'score':round(score,4),'status':'likely_variant'})
            if r.get('source_tags'):existing[q['id']].append({'labels':r['source_tags'],'source':source_ref(r),'facets':r.get('facets',{}),'method':'strict_option_text_candidate'})
        elif hits:ambiguous.append({'source':source_ref(r),'candidate_ids':[q['id'] for _,q in hits[:5]]})
        else:grouped[fingerprint(r)].append(r)
    for fp,rs in grouped.items():
        r=rs[0]
        new.append({'candidate_id':'candidate-'+hashlib.sha256(repr(fp).encode()).hexdigest()[:24],'paper':r['paper'],'year':r['year'],'sources':[source_ref(x) for x in rs],'record':r,'status':'unmatched_review_required','scoring_eligible':False})
    index=aliases_index();links=[];facets=[];coverage=collections.defaultdict(collections.Counter);review=[]
    for q in base:
        p=q['paper'];c=coverage[p];c['total']+=1
        found={}
        for l in match(q):
            if l['concept_id'] in N:found[l['concept_id']]=l
        original_micro=any(N[i].get('level')=='microtopic' for i in found)
        c['baseline_microtopic']+=original_micro
        for hint in existing[q['id']]:
            for ident in tag_links(q,hint['labels'],index):
                if ident not in found:found[ident]={'question_id':q['id'],'concept_id':ident,'method':'source_label_exact_alias','status':'candidate','taxonomy_version':T['version'],'source':hint['source'],'evidence':'unique taxonomy alias; question match '+hint['method']}
        micro=any(N[i].get('level')=='microtopic' for i in found)
        c['microtopic']+=micro;c['any_concept']+=bool(found);c['additional_microtopic']+=micro and not original_micro
        links.extend(found.values())
        facets.append({'question_id':q['id'],'facet':'question_format','value':format_tag(q),'method':'deterministic','status':'candidate','source':'local-format-rules-v1'})
        for hint in existing[q['id']]:
            for key,facet in [('difficulty_source','difficulty'),('nature_source','knowledge_type')]:
                v=normalized(hint.get('facets',{}).get(key))
                v={'current affairs':'current_affairs','static':'static','mixed':'mixed','easy':'easy','moderate':'moderate','medium':'moderate','hard':'hard'}.get(v)
                if v and ((facet=='difficulty' and v in ('easy','moderate','hard')) or (facet=='knowledge_type' and v in ('current_affairs','static','mixed'))):
                    facets.append({'question_id':q['id'],'facet':facet,'value':v,'method':'source_label','status':'candidate','source':hint['source']})
        if not micro:review.append({'question_id':q['id'],'paper':p,'year':q['year'],'reason':'no_microtopic_candidate'})
    breakdown=collections.Counter((r['paper'],r['year']) for r in new)
    for name,rows in [('microtheme-links',links),('populated-facets',facets),('microtheme-review',review),('likely-variants',variants),('ambiguous-matches',ambiguous),('unique-unmatched-candidates',new)]:lines(OUT/(name+'.jsonl'),rows)
    report={'coverage':{k:dict(v) for k,v in coverage.items()},'likely_variants':len(variants),'ambiguous':len(ambiguous),'distinct_unmatched_fingerprints':len(new),'unmatched_by_paper_year':{f'{p}:{y}':v for (p,y),v in sorted(breakdown.items())},'concept_links':len(links),'facet_assignments':len(facets),'new_verified_questions':0,'answer_keys_changed':0}
    dump(OUT/'population-summary.json',report);print('POPULATION',json.dumps(report),flush=True)
if __name__=='__main__':main()
