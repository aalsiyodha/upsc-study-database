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

## B004 checkpoint — 2026-12-06
Separate v0.0.4-b004 branch: candidate microtheme overlay for all 25 imported optionals plus GS/essay/CSAT/CAPF; pinned licensed syllabus source and independent seeds. See docs/B004.md. Offline audit and full release integration added; actual coverage and test outcomes must be checked in Actions. Official syllabus audit, independent gold validation and semantic/BM25 benchmarking remain pending. No main merge or public release.

B004.2/B004.3: lexical ranking expansion and literature official URL catalog workflow added on development branch. Check Actions; no independent accuracy or literature transcription claims.

B004 integrated candidate workflow: reacquire structured literature, gate and stage 22 subjects into temporary data/mains files, preserve IDs, map source-heading topics, reconstruct candidate paper/group/context hierarchy, export union coverage and SKOS JSON-LD, CASE-inspired profile and DCAT vocabulary metadata. No public publication or official validation implied. Optional group/choice rules inferred; review missing parts and marks. Full semantic optional benchmark, independent gold annotation, formal CASE/DCAT/SHACL validation, durable literature snapshot and taxonomy synonym curation remain pending. No OCR; Kashmiri and Hindi-medium acquisition deferred.

B004.5–11: multilingual sentence encoder with subject/paper mask, stem-only query, reciprocal rank fusion and conservative agreement selection; authored 32-case challenge benchmark and blind stratified annotation queue (not independent human gold); exact same-parent label redirects retaining IDs and source evidence; RDF/SHACL local profile, CASE prototype JSON Schema and references, question schema and hierarchy partition checks. Formal official CASE certification, human annotation, broader semantic synonym adjudication, and passing CI remain pending. No main merge.

B004 formatting and CI recovery: run 47678119968 integrated 35,756 CSE items, 1,296 paper groups, 13,352 question groups, 326 shared contexts; 1,443 marks-mismatch groups and 3,264 numbering flags. Run 47678673844 ranked 35,756 and added 967 candidate links, failed at missing lines import in benchmark; corrected. New content_blocks schema (text and rectangular table), exact-source curated example, explicit markdown/tab recovery, full CSE and staged CAPF scan, abstention review queue and post-layout practice/scoring exclusions, unchanged raw text/IDs/options/answers. No inferred space-column repair, no OCR, no official layout verification; additional source adapters and PDF rendering pending. CI results pending. Main unchanged.

2026-12-07: B004 baseline run 47681050080 verified 35,756 CSE items, 59 resources, local schema/interoperability checks, 111 layout flags (97 Prelims), 60 answer conflicts/candidate conflicts. Added standalone browser-local Review Studio, JSONL upload, exact-text-preserving table editing, evidence notes, local progress and JSON correction export. No dataset is bundled in Pages; export requires review before ingestion. Pages deployment needs repository Actions source and environment access. Hindi acquisition separately pending; shared question identity and mappings mandatory. Main unchanged.

2026-12-07: Hindi GS acquisition workflow added, reads pinned clean candidate run 47681050080; probes bilingual structured CSV and TestMeNow embedded JSON 2008–2026, exact English stem and option-permutation matching, no new canonical IDs or taxonomy, candidate sidecar and review queue. Actual source yield and CI pending. Review Studio Pages attempt 47705384456 failed before usable logs; owner settings may be required. Main unchanged.

2026-12-07: First Hindi run 47705874104 completed with zero pairs; CSV has English-only headers and embedded JSON parser recovered none. Added rendered HTML adapter for Minimalist IAS parallel GS papers with explicit number and same series checks, exact typography-normalized English stem and option permutation alignment, no explanation import, source provenance, nonzero-yield gate and diagnostic artifacts on failure. Live HTML shape and yield must be verified; no Hindi production integration. Main unchanged.

2026-12-07: Review Studio V2 auto-loads only 97 flagged Prelims records from pinned successful candidate run 47681050080, validates corpus and source text hashes, suggests lossless retained-spacing layouts, defaults to pending, optional source notes and one-tap local review. Public Pages includes only flagged question text/options/source, not full corpus or answer keys. Manual import remains fallback. Deployment pending. Main unchanged.

2026-12-07: Hindi alignment V3 removes the booklet-series hard gate, uses same-year multilingual mutual nearest retrieval across shared-number card pools, stem and all four options, unique permutation margins and numeric checks. Then exact canonical English stem and options attach candidate variants to existing IDs. No automatic official verification. Model pinned; thresholds heuristic, independent accuracy unknown. Run pending. Known zero-yield TestMeNow probe disabled. Main unchanged.

2026-12-07 morning audit: run 47708485184 succeeded with 711 semantic source pairs, 140 canonical Hindi candidates, 1,139 review items (no OCR or canonical changes). Build 47708485190 succeeded, 35,756 CSE items and local schema/interoperability checks passed. Audit 47708485203 failed importing bs4; install pinned dependency before tests. Studio 47708219460 generated 97 queue items but deploy failed due to two github-pages artifacts; use unique run/attempt artifact name consistently for upload/deploy. No account settings or canonical data changes. New workflow verification pending; Hindi candidates remain unreviewed.

2026-12-07 Hindi V6: full independent English/Hindi card pools, dense reciprocal option-aware scoring, deterministic bilingual answer-code permutations and Unicode digit normalization, duplicate numbering extraction fix, canonical fuzzy English matching with exact/code option permutation, numeric/negation invariants, ambiguity and layout abstention. Candidates only, same IDs, no OCR, no canonical writes. V3 baseline 140; V6 actual yield/accuracy pending. Additional provider/official PDF acquisition and independent LaBSE/IndicTrans2 benchmarks not yet implemented. No main merge.

2026-12-07: Hindi V6.1 implements identity-only option order, Roman statement labels and answer-code normalization, parallel-number corroboration with content/reciprocal guards, Python 3.11/cache and V6 regression report (retained/new/lost/changed). V6 baseline 550 from run 47751452561. No official order certification, no new sources yet, no OCR or canonical writes. Additional acquisition required for >80% coverage; accuracy and yield pending. Main unchanged.

## Production release requirement (P0)
Validate the stable-release workflow, complete source-specific rights review, document the initial changelog and publish the first approved main-build dataset. Subsequent production changes must follow RELEASE_POLICY.md. Do not treat Actions candidates as stable.

Configure the scoped Study Lab notification secret and verify delivery on the first approved stable release; notification failure does not block publication.

## Private engine separation
Before new proprietary ConceptMap™ development, establish and verify a separate private repository and audit existing public branches/artifacts. Maintain the public consumer contract; publish only approved outputs. No history rewriting or deletion without explicit approval.

Before first stable release, implement automated licence-version/hash packaging and verify asset-specific rights notices; obtain maintainer clearance and consider Indian IP counsel review of v2.0.

Review rendering-summary.json and rendering-review.jsonl from the next successful main build; recover source dependencies where verified and cleared. Prepare v1.0.0 only after revision-specific redistribution clearance.

## 2026-12-10 priorities (supersede historical release TODOs)
USDS.md governs. Reconcile PR #4 with the separate CSAT companion lane and current main validators; integrate PR #6 repairs with rendering/eligibility and explanation dependency checks. Audit 328 CSAT review reasons, resolve source/key conflicts before next stable release. Do not release until approved. Add resource schemas, quality report and consumer regression gates progressively.

### 2026-12-29: final PYQ reconciliation
24 papers / 2,160 verified practice positions; 2,067 stable ID matches, 93 candidate additions, 48 retained exclusions. See [reconciliation checkpoint](docs/PYQ-2020-2026-RECONCILIATION.md#final-20152026-reconciliation-checkpoint-29-december-2026). Metadata-only draft; no stable release or consumer promotion yet.
