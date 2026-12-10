"""Validate a synchronized candidate and prepare immutable stable release assets."""
import argparse
import hashlib
import json
import pathlib
import re
from release_extensions import build_extensions

PAYLOADS = ("questions.jsonl", "taxonomy.json", "question-mappings.jsonl",
            "knowledge-graph.jsonl", "papers.json")
FILES = set(PAYLOADS) | {"manifest.json"}
VERSION = re.compile(r"(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)")

def require(ok, message):
    if not ok:
        raise ValueError(message)

def version(s):
    require(isinstance(s, str) and VERSION.fullmatch(s), "invalid semantic version")
    return tuple(map(int, s.split(".")))

def load(p):
    return json.loads(p.read_text(encoding="utf-8"))

def lines(p):
    return [json.loads(s) for s in p.read_text(encoding="utf-8").splitlines() if s.strip()]

def index(rows, key):
    result = {r[key]: r for r in rows}
    require(len(result) == len(rows), "duplicate " + key)
    require(all(isinstance(k, str) and k for k in result), "invalid " + key)
    return result

def validate(folder, revision=None):
    m = load(folder / "manifest.json")
    require(set(m["resources"]) == set(PAYLOADS), "unexpected resource set")
    require(isinstance(m["dataset_revision"], str) and re.fullmatch(r"[0-9a-f]{40}", m["dataset_revision"]), "invalid revision")
    if revision is not None:
        require(m["dataset_revision"] == revision, "candidate revision mismatch")
    for name in PAYLOADS:
        raw = (folder / name).read_bytes()
        info = m["resources"][name]
        require(info["bytes"] == len(raw) and info["sha256"] == hashlib.sha256(raw).hexdigest(), "resource mismatch: " + name)
    qs = index(lines(folder / "questions.jsonl"), "id")
    require(bool(qs), "empty question corpus")
    require(all(q.get("paper") != "capf-paper1" and q.get("exam") != "upsc-capf" for q in qs.values()), "restricted corpus")
    t = load(folder / "taxonomy.json")
    nodes = index(t["nodes"], "id")
    redirects = t["redirects"]
    require(not set(redirects) & set(nodes) and all(x in nodes for x in redirects.values()), "invalid canonical redirects")
    for c in nodes:
        p, seen = c, set()
        while p:
            require(p in nodes and p not in seen, "taxonomy cycle or missing parent")
            seen.add(p)
            p = nodes[p].get("parent_id")
    mappings = lines(folder / "question-mappings.jsonl")
    pairs = {(r["question_id"], r["concept_id"]) for r in mappings}
    require(len(pairs) == len(mappings) and all(q in qs and c in nodes for q,c in pairs), "invalid mapping")
    edges = lines(folder / "knowledge-graph.jsonl")
    triples = {(r["source"], r["target"], r["type"]) for r in edges}
    require(len(triples) == len(edges) and all(a in nodes and b in nodes and a != b for a,b,_ in triples), "invalid graph")
    papers = load(folder / "papers.json")
    pids = index(papers["papers"], "id")
    parents = index(papers["parents"], "id")
    contexts = index(papers["contexts"], "id")
    for i,q in qs.items():
        h = q["hierarchy"]
        require(h["paper_id"] in pids and h["parent_question_id"] in parents and all(c in contexts for c in h.get("context_ids", [])), "dangling hierarchy")
        require(i in pids[h["paper_id"]]["question_ids"] and i in parents[h["parent_question_id"]]["child_ids"], "hierarchy membership mismatch")
    counts = {"records":len(qs), "concepts":len(nodes), "mappings":len(pairs),
              "mapped_questions":len({q for q,c in pairs}), "graph_edges":len(triples),
              "papers":len(pids)}
    require(all(m[k] == v for k,v in counts.items()), "manifest count mismatch")
    return m, qs, nodes, redirects, pairs, triples

OPTIONAL_REQUIRED = {"identifiers.json", "corrections.json", "relationship-types.json"}
CSAT_EXPLANATIONS = "csat-explanations.jsonl"
CSAT_PAPER = "prelims-csat"
OPTIONAL_ALLOWED = OPTIONAL_REQUIRED | {"question-relationships.json", "explanations.jsonl", "eligibility-audit.json", CSAT_EXPLANATIONS}

CSAT_LETTERS = {"A", "B", "C", "D"}
CSAT_CLEAN_FIELDS = {"question_id", "answer", "status", "explanation"}
CSAT_REVIEW_FIELDS = {"review_reasons", "explanation_applies_to", "official_accepted_answers"}

def validated_csat_explanations(rows, questions, *, authoring=False):
    expected = {i for i,q in questions.items() if q.get("paper") == CSAT_PAPER}
    entries = index(rows, "question_id")
    require(bool(expected) and entries.keys() == expected, "CSAT explanation coverage mismatch")
    clean = []
    for i, r in sorted(entries.items()):
        answer = questions[i].get("answer")
        clean_status = "unscored" if answer is None else "ok"
        status = r.get("status", clean_status if authoring else None)
        review = status == "review_required"
        public_fields = CSAT_CLEAN_FIELDS | (CSAT_REVIEW_FIELDS if review else set())
        require("answer" in r and r["answer"] == answer and
                (answer is None or isinstance(answer, str) and answer in CSAT_LETTERS) and
                (review or status == clean_status) and
                isinstance(r.get("explanation"), str) and r["explanation"].strip() and
                "short_explanation" not in r and "detailed_explanation" not in r and
                (review or not CSAT_REVIEW_FIELDS.intersection(r)) and
                (authoring or set(r) == public_fields),
                "invalid CSAT explanation: " + i)
        row = {"question_id": i, "answer": answer, "status": status,
               "explanation": r["explanation"].strip()}
        if review:
            reasons, accepted = r.get("review_reasons"), r.get("official_accepted_answers")
            require(isinstance(reasons, list) and bool(reasons)
                    and all(isinstance(reason, str) and reason.strip() for reason in reasons)
                    and r.get("explanation_applies_to") == "official_booklet"
                    and isinstance(accepted, list)
                    and all(isinstance(letter, str) and letter in CSAT_LETTERS for letter in accepted)
                    and len(set(accepted)) == len(accepted),
                    "invalid CSAT review metadata: " + i)
            # Editorial context is not a scoring override, even when the letters disagree.
            row.update(review_reasons=[reason.strip() for reason in reasons],
                       explanation_applies_to="official_booklet",
                       official_accepted_answers=accepted)
        clean.append(row)
    return clean

def emit_csat_explanations(folder, manifest, questions, source):
    rows = validated_csat_explanations(lines(source), questions, authoring=True)
    raw = "".join(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n" for row in rows).encode("utf-8")
    (folder / CSAT_EXPLANATIONS).write_bytes(raw)
    manifest["optional_resources"][CSAT_EXPLANATIONS] = {
        "schema_version": 1, "dataset_revision": manifest["dataset_revision"],
        "scope": CSAT_PAPER, "corpus_sha256": manifest["resources"]["questions.jsonl"]["sha256"],
        "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(), "records": len(rows),
    }

def validate_extensions(folder, manifest, required=OPTIONAL_REQUIRED):
    specs = manifest.get("optional_resources", {})
    require(isinstance(specs, dict) and required <= specs.keys() <= OPTIONAL_ALLOWED,
            "invalid optional resource inventory")
    require({n for n in OPTIONAL_ALLOWED if (folder/n).is_file()} == set(specs),
            "optional asset inventory mismatch")
    for name, info in specs.items():
        raw = (folder/name).read_bytes()
        require(info["bytes"] == len(raw) and info["sha256"] == hashlib.sha256(raw).hexdigest(),
                "optional resource hash mismatch: " + name)
        if name == "explanations.jsonl":
            qs = index(lines(folder / "questions.jsonl"), "id")
            ex = index(lines(folder / name), "question_id")
            require(info.get("schema_version") == 1 and info.get("dataset_revision") == manifest["dataset_revision"] and info.get("corpus_sha256") == manifest["resources"]["questions.jsonl"]["sha256"], "explanation revision mismatch")
            require(info.get("records") == len(ex) and set(ex) == {i for i,q in qs.items() if q.get("paper") == "prelims-gs1"}, "explanation coverage mismatch")
            for i,r in ex.items():
                require(r.get("answer") == qs[i].get("answer") and r.get("status") in {"ok","unscored"} and (r["status"] == "unscored") == (r["answer"] is None) and all(isinstance(r.get(k),str) and r[k].strip() for k in ("short_explanation","detailed_explanation")), "invalid explanation: "+i)
            continue
        if name == CSAT_EXPLANATIONS:
            require(info.get("schema_version") == 1 and info.get("scope") == CSAT_PAPER
                    and info.get("dataset_revision") == manifest["dataset_revision"]
                    and info.get("corpus_sha256") == manifest["resources"]["questions.jsonl"]["sha256"],
                    "CSAT explanation revision/scope mismatch")
            qs = index(lines(folder / "questions.jsonl"), "id")
            ex = validated_csat_explanations(lines(folder / name), qs)
            require(info.get("records") == len(ex), "CSAT explanation count mismatch")
            continue
        payload = json.loads(raw)
        require(info.get("schema_version") == payload.get("schema_version") == 1
                and info.get("dataset_revision") == payload.get("dataset_revision") == manifest["dataset_revision"],
                "optional resource revision/schema mismatch: " + name)
        if name == "question-relationships.json":
            require(payload.get("corpus_sha256") == manifest["resources"]["questions.jsonl"]["sha256"],
                    "optional index corpus hash mismatch")

# Internal candidates may contain independently validated explanation/audit assets.
CANDIDATE_OPTIONAL = {"explanations.jsonl", "eligibility-audit.json", CSAT_EXPLANATIONS}

def validate_candidate(folder, revision):
    current = validate(folder, revision)
    m = current[0]
    require(m.get("distribution_status") != "stable", "published package cannot be a candidate")
    specs = m.get("optional_resources", {})
    require(isinstance(specs, dict) and set(specs) <= CANDIDATE_OPTIONAL, "invalid candidate optional inventory")
    require({p.name for p in folder.iterdir()} == FILES | set(specs), "candidate asset inventory mismatch")
    # Reuse the exact stable extension checks with only the required registry
    # constraint relaxed: canonical publication regenerates registry resources.
    validate_extensions(folder, m, required=set())
    return current

def compare(old, new):
    _, oq, oc, od, om, og = old
    _, nq, nc, nd, nm, ng = new
    common = oq.keys() & nq.keys()
    identity = ("exam", "paper", "year", "subject", "paper_number", "number")
    core = ("text", "options", "answer")
    lost_concepts = sorted(c for c in oc if c not in nc and c not in nd)
    # Existing aliases must continue resolving; new redirects may point to a
    # newly canonicalized successor of the old target.
    changed_redirects = sorted(a for a,c in od.items() if a not in nd or nd[a] != nd.get(c,c))
    return {
        "questions_added": sorted(nq.keys()-oq.keys()),
        "questions_removed": sorted(oq.keys()-nq.keys()),
        "question_identity_changes": sorted(i for i in common if any(oq[i].get(k)!=nq[i].get(k) for k in identity)),
        "question_core_changes": sorted(i for i in common if any(oq[i].get(k)!=nq[i].get(k) for k in core)),
        "concepts_added": sorted(nc.keys()-oc.keys()),
        "concepts_removed_without_redirect": lost_concepts,
        "concepts_redirected": {i:nd[i] for i in sorted(oc.keys()-nc.keys()) if i in nd},
        "previous_redirect_changes": changed_redirects,
        "concept_records_changed": sorted(i for i in oc.keys()&nc.keys() if oc[i]!=nc[i]),
        "mappings_added":len(nm-om), "mappings_removed":len(om-nm),
        "graph_edges_added":len(ng-og), "graph_edges_removed":len(og-ng)
    }

def prepare(folder, previous, tag, schema, revision, run_id, rights, changelog, breaking, related=None, source_questions=None, release_revision=None, csat_explanations=None, require_explanations=False):
    require(tag.startswith("v"), "tag must be vMAJOR.MINOR.PATCH")
    dv = version(tag[1:])
    sv = version(schema)
    require(rights.get("approved") is True and rights.get("dataset_revision") == revision
            and str(rights.get("build_run_id")) == str(run_id)
            and isinstance(rights.get("reviewer"), str) and rights["reviewer"].strip()
            and isinstance(rights.get("evidence"), list) and rights["evidence"]
            and all(isinstance(e,str) and e.strip() for e in rights["evidence"]),
            "missing revision-specific redistribution clearance")
    release_revision = revision if release_revision is None else release_revision
    require(isinstance(release_revision, str) and re.fullmatch(r"[0-9a-f]{40}", release_revision), "invalid release revision")
    current = validate_candidate(folder, revision)
    m = current[0]
    supplied = dict(m.get("optional_resources", {}))
    header = "## " + tag
    sections = re.split(r"(?m)^## ", changelog)
    notes = next((s for s in sections[1:] if s.splitlines()[0].strip()==tag), None)
    require(notes is not None and bool("\n".join(notes.splitlines()[1:]).strip()), "missing version-specific changelog section: "+header)
    previous_tag = None
    changes = {"initial_release": True}
    old = None
    if previous:
        old = validate(previous)
        old_m = old[0]
        previous_tag = "v" + old_m["dataset_version"]
        pv, ps = version(old_m["dataset_version"]), version(old_m["schema_version"])
        require(dv > pv and sv >= ps, "release or schema version not monotonic")
        changes = compare(old,current)
        detected = any(changes[k] for k in ("questions_removed","question_identity_changes",
                   "concepts_removed_without_redirect","previous_redirect_changes"))
        require(not detected or breaking, "breaking identity change requires explicit approval")
        require(not breaking or (dv[0]>pv[0] and sv[0]>ps[0]), "breaking release must increment both major versions")
        require(breaking or (dv[0]==pv[0] and sv[0]==ps[0]), "major bump must be marked breaking")
        if breaking:
            require("migration" in notes.casefold(), "breaking release requires migration guidance")
        if changes["questions_added"] or changes["concepts_added"] or changes["mappings_added"] or changes["graph_edges_added"]:
            require(breaking or dv[:2]>pv[:2], "additive changes require minor or major release")
    else:
        require(not breaking, "initial release has no predecessor")
    m.update(dataset_version=tag[1:], schema_version=schema, dataset_revision=revision,
             release_revision=release_revision,
             build_run_id=str(run_id), distribution_status="stable",
             compatibility={"previous_release":previous_tag,"breaking":bool(breaking),"changes":changes})
    if related is not None:
        require(source_questions is not None, "missing source corpus for related index")
        # The legacy resource must match the same build and the exact question
        # payload before hierarchy was attached by the consumer exporter.
        source = index(lines(source_questions), "id")
        require(source.keys() == current[1].keys() and all(source[i] == {k:v for k,v in q.items() if k!="hierarchy"} for i,q in current[1].items()), "related source corpus differs from consumer")
        source_info = {"sha256":hashlib.sha256(source_questions.read_bytes()).hexdigest()}
    else:
        source_info = None
    # Carry predecessor GS only if every relevant dependency is unchanged.
    if old and "explanations.jsonl" in old[0].get("optional_resources", {}) and "explanations.jsonl" not in supplied:
        validate_extensions(previous, old[0])
        oq = {i:q for i,q in old[1].items() if q.get("paper")=="prelims-gs1"}
        nq = {i:q for i,q in current[1].items() if q.get("paper")=="prelims-gs1"}
        require(oq.keys()==nq.keys() and all(all(oq[i].get(k)==nq[i].get(k) for k in ("text","options","answer","passage","shared_stem","image_reference","content_blocks","hierarchy")) for i in oq), "updated explanation asset required for changed GS corpus")
        (folder/"explanations.jsonl").write_bytes((previous/"explanations.jsonl").read_bytes())
        supplied["explanations.jsonl"] = dict(old[0]["optional_resources"]["explanations.jsonl"], dataset_revision=revision, corpus_sha256=m["resources"]["questions.jsonl"]["sha256"])
    m["optional_resources"] = build_extensions(folder,current,old,previous,load(related) if related is not None else None,source_info)
    m["optional_resources"].update(supplied)
    if csat_explanations is not None:
        emit_csat_explanations(folder, m, current[1], csat_explanations)
    if require_explanations:
        require({"explanations.jsonl", CSAT_EXPLANATIONS} <= m["optional_resources"].keys(), "mandatory GS and CSAT explanation assets missing")
    (folder/"manifest.json").write_text(json.dumps(m,ensure_ascii=False,sort_keys=True,indent=2)+"\n",encoding="utf-8")
    counts = {k:len(v) if isinstance(v,(list,dict)) else v for k,v in changes.items()}
    text = "# Dataset changelog\n\n## "+notes.rstrip()+"\n\n"
    text += "### Compatibility summary\n\nPrevious release: "+str(previous_tag)+"\n\nBreaking: "+str(bool(breaking)).lower()+"\n\n"
    text += "\n".join("- "+k+": "+str(v) for k,v in counts.items())+"\n\n"
    text += "Full change IDs and redirects are in manifest.json. Stable distribution does not imply official or independently verified semantic accuracy.\n"
    (folder/"CHANGELOG.md").write_text(text,encoding="utf-8")
    validate_extensions(folder, validate(folder,revision)[0])

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--candidate",type=pathlib.Path,required=True)
    p.add_argument("--previous",type=pathlib.Path)
    p.add_argument("--tag",required=True)
    p.add_argument("--schema",required=True)
    p.add_argument("--revision",required=True)
    p.add_argument("--release-revision",required=True)
    p.add_argument("--run-id",required=True)
    p.add_argument("--rights",type=pathlib.Path,required=True)
    p.add_argument("--changelog",type=pathlib.Path,default=pathlib.Path("CHANGELOG.md"))
    p.add_argument("--breaking",action="store_true")
    p.add_argument("--related",type=pathlib.Path)
    p.add_argument("--source-questions",type=pathlib.Path)
    p.add_argument("--csat-explanations",type=pathlib.Path)
    p.add_argument("--require-explanations",action="store_true")
    a=p.parse_args()
    prepare(a.candidate,a.previous,a.tag,a.schema,a.revision,a.run_id,load(a.rights),
            a.changelog.read_text(encoding="utf-8"),a.breaking,a.related,a.source_questions,a.release_revision,a.csat_explanations,a.require_explanations)
    print("STABLE_RELEASE_VALIDATED",a.tag,a.revision)

if __name__=="__main__":
    main()
