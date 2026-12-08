"""Conservative concept graph enrichment from existing canonical mapping evidence."""
import collections
import itertools
import math
import unicodedata

def enrich(data, questions, links, redirects):
    nodes={n['id']:n for n in data['nodes']}
    canon=lambda i:redirects.get(i,i)
    def ancestor(a,b):
        seen=set()
        while b:
            if a==b:return True
            if b in seen:raise ValueError('taxonomy cycle')
            seen.add(b)
            b=canon(nodes[b]['parent_id']) if nodes[b].get('parent_id') else None
        return False
    groups=collections.defaultdict(set)
    families=collections.defaultdict(set)
    by_question=collections.defaultdict(set)
    stem_by_question={}
    for l in links:
        q,c=l['question_id'],canon(l['concept_id'])
        if q not in questions or c not in nodes:raise ValueError('dangling mapping')
        item=questions[q]
        if item.get('paper')=='capf-paper1' or item.get('exam')=='upsc-capf':continue
        if nodes[c].get('level')!='microtopic':continue
        stem=' '.join(unicodedata.normalize('NFKC',item['text']).casefold().split())
        if not stem:continue
        groups[stem].add(c)
        families[stem].add(q)
        by_question[q].add(c)
        stem_by_question[q]=stem
    freq=collections.Counter()
    pairs=collections.defaultdict(lambda:collections.defaultdict(set))
    for stem,cs in sorted(groups.items()):
        freq.update(cs)
    for q,cs in sorted(by_question.items()):
        if len(cs)>12:continue
        for a,b in itertools.combinations(sorted(cs),2):
            if not ancestor(a,b) and not ancestor(b,a):pairs[a,b][stem_by_question[q]].add(q)
    existing={(canon(e['source']),canon(e['target']),e['type']) for e in data.get('edges',[])}
    proposed=[]
    for (a,b),stems in sorted(pairs.items()):
        if len(stems)<3:continue
        ids=sorted({q for ids in stems.values() for q in ids})
        years=sorted({questions[q]['year'] for q in ids})
        strength=len(stems)/math.sqrt(freq[a]*freq[b])
        if len(years)<2 or strength<.15:continue
        if (a,b,'cooccurs_with') in existing or (b,a,'cooccurs_with') in existing:continue
        proposed.append({'source':a,'target':b,'type':'cooccurs_with','status':'unreviewed_candidate','support':len(stems),'years':years,'cosine':round(strength,5),'evidence_question_ids':ids,'method':'canonical_mapping_distinct_stem_cooccurrence'})
    return proposed

def main():
    import json
    from pathlib import Path
    p=Path('release')
    def read(n):return json.loads((p/n).read_text(encoding='utf-8'))
    def rows(n):return [json.loads(s) for s in (p/n).read_text(encoding='utf-8').splitlines() if s.strip()]
    data=read('unified-concepts.json')
    qs={q['id']:q for q in rows('questions.jsonl')}
    edges=enrich(data,qs,rows('canonical-concept-links.jsonl'),read('canonical-concept-redirects.json')['redirects'])
    old=len(data.get('edges',[]))
    data.setdefault('edges',[]).extend(edges)
    (p/'unified-concepts.json').write_text(json.dumps(data,ensure_ascii=False,sort_keys=True)+'\n',encoding='utf-8')
    (p/'conceptmap-enrichment-summary.json').write_text(json.dumps({'existing_edges':old,'added_candidate_edges':len(edges),'semantic_accuracy':'not_established','question_mutations':0,'mapping_mutations':0},indent=2)+'\n')
    print('CONCEPTMAP_ENRICHMENT',old,len(edges))
if __name__=='__main__':main()
