"""Independent objective-paper comparison. Only aggregate results are publishable by default."""
import csv,io,json,collections,re,unicodedata,hashlib
from build_release import ROOT,OUT,get
BASE='https://raw.githubusercontent.com/mahavishnu47/upsc-prelims-microthemes/fafb8b76fa5c65da890cf5e8ff7c82c572a73337/'
def norm(s):
    s=unicodedata.normalize('NFKC',str(s)).casefold()
    return ' '.join(re.findall(r'\w+',s))
def read(path):
    return list(csv.DictReader(io.StringIO(get(BASE+path).decode('utf-8-sig'))))
def main():
    OUT.mkdir(exist_ok=True)
    stats=collections.defaultdict(collections.Counter); refs=collections.defaultdict(list); capf=[]
    for kind,folder,years in [('prelims-gs1','gs',range(2011,2027)),('prelims-csat','csat',range(2013,2027))]:
        for y in years:
            try:rows=read(f'PRELIMS/{folder}/UPSC_PYQ_{y}_{"GS" if folder=="gs" else "CSAT"}.csv')
            except Exception as e:print('Reference unavailable',kind,y,e);continue
            for q in rows:
                opts=[norm(q.get('Option_'+c,'')) for c in 'ABCD'];a=q.get('Correct_Answer','').strip().upper()
                if len(set(opts))!=4 or not all(opts) or a not in ('A','B','C','D'):continue
                refs[(kind,y,tuple(sorted(opts)))].append((norm(q.get('Question','')),opts[ord(a)-65],q))
                stats[f'{kind}:{y}']['reference_valid']+=1
    for line in (OUT/'questions.jsonl').open():
        q=json.loads(line);kind=q['paper']
        if kind not in ('prelims-gs1','prelims-csat'):continue
        y=q['year'];s=stats[f'{kind}:{y}'];s['local']+=1
        opts=[norm(o) for o in q.get('options',[])];stem=norm(q['text'])
        candidates=[]
        for other,ans,row in refs.get((kind,y,tuple(sorted(opts))),[]):
            # Short or passage-dependent stems require exact matching and cannot be scored without context.
            a,b=set(stem.split()),set(other.split())
            overlap=len(a&b)/max(1,len(a|b))
            if stem==other or (min(len(a),len(b))>=12 and overlap>=.9):candidates.append((ans,row))
        if len(candidates)!=1:s['unmatched_or_ambiguous']+=1;continue
        s['unique_question_match']+=1
        ans,row=candidates[0];local=q.get('answer')
        if local in ('A','B','C','D'):s['answer_agreement' if opts[ord(local)-65]==ans else 'answer_conflict']+=1
        else:s['answer_missing']+=1
        if row.get('Subject') and q.get('topics'):s['both_have_subject_labels']+=1
    for y in range(2013,2025):
        try:rows=read(f'output/capf/capf {y}/capf_{y}_GAI.csv')
        except Exception as e:print('CAPF unavailable',y,e);continue
        s=stats[f'capf-paper1:{y}'];s['reference_rows']=len(rows)
        seen=set()
        for q in rows:
            opts=[norm(q.get('Option_'+c,'')) for c in 'ABCD'];stem=norm(q.get('Question',''));a=q.get('Correct_Answer','').strip().upper()
            if not stem or len(set(opts))!=4 or not all(opts):s['invalid']+=1;continue
            key=(stem,tuple(sorted(opts)))
            if key in seen:s['duplicate']+=1;continue
            seen.add(key);s['valid_unique']+=1
            if a in ('A','B','C','D'):s['answer_present_unverified']+=1
    report={'status':'independent_comparison_not_official','by_paper_year':dict(stats),'totals':{}}
    for p in ('prelims-gs1','prelims-csat','capf-paper1'):
        total=collections.Counter()
        for k,v in stats.items():
            if k.startswith(p+':'):total.update(v)
        report['totals'][p]=dict(total)
    (OUT/'independent-comparison.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2))
if __name__=='__main__':main()
