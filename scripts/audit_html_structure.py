"""Audit year-wise HTML structure against existing questions. No external explanations or question text are published."""
import json,re,collections,hashlib,time,os
from urllib.parse import urljoin,urlparse
from bs4 import BeautifulSoup
from build_release import ROOT,OUT,get,norm
from structure_geometry import similarity
def main():
    rows=[json.loads(l) for l in (OUT/'questions.jsonl').open()]
    reports=[]; matches=[]
    historical=collections.defaultdict(set)
    seeds=['https://mrunal.org/prelims','https://mrunal.org/answerkeys','https://mrunal.org/category/question-papers']
    seeds += ['https://www.legacyias.com/upsc-prelims-previous-year-question-papers/','https://upscthemes.live/prelims/','https://sovereignias.com/upsc/']
    for url in seeds:
        try:
            soup=BeautifulSoup(get(url),'html.parser')
            for a in soup.find_all('a',href=True):
                link=urljoin(url,a['href']).split('#')[0]
                if urlparse(link).hostname != urlparse(url).hostname:continue
                if '/comment-page-' in link:continue
                label=a.get_text(' ',strip=True)+' '+link
                if not re.search(r'prelim|csat',label,re.I) or not re.search(r'question.paper|answerkey|answer.key|solved',label,re.I):continue
                year=re.search(r'(?:prelim[s]?|csat)[\s/_-]*(20(?:1[3-9]|2[0-6]))',label,re.I)
                if not year:year=re.search(r'(?<!\d)(20(?:1[3-9]|2[0-6]))(?!\d)',label)
                if year and not re.search(r'\.pdf(?:\?|$)',link,re.I):historical[int(year.group(1))].add(link)
        except Exception as e:print('ARCHIVE_DISCOVERY_FAILURE',url,str(e))
    for year,url in [(2017,'https://mrunal.org/2017/06/download-upsc-prelim-2017-question-paper.html'),(2020,'https://mrunal.org/2020/10/upsc-prelims-2020-gs1-question-paper-topic-wise.html'),(2021,'https://mrunal.org/2021/10/download-upsc-prelim-2021-question-paper-topicwise-text.html')]:
        historical[year].add(url)
    historical[2026].update(['https://nexdapt.com/upsc/pyq/2026/gs','https://www.iaspirants.com/upsc-prelims-pyq/2026','https://questions.examside.com/past-years/civil-services/question/pwith-reference-to-different-committees-in-india-consider-upsc-civil-service-economy-rewhhvwuppsxrrfa'])
    print('HISTORICAL_DISCOVERY',json.dumps({y:len(v) for y,v in historical.items()}))
    from playwright.sync_api import sync_playwright
    pw=sync_playwright().start();browser=pw.chromium.launch(headless=True)
    page=browser.new_page()
    for year in range(2013,2027):
        qs=[q for q in rows if q['year']==year and q['paper']=='prelims-gs1']
        urls=([f'https://swaadhigam.com/pyq/prelims/{year}'] if year>=2015 else [])+sorted(historical[year])[:12]
        if not urls:reports.append({'year':year,'status':'no_html_source_discovered'})
        for url in urls:
            try:
                raw=get(url);soup=BeautifulSoup(raw,'html.parser'); root=soup.select_one('.entry-content') or soup.find('article') or soup.find('main') or soup
                rendered=False
                if not root.find('table') and 'swaadhigam.com' in url:
                    try:
                        page.goto(url,wait_until='domcontentloaded',timeout=30000)
                        try:page.wait_for_selector('table',timeout=8000)
                        except Exception:pass
                        soup=BeautifulSoup(page.content(),'html.parser');root=soup.select_one('.entry-content') or soup.find('article') or soup.find('main') or soup;rendered=True
                    except Exception as e:print('RENDER_FAILURE',url,str(e))
                for node in root.select('script,style,nav,footer'):node.decompose()
                tables=root.find_all('table');stat={'year':year,'url':url,'sha256':hashlib.sha256(raw).hexdigest(),'tables':len(tables),'matches':0,'rendered':rendered}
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
    browser.close();pw.stop()
    (OUT/'html-structure-audit.json').write_text(json.dumps(reports,indent=2))
    (OUT/'html-structure-matches.jsonl').write_text(''.join(json.dumps(x)+'\n' for x in matches))
    print('HTML_SUMMARY',len(reports),len(matches))
    targeted=[q for q in rows if 2013<=q['year']<=2026 and q['paper']=='prelims-gs1' and re.search(r'(?i)correctly (?:matched|paired)|following (?:pairs|rows)|sl\.?\s*no|column [i1]|match the following',q['text'])]
    matched={m['question_id'] for m in matches}
    coverage={y:{'targets':sum(q['year']==y for q in targeted),'matched_targets':sum(q['year']==y and q['id'] in matched for q in targeted)} for y in range(2013,2027)}
    (OUT/'html-structure-coverage.json').write_text(json.dumps(coverage,indent=2))
    print('HTML_TARGET_COVERAGE',json.dumps(coverage))
    if not matches:raise SystemExit('No structural matches recovered; audit unsuccessful')
if __name__=='__main__':main()
