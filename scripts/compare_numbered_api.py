"""Use documented cursor API; compare question/answer facts, not copyrighted explanations."""
import json,collections,urllib.parse,time,re
from build_release import ROOT,OUT,get,norm
from compare_objective_reference import canonical,similarity,option_alignment
BASE='https://cortexdesk.in/api/open/questions'
def main():
    rows=[];cursor=None;seen=set();inventory=collections.Counter()
    for page in range(200):
        params={'limit':100}
        if cursor:params['cursor']=cursor
        data=json.loads(get(BASE+'?'+urllib.parse.urlencode(params)))
        batch=data['questions']
        for q in batch:
            inventory[str((q.get('exam'),q.get('bank'),q.get('format')))]+=1
            rows.append({k:q.get(k) for k in ('key','exam','bank','format','year','qno','stem','options','answer','passage','source','subject','topic')})
        cursor=data.get('nextCursor')
        if not cursor:break
        if cursor in seen:raise RuntimeError('repeated pagination cursor')
        seen.add(cursor);time.sleep(.5)
    else:raise RuntimeError('pagination limit reached')
    print('API_REFERENCE_INVENTORY',json.dumps(inventory), 'rows',len(rows))
    pools=collections.defaultdict(list)
    for x in rows:
        exam=str(x['exam']).lower();bank=str(x['bank']).lower()
        if not ('cse' in exam or 'civil' in exam or 'cse' in bank):continue
        if not isinstance(x['options'],list) or len(x['options'])!=4:continue
        if not x['year'] or not x['stem']:continue
        pools[x['year']].append(x)
    audit=[];stats=collections.defaultdict(collections.Counter);hints=[]
    for q in map(json.loads,(OUT/'questions.jsonl').open()):
        if q['paper'] not in ('prelims-gs1','prelims-csat'):continue
        st=stats[q['paper']];st['total']+=1
        opts=q.get('options',[]);matches=[]
        for x in pools[q['year']]:
            score=similarity(canonical(q['text']),canonical(x['stem']))
            if score<.82:continue
            al=option_alignment(list(map(canonical,opts)),list(map(canonical,x['options'])))
            if not al:continue
            perm,os=al
            matches.append((.7*score+.3*os,x,perm))
        matches.sort(key=lambda t:t[0],reverse=True)
        if not matches or len(matches)>1 and matches[0][0]-matches[1][0]<.045:st['unmatched_or_ambiguous']+=1;continue
        score,x,perm=matches[0];st['matched']+=1
        a=str(x['answer']).strip().upper()
        if a not in ('A','B','C','D'):
            m=re.fullmatch(r'\(?([A-D])\)?[.)]?',a)
            if m:a=m.group(1)
            else:
                hits=[i for i,o in enumerate(x['options']) if norm(o)==norm(x['answer'])]
                a=chr(65+hits[0]) if len(hits)==1 else ''
        ctx=bool(q.get('passage') or x.get('passage') or q.get('shared_stem') or re.search(r'\bpassage\b',q['text'],re.I))
        strict=norm(q['text'])==norm(x['stem']) and sorted(map(norm,opts))==sorted(map(norm,x['options'])) and not ctx
        result='uncompared'
        if ctx:result='context_pending'
        elif a in ('A','B','C','D') and q.get('answer') in ('A','B','C','D'):
            result='agreement' if perm[ord(q['answer'])-65]==ord(a)-65 else 'conflict'
        st[result]+=1
        if strict:st['strict_'+result]+=1
        audit.append(dict(question_id=q['id'],year=q['year'],paper=q['paper'],reference_number=x['qno'],reference_url=BASE,reference_key_claim='source_reported_not_independently_verified',match_score=round(score,4),strict_raw_evidence=strict,comparison=result,reference_answer_in_local_order=chr(65+perm.index(ord(a)-65)) if a in ('A','B','C','D') else None))
        if q['paper']=='prelims-gs1' and score>=.93:
            hints.append({'question_id':q['id'],'topic':str(x['topic'] or ''),'tags':'','subject':str(x['subject'] or '')})
    (OUT/'numbered-reference-audit.jsonl').write_text(''.join(json.dumps(x)+'\n' for x in audit))
    (OUT/'numbered-reference-coverage.json').write_text(json.dumps(stats,indent=2)+'\n')
    (ROOT/'numbered-mapping-hints.tmp.json').write_text(json.dumps(hints))
    print('NUMBERED_API_COMPARISON',json.dumps(stats))
if __name__=='__main__':main()
