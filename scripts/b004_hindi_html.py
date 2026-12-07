"""Extract bilingual question cards from publicly rendered HTML, excluding explanations."""
import re,collections
from bs4 import BeautifulSoup
from build_release import get,norm
from difflib import SequenceMatcher
def clean(s):
    return ' '.join(s.replace('\u00a0',' ').split())
def enkey(s):
    # Ignore typography and list numbering punctuation, but preserve all words, digits and negation.
    s=norm(s.replace('\\n',' ').replace('\\r',' '))
    return ' '.join(re.findall(r'[a-z0-9]+|[^\W\d_]+',s))
def heading_number(h,year):
    s=h.get_text(' ',strip=True)
    m=re.search(r'(?:\bQ\s*|प्र\.\s*|Question\s+|प्रश्न\s+)(\d{1,3})\b',s,re.I)
    return int(m[1]) if m and 1<=int(m[1])<=120 else None
def label_option(s):
    m=re.match(r'^\s*\(?([a-dA-D])\)?[.)\s]+\s*(.+)$',s,re.S)
    return (m[1].lower(),clean(m[2])) if m else None
def parse_card(h,stop,year,lang):
    # Ascend only within the unique numbered card, never into a multi-question wrapper.
    card=h
    for p in h.parents:
        if p.name in ('body','html','[document]'):break
        if any(x is not h and heading_number(x,year) for x in p.find_all(['h2','h3','h4'])):break
        card=p
        if p.find('li') and (p.find('details') or p.find('summary')):break
    if card is h:return None
    # Leaf block text, retaining ordered statement lists with explicit numbering.
    chunks=[];opts={};started=False
    for el in card.find_all(['h2','h3','h4','p','li','summary','div']):
        if el is h:started=True;continue
        if not started:continue
        if el.name=='summary' or el.name in ('h2','h3','h4'):break
        if el.find_parent('details'):continue
        if el.name=='div' and el.find(['p','li','div','h3','h4']):continue
        if el.name in ('p','div') and el.find_parent('li'):continue
        s=clean(el.get_text(' ',strip=True))
        if not s:continue
        if re.search(r'^(?:Answer & explanation|Answer:|उत्तर और व्याख्या|उत्तर:|यह प्रश्न अंग्रेज़ी में पढ़ें|Read this question)',s,re.I):break
        option=label_option(s)
        if option and el.name in ('li','div','p'):
            k,v=option
            if k in opts:return None
            opts[k]=v
            if len(opts)==4:break
        elif not opts:
            if el.name=='li' and el.find_parent('ol'):
                siblings=el.find_parent('ol').find_all('li',recursive=False)
                if el in siblings and not re.match(r'^\s*\(?(?:\d{1,2}|[IVXivx]{1,4})[.)]\s+',s):s=f'{siblings.index(el)+1}. {s}'
            # Subject/difficulty chip: skip only a short prefix with explicit difficulty.
            if not chunks and len(s)<100 and re.search(r'\b(?:Easy|Medium|Hard)\s*$|(?:आसान|मध्यम|कठिन)\s*$',s):continue
            chunks.append(s)
    if set(opts)!=set('abcd') or not chunks:return None
    stem='\n'.join(chunks)
    if lang=='hi' and not re.search(r'[\u0900-\u097f]',stem):return None
    if lang=='en' and re.search(r'[\u0900-\u097f]',stem):return None
    return {'text':stem,'options':[opts[a] for a in 'abcd'],'links':[a.get('href','') for a in card.find_all('a',href=True)]}
def parse_page(raw,year,lang):
    soup=BeautifulSoup(raw,'html.parser')
    result={};duplicates=set()
    for h in soup.find_all(['h2','h3','h4']):
        n=heading_number(h,year)
        if n is None:continue
        row=parse_card(h,None,year,lang)
        if not row:continue
        if n in result:duplicates.add(n)
        result[n]=row
    return {k:v for k,v in result.items() if k not in duplicates}
def source_pairs(year):
    from urllib.parse import urlparse
    import hashlib
    base='https://www.minimalistias.com/pyqs/'
    enurl=base+f'prelims/{year}';hiurl=base+f'hindi/prelims/{year}'
    enraw=get(enurl);hiraw=get(hiurl)
    en=parse_page(enraw,year,'en');hi=parse_page(hiraw,year,'hi')
    # Preserve all candidate pairs; number agreement is a hint, not proof.
    pairs=[]
    for n,a in sorted(en.items()):
        pairs.append(dict(year=year,en=a['text'],eo=a['options'],english_url=enurl,url=hiurl,source_number=n,source_method='english_card',english_links=a['links']))
    for n,b in sorted(hi.items()):
        pairs.append(dict(year=year,hi=b['text'],ho=b['options'],url=hiurl,source_number=n,source_method='hindi_card',hindi_links=b['links']))
    return pairs,{'english_cards':len(en),'hindi_cards':len(hi),'number_candidates':len(en.keys()&hi.keys()),'english_sha256':hashlib.sha256(enraw).hexdigest(),'hindi_sha256':hashlib.sha256(hiraw).hexdigest()}
