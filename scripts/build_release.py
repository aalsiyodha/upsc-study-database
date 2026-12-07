"""Build a conservative, reproducible Study Lab candidate release."""
import collections, hashlib, json, pathlib, re, unicodedata, urllib.request
ROOT=pathlib.Path(__file__).resolve().parents[1]
DATA=ROOT/'data'
OUT=ROOT/'release'
def norm(s):
    return re.sub(r'\s+',' ',unicodedata.normalize('NFKC',str(s)).casefold()).strip()
def key(q):
    return (q['year'],q['paper'],norm(q.get('subject','')) if not q.get('options') else '',str(q.get('paper_number','')) if not q.get('options') else '',norm(q.get('passage') or ''),norm(q.get('shared_stem') or ''),norm(q['text']),tuple(sorted(norm(o) for o in q.get('options',[]))))
def get(url):
    # Retry transient transport failures and throttling, not permanent HTTP errors.
    import time, http.client, urllib.error
    for attempt in range(5):
        try:
            with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'StudyDatabase/1.0'}),timeout=45) as f:
                return f.read()
        except urllib.error.HTTPError as exc:
            if exc.code not in (408, 429, 500, 502, 503, 504) or attempt == 4:
                raise
            retry_after=exc.headers.get('Retry-After','')
            delay=min(60,max(2**attempt,int(retry_after))) if retry_after.isdigit() else 2**attempt
        except (urllib.error.URLError, OSError, http.client.HTTPException) as exc:
            if attempt == 4:
                raise
            delay=2**attempt
        print('FETCH_RETRY',attempt+1,url,delay,flush=True)
        time.sleep(delay)
def reference():
    base='https://api.github.com/repos/mailmeatdarshan/UPSC---TestBook'
    sha=json.loads(get(base+'/commits/main'))['sha']
    entries=json.loads(get(base+'/git/trees/'+sha+'?recursive=1'))['tree']
    idx=collections.defaultdict(list)
    for e in entries:
        path=e['path']
        if not path.startswith('web-app/public/upsc_jsons/') or not path.endswith('.json'):continue
        m=re.search(r'20\d{2}',path)
        if not m:continue
        year=int(m.group())
        url='https://raw.githubusercontent.com/mailmeatdarshan/UPSC---TestBook/'+sha+'/'+path
        try: rows=json.loads(get(url))
        except Exception as ex: print('Reference download failed',year,ex);continue
        if not isinstance(rows,list):continue
        for q in rows:
            if not isinstance(q,dict):continue
            opts=q.get('options')
            if not isinstance(opts,dict):continue
            opts={str(k).upper():norm(v) for k,v in opts.items()}
            ans=str(q.get('answer','')).upper()
            if set(opts)!=set('ABCD') or ans not in opts or not q.get('question'):continue
            idx[(year,norm(q['question']),tuple(sorted(opts.values())))].append((opts[ans],url))
    return idx
def main():
    OUT.mkdir(exist_ok=True)
    report=collections.Counter(); by=collections.Counter(); groups=collections.defaultdict(list); ids=collections.Counter()
    for p in sorted(DATA.glob('*/*.json')):
        if p.parent.name not in ('prelims','mains','capf'):continue
        rows=json.loads(p.read_text())
        if not isinstance(rows,list):continue
        for q in rows:
            if not isinstance(q,dict) or not all(q.get(k) for k in ('id','year','paper','text','source')) or not isinstance(q.get('year'),int):report['invalid']+=1;continue
            report['input']+=1;ids[q['id']]+=1;groups[key(q)].append(q)
    try: ref=reference()
    except Exception as e: print('Cross-check unavailable:',e);ref={};report['reference_error']=1
    report['reference_match_keys']=len(ref)
    output=[]
    for group in groups.values():
        q=dict(group[0]);report['duplicate_rows']+=len(group)-1
        opts=q.get('options',[])
        q['release_status']='candidate'
        q['topic_mapping_status']='upstream_unreviewed' if q.get('topics') else 'unmapped'
        if not q.get('topics') and q.get('subject'):q['topics']=[q['subject']];q['topic_mapping_status']='paper_level_only'
        if opts:
            if len(opts)!=4 or len(set(map(norm,opts)))!=4 or not all(norm(o) for o in opts):report['invalid_options']+=1;continue
            q['answer_check']='unverified'
            values=set()
            for row in group:
                a=row.get('answer')
                if a in ('A','B','C','D'):values.add(norm(row['options'][ord(a)-65]))
            if len(values)>1:q['answer_check']='conflict'
            hits=ref.get((q['year'],norm(q['text']),tuple(sorted(map(norm,opts)))),[]) if q['paper']=='prelims-gs1' else []
            if hits:
                vals={v for v,u in hits}
                q['answer_check']='cross_source_agrees' if len(values)==1 and vals==values else 'conflict'
                q['answer_check_sources']=sorted({u for v,u in hits})
            if q.get('answer_status')=='official' and q.get('verification')=='official_checked' and q.get('answer_check')!='conflict':q['answer_check']='official'
            report[q['answer_check']]+=1
            q['scoring_eligible']=q['answer_check'] in ('official','cross_source_agrees') and q.get('answer') in ('A','B','C','D') and not q.get('requires_review') and not q.get('image_reference')
        else:q['scoring_eligible']=False
        if ids[q['id']]>len(group):q['id']=q['id']+'-'+hashlib.sha256(repr(key(q)).encode()).hexdigest()[:12]
        report['scoring_eligible']+=int(q['scoring_eligible']);by[f"{q['paper']}:{q['year']}"]+=1;output.append(q)
    output.sort(key=lambda q:(q['paper'],q['year'],q['id']))
    raw=''.join(json.dumps(q,ensure_ascii=False,separators=(',',':'))+'\n' for q in output).encode()
    (OUT/'questions.jsonl').write_bytes(raw)
    manifest={'status':'candidate_not_officially_complete','records':len(output),'sha256':hashlib.sha256(raw).hexdigest(),'checks':dict(report),'by_paper_year':dict(sorted(by.items())),'limitations':['CAPF and missing language/literature papers not established','cross-source agreement is not official verification','topic labels are not independently reviewed','underlying content rights require review before public redistribution']}
    (OUT/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    print(json.dumps(manifest,indent=2))
if __name__=='__main__':main()
