"""Conservative rendering metadata; never rewrite source wording or infer missing figures."""
import collections, hashlib, json, re
from pathlib import Path

def digest(s):
    return hashlib.sha256(s.encode('utf-8')).hexdigest()

REFERENCE = re.compile(r'\b(?:table|figure|diagram|chart|graph)\b.{0,100}\b(?:given|provided|printed|shown|available)\b.{0,40}\b(?:page|annexure|appendix)\b|\b(?:table|figure|diagram|chart|graph)\s+(?:on|at)\s+page\b',re.I)
DOLLARS = re.compile(r'(?<!\\)\$\$|(?<!\\)\$')
ENV = re.compile(r'\\(begin|end)\{([A-Za-z*]+)\}')
SEP = re.compile(r'^\s*\|(?:\s*:?-{3,}:?\s*\|){2,}\s*$')

def inspect(text):
    issues=set()
    # Keep original markup intact. Dollar signs are a heuristic, not TeX validation.
    state=None
    for m in DOLLARS.finditer(text):
        token=m.group()
        if state is None: state=token
        elif state==token: state=None
        else: issues.add('mixed_math_delimiters')
    if state: issues.add('unclosed_math_delimiter')
    stack=[]
    for kind,name in ENV.findall(text):
        if kind=='begin': stack.append(name)
        elif not stack or stack.pop()!=name: issues.add('unbalanced_math_environment')
    if stack: issues.add('unbalanced_math_environment')
    if text.count(r'\(')!=text.count(r'\)') or text.count(r'\[')!=text.count(r'\]'):
        issues.add('unbalanced_tex_delimiters')
    if '\ufffd' in text: issues.add('replacement_character')
    ls=text.splitlines()
    for i,line in enumerate(ls):
        if not SEP.fullmatch(line): continue
        n=line.count('|')
        if i==0 or ls[i-1].strip().count('|')!=n: issues.add('table_header_width')
        j=i+1
        while j<len(ls) and ls[j].strip().startswith('|'):
            if ls[j].count('|')!=n: issues.add('table_row_width')
            j+=1
        if j==i+1: issues.add('table_without_rows')
    if REFERENCE.search(text): issues.add('external_reference_review')
    return issues

def annotate(q):
    text=q['text']
    values=[text]+[x for x in q.get('options',[]) if isinstance(x,str)]
    values += [q[k] for k in ('passage','shared_stem') if isinstance(q.get(k),str)]
    issues=set().union(*(inspect(s) for s in values))
    if q.get('image_reference'): issues.add('image_reference_review')
    if q.get('layout_review_required'): issues.add('existing_layout_review')
    math=any(DOLLARS.search(s) or ENV.search(s) or r'\(' in s or r'\[' in s for s in values)
    tables=any(SEP.search(l) for s in values for l in s.splitlines()) or any(b.get('type')=='table' for b in (q.get('content_blocks') or []) if isinstance(b,dict))
    # Metadata only; do not alter identity, source text, eligibility, answer or provenance.
    return dict(q, rendering={'version':1,'math':bool(math),'tables':bool(tables),'review_required':bool(issues),'issues':sorted(issues),'text_sha256':digest(text)})

def main():
    root=Path('release')
    path=root/'questions.jsonl'
    rows=[json.loads(l) for l in path.read_text(encoding='utf-8').splitlines() if l.strip()]
    out=[annotate(q) for q in rows]
    assert len({q['id'] for q in out})==len(rows)
    assert all({k:v for k,v in b.items() if k!='rendering'}==a for a,b in zip(rows,out))
    def write(p,items):
        p.write_text(''.join(json.dumps(x,ensure_ascii=False,separators=(',',':'))+'\n' for x in items),encoding='utf-8')
    write(path,out)
    for name,flag in [('practice-questions.jsonl','practice_eligible'),('scoring-questions.jsonl','scoring_eligible')]:
        if (root/name).exists():
            original=[json.loads(l) for l in (root/name).read_text(encoding='utf-8').splitlines() if l.strip()]
            by={q['id']:q for q in out}
            write(root/name,[dict(q,rendering=by[q['id']]['rendering']) for q in original])
    review=[{'question_id':q['id'],'paper':q['paper'],'year':q['year'],'source':q['source'],'rendering':q['rendering']} for q in out if q['rendering']['review_required']]
    write(root/'rendering-review.jsonl',review)
    report={'records':len(out),'math':sum(q['rendering']['math'] for q in out),'tables':sum(q['rendering']['tables'] for q in out),'review_required':len(review),'issues':dict(collections.Counter(i for q in review for i in q['rendering']['issues'])),'by_paper':dict(collections.Counter(q['paper'] for q in review)),'limitations':'Heuristic markup audit, not source verification or proof of valid TeX.'}
    (root/'rendering-summary.json').write_text(json.dumps(report,indent=2)+'\n')
    m=json.loads((root/'manifest.json').read_text());m['sha256']=hashlib.sha256(path.read_bytes()).hexdigest();m['rendering_audit']=report
    (root/'manifest.json').write_text(json.dumps(m,indent=2)+'\n')
    print('RENDERING_AUDIT',json.dumps(report))
if __name__=='__main__': main()
