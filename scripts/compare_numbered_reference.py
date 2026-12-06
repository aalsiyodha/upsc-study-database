"""Compare numbered UPSC paper pages against local question records, without importing explanations."""
import json,re,collections,hashlib,time
from bs4 import BeautifulSoup
from build_release import OUT,get,norm
from compare_objective_reference import canonical,similarity,option_alignment
BASE='https://cortexdesk.in/paper/cse-{year}-{paper}/read'
def paper(y,p):
    url=BASE.format(year=y,paper=p)
    raw=get(url); soup=BeautifulSoup(raw,'html.parser')
    rows=[]
    for h in soup.find_all('h2'):
        stem=h.get_text(' ',strip=True)
        parent=h.parent
        for _ in range(5):
            if parent is None:break
            txt=parent.get_text('\n',strip=True)
            matches=re.findall(r'Source:\s*UPSC CSE\s+\d{4}.*?Q(\d+)',txt,re.I)
            if len(matches)==1 and re.search(r'Answer:',txt,re.I):break
            if len(matches)>1:parent=None;break
            parent=parent.parent
        if parent is None or len(matches)!=1:continue
        num=int(matches[0]); a=re.search(r'(?:Correct\s+)?Answer\s*:\s*(?:\(([a-d])\)|([a-d])(?:[.)]|\s|$))',txt,re.I)
        opts=[]
        for li in parent.find_all('li'):
            z=li.get_text(' ',strip=True)
            z=re.sub(r'^[a-d]\s*[.)]?\s+', '',z,flags=re.I)
            if z:opts.append(z)
        if len(opts)!=4:
            continue
        rows.append(dict(number=num,stem=stem,options=opts,answer=(a.group(1) or a.group(2)).upper() if a else None,url=url))
    unique={x['number']:x for x in rows}
    print('CORTEX_PAPER',y,p,len(unique), 'answers',sum(bool(x['answer']) for x in unique.values()), 'expected',100 if p=='gs1' else 80)
    return list(unique.values())
def main():
    local=collections.defaultdict(list)
    for q in map(json.loads,(OUT/'questions.jsonl').open()):
        if q['paper'] in ('prelims-gs1','prelims-csat'):local[q['year'],q['paper']].append(q)
    report={}; audit=[]; missing=[]
    for y in range(2013,2027):
        for p in ('gs1','csat'):
            key='prelims-'+p; qs=local[y,key]; stats=collections.Counter(local=len(qs))
            try:refs=paper(y,p)
            except Exception as e:print('CORTEX_ERROR',y,p,repr(e));refs=[]
            stats['reference_parsed']=len(refs)
            stats['expected']=100 if p=='gs1' else 80
            seen=set()
            for ref in refs:
                matches=[]
                for q in qs:
                    st=similarity(canonical(ref['stem']),canonical(q['text']))
                    if st<.82:continue
                    a=option_alignment([canonical(x) for x in q.get('options',[])],[canonical(x) for x in ref['options']])
                    if a is None:continue
                    perm,os=a
                    matches.append((.7*st+.3*os,q,perm))
                matches.sort(key=lambda x:x[0],reverse=True)
                if not matches:
                    missing.append(dict(year=y,paper=key,series='A',number=ref['number'],source_url=ref['url'],reason='no_matching_local_question'))
                    stats['unmatched_reference']+=1;continue
                if len(matches)>1 and matches[0][0]-matches[1][0]<.045:
                    stats['ambiguous_reference']+=1;continue
                score,q,perm=matches[0];seen.add(q['id']);stats['matched_reference']+=1
                strict=(norm(ref['stem'])==norm(q['text']) and sorted(map(norm,ref['options']))==sorted(map(norm,q['options'])) and not q.get('passage') and not q.get('shared_stem') and not re.search(r'\bpassage\b',q['text'],re.I))
                ans=q.get('answer');r=ref['answer']
                status='uncompared'
                if ans in ('A','B','C','D') and r in ('A','B','C','D'):
                    status='agreement' if perm[ord(ans)-65]==ord(r)-65 else 'conflict'
                stats[status]+=1
                if strict:stats['strict_'+status]+=1
                audit.append(dict(question_id=q['id'],year=y,paper=key,series='A',reference_number=ref['number'],reference_url=ref['url'],reference_key_claim='provisional' if y==2026 else 'final',match_score=round(score,4),strict_raw_evidence=strict,comparison=status))
            stats['local_unmatched']=len(qs)-len(seen)
            report[f'{y}:{key}']=dict(stats)
            time.sleep(.6)
    (OUT/'numbered-reference-audit.jsonl').write_text(''.join(json.dumps(x)+'\n' for x in audit))
    (OUT/'numbered-reference-missing.jsonl').write_text(''.join(json.dumps(x)+'\n' for x in missing))
    (OUT/'numbered-reference-coverage.json').write_text(json.dumps(report,indent=2)+'\n')
    print('NUMBERED_REFERENCE_COVERAGE',json.dumps(report))
if __name__=='__main__':main()
