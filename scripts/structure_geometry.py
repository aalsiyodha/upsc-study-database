"""Document-level, targeted reconstruction; candidate evidence is never a verified table."""
import re,collections
def words(s):return re.findall(r'\w+',s.casefold())
def similarity(a,b):
    a,b=collections.Counter(words(a)),collections.Counter(words(b))
    return sum((a&b).values())/max(1,sum(a.values()))
def blocks(text):
    out=[]
    for line in text.split('\n'):
        m=re.match(r'^(\s*)([IVXLCDM]+|\d+)[.)]\s+(.*)$',line)
        out.append({'type':'statement','label':m[2],'text':m[3],'raw':line} if m else {'type':'line','text':line})
    return out
def ordered_columns(page_words,width,height):
    # Preserve page and column ownership; never sort both columns into one row.
    columns=[[],[]]
    for w in page_words:
        x0,y0,x1,y1=w[:4]
        if y0<height*.035 or y1>height*.965:continue
        columns[int((x0+x1)/2>=width/2)].append(w)
    return [sorted(c,key=lambda w:(round(w[1]/4),w[0])) for c in columns]
def compatible(a,b):
    if a['owner']!=b['owner'] or a['owner'] is None:return False
    if b['segment']!=a['segment']+1:return False
    if not a.get('open_end') or not b.get('open_start'):return False
    if a.get('options_seen') or b.get('new_question'):return False
    if len(a['anchors'])!=len(b['anchors']):return False
    return all(abs(x-y)<=.035 for x,y in zip(a['anchors'],b['anchors']))
def stitch(a,b):
    if not compatible(a,b):return None
    rows=list(a['rows']);more=list(b['rows'])
    if rows and more and rows[0]==more[0]:more=more[1:]
    # A split row must be reviewed rather than guessed.
    return {'owner':a['owner'],'rows':rows+more,'fragments':[a,b],'status':'review_required'}
def anchor_rows(ws,width):
    # Cluster word baselines, retaining coordinates for human review.
    groups=[]
    for w in sorted(ws,key=lambda x:(x[1],x[0])):
        if not groups or abs(w[1]-groups[-1][0][1])>4:groups.append([w])
        else:groups[-1].append(w)
    return [{'y':round(g[0][1],2),'words':[{'text':w[4],'x':round(w[0]/width,4),'bbox':list(w[:4])} for w in sorted(g,key=lambda x:x[0])]} for g in groups]
