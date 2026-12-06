import json,urllib.request,urllib.parse
BASE='https://cortexdesk.in'
for path in ['/api/open/papers','/api/open/questions?limit=3','/api/open/questions?subject=polity&limit=3','/api/open/syllabus']:
    try:
        req=urllib.request.Request(BASE+path,headers={'User-Agent':'StudyDatabase/1.0','Accept':'application/json'})
        with urllib.request.urlopen(req,timeout=30) as f:
            data=json.load(f)
        print('API_SHAPE',path,type(data).__name__,list(data)[:20] if isinstance(data,dict) else len(data))
        def shape(x):
            if isinstance(x,dict):return {k:shape(v) for k,v in x.items()}
            if isinstance(x,list):return [shape(x[0])] if x else []
            return type(x).__name__
        print('API_SCHEMA',json.dumps(shape(data))[:14000])
        if isinstance(data,dict):
            print('API_PAGING',json.dumps({k:v for k,v in data.items() if not isinstance(v,(list,dict))})[:1000])
    except Exception as e:print('API_FAILURE',path,repr(e))
