"""Consolidate manually inspected same-year variants in an isolated candidate.
No cross-year merges; no count-driven deletion. Preserve archived rows and aliases.
"""
import collections, json, pathlib, re, unicodedata
from repair_database_candidate import read, write, digest
from audit_prelims_completeness import audit
PAIRS = [
# canonical, alias; reviewed from existing raw records, not external transcription
("cse-4429d2c2375f19b46a16ab6b","cse-e033d03c0f33aadfc06b4092"),
("cse-be0fa8d48893e88c0aafff2d","cse-da9a01d89ba46a6edc964394"),
("cse-f9c26a5a52f8f1966a1c59a6","cse-fe6b7a156da3bec49b90d6a0"),
("cse-5a30c02991195fd63bd59ab7","cse-dd97c53189b7c7195a0908e4"),
("cse-658282882da91a0db078cc42","cse-c47b5a1bce61d456a651af62"),
("cse-dc3d4a61fa0301f9ab0e1fbd","cse-6b3881dbf10a2d5aeb08ea17"),
("cse-501d0112000eb8d46b389612","cse-0efd2809276dfb142b611978"),
("cse-f71370941c40c9691b10994a","cse-0fa17a09fbabf0edc1ed8ed6"),
("cse-268da2217baf070c31ee6ade","cse-9b807a3480edb9c4719bd0f3"),
("cse-2bf9489985d40e01710d4f34","cse-89af6dc287a8eeb8b339f436"),
("cse-95b9cd64a075064eb3a8b129","cse-5cf9ef16e73c492dad97a3a6"),
("cse-62fb3f718d6ba40eedb965aa","cse-e14a40ebcf92e3dc5d89fd98"),
("cse-6e53a19f94b5ca645ab69ebf","cse-9714ccfcca4a6907fef888f2"),
("cse-aa07ee1fbf4b3290b28f05f7","cse-9e54b06bba84f7221a15c6b3"),
("cse-3561db922528f5ced89f6878","cse-1d9d4b55f1021643583bc264"),
("cse-d97300e3d607d753d3908d68","cse-2cc2868a7e3b2128373d33f7"),
("cse-fd424565ade93b1addbc6587","cse-4d5fb02561edd04646918e77"),
("cse-aad42e1e1b0795899cf1a600","cse-5bd85fe45c43b4fdba51e945"),
("cse-6a6d1c0fd18a717617c12836","cse-6249dadb79d88b9ffbdd44c1"),
("cse-81a2cdb4c5b72539d454a7c6","cse-768074a1d414264a608d57dd"),
("cse-86fad5314c99c1bfff740eca","cse-a286c4e7bf9516a79b218b9f"),
("cse-e5aefc4fd798a750635587ca","cse-98e49c76a0c1b0b86c81d433"),
("cse-ea888865cb4781fdd8961cba","cse-b37436b3bc7470ef7c0dc859"),
("cse-27a54521e4bfc8bd3a835a74","cse-03ddc2bd4de37714adef4f38"),
("cse-4d284c1966182052232a2c00","cse-9245ca1f44a3a1c743ba895a"),
("cse-e0967594e66a08bdbde98247","cse-679a73434ecf87801006f2ef"),
("cse-7f853af92ba48575c80948c2","cse-b38e0d62ec5496f712111fc7"),
("cse-9fe8284e786b216825f824a5","cse-f2f345c61dab4e90413bf59e"),
("cse-13314d830cf4fac80116643b","cse-13a1af63aae432cab019d888"),
("cse-380aeab33e625e34a43b61f5","cse-59cae7a2855a37c5ac2cec31"),
("cse-61101111f51ad7872daa0b69","cse-50e17baf41c1ea7bbaa5f61a"),
("cse-d4791668187aa7c4659de60c","cse-57d0e7ed8f68f7733c1037a5"),
("cse-5f284e9cda5cd2cacb5c9c6e","cse-75c0b5e255e77bb316d84881"),
("cse-90bc30c98b77df5807c2ebde","cse-664235d884d275fd84a2e90a"),
("cse-9a42a146b5c081f72c59d73d","cse-dd5e6e4859b9277cdd1f5478"),
("cse-a3a464bec2ec36ace99cb477","cse-d2a0f04871203272b57ed151"),
("cse-698dc1450e56f48cb02d7ace","cse-04a1bf6fc19b6bb0dfcb25c2"),
("cse-9400fc86359bc88b3483e2d3","cse-0948622c3d03b988f986f656"),
("cse-8afa0416d7138debbbc17535","cse-4ac5f0d78942ccee0e1e03c8"),
("cse-e21cbd58dcb598f9fe6efa2e","cse-5cda8c79b683cac41c6d1c32"),
("cse-6043f0227c4a77168dc0a492","cse-ce634ac93c7e8cda65d20332"),
("cse-67e268104bb8001b2d7f6f19","cse-bdc0bee743b5ea6a83a2734b"),
("cse-82d11b12cde8bc93d6e799d2","cse-e376d723ca8ada7a43a43907"),
("cse-b25508840c58a73d69b32124","cse-f330bef3f453d27ae0a7d4d5"),
("cse-282dc78cc5106c0056baa3ae","cse-10f9f4bec1420705f12aa397"),
("cse-8ca08d9312133866f88da9b9","cse-d96627766056cf5ebdc864a3"),
("cse-b0957b70606db2916f3f4c0b","cse-d58e793e8ed92bd91aaf43c4"),
]
# PVTG numerical transcription conflict and India Sanitation answer conflict intentionally excluded.
def fingerprint(q):
    def n(s):return re.sub(r"\s+"," ",unicodedata.normalize("NFC",str(s or "")).replace("\\n"," ")).strip()
    return (n(q.get("text")),n(q.get("passage")),n(q.get("shared_stem")),tuple(sorted(map(n,q.get("options") or []))))
def consolidate(rows,pairs):
    idx={q["id"]:q for q in rows}
    if len(idx)!=len(rows):raise ValueError("Duplicate IDs")
    retired=set(); retained=set(); archive=[]
    for keep,old in pairs:
        if keep==old or old in retired or keep in retired or old in retained:raise ValueError("Invalid alias graph")
        a,b=idx[keep],idx[old]
        if a["year"]!=b["year"] or a["paper"]!=b["paper"] or a["paper"]!="prelims-gs1":raise ValueError("Cross-year/paper merge forbidden")
        if a.get("answer")!=b.get("answer") or any(a.get(k) or b.get(k) for k in ("passage","shared_stem","image_reference")) or a.get("requires_review") or b.get("requires_review"):raise ValueError("Unsafe duplicate")
        if a.get("number")!=b.get("number") or a.get("verification")!=b.get("verification"):raise ValueError("Metadata conflict")
        if len(a.get("options",[]))!=4 or len(b.get("options",[]))!=4:raise ValueError("Incomplete options")
        archive.append({"alias_id":old,"canonical_id":keep,"year":a["year"],"canonical_sha256":digest(a),"alias_sha256":digest(b),"archived_record":b,"status":"candidate_only"})
        retired.add(old);retained.add(keep)
    return [q for q in rows if q["id"] not in retired],archive
def repair_remaining_gs(rows,archive):
    """Explicit content corrections, based on full-paper reconciliation and independent HTML references."""
    import copy
    idx={q["id"]:q for q in rows}
    def record(id,reason,refs,after=None,canonical=None):
        before=copy.deepcopy(idx[id])
        archive.append({"alias_id":id,"canonical_id":canonical,"year":before["year"],"alias_sha256":digest(before),"archived_record":before,"replacement":after,"reason":reason,"references":refs,"status":"candidate_only"})
    def retire(id,reason,refs,canonical=None):
        record(id,reason,refs,canonical=canonical)
        del idx[id]
    # All 100 reference positions already match in 2015; isolate the unsupported extra, not an alias.
    retire("cse-09a3f95fff044deb59f296d2","Unsupported El Nino question; absent from the reconciled 2015 paper; quarantine, not permanent deletion",["https://cortexdesk.in/paper/cse-2015-gs1/read","https://www.nextgenpsc.com/prelims-pyq/year/2015","https://www.firstprinciplesias.com/resources/prelims-pyqs/2015"])
    # Both of these are 2015 questions mislabeled 2016; the 2015 recovered rows are already present.
    for old,needle,refs in [
        ("cse-7a29447fd92f012512456c01","H1N1 virus",["https://upscgrade.com/prelims/2015/gs-paper-1/92-h1n1-virus-sometimes-mentioned-news-reference","https://www.pmfias.com/h1n1-associated-disease-swine-flu-pyq-2015/"]),
        ("cse-a4afec45eb3bd05bba16b46c","Banaras Brocades",["https://www.pmfias.com/geographical-indication-banaras-tirupati-laddu-pyq-2015/","https://www.minimalistias.com/pyqs/prelims/2015/q99"])]:
        matches=[q for q in idx.values() if q["year"]==2015 and needle in q["text"]]
        if len(matches)!=1:raise ValueError("Ambiguous correct-year target: "+needle)
        retire(old,"Incorrect 2016 attribution; verified 2015 question",refs,matches[0]["id"])
    # Restore statements and combination options rather than treating each statement as an option.
    id="cse-2a87badc911c826948e7407a"
    q=dict(idx[id],text="Which of the following is/are the advantage/advantages of practising drip irrigation?\n1. Reduction in weed\n2. Reduction in soil salinity\n3. Reduction in soil erosion\nSelect the correct answer using the code given below.",options=["1 and 2 only","3 only","1 and 3 only","None of the above is an advantage of practising drip irrigation"],answer="C")
    refs=["https://vajiramandravi.com/upsc-exam/which-of-the-following-is-are-the-advantage-advantages-of-practicing-drip-irrigation/","https://www.turron.in/upsc/prelims/environment/sustainable-agriculture"]
    record(id,"Restore full original question and options",refs,q,id);idx[id]=q
    # Move the mislabeled 2018 question to 2019 while preserving its stable ID.
    id="cse-17afd4e98d26edf21db925e0"
    q=dict(idx[id],year=2019)
    record(id,"Correct year to 2019",["https://upscgrade.com/prelims/2019/gs-paper-1/25-context-do-some-scientists-suggest-use","https://www.insightsonindia.com/2019/06/09/final-key-with-detailed-solutions-upsc-civil-services-preliminary-exam-2019/"],q,id);idx[id]=q
    retire("cse-f33f4a55763ae6d09c0a4e3e","Duplicate PVTG question with erroneous 92 instead of original 95",["https://padhodost.com/exams/upsc/previous-year-papers/upsc-prelims-2019/q-51","https://www.insightsonindia.com/2019/06/09/final-key-with-detailed-solutions-upsc-civil-services-preliminary-exam-2019/"],"cse-983e08bdef8ccdbd6ba5f5fe")
    # Both preferred references report D, not B; retain the correctly transcribed stem.
    id="cse-961e1abc1d27320e72f6deec"
    refs=["https://vajiramandravi.com/upsc-exam/consider-the-following-statements-101/","https://forumias.com/blog/answer-key-upsc-ias-cse-prelims-2022-gs-paper-1-questions/"]
    q=dict(idx[id],answer="D",answer_status="unverified",verification="unverified")
    record(id,"Correct conflicting sanitation answer to D",refs,q,id);idx[id]=q
    retire("cse-15af5338cd6736a0cdac5287","Same-year sanitation duplicate; Minister transcription variant",refs,id)
    # Recover the genuine missing 2016 question.
    stem="India’s ranking in the ‘Ease of Doing Business Index’ is sometimes seen in the news. Which of the following has declared that ranking?"
    q={"year":2016,"paper":"prelims-gs1","text":stem,"options":["Organization for Economic Cooperation and Development (OECD)","World Economic Forum","World Bank","World Trade Organization (WTO)"],"answer":"C","number":None,"answer_status":"unverified","verification":"unverified","topics":["Indian Economy"],"passage":None,"image_reference":None,"requires_review":False}
    id="cse-"+digest({"year":2016,"paper":"prelims-gs1","text":stem})[:24]
    refs=["https://upscgrade.com/prelims/2016/gs-paper-1/37-india-s-ranking-ease-doing-business","https://www.pmfias.com/ease-of-doing-business-ranking-upsc-prelims-pyq-2016/"]
    q.update(id=id,source={"url":refs[0],"revision":digest(q)})
    if id in idx:raise ValueError("New question ID collision")
    idx[id]=q
    archive.append({"canonical_id":id,"reason":"Recover missing 2016 question","references":refs,"replacement":q,"status":"candidate_only"})
    return list(idx.values())

def main():
    root=pathlib.Path("repair-candidate")
    path=root/"data/prelims/prelims-gs1.json"
    # Guard reviewed raw file against drift. Prior content repair modifies one unrelated row.
    import subprocess
    blob=subprocess.check_output(["git","rev-parse","HEAD:data/prelims/prelims-gs1.json"],text=True).strip()
    if blob!="fcb8dac7405260efdbebb8b55c8febc0d2ad62ae":raise ValueError("Source changed; review pairs again")
    rows=read(path); result,archive=consolidate(rows,PAIRS)
    result=repair_remaining_gs(result,archive)
    write(path,result)
    write(root/"duplicate-aliases.json",archive)
    report=read(root/"repair-report.json")
    report["candidate"]=audit(root)
    report["unresolved_papers"]=[r for r in report["candidate"] if r["records"]!=r["expected"] or r["distinct_normalized_content"]!=r["expected"] or r["duplicate_ids"]]
    cross=[]
    for paper in ("prelims-gs1","prelims-csat"):
        groups=collections.defaultdict(list)
        for q in read(root/"data/prelims"/(paper+".json")):
            if 2013<=q["year"]<=2026:groups[fingerprint(q)].append({"id":q["id"],"year":q["year"]})
        cross.extend({"paper":paper,"records":v,"status":"cross_year_review_only"} for v in groups.values() if len({q["year"] for q in v})>1)
    report["cross_year_exact_matches"]=cross
    report["duplicate_consolidations"]=len(PAIRS)
    report["additional_gs_repair_events"]=len(archive)-len(PAIRS)
    report["status"]="review_required"
    write(root/"repair-report.json",report)
    print(json.dumps({"duplicate_consolidations":len(PAIRS),"additional_gs_repair_events":len(archive)-len(PAIRS),"unresolved_papers":len(report["unresolved_papers"]),"cross_year_exact_matches":len(cross),"candidate_counts":[{"year":r["year"],"paper":r["paper"],"count":r["records"]} for r in report["candidate"]]}))
if __name__=="__main__":main()
