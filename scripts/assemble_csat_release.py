#!/usr/bin/env python3
"""Assemble immutable-corpus CSAT companion data from original editorial drafts."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re

LETTERS=set('ABCD')
TEXT_FIELDS=('explanation','original_reasoning_draft','provisional_explanation')

def read(path):
    with path.open(encoding='utf-8') as f:
        for line in f:
            if line.strip():
                yield json.loads(line)

def require(condition, message):
    if not condition:
        raise ValueError(message)

def accepted(hold, review):
    for r in (review, hold):
        for field in ('official_accepted_answers','official_answers','official_answer'):
            if field not in r:
                continue
            v=r[field]
            if v in ('X','dropped','Dropped',''):
                return []
            if isinstance(v,list):
                require(all(isinstance(x,str) and x in LETTERS for x in v),'invalid official options')
                return sorted(set(v))
            if isinstance(v,str) and re.fullmatch(r'[A-D](?:[\s,;/+|]+(?:or\s+)?[A-D])*',v.strip()):
                return sorted(set(re.findall(r'\b[A-D]\b',v)))
            # Null can mean a drop or an item with two answers recorded elsewhere.
            if v is None and 'drop' in str(r.get('reason','')).lower():
                return []
    # Older review files use "answer" for the transcribed printed key.
    v=review.get('answer')
    return [v] if isinstance(v,str) and v in LETTERS else []

def check_slot(a,b):
    return all(a.get(k)==b.get(k) for k in ('year','paper','source_booklet_series','source_question_number'))

def assemble(corpus, manifest_path, drafts, output):
    manifest=json.loads(manifest_path.read_text(encoding='utf-8'))
    with corpus.open('rb') as f:
        dig=sha256()
        for chunk in iter(lambda:f.read(1<<20),b''): dig.update(chunk)
    require(dig.hexdigest()==manifest['resources']['questions.jsonl']['sha256'],'manifest/corpus checksum mismatch')
    require(manifest['dataset_version']=='1.2.0','unexpected source release')
    qs={}
    for r in read(corpus):
        if r.get('paper')=='prelims-csat':
            require(r['id'] not in qs,'duplicate CSAT corpus ID '+r['id'])
            qs[r['id']]=r
    require(len(qs)==1189,'expected 1189 CSAT records')
    clean, holds, note, slots={},{},{},{}
    for p in sorted(drafts.glob('csat-*.jsonl')):
        bucket=holds if p.stem.endswith('-holds') else clean
        for r in read(p):
            i=r['question_id']
            require(i in qs and qs[i]['year']==r['year'] and r['paper']=='prelims-csat' and i not in clean and i not in holds,
                    'invalid/duplicate canonical ID: '+str(i))
            slot=(r['year'],r['source_booklet_series'],r['source_question_number'])
            require(slot not in slots,'duplicate official booklet position: '+str(slot))
            slots[slot]=i
            bucket[i]=r
    require(clean.keys()|holds.keys()==qs.keys() and len(holds)==328,'candidate or hold inventory incomplete')
    for p in sorted((drafts/'review').glob('csat-*.jsonl')):
        for r in read(p):
            i=r.get('question_id')
            if not i: continue  # Official-paper item absent from the canonical release; not fabricated.
            require(i in holds and i not in note and check_slot(holds[i],r),'unmatched/duplicate review note: '+str(i))
            note[i]=r
    require(note.keys()==holds.keys(),'missing reviewed notes: '+str(sorted(holds.keys()-note.keys())))
    out=[]
    for i,q in sorted(qs.items()):
        a=q.get('answer')
        require(a is None or isinstance(a,str) and a in LETTERS,'invalid stored key: '+i)
        if i in clean:
            r=clean[i]
            require('answer' in r and r['answer']==a and isinstance(r.get('explanation'),str) and r['explanation'].strip(),'candidate key or explanation mismatch: '+i)
            out.append(dict(question_id=i,answer=a,status='unscored' if a is None else 'ok',explanation=r['explanation'].strip()))
        else:
            h,r=holds[i],note[i]
            require('stored_answer' in h and h['stored_answer']==a,'hold canonical key mismatch: '+i)
            pieces=[r[k].strip() for k in TEXT_FIELDS if isinstance(r.get(k),str) and r[k].strip()]
            require(len(set(pieces))==1,'missing or conflicting review explanation: '+i)
            reason=h.get('reason','').strip()
            require(bool(reason),'missing review reason: '+i)
            out.append(dict(question_id=i,answer=a,status='review_required',explanation=pieces[0],review_reasons=[reason],
                            explanation_applies_to='official_booklet',official_accepted_answers=accepted(h,r)))
    output.parent.mkdir(parents=True,exist_ok=True)
    output.write_text(''.join(json.dumps(r,ensure_ascii=False,sort_keys=True)+'\n' for r in out),encoding='utf-8')
    print(json.dumps(dict(dataset_revision=manifest['dataset_revision'],status_counts=Counter(r['status'] for r in out)),sort_keys=True))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('corpus','manifest','drafts','output'):
        p.add_argument('--'+k,required=True,type=Path)
    a=p.parse_args()
    assemble(a.corpus,a.manifest,a.drafts,a.output)
