"""Targeted layout recovery; never overwrite question text or answers."""
import json,re,hashlib,collections,pathlib,io
import pymupdf,pdfplumber
from structure_geometry import blocks,ordered_columns,anchor_rows,similarity,stitch
from build_release import ROOT,OUT,get,norm
def tokens(s):return re.findall(r'\w+',norm(s))
def main():
    registry=json.loads((ROOT/'sources/structure-papers.json').read_text())
    rows=[json.loads(l) for l in (OUT/'questions.jsonl').open()]
    out=[];review=[];stats=collections.Counter()
    for p in registry:
        targets=[q for q in rows if q['year']==p['year'] and q['paper']==p['paper'] and re.search(r'(?i)correctly (?:matched|paired)|following (?:pairs|rows)|sl\.?\s*no|column [i1]|match the following',q['text'])]
        stats['targets']+=len(targets)
        try:
            raw=get(p['url']);sha=hashlib.sha256(raw).hexdigest()
            doc=pymupdf.open(stream=raw,filetype='pdf')
            candidates=[]; segments=[]
            with pdfplumber.open(io.BytesIO(raw)) as pdf:
                for i,page in enumerate(doc):
                    # Native PDF coordinates only; scan-only pages are explicitly reported.
                    if len(page.get_text().strip())<40:
                        stats['scan_or_no_text_pages']+=1
                        try:
                            tp=page.get_textpage_ocr(language='eng',dpi=220,full=True)
                            ws=page.get_text('words',textpage=tp)
                            stats['ocr_pages']+=1
                        except Exception as e:
                            stats['ocr_failures']+=1;print('STRUCTURE_OCR_FAILURE',i+1,repr(e));continue
                    else:ws=page.get_text('words')
                    for col,words in enumerate(ordered_columns(ws,page.rect.width,page.rect.height)):
                        if not words:continue
                        segments.append({'page':i+1,'column':col,'segment':i*2+col,'text':' '.join(w[4] for w in words),'lines':anchor_rows(words,page.rect.width)})
                    if len(page.get_text().strip())<40:continue
                    for settings in ({},{'vertical_strategy':'text','horizontal_strategy':'text','min_words_vertical':3}):
                        try: tables=pdf.pages[i].find_tables(settings)
                        except Exception:stats['table_extraction_errors']+=1;continue
                        for table in tables:
                            cells=table.extract()
                            if not cells or len(cells)<2:continue
                            flat=' '.join(str(c or '') for row in cells for c in row)
                            if len(tokens(flat))<8:continue
                            candidates.append((i+1,list(table.bbox),cells,flat))
            for q in targets:
                qt=collections.Counter(tokens(q['text']));hits=[]
                for page,box,cells,flat in candidates:
                    ct=collections.Counter(tokens(flat));overlap=sum((qt&ct).values())/max(1,sum(ct.values()))
                    if overlap>=.85:hits.append((overlap,page,box,cells))
                hits.sort(key=lambda x:x[0],reverse=True)
                entry={'question_id':q['id'],'source_url':p['url'],'pdf_sha256':sha,'status':'review_required','candidates':[{'token_containment':round(s,4),'page':pg,'bbox':b,'rows':c} for s,pg,b,c in hits[:5]]}
                # Anchor by the opening phrase and score whole question plus options.
                # Keep neighboring column evidence for cross-page review, not automatic cell invention.
                anchor=' '.join(q['text'].split()[:14])
                matches=[]
                for k,seg in enumerate(segments):
                    if similarity(anchor,seg['text'])<.78:continue
                    group=[seg]
                    if k+1<len(segments) and segments[k+1]['segment']==seg['segment']+1:group.append(segments[k+1])
                    joined=' '.join(x['text'] for x in group)
                    score=similarity(q['text'],joined)
                    if score>=.65:matches.append((score,group))
                matches.sort(key=lambda x:x[0],reverse=True)
                entry['geometry_candidates']=[{'coverage':round(score,4),'segments':group} for score,group in matches[:2]]
                stats['with_geometry_candidates' if matches else 'no_geometry_candidate']+=1
                review.append(entry);stats['with_table_candidates' if hits else 'no_table_candidate']+=1
        except Exception as e:
            print('STRUCTURE_SOURCE_FAILURE',p['url'],repr(e));stats['source_failures']+=1
            for q in targets:review.append({'question_id':q['id'],'status':'source_unavailable','source_url':p['url']})
    for q in rows:
        # Lossless line blocks: preserve original labels, text and ordering, no inferred table cells.
        content_blocks=blocks(q['text'])
        out.append({'question_id':q['id'],'schema_version':'1.0','blocks':content_blocks,'status':'source_text_only','source_text_sha256':hashlib.sha256(q['text'].encode()).hexdigest()})
    (OUT/'question-structure.jsonl').write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in out))
    (OUT/'structure-review.jsonl').write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in review))
    (OUT/'structure-summary.json').write_text(json.dumps(dict(stats),indent=2)+'\n')
    print('STRUCTURE_SUMMARY',json.dumps(stats))
if __name__=='__main__':main()
