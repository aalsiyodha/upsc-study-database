# CSAT explanation pilot: 2025

Nine original worked explanations, one per question, tied to permanent IDs in stable corpus v1.2.0 (revision `869200589fcad169f0ba95a1cad64ff2de97427b`). The recorded answers agree with the official UPSC Series A key. Habitat IAS was used for cross-checking, not as the source of explanation wording. This is a review candidate, not a release asset or scoring change.

## Review queue

- **2025 Series A Q35** (`cse-1e98dd4c539673c0e370d3e3`): the published question asks for the maximum *n* but omits the exponent in `35^n`. Repair the stem against the source booklet in a separate correction before attaching a solution.
- **2025 Series A Q37** (`cse-ad94723e273945b39fbc5c67`): the published answer is C (14); the official Series A key is B (13). Crossings are every 7.5 minutes. Crossings at minutes 22.5 through 112.5 are strictly between the stated times; minute 120 is exactly the end time. Keep this candidate out of the explanation asset until the answer is separately corrected.
- **2025 Series A Q59** (`cse-f5d66a0b6bf8d6123bed9519`): the published stem says Y works alone for 8 days; the booklet says 8 2/3 days. The fraction changes the calculation, so fix the stem before adding the explanation.
- **2025 Series A Q78** (`cse-d9b1f25d21ef60063dc1502c`): the correct option agrees, but option D is `k/2` in the official booklet and `2p + q` in the published record. Correct the distractor before attaching the solution.
- **2025 Series A Q56**: the official key, the original calculation and the stored answer agree on A (399000). A reference's displayed answer label disagrees with its own calculation. The external label is not used.

## Release rules

The candidate stores one `explanation` string for CSAT. Do not duplicate it into a short/detailed pair. Keep existing GS fields unchanged. Before stable inclusion, update the optional explanation validation and downstream importer to support the single field, test parity with prior GS rows, and verify the CSAT display. Do not change keys or scoring via an explanation update. Audit incomplete, disputed or officially dropped questions separately, and do not turn a dropped question into a scored item.
