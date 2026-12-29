# GS and CSAT 2020–2026 reconciliation candidate (not a release)

This review ledger reconciles the pinned Study Database v1.2.0 source (revision
869200589fcad169f0ba95a1cad64ff2de97427b) against the audited PrelimsDaddy
practice exports. It is not an application script and never writes to a
stable corpus, release, or production. All existing IDs remain intact,
including 12 GS duplicate aliases and one unmatched GS historical row.
Candidates for missing questions have provisional identifiers, not approved
stable IDs. The 14 full paper maps use fixed digital practice positions;
they must not overwrite official booklet/question numbering.

The ledger records exact before/after content and answer values, reference
accepted choices, source links, observed repair reasons and existing
scoring eligibility state. Reference keys are **not official verification**.
Null is the proposed representation for an excluded key; an existing
single-answer consumer must not flatten a multi-accepted answer silently.
Review/exclusion flags are proposals, not changes already applied to
upstream scoring.

Only existing own-corpus explanations or independently authored reasoning
were considered. No VisionIAS explanations were copied. Missing or
unresolved explanations remain marked for editorial review. Some changes
affect question layout, context, or the integrity of the original answer;
review dependency fields together, never promote a raw patch alone.

Before any future approval-gated upstream release, verify permission for
the exact output, adjudicate disputed/reference-only keys, verify original
paper layout and numbering, assign stable identifiers for additions,
preserve aliases, reconcile taxonomy/mapping/hierarchy/contexts and
regenerate rendering/eligibility metadata. Existing stable release
validation requires exact synchronized hashes and references as well as
full CSAT explanation coverage, which this ledger neither claims nor
implements. Keep prior releases immutable.

Local audit verification:
```sh
python scripts/reconcile_pyq_practice_candidate.py --corpus-dir ORIGINAL_CORPUS_DIR \
  --practice-repo PRELIMSDADDY_CHECKOUT \
  --ledger gs-csat-2020-2026-candidate.json --verify
```
Inputs: the two array-form JSON files gs1.json and csat.json from the pinned
own-corpus snapshot; PrelimsDaddy's 14 static practice exports and their
two audit JSON files. Verification checks exact audited export hashes,
question counts/order, unique identities, key/options consistency and exact
deterministic ledger reconstruction from source. No network or dependencies.

This draft PR contains a metadata-only review index with all 1,260 practice
positions and 281 correction candidates, including original/candidate IDs,
answer proposals, exclusion and alias decisions, and content hashes. It does
not publish new question or explanation text. The full content ledger can
be generated locally using the command above from the audited PrelimsDaddy
checkout (merge 4eb9ceb227a819061082cbd0c4950ca2ec1237ca). Omit --verify to
generate a new local ledger. Add --index and use the committed index path
to verify the public review index deterministically. A draft is not a
release or a change to the active corpus.

## Final 2015–2026 reconciliation checkpoint (29 December 2026)

The final 24-paper practice snapshot at commit `807330832dca12b778cb72cf9b1fdecc9ea0f741` supersedes the earlier 14-paper review. The locally verified v1.2.0 corpus SHA-256 is `fd0ba1f8885e3fad76b49821159ac5028969de8e07727e7ba3a3a9669d82b53d`. The existing private ID crosswalk maps 2,067 positions directly to stable Study Database IDs; 93 missing positions have candidate source IDs. Retain 48 excluded older rows for history (20 explicit alias decisions), correct three misdated existing IDs without renaming them, and review 83 answer changes and 38 figure/layout dependencies. 1,871 explanation candidates are bound to exact content and practice keys; 289 lack explanations in this export. Retain existing editorial assets and verify coverage before release. The official 2015 CSAT cancellation is null in the official answer field; its practice answer is separate. The 2026 key remains provisional.

The full ledger is reproducible from the authorized private checkout and immutable stable corpus, not a new public dataset. The metadata-only index omits question text, diagrams, explanations, and practice-platform IDs. Neither release assets nor live student records are modified. The canonical stable-release and Study Lab synchronization gates remain mandatory.

```sh
python scripts/reconcile_final_pyqs.py --corpus /path/to/v1.2.0/questions.jsonl \
  --practice-repo /path/to/private/checkout --ledger /private/final-ledger.json
python scripts/reconcile_final_pyqs.py --corpus /path/to/v1.2.0/questions.jsonl \
  --practice-repo /path/to/private/checkout \
  --ledger data/corrections/pyq-2015-2026-review-index.json --index --verify
```

All 24 file hashes, position sequences, practice key strings, ordered four-choice options, canonical ID uniqueness, previous 2020–2026 positions and official historical key evidence validate in the local deterministic run. Release eligibility, figure representation, hierarchy, mapping joins and exact explanation/rights gates must still be integrated and verified before stable publication.
