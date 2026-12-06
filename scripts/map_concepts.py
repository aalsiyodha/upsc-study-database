"""Generate portable many-to-many concept links; no runtime AI required."""
import json,re,pathlib,collections,unicodedata
from difflib import SequenceMatcher
ROOT=pathlib.Path(__file__).resolve().parents[1]
T=json.loads((ROOT/'taxonomy/concepts.json').read_text())
N={n['id']:n for n in T['nodes']}
R=collections.defaultdict(list)
for row in json.loads((ROOT/'taxonomy/reference-mappings.json').read_text()):
    R[(row['year'],'mains-'+row['paper'].lower(),row['number'])].append(row)
def tokens(s):
    return set(re.findall(r'\w+',unicodedata.normalize('NFKC',s).casefold()))
def reference_match(q):
    candidates=[]
    for row in R.get((q['year'],q['paper'],str(q.get('number'))),[]):
        a,b=tokens(q['text']),tokens(row['summary'])
        if len(a&b)>=3 and len(a&b)/max(1,min(len(a),len(b)))>=.65 and (q.get('marks') is None or str(q['marks'])==str(row['marks'])):
            candidates.append(row)
    return candidates[0] if len(candidates)==1 else None
def match(q):
    # Stem only: options can be distractors.
    s=q['text'].casefold()
    found={}
    for n in N.values():
        for alias in n['aliases']:
            if re.search(r'(?<!\w)'+re.escape(alias.casefold())+r'(?!\w)',s):
                found[n['id']]=('stem_alias',alias);break
    # Constitutional article numbers are meaningful only in constitutional context.
    if re.search(r'\bconstitution(?:al)?\b',s) or (q.get('topics') or [''])[0]=='Indian Polity and Governance':
        for m in re.finditer(r'\barticles?\s+(\d+[a-z]?)\b',s):
            id='in.const.art.'+m.group(1)
            if id in N:found[id]=('explicit_article',m.group(0))
    row=reference_match(q)
    if row:
        for id in row['concept_ids']:
            if id in N:found[id]=('reference_number_marks_text',row['summary'])
    return [{'question_id':q['id'],'concept_id':id,'method':method,'evidence':evidence,'status':'candidate','taxonomy_version':T['version']} for id,(method,evidence) in sorted(found.items())]
def main():
    out=ROOT/'release';out.mkdir(exist_ok=True)
    src=out/'questions.jsonl'
    if not src.exists():raise SystemExit('Run build_release.py first')
    links=[];counts=collections.defaultdict(set); related=collections.defaultdict(set)
    for e in T['edges']:related[e['source']].add(e['target'])
    for line in src.open():
        q=json.loads(line);links.extend(match(q))
    for link in links:
        id=link['concept_id'];qid=link['question_id']
        while id:
            counts[id].add(qid);id=N[id]['parent_id']
    (out/'concept-links.jsonl').write_text(''.join(json.dumps(l,ensure_ascii=False)+'\n' for l in links))
    (out/'concepts.json').write_text(json.dumps(T,ensure_ascii=False,indent=2)+'\n')
    (out/'concept-coverage.json').write_text(json.dumps({'status':'expanded_candidate','linked_questions':len({l['question_id'] for l in links}),'direct_links':len(links),'counts_including_descendants':{k:len(counts[k]) for k in sorted(N)}},indent=2)+'\n')
    print((out/'concept-coverage.json').read_text())
if __name__=='__main__':main()
