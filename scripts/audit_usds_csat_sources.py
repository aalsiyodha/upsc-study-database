"""Parallel source-evidence acquisition for unresolved CSAT items; never auto-promote."""
import concurrent.futures as cf, collections, hashlib, json, pathlib, subprocess, urllib.request, urllib.parse, re
P=pathlib.Path
def rows(p):return [json.loads(x) for x in p.read_text().splitlines() if x.strip()]
out=P('source-evidence');out.mkdir(exist_ok=True)
pending=rows(P('repair-candidate/remaining.jsonl'))
holds={r['question_id']:r for p in P('data/explanations').glob('csat-*-holds.jsonl') for r in rows(p)}
groups=collections.defaultdict(list)
for r in pending:groups[r['year']].append(r)
def download(url):
 u=urllib.parse.urldefrag(url)[0]
 name=hashlib.sha256(u.encode()).hexdigest()[:20]
 p=out/name
 if not p.exists():
  with urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0 (compatible; USDS source audit)'}),timeout=35) as f:raw=f.read(80*1024*1024+1)
  if len(raw)>80*1024*1024:raise ValueError('source too large')
  p.write_bytes(raw)
 raw=p.read_bytes()
 if raw.startswith(b'%PDF'):
  txt=out/(name+'.txt')
  subprocess.run(['pdftotext','-layout',str(p),str(txt)],check=True,timeout=45)
  return {'url':url,'sha256':hashlib.sha256(raw).hexdigest(),'kind':'pdf','text_bytes':txt.stat().st_size,'official_host':urllib.parse.urlsplit(u).hostname in ('upsc.gov.in','www.upsc.gov.in')}
 from bs4 import BeautifulSoup
 soup=BeautifulSoup(raw,'html.parser')
 for t in soup(['script','style','nav','footer']):t.decompose()
 txt=out/(name+'.txt');txt.write_text(soup.get_text(' ',strip=True))
 return {'url':url,'sha256':hashlib.sha256(raw).hexdigest(),'kind':'html','text_bytes':txt.stat().st_size,'official_host':False}
def year_task(item):
 year,rs=item
 urls=set()
 for r in rs:
  h=holds[r['question_id']]
  for k in ('question_paper_url','answer_key_url'):
   if h.get(k):urls.add(urllib.parse.urldefrag(h[k])[0])
 urls.add('https://habitatias.com/upsc/csat/year/'+str(year)+'/')
 urls.add('https://www.firstprinciplesias.com/resources/prelims-pyqs/csat/'+str(year))
 urls.add('https://www.writeupsc.app/upsc-csat-pyq/'+str(year))
 urls.add('https://www.ungist.com/uploads/pdfs/UPSC_CSAT_'+str(year)+'_Question_Paper_with_Answer_Key.pdf')
 if year==2021:urls.add('https://forumias.com/blog/download-pdf-upsc-cse-prelims-2021-csat-question-paper/')
 if year==2025:urls.add('https://www.drishtiias.com/images/pdf/02%20CSAT%20UPSC%202025_Answer%20Key_Eng.pdf')
 results=[]
 for u in sorted(urls):
  try:results.append(download(u))
  except Exception as e:results.append({'url':u,'error':str(e)})
 return {'year':year,'questions':[r['number'] for r in rs],'sources':results}
with cf.ThreadPoolExecutor(max_workers=8) as pool: report=list(pool.map(year_task,sorted(groups.items())))
# Do not upload raw third-party text or PDFs. Only source inventory and diagnostics.
summary={'pending':len(pending),'years':report,'successful_sources':sum('sha256' in s for r in report for s in r['sources']),'limitations':'Source acquisition only; nonempty extracted text is not question-level corroboration. Visuals and alignment need separate verification.'}
P('source-audit.json').write_text(json.dumps(summary,indent=2)+'\n')
print('USDS_SOURCE_AUDIT',json.dumps(summary))
