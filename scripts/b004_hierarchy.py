"""Original paper hierarchy overlay. Preserve all existing question IDs and text."""
import collections, hashlib, json, re
from b004_map import ROOT, rows, write, lines, scope
def uid(prefix,*parts):
    return prefix+'-'+hashlib.sha256(json.dumps(parts,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()[:24]
def number(q):
    raw=str(q.get('number') or '').lower().strip()
    m=re.fullmatch(r'(\d+)\s*(?:\(?([a-z][a-z0-9]*)\)?)?',raw)
    if not m:return None,None
    n=int(m[1]);part=m[2]
    if not part and q['paper']=='mains-optional':
        x=re.search(r'-(\d+)([a-z][a-z0-9]*)$',q['id'])
        if x and int(x[1])==n:part=x[2]
    return n,part
def build(qs):
    papers={};parents={};edges=[];contexts={};review=[]
    for q in qs:
        sc=scope(q);pn=q.get('paper_number')
        pid=uid('paper',q.get('exam','upsc-cse' if q['paper']!='capf-paper1' else 'upsc-capf'),q['year'],q['paper'],sc,pn,q.get('booklet_series'))
        p=papers.setdefault(pid,{'id':pid,'year':q['year'],'paper':q['paper'],'scope':sc,'paper_number':pn,'question_ids':[],'parent_ids':[],'reconstruction_status':'candidate'})
        p['question_ids'].append(q['id'])
        n,part=number(q)
        # Do not group ambiguous/un-numbered items or objective questions by guesswork.
        optional=q['paper']=='mains-optional'
        group=optional and n is not None and 1<=n<=8
        parent=uid('parent',pid,n if group else q['id'])
        section=('A' if n<=4 else 'B') if group else None
        g=parents.setdefault(parent,{'id':parent,'paper_id':pid,'number':n,'section_candidate':section,'child_ids':[],'marks_sum':0,'marks_complete':True,'compulsory_candidate':n in (1,5) if group else None,'structure_status':'inferred_optional_numbering' if group else 'single_item'})
        g['child_ids'].append(q['id'])
        if isinstance(q.get('marks'),(int,float)):g['marks_sum']+=q['marks']
        else:g['marks_complete']=False
        if parent not in p['parent_ids']:p['parent_ids'].append(parent)
        ctx=[]
        for k in ('passage','shared_stem'):
            if q.get(k):
                cid=uid('context',pid,k,q[k]);contexts.setdefault(cid,{'id':cid,'paper_id':pid,'kind':k,'text':q[k]});ctx.append(cid)
        edges.append({'question_id':q['id'],'paper_id':pid,'parent_question_id':parent,'question_number':n,'subpart':part,'section_candidate':section,'context_ids':ctx,'order_status':'number_inferred' if n else 'unknown','display_order':None})
        if n is None or (optional and not part):review.append({'question_id':q['id'],'reason':'number_or_subpart_missing'})
    byedge={e['question_id']:e for e in edges}
    for p in papers.values():
        def key(i):
            e=byedge[i];return (e['question_number'] is None,e['question_number'] or 0,e['subpart'] or '',i)
        p['question_ids'].sort(key=key)
        p['parent_ids'].sort(key=lambda i:(parents[i]['number'] is None,parents[i]['number'] or 0,i))
        for i,qid in enumerate(p['question_ids'],1):
            if byedge[qid]['question_number'] is not None:byedge[qid]['display_order']=i
        p['numbered_groups']=len(p['parent_ids'])
        p['answerable_items']=len(p['question_ids'])
        p['choice_rule_candidate']={'required':[1,5],'choose_additional':3,'minimum_from_each_section':1,'status':'inferred_not_officially_verified'} if p['paper']=='mains-optional' else None
    for g in parents.values():
        g['child_ids'].sort(key=lambda i:(byedge[i]['subpart'] or '',i))
        if len(g['child_ids'])>1:
            parts=[byedge[i]['subpart'] for i in g['child_ids']]
            if None in parts or len(set(parts))!=len(parts):g['structure_status']='ambiguous_parts'
        if g['structure_status']=='inferred_optional_numbering' and g['marks_complete'] and g['marks_sum']!=50:g['structure_status']='marks_mismatch_review'
    assert len(byedge)==len(qs)
    assert sum(len(g['child_ids']) for g in parents.values())==len(qs)
    assert all(e['parent_question_id'] in parents and e['paper_id'] in papers for e in edges)
    return papers,parents,edges,contexts,review
def main():
    out=ROOT/'release';qs=rows(out/'questions.jsonl');assert qs
    p,g,e,c,r=build(qs)
    write(out/'paper-hierarchy.json',{'version':1,'status':'candidate','papers':list(p.values()),'parents':list(g.values()),'contexts':list(c.values())})
    lines(out/'question-hierarchy.jsonl',e);lines(out/'hierarchy-review.jsonl',r)
    counts=collections.defaultdict(collections.Counter)
    for x in p.values():
        a=counts[x['scope']];a['papers']+=1;a['numbered_groups']+=x['numbered_groups'];a['answerable_items']+=x['answerable_items']
    report={'papers':len(p),'groups':len(g),'answerable_items':len(e),'shared_contexts':len(c),'review_items':len(r),'by_scope':{k:dict(v) for k,v in counts.items()},'group_status':dict(collections.Counter(x['structure_status'] for x in g.values()))}
    write(out/'hierarchy-summary.json',report);print('HIERARCHY_SUMMARY',json.dumps(report))
if __name__=='__main__':main()
