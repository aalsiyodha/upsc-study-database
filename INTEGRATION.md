# Consumer integration — v0.0.5
Use the [verified main build](https://github.com/aalsiyodha/upsc-study-database/actions/runs/47818559014), pin `564169ae192dfc1b2e26872cb0f77d03e5310d6b` and download `c002-consumer-candidate` for new integrations. Verify the five payload hashes and byte sizes in `manifest.json`. For legacy and full evidence use `study-lab-candidate` with `resources.json`. Both are candidate artifacts.

## Six-file contract
- `questions.jsonl`: preserved records plus `hierarchy` reference.
- `taxonomy.json`: canonical `nodes` and `redirects`.
- `question-mappings.jsonl`: question_id, concept_id, methods, candidate status.
- `knowledge-graph.jsonl`: source, target, type, candidate status (17 explicit edges).
- `papers.json`: papers, parents, contexts.
- `manifest.json`: version, revision, counts, payload hashes.

Resolve redirects, validate references, keep revision-pinned attempts and load partitions rather than the entire corpus on each page. For conservative scoring use eligibility fields and legacy scoring subset; no change to historical scores. [RC2 review overlays](https://github.com/aalsiyodha/upsc-study-database/actions/runs/47816901621) separately contain 650 proposed co-occurrences and 674 Hindi candidates, not in the base export. Verify identity/content against the pinned corpus before use. See [ConceptMap™](ENGINE.md).

## Minimum application
Load questions.jsonl for browsing; use scoring-questions.jsonl for provisional scored practice. Keep question IDs, dataset hash, ordered options, scoring rules and answer snapshots with every attempt. Never score a conflict, missing answer, missing passage or image-dependent question. Clearly label cross-source answers as non-official. Use concept-links.jsonl for candidate topic filters; retain original subject/paper labels and allow correction. Mains questions are descriptive, not automatically scored.

## Extend independently
Use namespaced IDs (e.g. org.example:question:123 and org.example:concept:abc); preserve upstream IDs and provenance. Add local question-concept links, skos:broader and skos:related relationships without mutating upstream records. Maintain your own licensing and personal data stores. A later database update must not change completed test snapshots. Use concept hierarchy descendants for broad tests and direct microtopic links for targeted practice. Candidate links are not independently validated classifications.

## Data products
- questions.jsonl: candidate corpus, one record per line.
- scoring-questions.jsonl: conservative cross-source scoring subset.
- concepts.json / concepts.jsonld: stable concept IDs and SKOS graph.
- concept-links.jsonl: candidate many-to-many links.
- concept-coverage.csv / mapping-summary.json: counts, not accuracy.
- independent-match-audit.jsonl / answer-review.jsonl: answer evidence and review queue.
- gs-microtopic-review.jsonl: unmapped GS review queue.
- capf-coverage.json: staged CAPF inventory only; question export withheld pending review.
- official-key-audit.json: acquisition audit; no official mapping implied.
- manifest.json / resources.json: corpus counts and file hashes.

## Possible products
Custom PYQ tests, subject/year filters, printable tests, mistake revision, weak-topic analysis, Mains practice, longitudinal trends, and independent coaching question banks. None is mandatory.

## Rights and limitations
Current custom community/institutional license is in LICENSE.md; source-specific redistribution review remains pending. Existing upstream licence notices must be retained; the availability of a source does not imply redistribution permission. 22 literature optional subjects are included with partial coverage; Kashmiri and compulsory languages are excluded. No guarantee of full official question or answer coverage.

## Final candidate consumer profiles
`practice-questions.jsonl` contains source-answer practice questions excluding flagged conflicts and known missing context. It is not an official-key-verified subset; display source-answer status. `scoring-questions.jsonl` remains the conservative corroborated subset. `paper-inventory.json` reports exact counts by paper. Numbered-reference audit and missing-reference files are comparison evidence, not proof that unmatched questions are genuinely absent. Do not assume 2026 keys are final. The database does not prescribe product features, storage backend, licensing of private extensions, or OMR integration.

## Related-question index (candidate)
`question-relationships.json` uses schema_version 1, dataset_revision, corpus_sha256, model and a map of question IDs to up to 20 ordered neighbors. Each edge includes score, semantic similarity and shared concept IDs. Scores are uncalibrated retrieval signals; do not treat them as verified equivalence. CAPF cross-exam research is staged separately, not eligible for public release. Match both dataset revision and corpus hash; reject missing or incompatible assets. Automated artifacts are temporary; permanent release publication requires rights review and explicit approval. `microtopic-extension-summary.json` reports additional candidate mapping coverage after stem-only lexical and semantic agreement.

B004 integrated candidate workflow: reacquire structured literature, gate and stage 22 subjects into temporary data/mains files, preserve IDs, map source-heading topics, reconstruct candidate paper/group/context hierarchy, export union coverage and SKOS JSON-LD, CASE-inspired profile and DCAT vocabulary metadata. No public publication or official validation implied. Optional group/choice rules inferred; review missing parts and marks. Full semantic optional benchmark, independent gold annotation, formal CASE/DCAT/SHACL validation, durable literature snapshot and taxonomy synonym curation remain pending. No OCR; Kashmiri and Hindi-medium acquisition deferred.

B004 formatting and CI recovery: run 47678119968 integrated 35,756 CSE items, 1,296 paper groups, 13,352 question groups, 326 shared contexts; 1,443 marks-mismatch groups and 3,264 numbering flags. Run 47678673844 ranked 35,756 and added 967 candidate links, failed at missing lines import in benchmark; corrected. New content_blocks schema (text and rectangular table), exact-source curated example, explicit markdown/tab recovery, full CSE and staged CAPF scan, abstention review queue and post-layout practice/scoring exclusions, unchanged raw text/IDs/options/answers. No inferred space-column repair, no OCR, no official layout verification; additional source adapters and PDF rendering pending. CI results pending. Main unchanged.

## Stable release discovery
Poll https://api.github.com/repos/aalsiyodha/upsc-study-database/releases/latest for the latest non-prerelease, non-draft release. If none exists, retain the current pinned dataset. Download the six resources by exact release tag, validate manifest schema version, dataset revision, hashes and sizes, check compatibility and resolve redirects before atomically activating. Reject unknown breaking changes; retain prior release for rollback. See RELEASE_POLICY.md. Never auto-ingest Actions candidates.

## Optional stable-release resources (schema 1)
The core six-file interface and manifest.resources remain unchanged. Discover additive assets in manifest.optional_resources (each contains SHA-256, bytes, dataset_revision and schema_version). Verify before use; older consumers may ignore this section.
- identifiers.json: exam IDs, canonical subject scope IDs and paper type IDs derived from existing hierarchy scopes; paper instance IDs are unchanged. Scope is the paper/syllabus subject, not a classification of every GS question. Source labels are aliases, not identity keys.
- corrections.json: predecessor revision and changed question IDs/fields, additions, removals and concept redirects. Old values remain in the previous immutable release. Initial release has no predecessor.
- relationship-types.json: meanings and direction of recognized relationship types; unknown observed types are explicitly listed and must not be inferred. Candidate relationships are not verified equivalence or prerequisites.
- question-relationships.json: optional candidate Prelims GS retrieval index, revision- and corpus-hash-bound to the six-file package; retains scores, canonical shared concepts and model provenance. No CAPF, no claim of all-paper coverage. Scores are uncalibrated. Existing mapping methods remain available in question-mappings.jsonl.


## Downstream release notification
After approved stable publication succeeds, the release workflow sends a `study-database-stable-release` repository_dispatch event to Study Lab. This is an optional notification, not a dependency of the release contract. Configure `STUDY_LAB_DISPATCH_TOKEN` in this repository's Actions secrets with a fine-grained token restricted to the Study Lab repository and Contents: write. Never commit credentials. Missing or failed notification logs a warning without invalidating a published release; Study Lab independently checks the stable Releases API weekly (Sunday) and on manual dispatch. No notifications for candidates, drafts or validation-only runs. Other consumers may continue independent polling or configure their own notifications.

Approved public dataset resources remain accessible without registration. Future proprietary engine work and advanced outputs are not automatically included or licensed. See PUBLICATION_POLICY.md; existing public compatibility commitments and prior grants remain unaffected.

## Mathematical content and printable papers
See [RENDERING.md](RENDERING.md) for LaTeX, Markdown tables, content blocks and external reference review metadata. Do not print raw markup or omit unresolved source dependencies silently.

## Current distribution
Prefer a published stable release from https://github.com/aalsiyodha/upsc-study-database/releases. Until available, use validated candidate run 48021621376. Optional related-question index may be absent when its source checksum cannot be verified; continue with core mappings and graph. Never invent or bypass a checksum.

## Release revision contract (important for v1.0.0 and later)
The Git tag identifies the release orchestration commit, not necessarily the dataset build commit. Use manifest.dataset_revision as the data identity; verify it against the successful main build identified by manifest.build_run_id via the GitHub Actions API. Require the build head SHA to equal dataset_revision, the build workflow to be build-release.yml, and the build commit to be an ancestor of the resolved release tag commit. Check all core hashes and every supported optional resource's hash, bytes, schema and revision against the manifest. Never substitute the tag SHA for dataset_revision. A related-question index is optional and, if declared, must match the consumer corpus hash. Retain the last validated snapshot on failure.

From v1.0.1 onward, manifest.release_revision explicitly binds the package to the resolved Git tag commit. Check that equality in addition to build-run provenance and ancestry; the two fields are not interchangeable. A packaging-only patch may reuse the same dataset_revision and identical core hashes. Consumers should track the release tag/version separately from content identity, preserve existing attempts and update metadata atomically. A consumer with no installed stable release may bootstrap directly from the latest verified nonbreaking full snapshot; sequential migration applies when a stable predecessor is already installed.

## Integrated explanations in future stable releases
GS and CSAT explanation assets are required on the producer side and distributed under the same stable tag as the corpus. Discover them through `manifest.optional_resources`; verify checksums, revision and applicable question content before atomically activating supported resources. Legacy consumers can retain the six-file interface. Preserve official scoring separately from editorial explanations, and surface review/dispute status. Historical companion releases remain pinned to their original corpus and are not the future distribution mechanism.
