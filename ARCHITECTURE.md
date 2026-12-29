# Architecture
Current status (7 December 2026): v0.0.5 main build passed 41/41 steps. ConceptMap™ is the implemented offline general-purpose mapping pipeline; see [engine guide](ENGINE.md) and [integration contract](INTEGRATION.md). Six-file consumer and legacy/evidence exports coexist. RC2 overlays remain separate; downstream adaptive logic is outside this project. Historical checkpoints below describe earlier states.

## Database
Canonical JSON using schema/question.schema.json; source registry data/sources.json; coverage data/coverage.json. Existing question fields include id, year, paper, text, source, verification, options, answer status, marks and topics.
Proposed flow: official paper catalog + permitted upstream structured data -> immutable source snapshots/checksums -> parse/normalize -> deduplicate with paper identity and original numbering -> verify against official papers/keys -> publish validated JSON and optional JSONL/CSV.
Keep raw candidate content and verified releases distinct. Track source revisions, source rights and rejection reasons. Preserve booklet series, language, optional subject and paper number; extend schema where missing. Add exam identity and CAPF Paper I support without breaking existing IDs. Retain original wording, diagrams and options. No unofficial key may be presented as official.

## Mapping
Use versioned UPSC syllabus taxonomy with many-to-many question links, provenance, confidence and review state. Reuse existing reliable mappings when rights permit; prefer deterministic rules and lightweight models where useful. Do not overwrite source text.

## Downstream applications (historical design proposal)
Minimal mobile-friendly test generation by year, subject, topic and paper; personal attempts, scoring, negative marking, progress and revision. Google sign-in and a low-cost backend are candidates, not final decisions. No ranking or complex social features for initial release. Keep public dataset independent of private student records.

## Operations
Prefer reproducible acquisition scripts and GitHub Actions with concise progress logs, manifest, validation and release gates. Never silently publish a partial or rights-uncertain corpus as complete. Document actual commands once verified.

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

## Production distribution layer
Versioned GitHub Releases are separate from experimental Actions artifacts. The existing synchronized six-file package is retained, with additive manifest compatibility metadata and a separate changelog. Stable release activation requires validation, explicit approval and rights clearance; see RELEASE_POLICY.md.

Stable release notifications are optional downstream wake-up signals; the distribution contract remains application-independent. See RELEASE_POLICY.md.

## Prospective public/private boundary
Maintain this public repository for approved datasets and integration. Future proprietary engine development belongs in a separate private repository; export only approved resources via an allowlisted interface. Migration is pending. See PUBLICATION_POLICY.md.

### 2026-12-29: final PYQ reconciliation
24 papers / 2,160 verified practice positions; 2,067 stable ID matches, 93 candidate additions, 48 retained exclusions. See [reconciliation checkpoint](docs/PYQ-2020-2026-RECONCILIATION.md#final-20152026-reconciliation-checkpoint-29-december-2026). Metadata-only draft; no stable release or consumer promotion yet.
