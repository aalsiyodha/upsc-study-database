# Experiments and validation ledger

## Baseline B001 — imported corpus inspection, 2026-12-06
Evidence: data/coverage.json and data/sources.json, not an independently rerun benchmark.
- 2,839 imported; 9 incomplete rejected; 0 official verified.
- GS I examples: 2011=95, 2016=109, 2017=109, 2026=100.
- CSAT examples: 2013=79, 2019=79, 2024=76.
- These discrepancies motivate duplicate/omission and booklet-series checks; causes not established.
- Source SHA256 recorded in coverage: b706613b6b51fd0102a0cc209faa1b614d03acbb8b4dcea69f6b198780701a38.
- Mains and optionals not imported. CAPF absent from schema.

## Future experiments
Compare official PDF extraction vs structured candidate imports; exact question/option fidelity, question numbering, paper coverage, duplicates, official answer alignment, image completeness, topic classification accuracy and rights/provenance completeness. Report denominators and independent reference sets.

## Entry format
ID/date; hypothesis; commit and source revision; command/workflow URL; dataset and denominator; metrics; failures; decision; reproducibility notes. Mark planned, running, failed or verified. Never convert a planned run into a completed result without evidence.

## B002 — pinned structured-source audit, 2026-12-06
Branch v1-dataset-hardening. Hypothesis: alternative machine-readable data can identify exact overlap, conflicts, missing candidates and editorial-year annotation proposals without OCR. Workflow structured-hardening.yml; results pending verification. Exact-only comparisons intentionally underestimate overlap. No source independence or official verification inferred. No text changes applied.
