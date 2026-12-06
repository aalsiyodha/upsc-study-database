"""Independent objective-paper comparison. Only aggregate results are publishable by default."""
import csv,io,json,collections,re,unicodedata,hashlib,itertools
from difflib import SequenceMatcher
from build_release import ROOT,OUT,get
BASE='https://raw.githubusercontent.com/mahavishnu47/upsc-prelims-microthemes/fafb8b76fa5c65da890cf5e8ff7c82c572a73337/'
def norm(s):
    s=unicodedata.normalize('NFKC',str(s)).casefold()
    return ' '.join(re.findall(r'\w+',s))
def read(path):
    from urllib.parse import quote
    return list(csv.DictReader(io.StringIO(get(BASE+quote(path,safe='/')).decode('utf-8-sig'))))
def canonical(s):
    s=unicodedata.normalize('NFKC',str(s)).casefold().replace('’',"'")
    s=re.sub(r'^\s*(?:question\s*)?\d+[.)]\s+','',s)
    s=re.sub(r'\b(?:statement|pair)\s+([ivx]+)\b',r'\1',s)
    for a,b in [('iii','3'),('ii','2'),('iv','4'),('i','1')]:
        s=re.sub(r'\b'+a+r'\b',b,s)
    return norm(s)
def similarity(a,b):
    if a==b:return 1.0
    if not a or not b:return 0.0
    x,y=set(a.split()),set(b.split())
    j=len(x&y)/max(1,len(x|y))
    if j<.35:return j
    return .5*j+.5*SequenceMatcher(None,a,b,autojunk=False).ratio()
def option_alignment(a,b):
    if len(a)!=4 or len(b)!=4:return None
    # Never fuzzy-match numerical answers or short options.
    def score(x,y):
        if x==y:return 1.
        if min(len(x),len(y))<12 or re.findall(r'\d+',x)!=re.findall(r'\d+',y):return 0.
        return similarity(x,y)
    m=[[score(x,y) for y in b] for x in a]
    candidates=sorted(((min(m[i][p[i]] for i in range(4)),sum(m[i][p[i]] for i in range(4))/4,p) for p in itertools.permutations(range(4))),reverse=True)
    floor,avg,p=candidates[0]
    if floor<.88 or avg<.95 or avg-candidates[1][1]<.08:return None
    return p,avg
def subject_family(s):
    s=norm(s)
    for family,aliases in [('history',('history','ancient','medieval','modern india','art culture','art and culture')),('polity',('polity','governance','constitution')),('economy',('economy','economics','finance')),('geography',('geography',)),('environment',('environment','ecology')),('science',('science','technology')),('ir',('international relations',)),('current',('current affairs',)),('aptitude',('quantitative','mathematics')),('reasoning',('reasoning',)),('reading',('comprehension',))]:
        if any(a in s for a in aliases):return family
    return None
def main():
    OUT.mkdir(exist_ok=True)
    stats=collections.defaultdict(collections.Counter); refs=collections.defaultdict(list); pools=collections.defaultdict(list); details=[]; hints=[]; seen_ref=collections.defaultdict(set)
    for kind,folder,years in [('prelims-gs1','gs',range(2011,2027)),('prelims-csat','csat',range(2013,2027))]:
        for y in years:
            try:rows=read(f'PRELIMS/{folder}/UPSC_PYQ_{y}_{"GS" if folder=="gs" else "CSAT"}.csv')
            except Exception as e:print('Reference unavailable',kind,y,e);continue
            for q in rows:
                opts=[norm(q.get('Option_'+c,'')) for c in 'ABCD'];a=q.get('Correct_Answer','').strip().upper()
                if len(set(opts))!=4 or not all(opts) or a not in ('A','B','C','D'):continue
                stem=canonical(q.get('Question',''));copts=[canonical(q.get('Option_'+c,'')) for c in 'ABCD']
                if not stem or len(set(copts))!=4 or not all(copts):continue
                rid=str(q.get('ID') or q.get('Id') or hashlib.sha256(repr((stem,copts)).encode()).hexdigest())
                record=(stem,copts,a,q,rid)
                refs[(kind,y,tuple(sorted(copts)))].append(record)
                pools[(kind,y)].append(record)
                stats[f'{kind}:{y}']['reference_valid']+=1
    for line in (OUT/'questions.jsonl').open():
        q=json.loads(line);kind=q['paper']
        if kind not in ('prelims-gs1','prelims-csat'):continue
        y=q['year'];s=stats[f'{kind}:{y}'];s['local']+=1
        opts=[canonical(o) for o in q.get('options',[])];stem=canonical(q['text'])
        candidates=[]
        for other,bopts,ans,row,rid in pools[(kind,y)]:
            st=similarity(stem,other)
            if st<.67:continue
            align=option_alignment(opts,bopts)
            if align is None:
                if st>=.90:s['high_stem_option_mismatch_candidates']+=1
                continue
            perm,os=align
            # Passage-dependent questions cannot establish answer agreement from stem alone.
            passage_dependent=bool(q.get('passage')) or bool(re.search(r'\b(passage|above passage|following passage)\b',stem))
            if st<.82 or (min(len(stem.split()),len(other.split()))<8 and st<.98):continue
            score=.7*st+.3*os
            candidates.append((score,st,os,perm,ans,row,rid,passage_dependent))
        candidates.sort(key=lambda v:v[0],reverse=True)
        if not candidates:s['unmatched']+=1;continue
        if len(candidates)>1 and candidates[0][0]-candidates[1][0]<.045:s['ambiguous']+=1;continue
        score,st,os,perm,ans,row,rid,passage_dependent=candidates[0]
        s['unique_question_match']+=1
        seen_ref[(kind,y)].add(rid)
        tier='strict' if st>=.97 and os==1 else 'fuzzy_candidate'
        s[tier]+=1
        local=q.get('answer')
        outcome='not_compared'
        if passage_dependent:s['passage_context_unverified']+=1;outcome='context_pending'
        elif local in ('A','B','C','D'):
            outcome='agreement' if perm[ord(local)-65]==ord(ans)-65 else 'conflict'
            s['answer_'+outcome]+=1
            s[tier+'_answer_'+outcome]+=1
        else:s['answer_missing']+=1
        tags=q.get('topics') or []
        left=subject_family(tags[0]) if tags else None;right=subject_family(row.get('Subject',''))
        family='unclassified'
        if left and right:
            family='agreement' if left==right else 'conflict'
            s['subject_'+family]+=1
        if len(tags)>1 and row.get('Topics'):
            s['both_have_topic_labels']+=1
            if norm(tags[1])==norm(row['Topics']):s['topic_exact_label_agreement']+=1
            elif similarity(norm(tags[1]),norm(row['Topics']))>=.65:s['topic_similar_label_candidate']+=1
            else:s['topic_different_label']+=1
        # Exact raw comparison retains mathematical signs, negations and punctuation.
        from build_release import norm as strict_norm
        raw_opts=[strict_norm(o) for o in q.get('options',[])]
        ref_opts=[strict_norm(row.get('Option_'+c,'')) for c in 'ABCD']
        strict_evidence=(strict_norm(q['text'])==strict_norm(row.get('Question','')) and len(set(raw_opts))==4 and sorted(raw_opts)==sorted(ref_opts) and not passage_dependent and not q.get('shared_stem'))
        if kind=='prelims-gs1' and family!='conflict' and st>=.90 and os>=.98:
            hints.append({'question_id':q['id'],'subject':row.get('Subject',''),'topic':row.get('Topics',''),'tags':row.get('Tags','')})
        details.append({'strict_raw_evidence':strict_evidence,'reference_revision':BASE.split('/')[-2],'question_id':q['id'],'paper':kind,'year':y,'tier':tier,'stem_score':round(st,4),'option_score':round(os,4),'answer_comparison':outcome,'subject_comparison':family})
    for (kind,y),rows in pools.items():
        stats[f'{kind}:{y}']['reference_unmatched']=len({x[4] for x in rows}-seen_ref[(kind,y)])
    for y in range(2013,2025):
        try:rows=read(f'output/capf/capf {y}/capf_{y}_GAI.csv')
        except Exception as e:print('CAPF unavailable',y,e);continue
        s=stats[f'capf-paper1:{y}'];s['reference_rows']=len(rows)
        seen=set()
        for q in rows:
            opts=[norm(q.get('Option_'+c,'')) for c in 'ABCD'];stem=norm(q.get('Question',''));a=q.get('Correct_Answer','').strip().upper()
            if not stem or len(set(opts))!=4 or not all(opts):s['invalid']+=1;continue
            key=(stem,tuple(sorted(opts)))
            if key in seen:s['duplicate']+=1;continue
            seen.add(key);s['valid_unique']+=1
            if a in ('A','B','C','D'):s['answer_present_unverified']+=1
    report={'status':'independent_comparison_not_official','by_paper_year':dict(stats),'totals':{}}
    for p in ('prelims-gs1','prelims-csat','capf-paper1'):
        total=collections.Counter()
        for k,v in stats.items():
            if k.startswith(p+':'):total.update(v)
        report['totals'][p]=dict(total)
    (ROOT/'reference-mapping-hints.tmp.json').write_text(json.dumps(hints,ensure_ascii=False))
    (OUT/'independent-match-audit.jsonl').write_text(''.join(json.dumps(x)+'\n' for x in details))
    (OUT/'independent-comparison.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2))
if __name__=='__main__':main()
