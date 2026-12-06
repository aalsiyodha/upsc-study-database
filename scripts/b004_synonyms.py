"""Conservative canonical redirects: identical label, same parent/scope/paper/level only."""
import collections,json,unicodedata
from b004_map import ROOT,write,lines,rows
OUT=ROOT/'release'
def key(s):return ' '.join(unicodedata.normalize('NFC',s).casefold().split())
def consolidate(data):
    groups=collections.defaultdict(list)
    for n in data['nodes']:
        if n.get('level') not in ('topic','microtopic') or not n.get('parent_id'):continue
        groups[(n['parent_id'],tuple(sorted(n.get('scopes',[]))),n.get('paper_number'),n['level'],key(n['label']))].append(n)
    redirects={};review=[]
    for ns in groups.values():
        if len(ns)<2:continue
        ns.sort(key=lambda n:(n['id'].startswith('b004.'),n['id']))
        for n in ns[1:]:redirects[n['id']]=ns[0]['id']
    # Same label across different branches is only a candidate, never an automatic merge.
    other=collections.defaultdict(list)
    for n in data['nodes']:
        if n.get('level')=='microtopic':other[key(n['label'])].append(n['id'])
    for label,ids in other.items():
        roots=sorted(set(redirects.get(i,i) for i in ids))
        if len(roots)>1:review.append({'label':label,'concept_ids':roots,'status':'review_only'})
    assert not set(redirects)&set(redirects.values())
    return redirects,review
def main():
    data=json.loads((OUT/'b004-concepts.json').read_text());redirects,review=consolidate(data)
    write(OUT/'canonical-concept-redirects.json',{'status':'same_context_exact_label_only','redirects':redirects})
    lines(OUT/'synonym-review.jsonl',review)
    links=rows(OUT/'concept-links.jsonl')+rows(OUT/'b004-links.jsonl')+rows(OUT/'b004-semantic-links.jsonl')
    groups=collections.defaultdict(list)
    for l in links:groups[(l['question_id'],redirects.get(l['concept_id'],l['concept_id']))].append(l)
    lines(OUT/'canonical-concept-links.jsonl',[{'question_id':q,'concept_id':c,'evidence_links':ls,'status':'candidate'} for (q,c),ls in groups.items()])
    print('SYNONYM_SUMMARY',json.dumps({'redirects':len(redirects),'review_groups':len(review),'canonical_links':len(groups)}))
if __name__=='__main__':main()
