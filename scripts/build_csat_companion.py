"""Package a read-only CSAT explanation companion to immutable Database v1.2.0."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
import shutil

from stable_release import (
    CSAT_EXPLANATIONS, emit_csat_explanations, load, require,
    validate, validate_extensions, validated_csat_explanations, lines,
)

BASE_TAG = "v1.2.0"
BASE_REV = "869200589fcad169f0ba95a1cad64ff2de97427b"
BASE_REPO = "aalsiyodha/upsc-study-database"
COMPANION = "csat-explanations-v1.0.0"
BASE_HASHES = {
    "CHANGELOG.md": "d425c1cd8ddbb05dce2958223d591548fe0a5edb140d179457e09b29cbfcb84c",
    "manifest.json": "1f573a3e3897f1894ec7bbd9559aef602d7785663f6b69a3e3b3da4e5d5f5337",
    "LICENSE.md": "c2aac7a9def5886bfab90ae96445bc75b7f6e332ae0549f5df1071909808e8fa",
    "THIRD_PARTY_NOTICES.md": "0d4bc2857be1fa7dfccb2f9ef4cd148c91cb6551b53d34920defd0308189a0b0",
}
METADATA = "csat-explanations-manifest.json"
NOTICE_NAMES = ("LICENSE.md", "THIRD_PARTY_NOTICES.md")


def digest(path):
    raw = path.read_bytes()
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def dump(path, payload):
    path.write_text(json.dumps(payload, ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8")


def read_base(base, *, full=False):
    for name, sha in BASE_HASHES.items():
        require(digest(base / name)["sha256"] == sha, "Pinned predecessor asset mismatch: " + name)
    m = load(base / "manifest.json")
    require(m["distribution_status"] == "stable" and "v" + m["dataset_version"] == BASE_TAG
            and m["dataset_revision"] == m["release_revision"] == BASE_REV, "Unexpected predecessor")
    # Companion release cannot mutate the base. Verify every published payload
    # against the byte-pinned manifest, then decode only relevant canonical rows.
    files = {**m["resources"], **m["optional_resources"]}
    require({x.name for x in base.iterdir()} == set(files) | set(BASE_HASHES), "Unexpected predecessor asset inventory")
    for name, info in files.items():
        require(digest(base / name) == {k: info[k] for k in ("bytes", "sha256")},
                "Pinned predecessor payload mismatch: " + name)
    if full:
        old = validate(base, BASE_REV)
        validate_extensions(base, m)
        return old
    qs = {}
    pattern = re.compile(rb'"paper"\s*:\s*"prelims-csat"')
    with (base / "questions.jsonl").open("rb") as corpus:
        for line in corpus:
            if not pattern.search(line):
                continue
            q = json.loads(line)
            if q.get("paper") == "prelims-csat":
                require(q["id"] not in qs, "Duplicate canonical CSAT record")
                qs[q["id"]] = q
    require(len(qs) == 1189, "Unexpected pinned CSAT corpus inventory")
    return m, qs


def base_binding(m):
    return {"repository": BASE_REPO, "tag": BASE_TAG, "dataset_revision": BASE_REV,
            "manifest_sha256": BASE_HASHES["manifest.json"],
            "questions_sha256": m["resources"]["questions.jsonl"]["sha256"]}


def build_companion(base, source, out):
    m, qs, *_ = read_base(base)
    out.mkdir()
    descriptor = {"dataset_revision": BASE_REV, "resources": m["resources"], "optional_resources": {}}
    emit_csat_explanations(out, descriptor, qs, source)
    info = descriptor["optional_resources"][CSAT_EXPLANATIONS]
    statuses = Counter(r["status"] for r in lines(out / CSAT_EXPLANATIONS))
    for name in NOTICE_NAMES:
        shutil.copyfile(base / name, out / name)
    (out / "README.md").write_text(
        "# CSAT worked explanations 1.0.0\n\n"
        "Optional companion to UPSC Study Database v1.2.0, not a replacement for its question corpus or score keys. "
        "Join by question_id only after verifying the corpus hash. No Study Lab deployment is implied.\n\n"
        "Explanations are original editorial work, not official UPSC solutions. "
        "Review-required rows can explain the official booklet rather than the current stored wording; "
        "consumers choose how to display or review them. The official accepted answers are evidence, not a scoring override. "
        "See LICENSE.md and THIRD_PARTY_NOTICES.md.\n", encoding="utf-8")
    dump(out / METADATA, {
        "schema_version": 1, "version": "1.0.0", "tag": COMPANION,
        "distribution_status": "optional_companion", "base": base_binding(m),
        "resources": {CSAT_EXPLANATIONS: info, **{n: digest(out / n) for n in (*NOTICE_NAMES, "README.md")}},
        "status_counts": dict(sorted(statuses.items())),
        "scoring_policy": "No scoring overrides. Review-required markers are advisory; consumers choose how to display them.",
    })
    check_companion(base, out, old=(m, qs))
    print(f"Validated {info['records']} companion explanations: {dict(statuses)}")


def check_companion(base, out, old=None):
    m, qs, *_ = old if old is not None else read_base(base)
    doc = load(out / METADATA)
    require(doc.get("base") == base_binding(m) and doc.get("schema_version") == 1
            and doc.get("tag") == COMPANION and doc.get("version") == "1.0.0"
            and doc.get("distribution_status") == "optional_companion", "Companion pin mismatch")
    expected = {CSAT_EXPLANATIONS, *NOTICE_NAMES, "README.md"}
    require({x.name for x in out.iterdir()} == expected | {METADATA}
            and set(doc["resources"]) == expected, "Unexpected companion asset inventory")
    for name, info in doc["resources"].items():
        require(all(info[k] == v for k, v in digest(out / name).items()), "Companion hash mismatch: " + name)
    for name in NOTICE_NAMES:
        require(doc["resources"][name]["sha256"] == BASE_HASHES[name], "Changed notice: " + name)
    info = doc["resources"][CSAT_EXPLANATIONS]
    require(info.get("schema_version") == 1 and info.get("scope") == "prelims-csat"
            and info.get("dataset_revision") == BASE_REV
            and info.get("corpus_sha256") == m["resources"]["questions.jsonl"]["sha256"], "Invalid companion sidecar binding")
    rows = validated_csat_explanations(lines(out / CSAT_EXPLANATIONS), qs)
    require(info.get("records") == len(rows) and doc["status_counts"] == Counter(r["status"] for r in rows),
            "Invalid companion counts")


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("--previous", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    mode = p.add_mutually_exclusive_group(required=True)
    mode.add_argument("--source", type=Path)
    mode.add_argument("--verify", action="store_true")
    a = p.parse_args()
    if a.verify:
        check_companion(a.previous, a.output)
    else:
        build_companion(a.previous, a.source, a.output)
