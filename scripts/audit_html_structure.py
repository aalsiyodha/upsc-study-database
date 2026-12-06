"""Audit year-wise HTML structure against existing questions. No external explanations or question text are published."""
import json,re,collections,hashlib,time
from bs4 import BeautifulSoup
from build_release import ROOT,OUT,get,norm
from structure_geometry import similarity
def main():
    rows=[json.loads(l) for l in (OUT/'questions.jsonl').open()]
    reports=[]; matches=[]
    for year in range(2013,2027):
        qs=[q for q in rows if q['year']==year and q['paper']=='prelims-gs1']
        urls=[f'https://swaadhigam.com/pyq/prelims/{year}'] if year>=2015 else []
        for url in urls:
            try:
                raw=get(url);soup=BeautifulSoup(raw,'html.parser'); root=soup.find('main') or soup
                for node in root.select('details,script,style,nav,footer'):node.decompose()
                tables=root.find_all('table');stat={'year':year,'url':url,'sha256':hashlib.sha256(raw).hexdigest(),'tables':len(tables),'matches':0}
                for table in tables:
                    cellrows=[[c.get_text(' ',strip=True) for c in tr.find_all(['td','th'],recursive=False)] for tr in table.find_all('tr')]
                    cellrows=[x for x in cellrows if x]
                    if len(cellrows)<2:continue
                    flat=' '.join(c for row in cellrows for c in row)
                    if len(flat.split())<5:continue
                    ranked=sorted([(similarity(flat,q['text']+' '+' '.join(q.get('options',[]))),q['id']) for q in qs],reverse=True)
                    if not ranked or ranked[0][0]<.85:continue
                    if len(ranked)>1 and ranked[0][0]-ranked[1][0]<.1:continue
                    score,qid=ranked[0];stat['matches']+=1
                    matches.append({'question_id':qid,'year':year,'source_url':url,'source_sha256':stat['sha256'],'table_index':tables.index(table),'row_widths':[len(x) for x in cellrows],'cell_token_counts':[[len(c.split()) for c in row] for row in cellrows],'score':round(score,4),'status':'structure_evidence_only'})
                reports.append(stat);print('HTML_YEAR',json.dumps(stat))
            except Exception as e:reports.append({'year':year,'url':url,'error':str(e)});print('HTML_FAILURE',year,str(e))
            time.sleep(1)
    (OUT/'html-structure-audit.json').write_text(json.dumps(reports,indent=2))
    (OUT/'html-structure-matches.jsonl').write_text(''.join(json.dumps(x)+'\n' for x in matches))
    print('HTML_SUMMARY',len(reports),len(matches))
if __name__=='__main__':main()
