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
