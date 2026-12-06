# Next steps
Updated 2026-12-06. Priority order is proposed based on latest project scope.

## P0 — acquisition and correctness
- [ ] Inspect latest branch, acquisition scripts and workflow status; reconcile this snapshot.
- [ ] Build official paper/year catalog and coverage matrix for CSE Prelims, Mains GS/Essay, all optionals, language papers and CAPF Paper I.
- [ ] Acquire permitted structured sources and official PDFs; record rights and revision per source. Do not bundle restricted explanations.
- [ ] Fix GS/CSAT missing/excess counts via source comparison and deduplication; verify official question text and available answer keys.
- [ ] Acquire mains, optional and CAPF papers; extend schema for exam, optional subject, paper number, language and booklet identity where necessary.
- [ ] Publish validation report with counts per paper/year and unresolved failures; never conflate imported with verified.

## P1 — mapping and exports
- [ ] Version syllabus taxonomy, crosswalk upstream mappings and review mapping quality.
- [ ] Produce canonical releases and JSONL/CSV exports with manifests and licenses.
- [ ] Add automated regression tests and reproducible GitHub Actions acquisition with clear logs.

## P2 — personal Study Lab
- [ ] Decide backend and auth after corpus validation.
- [ ] Build minimal test generator, scoring, attempt history and personal analytics.
- [ ] Defer ranking and social features.

## Handover rule
At every milestone update PROJECT_STATE.md and this checklist; record architecture decisions and experimental outcomes in their respective files. Link evidence and state blockers. Keep files short; archive long logs separately.
