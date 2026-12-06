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

## B004 checkpoint — 2026-12-06
Separate v0.0.4-b004 branch: candidate microtheme overlay for all 25 imported optionals plus GS/essay/CSAT/CAPF; pinned licensed syllabus source and independent seeds. See docs/B004.md. Offline audit and full release integration added; actual coverage and test outcomes must be checked in Actions. Official syllabus audit, independent gold validation and semantic/BM25 benchmarking remain pending. No main merge or public release.

B004.2/B004.3: lexical ranking expansion and literature official URL catalog workflow added on development branch. Check Actions; no independent accuracy or literature transcription claims.
