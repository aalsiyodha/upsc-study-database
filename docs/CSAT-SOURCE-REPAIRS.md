# Source-confirmed CSAT question repairs

These proposed corrections are for the immutable UPSC Study Database v1.2.0 release (`869200589fcad169f0ba95a1cad64ff2de97427b`). They correct text/option transcription on existing canonical IDs. They do not introduce new questions, change keys, or clear either scoring or review flags.

## Verification

- Series A 2024 **Q20**, the distinct-prime-sums problem, is already present as `cse-d282f054dbc19936613f59c4`; all three statements and four options are present, the key is C, and the released explanation is not on hold. No edit needed. [UPSC booklet, page 11](https://www.upsc.gov.in/uploads/2026/07/general-studies-paper-ii-4-1.pdf#page=11).
- Series A 2025 **Q35** restores the missing exponent in `35ⁿ`; key B and the canonical ID are unchanged. [UPSC booklet, page 21](https://upsc.gov.in/uploads/2026/07/QP-CSP-25-GENERAL-STUDIES-PAPER-II-26052025-1.pdf#page=21).
- Other examples: 2024 Q60 restores both data-sufficiency statements, including the printed decimal 2.4; 2025 Q7 restores the missing equation; 2025 Q59 restores the fraction in the working time. Each exact before/after edit and official source is in the machine-readable ledger.
- Answer-key conflicts (such as 2025 Q42), multiple-answer cases, ambiguous or dropped questions, and unverified visuals are excluded from the edits. Their questions and review notes stay available in the published data.

## Candidate replay

Verify the base `questions.jsonl` against the official v1.2.0 manifest first (SHA-256 `fd0ba1f8885e3fad76b49821159ac5028969de8e07727e7ba3a3a9669d82b53d`). Then:

```sh
python scripts/apply_csat_source_corrections.py \
  --corpus /path/to/v1.2.0/questions.jsonl \
  --corrections data/corrections/csat-source-repairs-v1.2.0.jsonl \
  --output /path/to/new-candidate/questions.jsonl
```

Never overwrite the stable release. The tool enforces exact original field values and doesn't touch answers, hierarchy, or eligibility. A newly published base revision would need a matching explanation companion manifest and a separate check before any advisory marks are cleared. The public companion at `csat-explanations-v1.0.0` still includes all 1,189 previous IDs and all 328 review-marked explanations.
