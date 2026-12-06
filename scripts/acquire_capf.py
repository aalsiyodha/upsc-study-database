import pathlib, json, re, urllib.request, hashlib
from bs4 import BeautifulSoup
from urllib.parse import urljoin,urlparse
ROOT=pathlib.Path(__file__).resolve().parents[1]
PAGES=["https://www.upsc.gov.in/exam-documents/question-papers/","https://www.upsc.gov.in/archived-exam-documents/question-papers/"]
def get(url):
    with urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"Mozilla/5.0"}),timeout=90) as r:return r.read()
papers={}
for page in PAGES:
    try: soup=BeautifulSoup(get(page),"html.parser")
    except Exception as e: print(page,e);continue
    for a in soup.find_all("a",href=True):
        url=urljoin(page,a["href"]); name=urlparse(url).path.lower()
        if ".pdf" not in name:continue
        label=" ".join(a.stripped_strings)
        context=" ".join(a.find_parent("tr").stripped_strings) if a.find_parent("tr") else label
        if not re.search(r"capf|central.armed.police|(?:^|[-_])cpf(?:[-_]|$)",name+" "+context,re.I):continue
        if not re.search(r"general.ability|paper[-_ ]?(?:i|1)(?![i\d])|[-_]gai",name+" "+label,re.I):continue
        if re.search(r"paper[-_ ]?(?:ii|2)(?!\d)|essay|comprehension",name+" "+label,re.I):continue
        papers[url]={"url":url,"label":label,"context":context,"exam":"capf","paper":"capf-paper1"}
out=ROOT/"data"/"capf";out.mkdir(parents=True,exist_ok=True)
(out/"official-papers.json").write_text(json.dumps(list(papers.values()),indent=2)+"\n")
print("Official CAPF paper links",len(papers))
assert papers,"CAPF links not found; inspect official archive layout"
