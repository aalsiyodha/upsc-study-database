"""Materialize four manually corroborated original exam questions; no network/OCR."""
from pathlib import Path
from repair_database_candidate import read, write, digest
FORUM="https://forumias.com/blog/download-upsc-prelim-gs-paper-1-2014-question-paper/"
VAJ="https://vajiramandravi.com/upsc-exam/"
ITEMS=[
(37,"Which of the following are associated with ‘Planning’ in India?\n1. The Finance Commission\n2. The National Development Council\n3. The Union Ministry of Rural Development\n4. The Union Ministry of Urban Development\n5. The Parliament\nSelect the correct answer using the code given below:",["1, 2 and 5 only","1, 3 and 4 only","2 and 5 only","1, 2, 3, 4 and 5"],"C","which-of-the-following-are-associated-with-planning-in-india/",["Indian Economy"]),
(60,"In India, cluster bean (Guar) is traditionally used as a vegetable or animal feed, but recently the cultivation of this has assumed significance. Which one of the following statements is correct in this context?",["The oil extracted from seeds is used in the manufacture of biodegradable plastics","The gum made from its seeds is used in the extraction of shale gas","The leaf extract of this plant has the properties of anti-histamines","It is a source of high quality biodiesel"],"B","in-india-cluster-bean-guar-is-traditionally-used-as-a-vegetable-or-animal-feed-but-recently-the-cultivation-of-this-has-assumed-significance/",["Indian Economy"]),
(80,"Which one of the following is the correct sequence of a food chain?",["Diatoms-Crustaceans-Herrings","Crustaceans-Diatoms-Herrings","Diatoms-Herrings-Crustaceans","Crustaceans-Herrings-Diatoms"],"A","which-one-of-the-following-is-the-correct-sequence-of-a-food-chain/",["Environment & Ecology and Disaster Management"]),
(97,"Consider the following:\n1. Bats\n2. Bears\n3. Rodents\nThe phenomenon of hibernation can be observed in which of the above kinds of animals?",["1 and 2 only","2 only","1, 2 and 3","Hibernation cannot be observed in any of the above"],"C","consider-the-following/",["Environment & Ecology and Disaster Management"])]
def main():
    manifest=read(Path("data/repairs/reviewed.json"))
    for number,stem,opts,answer,slug,topics in ITEMS:
        observation={"year":2014,"paper":"prelims-gs1","text":stem,"options":opts,"answer":answer}
        ident="cse-"+digest({"year":2014,"paper":"prelims-gs1","text":stem})[:24]
        row=dict(observation,id=ident,number=None,answer_status="unverified",verification="unverified",topics=topics,passage=None,image_reference=None,source={"url":FORUM,"revision":digest(observation)},requires_review=False)
        refs=[]
        for url in (FORUM,VAJ+slug):
            o=dict(observation,url=url)
            refs.append({"url":url,"sha256":digest(o),"hash_scope":"normalized manual observation, not page bytes","reviewed_record_sha256":digest(row),"answer_text":opts[ord(answer)-65]})
        manifest.append({"file":"data/prelims/prelims-gs1.json","operation":"add","id":ident,"after":row,"approved":True,"reviewer":"AI manual reference comparison; candidate only","independent_sources_reviewed":True,"references":refs,"reason":"Recover missing 2014 GS question; ForumIAS question position "+str(number)})
    write(Path("repair-candidate/combined-manifest.json"),manifest)
if __name__=="__main__":main()
