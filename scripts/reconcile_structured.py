"""Conservative matching and evidence-only corrections. Existing IDs and source text remain intact."""
import collections, hashlib, json, re, unicodedata
from structured_acquire import ROOT,OUT,dump,lines
def norm(s):return re.sub(r'\s+',' ',unicodedata.normalize('NFC',str(s or '')).casefold()).strip()
def options(q):return tuple(sorted(norm(x) for x in q.get('options',[])))
def context(q):return (norm(q.get('passage')),norm(q.get('shared_stem')))
def scope(q):return (q['paper'],q['year'],norm(q.get('subject')) if q['paper']=='mains-optional' else '',str(q.get('paper_number') or q.get('facets',{}).get('paper_number') or '') if q['paper']=='mains-optional' else '')
def fingerprint(q,text=None):
    return (*scope(q),norm(q['text'] if text is None else text),options(q),context(q))
def year_candidates(q):
    # Matching the exam year is necessary, never sufficient. Limit to bracketed annotations.
    y=str(q['year']);pat=re.compile(r'(?<!\w)(?:\('+y+r'\)|\['+y+r'\])(?!\w)')
    for m in pat.finditer(q['text']):
        new=(q['text'][:m.start()]+q['text'][m.end():]).strip()
        new=re.sub(r'[ \t]{2,}',' ',new)
        if new:yield m.start(),m.end(),new
def correct_value(q):
    a=q.get('answer');o=q.get('options',[])
    return norm(o[ord(a)-65]) if a in ('A','B','C','D') and len(o)==4 else None
def assess(q,index):
    exact=index.get(fingerprint(q),[])
    proposals=[]
    for start,end,clean in year_candidates(q):
        matches=index.get(fingerprint(q,clean),[])
        refs=[r for r in matches if r['source_id']!='mous']
        proposals.append({'question_id':q['id'],'start':start,'end':end,'original':q['text'][start:end],'candidate_text':clean,'status':'corroborated_candidate' if refs else 'unconfirmed_preserve','source_refs':[source_ref(r) for r in refs],'apply':False,'reason':'Source lineage and original official wording require confirmation'})
    return exact,proposals
def source_ref(r):return {k:r.get(k) for k in ('source_id','source_revision','source_path','source_record')}
def main():
    rows=[json.loads(l) for l in (OUT/'normalized-source-records.jsonl').open()]
    base=[]
    for p in sorted((ROOT/'data').glob('*/*.json')):
        if p.parent.name not in ('prelims','mains','capf'):continue
        for q in json.loads(p.read_text()):
            if isinstance(q,dict) and all(q.get(k) for k in ('id','paper','year','text')):base.append(q)
    index=collections.defaultdict(list);by_option=collections.defaultdict(list)
    for r in rows:
        index[fingerprint(r)].append(r)
        if len(r.get('options',[]))==4:by_option[(*scope(r),options(r))].append(r)
    base_keys={fingerprint(q) for q in base};matched=[];year_review=[];conflicts=[];tags=[];counts=collections.Counter();dup=collections.defaultdict(list);seen_refs=set()
    for q in base:
        fp=fingerprint(q);dup[fp].append(q['id'])
        exact,proposals=assess(q,index);year_review.extend(proposals)
        for r in exact:seen_refs.add(tuple(source_ref(r).values()))
        for p in proposals:
            for r in p['source_refs']:seen_refs.add(tuple(r.values()))
        # No automatic answer promotion, even when many mirrors agree.
        if exact:
            counts['exact_matched_questions']+=1
            matched.append({'question_id':q['id'],'refs':[source_ref(r) for r in exact]})
            v=correct_value(q)
            for r in exact:
                rv=correct_value(r)
                if v and rv and v!=rv:conflicts.append({'question_id':q['id'],'source':source_ref(r),'status':'candidate_conflict','source_answer_value_sha256':hashlib.sha256(rv.encode()).hexdigest()})
                if r.get('source_tags'):tags.append({'question_id':q['id'],'source':source_ref(r),'labels':r['source_tags'],'facets':r.get('facets',{}),'status':'candidate','method':'exact_text_options_context'})
    # Unmatched candidates remain separate; never infer a new official question from mismatch alone.
    additions=[];by=collections.Counter()
    for r in rows:
        if tuple(source_ref(r).values()) in seen_refs or fingerprint(r) in base_keys:continue
        by[(r['paper'],r['year'])]+=1
        additions.append({**r,'status':'unmatched_candidate_not_new_question','scoring_eligible':False})
    counts.update(base_records=len(base),source_records=len(rows),year_annotations=len(year_review),corroborated_year_candidates=sum(p['status']=='corroborated_candidate' for p in year_review),answer_conflicts=len(conflicts),tag_candidates=len(tags),exact_duplicate_groups=sum(len(v)>1 for v in dup.values()),unmatched_source_rows=len(additions))
    for name,data in [('exact-matches',matched),('year-annotation-review',year_review),('answer-conflicts',conflicts),('source-tag-candidates',tags),('unmatched-candidates',additions),('duplicates',[{'ids':v} for v in dup.values() if len(v)>1])]:lines(OUT/(name+'.jsonl'),data)
    dump(OUT/'reconciliation-summary.json',{'counts':dict(counts),'unmatched_by_paper_year':{f'{p}:{y}':n for (p,y),n in sorted(by.items())},'official_verified_added':0,'automatically_modified_questions':0})
    print('RECONCILIATION',json.dumps(dict(counts)),flush=True)
if __name__=='__main__':main()
