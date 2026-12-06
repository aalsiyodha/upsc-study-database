"""Discover official literature PDFs; retain original URL and source provenance. No OCR."""
import json,re,pathlib,urllib.request,urllib.parse,html,collections
from html.parser import HTMLParser
ROOT=pathlib.Path(__file__).resolve().parents[1]
LANGS=["assamese","bengali","bodo","dogri","english","gujarati","hindi","kannada","kashmiri","konkani","maithili","malayalam","manipuri","marathi","nepali","odia","punjabi","sanskrit","santhali","sindhi","tamil","telugu","urdu"]
PAGES=['https://upsc.gov.in/examinations/previous-question-papers','https://upsc.gov.in/examinations/previous-question-papers/archives']
class Links(HTMLParser):
    def __init__(self):super().__init__();self.href=None;self.label=[];self.links=[]
    def handle_starttag(self,tag,attrs):
        if tag=='a':self.href=dict(attrs).get('href');self.label=[]
    def handle_data(self,data):
        if self.href:self.label.append(data)
    def handle_endtag(self,tag):
        if tag=='a' and self.href:self.links.append((self.href,' '.join(self.label)));self.href=None
def main():
    out=ROOT/'literature-review';out.mkdir(exist_ok=True)
    records={};errors=[]
    for page in PAGES:
        try:
            req=urllib.request.Request(page,headers={'User-Agent':'Mozilla/5.0'})
            with urllib.request.urlopen(req,timeout=60) as f: raw=f.read().decode('utf-8','replace')
            parser=Links();parser.feed(raw)
            for href,label in parser.links:
                url=urllib.parse.urljoin(page,href)
                if urllib.parse.urlparse(url).hostname not in ('upsc.gov.in','www.upsc.gov.in') or not urllib.parse.urlparse(url).path.lower().endswith('.pdf'):continue
                key=urllib.parse.unquote(url+' '+label).lower()
                if not re.search(r'lit(?:erature)?[\s_-]|literature',key):continue
                matches=[x for x in LANGS if re.search(r'(?<![a-z])'+x+r'(?![a-z])',key)]
                if not matches and re.search(r'\b(?:oriya|odia)\b',key):matches=['odia']
                if not matches and 'santali' in key:matches=['santhali']
                if len(matches)!=1:continue
                records[url]={'language':matches[0],'url':url,'label':label,'catalog_source':page,'status':'official_url_candidate','question_count':None}
        except Exception as e:errors.append({'page':page,'error':str(e)})
    counts=collections.Counter(x['language'] for x in records.values())
    report={'status':'catalog_only_not_transcribed','papers':len(records),'languages':{x:counts[x] for x in LANGS},'errors':errors,'records':list(records.values())}
    (out/'catalog.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    print('LITERATURE_CATALOG',json.dumps({k:v for k,v in report.items() if k!='records'}))
if __name__=='__main__':main()
