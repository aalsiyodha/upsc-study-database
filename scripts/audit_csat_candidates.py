#!/usr/bin/env python3
"""Count draft CSAT explanations against the immutable release, without publishing."""
import argparse
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path

def read_jsonl(path):
    with path.open(encoding='utf-8') as f:
        for n,line in enumerate(f, 1):
            if line.strip():
                try: yield json.loads(line)
                except json.JSONDecodeError as exc: raise ValueError(f'{path}:{n}: invalid JSON') from exc

def audit(corpus, manifest, drafts):
    m=json.loads(manifest.read_text(encoding='utf-8'))
    with corpus.open('rb') as f:
        dig=sha256()
        for chunk in iter(lambda:f.read(1<<20), b''): dig.update(chunk)
    if dig.hexdigest() != m['resources']['questions.jsonl']['sha256']:
        raise ValueError('Questions file hash differs from the release manifest')
    qs={r['id']:r for r in read_jsonl(corpus) if r['paper']=='prelims-csat'}
    years=Counter(r['year'] for r in qs.values())
    seen={}
    slots={}
    coverage=defaultdict(Counter)
    for p in sorted(drafts.glob('csat-*.jsonl')):
        held=p.stem.endswith('-holds')
        for r in read_jsonl(p):
            i=r['question_id']; q=qs.get(i)
            if not q or r.get('year')!=q['year'] or r.get('paper')!=q['paper']:
                raise ValueError(f'{p}: wrong corpus identity: {i}')
            if i in seen:
                raise ValueError(f'{p}: duplicate or simultaneous hold: {i} already in {seen[i]}')
            seen[i]=p.name
            bookmark=(r['year'],r.get('source_booklet_series'),r.get('source_question_number'))
            if bookmark in slots:
                raise ValueError(f'{p}: same booklet question assigned twice: {bookmark}')
            slots[bookmark]=i
            if held:
                if not str(r.get('reason','')).strip() or r.get('stored_answer')!=q.get('answer'):
                    raise ValueError(f'{p}: invalid hold: {i}')
                coverage[q['year']]['held']+=1
            else:
                if r.get('answer')!=q.get('answer') or not isinstance(r.get('explanation'),str) or not r['explanation'].strip():
                    raise ValueError(f'{p}: missing text or answer mismatch: {i}')
                if 'short_explanation' in r or 'detailed_explanation' in r:
                    raise ValueError(f'{p}: CSAT must have only one explanation field: {i}')
                if not (r.get('answer_key_url') and r.get('question_paper_url')):
                    raise ValueError(f'{p}: no source URLs: {i}')
                coverage[q['year']]['drafted']+=1
    rows=[]
    for y,n in sorted(years.items()):
        d,h=(coverage[y][s] for s in ('drafted','held'))
        rows.append(dict(year=y,release_records=n,explanations_drafted=d,source_holds=h,not_yet_accounted_for=n-d-h))
    return {'dataset_revision':m['dataset_revision'], 'years':rows, 'totals':{k:sum(r[k] for r in rows) for k in rows[0] if k!='year'}}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('corpus',type=Path)
    p.add_argument('manifest',type=Path)
    p.add_argument('drafts',type=Path)
    a=p.parse_args()
    print(json.dumps(audit(a.corpus,a.manifest,a.drafts),indent=2))
