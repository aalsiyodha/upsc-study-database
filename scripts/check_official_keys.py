"""Confirm authoritative key document availability without guessing booklet order."""
import json,hashlib,subprocess,tempfile,pathlib,re
from build_release import ROOT,OUT,get
def main():
    results=[]
    for item in json.loads((ROOT/'sources/official-keys.json').read_text()):
        row=dict(item)
        try:
            raw=get(item['url'])
            if not raw.startswith(b'%PDF'):raise ValueError('not a PDF')
            row.update(downloaded=True,sha256=hashlib.sha256(raw).hexdigest())
            with tempfile.TemporaryDirectory() as d:
                p=pathlib.Path(d)/'key.pdf';p.write_bytes(raw)
                txt=subprocess.check_output(['pdftotext','-layout',str(p),'-'],timeout=30).decode(errors='replace')
                row['series_detected']=sorted(set(re.findall(r'\bSeries\s*[:\-]?\s*([ABCD])\b',txt,re.I)))
            row['status']='document_acquired_question_series_alignment_pending'
        except Exception as e:row.update(status='download_or_parse_failed',error=str(e))
        results.append(row)
    report={'documents':results,'official_question_answers_verified':0,'blocker':'Original booklet series and question-option alignment must be independently established; reference row order is not official numbering.'}
    (OUT/'official-key-audit.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2))
if __name__=='__main__':main()
