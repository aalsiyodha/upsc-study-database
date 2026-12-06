import json, urllib.request, collections, pathlib
url="https://raw.githubusercontent.com/hashin/topperscopy/main/data/pyq.json"
with urllib.request.urlopen(url, timeout=90) as r:
    data=json.load(r)
out=[]
for s in data["subjects"]:
    key=s.get("key","")
    if not (key in {"cse-gs1","cse-gs2","cse-gs3","cse-gs4","cse-essay"} or ("cse" in key and ("political" in key or "psir" in key))):
        continue
    counts=collections.Counter(str(q.get("y")) for q in s.get("questions",[]))
    out.append({"key":key,"name":s.get("name"),"counts":dict(counts),"total":sum(counts.values()),"papers":s.get("papers",[]),"status":"upstream inventory; unverified"})
assert out, "No matching subjects"
pathlib.Path("reports").mkdir(exist_ok=True)
pathlib.Path("reports/inventory.json").write_text(json.dumps({"source":url,"subjects":out,"available_subject_keys":[s.get("key") for s in data["subjects"]]},indent=2))
print([(x["key"],x["total"]) for x in out])
