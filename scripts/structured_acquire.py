"""Pinned structured-only acquisition. No OCR, code execution, or public release of upstream text."""
import csv, fnmatch, hashlib, io, json, os, pathlib, re, urllib.request, urllib.parse, collections
ROOT=pathlib.Path(__file__).resolve().parents[1]
OUT=ROOT/'hardening-review'
def dump(path, obj):path.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n')
def lines(path, rows):
    with path.open('w') as f:
        for row in rows:f.write(json.dumps(row,ensure_ascii=False,separators=(',',':'))+'\n')
def get(url):
    h={'User-Agent':'UPSC-study-database-audit'}
    if url.startswith('https://api.github.com/') and os.getenv('GH_TOKEN'):h['Authorization']='Bearer '+os.environ['GH_TOKEN']
    with urllib.request.urlopen(urllib.request.Request(url,headers=h),timeout=60) as r:
        raw=r.read(40000001)
    if len(raw)>40000000:raise ValueError('file exceeds 40 MB')
    return raw
def clean(x):return str(x or '').strip()
def year(x):
    try:y=int(x)
    except (ValueError,TypeError):return None
    return y if 1900<=y<=2100 else None
def opt(x):
    if isinstance(x,dict):x=[x.get(c,x.get(c.lower())) for c in 'ABCD']
    if not isinstance(x,list) or len(x)!=4 or not all(isinstance(o,str) and o.strip() for o in x):return []
    return [re.sub(r'^\s*\(?[a-dA-D]\)[. ]*','',o.strip()) for o in x]
def answer(x):
    m=re.fullmatch(r'\s*\(?([A-Da-d])\)?[.)]?\s*',clean(x))
    return m.group(1).upper() if m else None
def paper_for(p,id=''):
    s=clean(p).lower().replace('_',' ').replace('-',' ')
    if 'cds' in id.lower() or 'nda' in id.lower():return None
    if 'capf' in id.lower() or s in ('gai','capf paper1'):return 'capf-paper1'
    if s in ('gs paper 1','gs paper i','gs1','gs 1','gs','prelims gs1','paper 1','paper i'):return 'prelims-gs1'
    if s in ('gs paper 2','gs paper ii','csat','gs2','gs 2','prelims csat','paper 2','paper ii'):return 'prelims-csat'
    return None
def row(s,path,n,y,p,text,options=None,key=None,tags=None,number=None,subject=None,passage=None,shared=None,extra=None):
    if not y or not p or not clean(text):return None
    options=opt(options)
    if p.startswith(('prelims','capf')) and not options:return None
    return dict(source_id=s['id'],source_revision=s['sha'],source_path=path,source_record=str(n),year=y,paper=p,text=clean(text),options=options,answer=answer(key),source_tags=[clean(x) for x in (tags or []) if clean(x)],number=number,subject=subject,passage=clean(passage),shared_stem=clean(shared),facets=extra or {},redistribution='pending_rights_review')
def parse(s,path,raw):
    a=s['adapter'];t=raw.decode('utf-8-sig');out=[]
    if a in ('mous','microthemes','flag_report'):
        rs=list(csv.DictReader(io.StringIO(t)))
        if a=='flag_report':return [],{'quality_hints':len(rs),'fields':list(rs[0]) if rs else []}
        for i,r in enumerate(rs):
            micro=a=='microthemes';p=paper_for(r.get('Paper'),r.get('Id',''));y=year(r.get('Year'))
            o=[r.get(('Option_' if micro else 'Option ')+c) for c in 'ABCD']
            tags=[r.get('Subject'),r.get('Topics' if micro else 'Topic')]
            if micro:tags+=clean(r.get('Tags')).split('|')
            out.append(row(s,path,r.get('Id') or i,y,p,r.get('Question'),o,r.get('Correct_Answer' if micro else 'Correct Answer'),tags,passage=r.get('Passage'),extra={'difficulty_source':r.get('Difficulty')}))
    elif a in ('exam_website','testbook'):
        rs=json.loads(t);assert isinstance(rs,list)
        for i,r in enumerate(rs):
            if not isinstance(r,dict):continue
            match=re.search(r'20\d{2}',path)
            y=year(r.get('year') or (match.group() if match else None))
            out.append(row(s,path,r.get('id',i),y,'prelims-gs1',r.get('question'),r.get('options'),r.get('answer'),[r.get('subject'),r.get('section'),r.get('theme'),r.get('micro_topic')],extra={'difficulty_source':r.get('difficulty'),'nature_source':r.get('nature')}))
    elif a=='star':
        data=json.loads(t)
        for group,rs in data.items():
            if not isinstance(rs,list):continue
            for i,r in enumerate(rs):
                if not isinstance(r,dict):continue
                p={'GSI':'mains-gs1','GSII':'mains-gs2','GSIII':'mains-gs3','GSIV':'mains-gs4','ESSAY':'mains-essay'}.get(re.sub(r'[^A-Z]','',group.upper()))
                out.append(row(s,path,r.get('Id',i),year(r.get('Year')),p,r.get('Question'),extra={'marks':r.get('Marks'),'word_limit':r.get('WordLimit')}))
    elif a=='topperscopy':
        for group in json.loads(t)['subjects']:
            k=group.get('key','')
            if not k.startswith('cse-'):continue
            p={'cse-gs1':'mains-gs1','cse-gs2':'mains-gs2','cse-gs3':'mains-gs3','cse-gs4':'mains-gs4','cse-essay':'mains-essay'}.get(k,'mains-optional')
            for i,r in enumerate(group.get('questions',[])):
                out.append(row(s,path,r.get('id',i),year(r.get('y')),p,r.get('t'),number=r.get('q'),subject=group.get('name'),extra={'paper_number':r.get('n'),'marks':r.get('m'),'word_limit':r.get('w')}))
    elif a=='analysis':
        # Metadata only: question numbers are not safe joins across booklet series.
        return [],{'numbered_hints':len(re.findall(r'\bq:\s*\d+',t)),'requires_booklet_alignment':True}
    elif a=='dashboard':
        # Parse JSON wrapper, never execute source JS. Record schema, do not guess row identities.
        d=json.loads(t[t.index('{'):t.rindex('}')+1])
        return [],{'top_level_keys':list(d),'array_sizes':{k:len(v) for k,v in d.items() if isinstance(v,list)},'meta':d.get('meta',{})}
    else:raise ValueError('unknown adapter')
    return [r for r in out if r],{'rejected':sum(r is None for r in out)}
def main():
    OUT.mkdir(exist_ok=True);report=[];records=[]
    for s in json.loads((ROOT/'sources/structured-sources.json').read_text()):
        result={'id':s['id'],'revision':s['sha'],'files':[],'count':0,'coverage':{},'status':'pending'}
        paths=s.get('files',[])
        try:
            if s.get('glob'):
                tree=json.loads(get('https://api.github.com/repos/'+s['repo']+'/git/trees/'+s['sha']+'?recursive=1'))
                paths=[e['path'] for e in tree['tree'] if e['type']=='blob' and fnmatch.fnmatchcase(e['path'],s['glob'])]
            if not paths:result['status']='export_required';result['blocker']=s.get('blocker','No matching files')
            for path in sorted(paths):
                try:
                    url='https://raw.githubusercontent.com/'+s['repo']+'/'+s['sha']+'/'+urllib.parse.quote(path,safe='/')
                    raw=get(url);rows,meta=parse(s,path,raw);records.extend(rows);result['count']+=len(rows)
                    result['files'].append(dict(path=path,sha256=hashlib.sha256(raw).hexdigest(),bytes=len(raw),records=len(rows),**meta))
                    for r in rows:
                        k=f"{r['paper']}:{r['year']}";result['coverage'][k]=result['coverage'].get(k,0)+1
                    print('ACQUIRED',s['id'],path,len(rows),flush=True)
                except Exception as e:result['files'].append(dict(path=path,error=str(e)));print('SOURCE_ERROR',s['id'],path,str(e),flush=True)
            if paths:result['status']='partial' if any('error' in x for x in result['files']) else 'acquired' if result['count'] else 'metadata_only'
        except Exception as e:result.update(status='failed',error=str(e))
        report.append(result)
    lines(OUT/'normalized-source-records.jsonl',records)
    dump(OUT/'source-inventory.json',report)
    print('SOURCE_COUNTS',json.dumps({r['id']:r['count'] for r in report}),flush=True)
    if not records:raise RuntimeError('No structured records acquired')
if __name__=='__main__':main()
