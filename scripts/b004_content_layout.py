"""Explicit layout recovery; never infer columns from spaces. Raw text is immutable."""
import collections,hashlib,json,re
from b004_map import ROOT,rows,lines,write
OUT=ROOT/'release'
CUE=re.compile(r'\b(?:following pairs|pairs given|correctly matched|match\s+(?:the|list)|list\s*[-–]?\s*(?:i|ii|1|2)\b|following table|table below|given table|tabulated|column\s*[-–]?\s*[iab12])\b',re.I)
def digest(s):return hashlib.sha256(s.encode('utf-8')).hexdigest()
def display(s):return s.replace('\\r\\n','\n').replace('\\n','\n').replace('\\r','\n').replace('\r\n','\n').replace('\r','\n')
def valid(bs):
    if not isinstance(bs,list) or not bs:return False
    for b in bs:
        if not isinstance(b,dict):return False
        if b.get('type')=='text':
            if not isinstance(b.get('text'),str):return False
        elif b.get('type')=='table':
            h=b.get('headers');r=b.get('rows')
            if not isinstance(h,list) or len(h)<2 or not all(isinstance(x,str) for x in h) or not isinstance(r,list) or not r:return False
            if any(not isinstance(a,list) or len(a)!=len(h) or not all(isinstance(x,str) for x in a) for a in r):return False
        else:return False
    return True
def linear(bs):return ' '.join(b['text'] if b['type']=='text' else ' '.join(b['headers']+[c for row in b['rows'] for c in row]) for b in bs)
def ws(s):return re.sub(r'\s+',' ',s).strip()
def cells(l):
    l=l.strip()
    if not l.startswith('|') or not l.endswith('|') or '\\|' in l:return None
    return [x.strip() for x in l[1:-1].split('|')]
def markdown(t):
    ls=t.splitlines();bs=[];start=0;i=0
    while i+2<len(ls):
        h=cells(ls[i]);sep=cells(ls[i+1])
        if not h or len(h)<2 or not sep or len(sep)!=len(h) or not all(re.fullmatch(r':?-{3,}:?',x) for x in sep):
            i+=1;continue
        j=i+2;rs=[]
        while j<len(ls) and ls[j].strip().startswith('|'):
            row=cells(ls[j])
            if not row or len(row)!=len(h):return None
            rs.append(row);j+=1
        if not rs:return None
        if i>start:bs.append({'type':'text','text':'\n'.join(ls[start:i])})
        bs.append({'type':'table','headers':h,'rows':rs});start=j;i=j
    if not bs:return None
    if start<len(ls):bs.append({'type':'text','text':'\n'.join(ls[start:])})
    return bs
def tabs(t):
    if not CUE.search(t):return None
    ls=t.splitlines();ix=[i for i,l in enumerate(ls) if '\t' in l]
    if len(ix)<3 or ix!=list(range(ix[0],ix[-1]+1)):return None
    i,j=ix[0],ix[-1]+1;cs=[l.split('\t') for l in ls[i:j]]
    if len(cs[0])<2 or any(len(x)!=len(cs[0]) or not all(c.strip() for c in x) for x in cs):return None
    if re.match(r'\s*(?:\d+|[IVXLCDM]+)[.)]',cs[0][0],re.I):return None
    # Header must be an explicit list/column heading or named header reviewed separately.
    if not all(re.search(r'\b(?:list|column)\b',c,re.I) for c in cs[0]):return None
    b=[]
    if i:b.append({'type':'text','text':'\n'.join(ls[:i])})
    b.append({'type':'table','headers':cs[0],'rows':cs[1:]})
    if j<len(ls):b.append({'type':'text','text':'\n'.join(ls[j:])})
    return b if ws(linear(b))==ws(t) else None
def classify(q,curated):
    raw=q['text'];t=display(raw);e=curated.get(q['id']);bs=None
    if e:
        if e.get('source_text')!=raw or not valid(e.get('content_blocks')) or ws(linear(e['content_blocks']))!=ws(t):return None,'curated_evidence_mismatch',None
        bs=e['content_blocks'];method='source_transcription_curated'
    else:
        bs=markdown(t);method='explicit_markdown_delimiters'
        if not bs:bs=tabs(t);method='explicit_tab_delimiters'
    if bs and valid(bs):
        return bs,'structured',{'method':method,'text_sha256':digest(raw),'source_url':q['source']['url'],'official_layout_verified':False,'evidence_note':e.get('evidence_note') if e else 'Explicit retained delimiters'}
    if CUE.search(t) or re.search(r'(?m)^.*\S[ \t]{3,}\S.*$',t) or q.get('content_blocks'):
        return None,'layout_review_required',None
    return None,'no_layout_signal',None
def process(qs,curated):
    counts=collections.defaultdict(collections.Counter);review=[];out=[]
    for old in qs:
        q=dict(old);bs,status,evidence=classify(q,curated);q['content_structure_status']=status
        if bs:
            q['content_blocks']=bs;q['content_structure_evidence']=evidence
        else:
            q.pop('content_blocks',None);q.pop('content_structure_evidence',None)
            if status!='no_layout_signal':
                q['layout_review_required']=True;q['practice_eligible']=False;q['scoring_eligible']=False
                review.append({'question_id':q['id'],'paper':q['paper'],'year':q['year'],'reason':status,'source':q['source'],'text_sha256':digest(q['text'])})
        assert all(q.get(k)==old.get(k) for k in ('id','text','options','answer','passage','shared_stem'))
        counts[q['paper']][status]+=1;out.append(q)
    assert len(out)==len(qs)==len({q['id'] for q in out})
    return out,review,{k:dict(v) for k,v in counts.items()}
def main():
    curated=json.loads((ROOT/'taxonomy/b004-layout-curated.json').read_text())
    qs=rows(OUT/'questions.jsonl');assert qs
    out,review,counts=process(qs,curated);lines(OUT/'questions.jsonl',out)
    lines(OUT/'content-layout-review.jsonl',review)
    lines(OUT/'structured-content.jsonl',[{'question_id':q['id'],'content_blocks':q['content_blocks'],'evidence':q['content_structure_evidence']} for q in out if q.get('content_blocks')])
    for name,field in [('practice-questions.jsonl','practice_eligible'),('scoring-questions.jsonl','scoring_eligible')]:
        lines(OUT/name,[q for q in out if q.get(field)])
    manifest=json.loads((OUT/'manifest.json').read_text());manifest['sha256']=hashlib.sha256((OUT/'questions.jsonl').read_bytes()).hexdigest();manifest['content_structure_version']=1;manifest['layout_review_count']=len(review)
    manifest['post_layout_scoring_eligible']=sum(bool(q.get('scoring_eligible')) for q in out);manifest['post_layout_practice_eligible']=sum(bool(q.get('practice_eligible')) for q in out)
    write(OUT/'manifest.json',manifest)
    capf=ROOT/'capf-review/capf-candidate.jsonl';capf_counts={}
    if capf.exists():
        co,cr,capf_counts=process(rows(capf),curated);lines(capf,co);lines(capf.parent/'content-layout-review.jsonl',cr)
    report={'cse_scanned':len(out),'structured':sum(bool(q.get('content_blocks')) for q in out),'review_required':len(review),'by_paper':counts,'capf_review_counts':capf_counts,'ocr_used':False,'official_layout_verification':False}
    write(OUT/'content-layout-summary.json',report);print('CONTENT_LAYOUT_SUMMARY',json.dumps(report))
if __name__=='__main__':main()
