"""Apply explicitly reviewed CSAT stem/option corrections to a new local JSONL candidate."""
import argparse
import json
import os
from pathlib import Path
import tempfile
from urllib.parse import urlsplit

PAPER = "prelims-csat"
FIELDS = {"question_id", "year", "paper", "source_booklet_series", "source_question_number",
          "changes", "sources", "reason"}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def nonblank(value):
    return isinstance(value, str) and bool(value.strip())


def https_source(value):
    if not nonblank(value):
        return False
    try:
        url = urlsplit(value)
        return url.scheme == "https" and bool(url.hostname) and not (url.username or url.password)
    except ValueError:
        return False


def normalize(s):
    return " ".join(s.split()).casefold()


def load_overlays(path):
    overlays = {}
    with path.open(encoding="utf-8") as source:
        for number, line in enumerate(source, 1):
            if not line.strip():
                continue
            row = json.loads(line)
            where = f"correction line {number}"
            require(isinstance(row, dict) and row.keys() == FIELDS, f"{where}: invalid correction fields")
            qid = row["question_id"]
            require(nonblank(qid) and qid not in overlays, f"{where}: missing or duplicate question_id")
            require(row["paper"] == PAPER and type(row["year"]) is int and row["year"] >= 2011,
                    f"{qid}: invalid CSAT identity")
            require(isinstance(row["source_booklet_series"], str) and row["source_booklet_series"] in "ABCD"
                    and len(row["source_booklet_series"]) == 1 and type(row["source_question_number"]) is int
                    and 1 <= row["source_question_number"] <= 80, f"{qid}: invalid booklet position")
            require(isinstance(row["sources"], list) and row["sources"] and all(map(https_source, row["sources"]))
                    and nonblank(row["reason"]), f"{qid}: HTTPS sources and a reason are required")
            changes = row["changes"]
            require(isinstance(changes, dict) and changes and changes.keys() <= {"text", "options"},
                    f"{qid}: only text and ordered options can be changed")
            for field, change in changes.items():
                require(isinstance(change, dict) and change.keys() == {"before", "after"},
                        f"{qid}: {field} requires explicit before and after")
                before, after = change["before"], change["after"]
                require(before != after, f"{qid}: {field} correction has no change")
                if field == "text":
                    require(isinstance(before, str) and nonblank(after), f"{qid}: invalid text correction")
                else:
                    require(before is None or (isinstance(before, list) and all(isinstance(x, str) for x in before)),
                            f"{qid}: invalid before options")
                    require(isinstance(after, list) and len(after) == 4 and all(map(nonblank, after))
                            and len(set(map(normalize, after))) == 4, f"{qid}: supply four distinct ordered A–D options")
                    for old_index, old in enumerate(before or []):
                        if nonblank(old) and normalize(old) in set(map(normalize, after)):
                            require(old_index < 4 and normalize(old) == normalize(after[old_index]),
                                    f"{qid}: an existing option moved to another slot")
            overlays[qid] = row
    require(bool(overlays), "no corrections")
    return overlays


def apply_corrections(corpus, corrections, output):
    corpus, corrections, output = map(Path, (corpus, corrections, output))
    require(not os.path.lexists(output), "output already exists; choose a new candidate path")
    overlays = load_overlays(corrections)
    seen, updated = set(), set()
    temporary = None
    try:
        with (corpus.open(encoding="utf-8", newline="") as source,
              tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", newline="",
                                          dir=output.parent, delete=False) as target):
            temporary = Path(target.name)
            for number, line in enumerate(source, 1):
                if not line.strip():
                    target.write(line)
                    continue
                question = json.loads(line)
                qid = question.get("id") if isinstance(question, dict) else None
                require(nonblank(qid) and qid not in seen, f"corpus line {number}: missing or duplicate question ID")
                seen.add(qid)
                patch = overlays.get(qid)
                if patch is None:
                    target.write(line)
                    continue
                require(question.get("year") == patch["year"] and question.get("paper") == patch["paper"],
                        f"{qid}: year/paper mismatch")
                for field, change in patch["changes"].items():
                    require(field in question and question[field] == change["before"],
                            f"{qid}: exact before {field} mismatch")
                    question[field] = change["after"]
                target.write(json.dumps(question, ensure_ascii=False, separators=(",", ":"))+"\n")
                updated.add(qid)
        require(updated == overlays.keys(), "correction IDs absent from corpus: " + ", ".join(sorted(overlays.keys()-updated)))
        # Create the candidate only after every row is validated; an existing file never gets replaced.
        os.link(temporary, output)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
    return len(updated)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--corpus", type=Path, required=True, help="pinned original questions.jsonl")
    parser.add_argument("--corrections", type=Path, required=True, help="reviewed correction JSONL")
    parser.add_argument("--output", type=Path, required=True, help="new candidate questions.jsonl (must not exist)")
    args = parser.parse_args()
    try:
        count = apply_corrections(args.corpus, args.corrections, args.output)
    except (ValueError, OSError) as exc:
        parser.exit(1, f"CSAT corrections rejected: {exc}\n")
    print(f"Applied {count} reviewed CSAT correction(s) to {args.output}")


if __name__ == "__main__":
    main()
