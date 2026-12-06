"""Structured HTML acquisition of UPSC CSE literature optionals. No OCR.
Only original questions, never model answers. Review-stage artifacts only.
"""
import collections,concurrent.futures,hashlib,json,pathlib,re,urllib.request,urllib.parse,time
from bs4 import BeautifulSoup
from b004_literature import LANGS
LANGS=[lang for lang in LANGS if lang != 'kashmiri']
ROOT=pathlib.Path(__file__).resolve().parents[1]
OUT=ROOT/'literature-review'
BASE='https://optionalprovince.com'
META=re.compile(r'\[((?:19|20)\d{2})/([^\]\n]+)\]')
QNUM=re.compile(r'^[1-8](?:[a-z]|[ivx]+)(?:[ivx]+|\d+)?$|^[1-8]$',re.I)
ALIASES={'santhali':['santhali','santali'],'odia':['odia','oriya']}
def fetch(url):
    for attempt in range(3):
        try:
            req=urllib.request.Request(url,headers={'User-Agent':'UPSCStudyDatabase/0.0.4'})
            with urllib.request.urlopen(req,timeout=35) as f:return BeautifulSoup(f.read(),'html.parser'),f.geturl()
        except Exception:
            if attempt==2:raise
            time.sleep(attempt+1)
def text(n):return n.get_text(' ',strip=True)
def links(soup,url):
    for a in soup.select('a[href]'):
        yield urllib.parse.urljoin(url,a['href']),text(a)
def heading(soup):return ' '.join(text(n) for n in soup.select('title,h1'))
def paper_num(s):
    m=re.search(r'\bpaper[\s_-]*(ii|i|[12])\b',s,re.I)
    return {'i':1,'ii':2,'1':1,'2':2}.get(m[1].lower()) if m else None
def allowed(soup,lang):
    h=heading(soup).lower()
    return 'upsc' in h and 'literature' in h and any(x in h for x in ALIASES.get(lang,[lang])) and not re.search(r'\b(?:uppsc|bpsc|mppsc|jkpsc|ugc net)\b',h)
def parse_unit(soup,url,lang,paper):
    if not allowed(soup,lang):raise ValueError('page identity not established')
    result=[];rejected=0
    for n in soup.select('li,p,div'):
        if n.find(['li','p','div']):continue
        raw=n.get_text(' ',strip=True)
        m=META.search(raw)
        if not m:continue
        parts=m[2].split('/')
        qn=parts[-1].strip().lower()
        if not QNUM.fullmatch(qn):continue
        year=int(m[1])
        if not 1979<=year<=2026:continue
        mark=next((re.fullmatch(r'(\d+(?:\.\d+)?)m(?:\s*Q)?',p.strip(),re.I) for p in parts[:-1] if re.fullmatch(r'(\d+(?:\.\d+)?)m(?:\s*Q)?',p.strip(),re.I)),None)
        if not mark:continue
        tail=raw[m.end():].strip()
        actual=paper_num(tail) or paper
        if not actual:rejected+=1;continue
        stem=raw[:m.start()].strip()
        img=n.find('img')
        if not img and not stem:
            sibling=n.find_next_sibling()
            if sibling:img=sibling.find('img') if sibling.name!='img' else sibling
        image=urllib.parse.urljoin(url,img.get('src','')) if img and img.get('src') else None
        if len(stem)<8 or image:rejected+=1;continue
        h=n.find_previous(['h2','h3','h4'])
        topic=text(h) if h else ''
        word_limit=next((int(p.strip()[:-1]) for p in parts if re.fullmatch(r'\d+w',p.strip())),None)
        result.append({'id':f'cse-{year}-literature-{lang}-{actual}-{qn}','exam':'upsc-cse','year':year,'paper':'mains-optional','subject':lang.title()+' Literature','paper_number':actual,'number':qn,'text':stem if len(stem)>=8 else '', 'image_reference':image,'marks':float(mark[1]) if not mark[0].endswith(' Q') else None,'word_limit':word_limit,'topics':[],'source':{'url':url,'provider':'optionalprovince','metadata_code':m[0]},'verification':'unverified','answer_status':'unavailable','requires_review':True,'source_topic_candidate':topic})
    return result,rejected
def acquire(lang):
    errors=[];index=None
    for alias in ALIASES.get(lang,[lang]):
        try:
            index,url=fetch(f'{BASE}/{alias}-literature/pyqs/')
            if not allowed(index,lang):raise ValueError('index identity not established')
            break
        except Exception as e:errors.append(str(e));index=None
    if index is None:return [],{'errors':errors,'units':0}
    units={}
    for table in index.select('table'):
        h=table.find_previous(['h2','h3'])
        p=paper_num(text(h)) if h else None
        if not p:continue
        for u,label in links(table,url):
            if urllib.parse.urlparse(u).hostname not in ('optionalprovince.com','www.optionalprovince.com'):continue
            if u.rstrip('/')==url.rstrip('/') or 'question-papers' in u or 'syllabus' in u or 'analysis' in u:continue
            units[u]=p
    if not units:
        for a in index.select('a[href]'):
            u=urllib.parse.urljoin(url,a['href'])
            if urllib.parse.urlparse(u).hostname not in ('optionalprovince.com','www.optionalprovince.com'):continue
            if '/pyqs/' not in u or u.rstrip('/')==url.rstrip('/'):continue
            h=a.find_previous(['h2','h3'])
            p=paper_num(text(h)) if h else None
            if p:units[u]=p
    rows=[];rejected=0
    for u,p in units.items():
        try:
            soup,actual=fetch(u)
            rr,rej=parse_unit(soup,actual,lang,p);rows.extend(rr);rejected+=rej
        except Exception as e:errors.append(f'{u}: {e}')
    return rows,{'units':len(units),'rejected':rejected,'errors':errors}
def main():
    OUT.mkdir(exist_ok=True)
    by={};conflicts=[];unique={}
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        for lang,(rows,report) in zip(LANGS,pool.map(acquire,LANGS)):
            for q in rows:
                old=unique.get(q['id'])
                if old is None:unique[q['id']]=q
                elif (old['text'],old['image_reference'],old['marks'])!=(q['text'],q['image_reference'],q['marks']):
                    conflicts.append({'id':q['id'],'sources':[old['source'],q['source']]})
                    old['requires_review']=True
            by[lang]={**report,'raw':len(rows),'unique':sum(q['subject']==lang.title()+' Literature' for q in unique.values())}
            print('LITERATURE_LANGUAGE',lang,json.dumps(by[lang],ensure_ascii=False),flush=True)
    bad={c['id'] for c in conflicts}
    clean=[q for q in unique.values() if q['id'] not in bad]
    (OUT/'optionalprovince-candidates.jsonl').write_text(''.join(json.dumps(q,ensure_ascii=False)+'\n' for q in clean),encoding='utf-8')
    (OUT/'conflicts.json').write_text(json.dumps(conflicts,ensure_ascii=False,indent=2))
    report={'status':'candidate' if clean else 'failed_empty','unique_nonconflicting':len(clean),'conflicting_ids':len(bad),'by_language':by,'ocr_used':False,'excluded_languages':['kashmiri'],'image_only_policy':'skip','nextgenpsc':'adapter pending','unlockias':'adapter pending'}
    (OUT/'structured-summary.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
    print('LITERATURE_STRUCTURED_SUMMARY',json.dumps(report,ensure_ascii=False))
    if not clean:raise SystemExit('No structured literature questions acquired')
if __name__=='__main__':main()
