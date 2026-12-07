"""Acquire paired Hindi question candidates; exact English stem and options only."""
import csv,io,re,json,hashlib,collections,unicodedata
from build_release import ROOT,OUT,get,norm
from bs4 import BeautifulSoup
from urllib.parse import quote
from b004_hindi_html import source_pairs,enkey
PIN='2b4d9efbc28784abd2399c86e45f408ad2af0c73'
CSV='https://raw.githubusercontent.com/Oppenhymen/upsc-PYQ-Analysis/'+PIN+'/public/upscpyqs.csv'
def has_hi(s):return bool(re.search(r'[\u0900-\u097f]',str(s)))
def field(obj,names):
    d={re.sub(r'[^a-z0-9]','',str(k).lower()):v for k,v in obj.items()}
    return next((d[n] for n in names if n in d and d[n]),None)
def options(v):
    if isinstance(v,list) and len(v)==4 and all(isinstance(x,str) and x.strip() for x in v):return v
    if isinstance(v,dict) and set(str(k).upper() for k in v)==set('ABCD'):return [next(x for k,x in v.items() if str(k).upper()==a) for a in 'ABCD']
    if isinstance(v,str):
        try:return options(json.loads(v))
        except (ValueError,TypeError):pass
    return None
def pair(obj,year,url):
    en=field(obj,['questionen','questionenglish','englishquestion','texten','stemen','questiontext','question','stem','text'])
    hi=field(obj,['questionhi','questionhindi','hindiquestion','texthi','stemhi','hinditext','questiontext hindi'.replace(' ',''),'questionhin'])
    eo=options(field(obj,['optionsen','optionsenglish','englishoptions','options','choices']))
    ho=options(field(obj,['optionshi','optionshindi','hindioptions','choiceshi']))
    if not eo:eo=options([field(obj,[f'option{a}en',f'optionen{a}',f'option{a}']) for a in 'abcd'])
    if not ho:ho=options([field(obj,[f'option{a}hi',f'option{a}hindi',f'optionhi{a}',f'hindioption{a}']) for a in 'abcd'])
    if isinstance(en,dict):
        hi=hi or en.get('hi');en=en.get('en')
    if not isinstance(en,str) or not isinstance(hi,str) or has_hi(en) or not has_hi(hi) or not eo or not ho:return None
    if len(set(map(norm,eo)))!=4 or len(set(map(norm,ho)))!=4:return None
    if not any(has_hi(x) for x in ho):return None
    try:y=int(field(obj,['year','examyear']) or year)
    except (ValueError,TypeError):return None
    if y!=year and year is not None:return None
    return dict(year=y,en=en,hi=hi,eo=eo,ho=ho,url=url)
def walk(v,year,url):
    if isinstance(v,dict):
        p=pair(v,year,url)
        if p:yield p
        for x in v.values():yield from walk(x,year,url)
    elif isinstance(v,list):
        for x in v:yield from walk(x,year,url)
def objects(s):
    # Parse embedded JSON only, including Next.js streamed JSON strings.
    dec=json.JSONDecoder()
    try:yield json.loads(s);return
    except ValueError:pass
    for m in re.finditer(r'(?:self\.__next_f\.push\(|(?:window\.)?__INITIAL_STATE__\s*=\s*)',s):
        try:
            v,_=dec.raw_decode(s[m.end():].lstrip());yield v
            if isinstance(v,list):
                for x in v:
                    if isinstance(x,str):
                        for mm in re.finditer(r'(?m)^(?:[0-9a-f]+:)?(?=[{\[])',x):
                            try:yield dec.raw_decode(x[mm.end():])[0]
                            except ValueError:pass
        except ValueError:pass
def align(q,p):
    if q['year']!=p['year'] or q['paper']!='prelims-gs1' or q.get('passage') or q.get('shared_stem') or q.get('image_reference') or q.get('layout_review_required'):return None
    if enkey(q['text'])!=enkey(p['en']):return None
    a=list(map(enkey,q.get('options',[])));b=list(map(enkey,p['eo']))
    if len(a)!=4 or len(set(a))!=4 or a!=b:return None
    perm=[b.index(x) for x in a]
    return {'question_id':q['id'],'language':'hi','text':p['hi'],'options':list(p['ho']),'source_url':p['url'],'english_source_url':p.get('english_url',p['url']),'source_number':p.get('source_number'),'source_series':p.get('series'),'bilingual_evidence':p.get('bilingual_evidence',{'method':'paired_source_fields'}),'source_option_indices':perm,'alignment':'exact_typographic_normalized_english_stem_and_options','status':'candidate_translation_review_required','english_text_sha256':hashlib.sha256(q['text'].encode()).hexdigest()}
def main():
    qs=[json.loads(l) for l in (OUT/'questions.jsonl').open()]
    idx=collections.defaultdict(list)
    for q in qs:
        if q['paper']=='prelims-gs1':idx[(q['year'],enkey(q['text']))].append(q)
    pairs=[];stats={};review=[]
    try:
        raw=get(CSV);rs=list(csv.DictReader(io.StringIO(raw.decode('utf-8-sig'))))
        found=[p for x in rs if (p:=pair(x,None,CSV))]
        pairs.extend(found);stats[CSV]={'rows':len(rs),'headers':list(rs[0]) if rs else [],'pairs':len(found),'sha256':hashlib.sha256(raw).hexdigest()}
    except Exception as e:stats[CSV]={'error':str(e)}
    for y in []:
        url=f'https://testmenow.in/pyq/upsc/{y}'
        try:
            raw=get(url);soup=BeautifulSoup(raw,'html.parser');found=[]
            for s in soup.find_all('script'):
                for obj in objects(s.string or s.get_text()):found.extend(walk(obj,y,url))
            pairs.extend(found);stats[url]={'pairs':len(found),'sha256':hashlib.sha256(raw).hexdigest()}
        except Exception as e:stats[url]={'error':str(e)}
        print('HINDI_SOURCE',url,stats[url],flush=True)
    for y in range(2011,2027):
        url=f'https://www.minimalistias.com/pyqs/hindi/prelims/{y}'
        try:
            found,info=source_pairs(y);pairs.extend(found);stats[url]=dict(info,pairs=len(found))
        except Exception as ex:stats[url]={'error':str(ex)}
        print('HINDI_HTML_SOURCE',url,stats[url],flush=True)
    from b004_hindi_semantic import verify_parallel
    pairs,semantic_review=verify_parallel(pairs)
    review.extend(semantic_review)
    from b004_hindi_match import canonical_candidates,key
    grouped=collections.defaultdict(list)
    year_qs=collections.defaultdict(list)
    for q in qs:
        if q['paper']=='prelims-gs1':year_qs[q['year']].append(q)
    for p in pairs:
        hit,ev=canonical_candidates(year_qs[p['year']],p)
        if hit:
            q,perm=hit
            a={'question_id':q['id'],'language':'hi','text':p['hi'],'options':[p['ho'][i] for i in perm],'source_url':p['url'],'english_source_url':p.get('english_url',p['url']),'source_number':p.get('source_number'),'bilingual_evidence':p.get('bilingual_evidence',{'method':'paired_source_fields'}),'source_option_indices':list(perm),'canonical_evidence':ev,'alignment':'v6_1_ordered_fuzzy_stem_exact_or_code_options','status':'candidate_translation_review_required','english_text_sha256':hashlib.sha256(q['text'].encode()).hexdigest()}
            grouped[q['id']].append(a)
        else:review.append({'year':p['year'],'source_url':p['url'],'reason':ev['reason'],'canonical_evidence':ev,'english_text':p['en'],'hindi_text':p['hi'],'english_options':p['eo'],'hindi_options':p['ho']})
    out=[]
    for qid,rs in sorted(grouped.items()):
        variants={(key(a['text']),tuple(map(key,a['options']))) for a in rs}
        if len(variants)==1:out.append(rs[0])
        else:review.append({'question_id':qid,'reason':'conflicting_hindi_variants','candidates':rs})
    assert len(out)==len({a['question_id'] for a in out})
    assert all(a['source_option_indices']==[0,1,2,3] and a['bilingual_evidence'].get('option_permutation',[0,1,2,3])==[0,1,2,3] for a in out)
    dest=ROOT/'hindi-review';dest.mkdir(exist_ok=True)
    for name,rows in [('hindi-variants.jsonl',out),('hindi-alignment-review.jsonl',review)]:
        (dest/name).write_text(''.join(json.dumps(a,ensure_ascii=False)+'\n' for a in rows),encoding='utf-8')
    report={'version':'6.1','rejection_reasons':dict(collections.Counter(x['reason'] for x in review)),'canonical_option_methods':dict(collections.Counter(x['canonical_evidence']['option_method'] for x in out)),'source_pairs':len(pairs),'aligned_candidates':len(out),'review_items':len(review),'by_year':dict(collections.Counter(q['year'] for a in out for q in [next(q for q in qs if q['id']==a['question_id'])])),'sources':stats,'ocr_used':False,'canonical_mapping_changed':False}
    (dest/'hindi-summary.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
    print('HINDI_SUMMARY',json.dumps(report,ensure_ascii=False))
    if not out:raise SystemExit('No aligned Hindi candidates: acquisition incomplete')
if __name__=='__main__':main()
