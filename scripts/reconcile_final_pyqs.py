#!/usr/bin/env python3
"""Reconcile the immutable v1.2.0 corpus with the final private practice export.
No publication, scoring changes, or writes to the predecessor. The full ledger
is private; only review_index() output is intended for the public review PR.
"""
import argparse
import collections
import json
from pathlib import Path
from reconcile_pyq_practice_candidate import digest, load, normalized, references, review_index

BASE_SHA = 'fd0ba1f8885e3fad76b49821159ac5028969de8e07727e7ba3a3a9669d82b53d'
BASE_REV = '869200589fcad169f0ba95a1cad64ff2de97427b'
PRACTICE_REV = '807330832dca12b778cb72cf9b1fdecc9ea0f741'
PAPERS = {'gs': ('prelims-gs1', 100), 'csat': ('prelims-csat', 80)}


def build(corpus, practice, previous):
    raw = corpus.read_bytes()
    assert digest(raw) == BASE_SHA, 'unexpected predecessor corpus'
    base = {q['id']: q for line in raw.splitlines() if (q := json.loads(line))['paper'] in {p[0] for p in PAPERS.values()}}
    scope = {i for i, q in base.items() if 2015 <= q['year'] <= 2026}
    final = load(practice / 'docs/legacy-pyq-final-manifest.json')
    opaque = load(practice / 'private/pyq/question-ids.json')
    crosswalk = {v: k for k, v in opaque.items()}
    assert len(crosswalk) == len(opaque) == 2160
    prior_positions = {(p['paper'], p['year'], int(n)): i for p in previous['papers'] for n, i in p['positions'].items()}
    prior_exclusions = {r['question_id']: r for r in previous['corrections'] if r['action'] == 'exclude_from_practice_candidate'}
    duplicate_decisions = {r['exclude_from_new_pool']: r for r in load(practice / 'docs/legacy-pyq-duplicate-decisions.json')['decisions']}
    seen, positions, corrections, counts = set(), [], [], collections.Counter()
    for kind, (paper, expected) in PAPERS.items():
        audit = {x['year']: x for x in load(practice / 'docs' / f'pyq-{kind}-v1-audit.json')['papers']}
        assert set(audit) == set(range(2015, 2027))
        for year in range(2015, 2027):
            path = practice / 'public/pyq/v1' / f'{kind}-{year}.json'
            data = path.read_bytes(); meta = audit[year]
            assert digest(data) == meta['sha256'] and len(data) == meta['bytes'], str(path)
            test = json.loads(data); qs = test['questions']
            assert test['count'] == len(qs) == expected and [q['number'] for q in qs] == list(range(1, expected+1))
            assert test['key'] == ''.join(q['answer'] for q in qs)
            historical = final['papers'].get(f'{kind}-{year}')
            evid = {x['number']: x for x in historical['sourceIds']} if historical else {}
            assert not historical or len(evid) == expected
            ids = {}
            for q in qs:
                n = q['number']; qid = crosswalk[q['questionId']]
                assert qid not in seen and not qid.startswith('p_'); seen.add(qid); ids[str(n)] = qid
                old = base.get(qid)
                assert old is None or (qid in scope and old['paper'] == paper)
                options = q['options']; assert len(options) == 4 and len({normalized(o) for o in options}) == 4 and all(map(normalized, options))
                key = None if q['answer'] == 'x' else q['answer'].upper()
                accepted = [a.upper() for a in q.get('acceptedAnswers', [key] if key else [])]
                assert set(accepted) <= set('ABCD') and len(set(accepted)) == len(accepted) and (key in accepted if key else not accepted)
                if historical:
                    e = evid[n]; assert e['canonicalId'] == qid and e['practiceAnswer'] == q['answer']
                    official = e['officialAnswer']; assert official is None or official == key
                    status = 'official_key_source_checked' if official else 'official_cancelled'
                    sources = [e['sourceEvidence'], e['keyEvidence']]
                    assert all(s.startswith('https://') for s in sources)
                else:
                    assert prior_positions[(paper, year, n)] == qid, (paper, year, n, qid)
                    official = None; status = 'provisional_reference' if year == 2026 else 'reference_checked_not_official'
                    sources = references(kind, year)
                    if key is None: status = 'excluded_in_reference'
                content = {'text': q['stem'], 'options': options, 'passage': q.get('passage') or None}
                if q.get('blocks'): content['content_blocks'] = q['blocks']; counts['figure_or_layout_records'] += 1
                entry = {'paper': paper, 'year': year, 'practice_position': n, 'sources': sources,
                         'review_status': 'candidate_only', 'reference_answer': {'answer': key, 'accepted_answers': accepted, 'status': status, 'official_answer': official, 'note': q.get('issue', '')}}
                if old is None:
                    entry.update(action='new_candidate', candidate_id=qid, proposed_content=content); counts['new'] += 1
                else:
                    entry.update(action='review_existing', question_id=qid); counts['existing'] += 1
                    changes = {}
                    for field, value in content.items():
                        before = old.get(field)
                        if field in ('text','passage'): different = normalized(before) != normalized(value)
                        elif field == 'options': different = [normalized(o) for o in before or []] != [normalized(o) for o in value]
                        else: different = before != value
                        if different: changes[field] = {'before': before, 'after': value}
                    if old['year'] != year:
                        changes['year'] = {'before':old['year'], 'after':year}; counts['year_corrections'] += 1
                    # Keep official cancellations separate from normal practice keys.
                    proposed = official if historical else key
                    if old.get('answer') != proposed:
                        changes['answer'] = {'before': old.get('answer'), 'after': proposed}; counts['answer_changes'] += 1
                    if changes: entry['changes'] = changes; counts['existing_changed'] += 1
                    if len(accepted) != 1 or historical or changes or old.get('requires_review'):
                        entry['eligibility_review_required'] = True
                if q.get('explanation'):
                    # Bind to exact stem, option order, passage and accepted practice answer.
                    # The private candidate is not a licence grant or replacement for existing editorial assets.
                    entry['explanation_candidate'] = {'text': q['explanation'], 'practice_answer': key, 'content_sha256': digest(json.dumps(content,sort_keys=True,ensure_ascii=False).encode()), 'provenance': 'audited practice export; editorial and rights review required'}
                    counts['explanations_available'] += 1
                else:
                    entry['explanation_review_required'] = True; counts['explanations_missing'] += 1
                if status == 'official_cancelled': counts['official_cancelled'] += 1
                if len(accepted) > 1: counts['multiple_answers'] += 1
                corrections.append(entry)
            positions.append({'paper':paper,'year':year,'count':expected,'practice_export_sha256':digest(data),'positions':ids})
            counts[kind+'_positions'] += expected
    for i in sorted(scope - seen):
        old = base[i]; prior = prior_exclusions.get(i); duplicate = duplicate_decisions.get(i)
        target = prior.get('alias_of') if prior else duplicate.get('keep') if duplicate else None
        # Alias only when the explicit previous decision points at a retained canonical ID.
        e = {'action':'exclude_from_practice_candidate','question_id':i,'year':old['year'],'paper':old['paper'],
             'review_status':'candidate_only','original_record_sha256':digest(json.dumps(old,sort_keys=True,ensure_ascii=False).encode()),
             'reason':'Not selected in the verified original-paper position map; retain historical record and scoring snapshots.'}
        if target in seen and target != i: e['alias_of'] = target; counts['explicit_aliases'] += 1
        corrections.append(e); counts['excluded_from_new_pool'] += 1
    assert len(seen) == 2160 and counts['gs_positions'] == 1200 and counts['csat_positions'] == 960
    assert counts['existing'] + counts['excluded_from_new_pool'] == len(scope)
    assert len({x.get('question_id',x.get('candidate_id')) for x in corrections}) == len(corrections)
    return {'schema_version':1,'status':'review_candidate_not_a_release','pinned_source_revision':BASE_REV,'pinned_source_sha256':BASE_SHA,
            'practice_revision':PRACTICE_REV,'rights_review_status':'pending exact release scope; do not publish full ledger',
            'policy':'Preserve all predecessor IDs and attempt snapshots; practice positions are not canonical numbering. Review new IDs, hierarchy, layout, eligibility, mappings and explanation bindings before release.',
            'summary':dict(counts),'papers':positions,'corrections':corrections}


def main():
    a=argparse.ArgumentParser(description=__doc__); a.add_argument('--corpus',type=Path,required=True);a.add_argument('--practice-repo',type=Path,required=True);a.add_argument('--previous-index',type=Path,default=Path('data/corrections/pyq-2020-2026-review-index.json'));a.add_argument('--ledger',type=Path,required=True);a.add_argument('--index',action='store_true');a.add_argument('--verify',action='store_true'); args=a.parse_args()
    result=build(args.corpus,args.practice_repo,load(args.previous_index)); result=review_index(result) if args.index else result
    if args.verify: assert load(args.ledger)==result, 'reconciliation changed'
    else:
        with args.ledger.open('x',encoding='utf-8') as f:json.dump(result,f,ensure_ascii=False,separators=(',',':'));f.write('\n')
    print(json.dumps(result['summary'],sort_keys=True))

if __name__=='__main__':main()
