import json,hashlib
from build_release import OUT
def main():
    data=json.loads((OUT/'question-relationships.json').read_text())
    rows={q['id']:q for q in map(json.loads,(OUT/'questions.jsonl').open()) if q['paper']=='prelims-gs1' and q.get('options')}
    assert data['schema_version']==1
    assert data['corpus_sha256']==hashlib.sha256((OUT/'questions.jsonl').read_bytes()).hexdigest()
    assert set(data['relationships'])==set(rows)
    for qid,edges in data['relationships'].items():
        assert len(edges)<=20 and len({e['question_id'] for e in edges})==len(edges)
        assert all(e['question_id'] in rows and e['question_id']!=qid and 0<=e['score']<=1 and not e['duplicate'] for e in edges)
        assert all(a['score']>=b['score'] for a,b in zip(edges,edges[1:]))
    assert any(data['relationships'].values())
    print('RELATIONSHIP_VALIDATION_OK',len(rows))
if __name__=='__main__':main()
