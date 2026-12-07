"""V6 conservative identity matching; all outputs remain review candidates."""
import re,unicodedata,itertools,collections
from difflib import SequenceMatcher
def digits(s):
    return ''.join(str(unicodedata.decimal(c)) if c.isdecimal() else c for c in unicodedata.normalize('NFKC',s))
ROMAN={'i':'1','ii':'2','iii':'3','iv':'4','v':'5','vi':'6','vii':'7','viii':'8','ix':'9','x':'10'}
def statement_norm(s):
    s=digits(s).replace('\\n','\n').replace('\\r','\n')
    def label(m):
        prefix,outer,inner=m.groups()
        n=ROMAN[inner.lower()]
        return prefix+n+'. ' if not outer or outer==n else m.group(0)
    return re.sub(r'(?im)(^|\n)(?:[ \t]*(\d{1,2})[.)][ \t]+)?[ \t]*\(?([ivx]{1,4})[.)][ \t]+',lambda m:label(m) if m[3].lower() in ROMAN else m.group(0),s)
def key(s):
    s=statement_norm(s).casefold()
    s=re.sub(r'(?m)^(\s*(\d{1,2})[.)]\s+)\2[.)]\s+',r'\1',s)
    s=''.join(c if unicodedata.category(c)[0] in 'LMN' else ' ' for c in s)
    words={'organisation':'organization','organisations':'organizations','fertiliser':'fertilizer','fertilisers':'fertilizers','colour':'color','colours':'colors','recognise':'recognize','recognised':'recognized','centre':'center','centres':'centers'}
    return ' '.join(words.get(w,w) for w in s.split())
def nums(s):return sorted(re.findall(r'\d+(?:[.,]\d+)*',digits(s)))
def neg(s):return collections.Counter(re.findall(r'\b(?:not|incorrect|except|never|neither|without|false|cannot|only|least|most)\b',key(s)))
def code(s):
    # Full-string grammar only; never interpret arbitrary prose as an answer code.
    t=key(s)
    # Roman labels are interpreted only within restricted answer-code grammar.
    t=' '.join(ROMAN.get(w,w) for w in t.split())
    t=re.sub(r'\b(?:statements?|कथन)\b','',t)
    t=' '.join(t.split())
    if t in ('all the three','all three','तीनों','सभी तीन'):return ('count',3)
    if t in ('all the four','all four','चारों','सभी चार'):return ('count',4)
    if t in ('only two','केवल दो','दो ही'):return ('count',2)
    if t in ('only one','केवल एक','एक ही'):return ('count',1)
    if t in ('neither 1 nor 2','neither 1 nor 2 is correct','न तो 1 न ही 2','न तो 1 और न ही 2','न 1 न 2','न तो 1 न 2'):return ('subset',())
    if t in ('both 1 and 2','1 and 2 both','1 और 2 दोनों','1 तथा 2 दोनों','1 और 2 दोनो','दोनों 1 और 2'):return ('subset',(1,2))
    if re.fullmatch(r'(?:only|केवल) [1-9](?: (?:and|or|और|तथा|एवं) [1-9])*',t) or re.fullmatch(r'[1-9](?: (?:and|और|तथा|एवं)? ?[1-9])* (?:only|केवल)',t):
        if ' or ' in t:return None
        return ('subset',tuple(sorted(map(int,re.findall(r'\d+',t)))))
    if re.fullmatch(r'(?:only|केवल) (?:one|two|three|four|एक|दो|तीन|चार)(?: (?:pair|pairs|जोड़ा|जोड़े|युग्म))?',t):
        return ('count',{'one':1,'two':2,'three':3,'four':4,'एक':1,'दो':2,'तीन':3,'चार':4}[t.split()[1]])
    if t in ('all four','all four pairs','सभी चार','चारों','चारों युग्म'):return ('count',4)
    if t in ('none','none of the above','इनमें से कोई नहीं','उपर्युक्त में से कोई नहीं'):return ('none',)
    return None
def option_perm(a,b):
    if len(a)!=4 or len(b)!=4:return None
    for mode,fn in [('normalized_exact',key),('deterministic_answer_code',code)]:
        x=list(map(fn,a));y=list(map(fn,b))
        if None not in x+y and len(set(x))==4 and set(x)==set(y):
            return tuple(y.index(v) for v in x),mode
    return None
def ordered_options(a,b):
    result=option_perm(a,b)
    if result and result[0]==(0,1,2,3):return result
    return None
def canonical_candidates(qs,p):
    # Compare all same-year canonical records, including excluded ones for ambiguity.
    ranked=[]
    source=key(p['en'])
    for q in qs:
        if q['paper']!='prelims-gs1' or q['year']!=p['year']:continue
        t=key(q['text']);ratio=SequenceMatcher(None,source,t,autojunk=False).ratio()
        perm=ordered_options(q.get('options',[]),p['eo'])
        ranked.append((ratio,q,perm,nums(source)==nums(t) and neg(source)==neg(t)))
    ranked.sort(key=lambda x:(-x[0],x[1]['id']))
    if not ranked:return None,{'reason':'no_year_candidates'}
    # Exact option identity is required; ambiguity against all strong stem competitors.
    viable=[x for x in ranked if x[2] and x[3]]
    if not viable:return None,{'reason':'canonical_options_or_invariants','nearest':ranked[0][1]['id'],'stem_similarity':ranked[0][0]}
    score,q,perm,_=viable[0]
    margin=score-max([x[0] for x in ranked if x[1]['id']!=q['id'] and x[2]] or [0.])
    ev={'stem_similarity':round(score,5),'margin':round(margin,5),'option_method':perm[1],'canonical_option_permutation':list(perm[0]),'question_id':q['id']}
    if score<.93 or margin<.035:return None,dict(ev,reason='canonical_ambiguous_or_low_similarity')
    if any(q.get(k) for k in ('passage','shared_stem','image_reference','layout_review_required')):return None,dict(ev,reason='canonical_layout_context_excluded')
    return (q,perm[0]),ev
