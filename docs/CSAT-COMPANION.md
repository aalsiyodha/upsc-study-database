# CSAT worked explanations companion

This optional dataset is bound to the unchanged UPSC Study Database v1.2.0 snapshot. The companion release does not replace the latest base release, change question records or change Study Lab scoring. Join on `question_id` after checking `base.questions_sha256` in `csat-explanations-manifest.json`.

## Row contract

Each canonical CSAT ID occurs exactly once. Every row has the base corpus `answer` (A–D or null), `status` and one original `explanation`. These are editorial solutions, not explanations issued by UPSC.

- `ok`: the note is written for the stored question and matches its answer.
- `unscored`: the base answer is null, such as for a dropped question. The note does not supply a scoring key.
- `review_required`: the note is published with `review_reasons`, `explanation_applies_to: "official_booklet"` and `official_accepted_answers` (UPSC option evidence, potentially multiple or empty). Compare the booklet with the stored stem/options before using the note with that record. Display and review choices belong to the consumer. Do not mistake the option evidence for an automatic change to the corpus answer.

Examples from Series A: 2025 Q35 lost a power of 35; 2025 Q37 has stored C, official B; 2024 Q60 lost both statements. Official booklet questions with no matching base ID are separately tracked in review files and are not inserted under invented IDs.

Run `scripts/assemble_csat_release.py` with the clean immutable v1.2.0 release inputs to reproduce the sidecar. Do not use candidate review files as direct scoring data.
