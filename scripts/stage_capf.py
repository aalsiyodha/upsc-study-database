"""Stage CAPF official-question transcriptions for review; no explanations or third-party taxonomy."""
import json,hashlib,collections
from compare_objective_reference import read,norm,BASE
from urllib.parse import quote
from build_release import OUT
def main():
    OUT.mkdir(exist_ok=True)
    counts={};records=[]
    for y in range(2013,2025):
        path=f'output/capf/capf {y}/capf_{y}_GAI.csv'
        try:rows=read(path)
        except Exception as e:print('CAPF unavailable',y,e);continue
        seen=set()
        for row in rows:
            text=row.get('Question','').strip();opts=[row.get('Option_'+c,'').strip() for c in 'ABCD']
            if not text or not all(opts) or len(set(map(norm,opts)))!=4:continue
            key=(norm(text),tuple(sorted(map(norm,opts))))
            if key in seen:continue
            seen.add(key)
            a=row.get('Correct_Answer','').strip().upper()
            records.append({'id':'capf-'+hashlib.sha256(repr((y,key)).encode()).hexdigest()[:24],'year':y,'paper':'capf-paper1','text':text,'options':opts,'number':None,'answer':a if a in ('A','B','C','D') else None,'answer_status':'unverified' if a in ('A','B','C','D') else 'unavailable','verification':'unverified','source':{'url':BASE+quote(path,safe='/'),'record_id':row.get('Id'),'official_url_pending':True},'topics':[],'requires_review':True,'answer_check':'unverified','scoring_eligible':False,'release_status':'candidate','redistribution_status':'pending_source_rights_and_official_text_review'})
        counts[y]=len(seen)
    (OUT/'capf-candidate.jsonl').write_text(''.join(json.dumps(q,ensure_ascii=False)+'\n' for q in records))
    (OUT/'capf-coverage.json').write_text(json.dumps({'status':'candidate_transcriptions_unverified','count':len(records),'by_year':counts,'official_verified':0},indent=2)+'\n')
    print((OUT/'capf-coverage.json').read_text())
if __name__=='__main__':main()
