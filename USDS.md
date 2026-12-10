# UPSC Study Database Standard (USDS) v1.0

Effective 2026-12-10. This is the governing public data and release standard, independently versioned from dataset and resource schemas. Existing immutable releases remain unchanged. MUST denotes a normative requirement; SHOULD denotes an improvement unless a documented reason prevents it. Implementation gaps must be disclosed, not described as passed. PUBLICATION_POLICY.md and RIGHTS_RECORDS.md continue to govern rights and private intellectual property.

## USDS-01 Identity and source integrity
Permanent IDs MUST never be silently reused or changed. Preserve question structure, ordered options, original numbering, shared context and source evidence. Distinguish duplicate, translation, repeated question and shared passage. Source references SHOULD include paper, year, booklet, page and immutable digest where available. Missing content must not be invented.

## USDS-02 Answers and explanations
Official keys take precedence after verified booklet/option alignment. Distinguish official, corroborated, editorial, disputed, unavailable and dropped answers. Preserve multiple accepted choices explicitly; null is not an invented answer. Explanation availability and scoring eligibility are independent. Explanations MUST join by permanent ID and bind to the exact applicable corpus/content. GS short/detailed and CSAT worked solutions may use distinct resource schemas within a common identity, language, provenance and status envelope. Review notes for different source wording must not masquerade as validated stored-question solutions. Corrections must reconcile key, text, options and explanation together.

## USDS-03 Taxonomy and knowledge
Stable concept IDs, acyclic hierarchy, aliases and redirects; many-to-many mappings. Distinguish primary, secondary, supporting, prerequisite, thematic, distractor and misconception roles when supported. Themes are not forced into subject hierarchy. Typed directed relationships with evidence, method and candidate/verified status; similarity is not equivalence and uncalibrated scores are not probabilities. Proprietary advanced mappings remain private unless explicitly cleared.

## USDS-04 Quality and eligibility
Separate structural integrity, answer availability, verification, explanation availability, practice, scoring and rendering eligibility. Machine-readable reasons accompany exclusions. Preserve unresolved records for appropriate browsing; exclude unsafe scoring, not entire datasets. Report coverage by exam/paper and distinguish coverage from accuracy. Recompute affected eligibility and rendering metadata after repairs.

## USDS-05 Change and interoperability
Keep six-file core contract; extend with separately declared optional resources. Version schemas, controlled vocabularies, null meanings and language-independent IDs. Record additions/removals, redirects and changed text/options/answers/explanations/mappings/eligibility. Preserve historical snapshots. Use portable JSON/JSONL and documented SKOS-compatible semantics; no consumer-specific runtime dependency. A companion must be pinned to exact base tag, revision, manifest and dependency hashes and cannot silently replace the base.

## USDS-06 Release engineering
Canonical stable base build: build-release.yml on main; sole stable base publisher: stable-release.yml. Internal candidate and explicitly scoped companion workflows may exist, but must not set latest or dispatch base updates. Historical releases remain immutable; historical provenance exceptions are explicit and never generalized. Require semantic versioning (compatible corrections patch, additive contract minor, breaking major with migration), predecessor comparison, exact inventories and cryptographic hashes, revision/tag ancestry, rights approval, draft upload/re-download verification before public activation, and post-publication notification with polling fallback. Never rebind a stale optional asset merely by changing its hash metadata. A changed question dependency requires validated regeneration or omission with disclosure; no silent loss of existing explanation coverage.

## USDS-07 Governance
Document methodology, source attribution, licensing, corrections, limitations and public/private boundary. Publish machine-readable quality/compatibility reports with future stable releases as implemented. Independent semantic validation is distinct from structural validation. No fabricated clearance or official verification. Consumers choose display policy within the documented data semantics.

## Mandatory release gates
G01 schema/inventory; G02 identity/references; G03 content/context integrity; G04 answer/explanation alignment; G05 taxonomy/graph; G06 eligibility/reasons; G07 compatibility; G08 hashes/dependency bindings; G09 provenance/rights; G10 atomic distribution/re-download.
Fail closed on integrity, provenance, rights, compatibility or hash failures. Individual source defects may remain only with truthful status and appropriate restrictions. No mandatory AI provider, proprietary engine or application-specific dependency.
Implementation is phased: current validators cover many structural gates; complete schemas, independent semantic review, quality report and full consumer-contract CI remain work items. This standard is policy, not evidence that all ten gates are automated.

## USDS-02 clarification: independent editorial answers (2026-12-10)
Official precedence applies to reproduction of examination scoring, not to independent editorial truth. Preserve official accepted choices (including multiple choices), official disposition (available, dropped, excluded, unavailable), source evidence and independently reasoned editorial answer separately. Never overwrite one with the other. A documented disagreement or multiple accepted choices is not itself an unresolved defect. A dropped item can retain a defensible editorial solution but must not be treated as an officially scored item. Preserve legacy answer semantics until a compatible schema extension is validated; downstream consumers select their scoring/display policy explicitly. Repair incorrect passages, options and equations against traceable source evidence and revalidate shared contexts, explanation alignment and eligibility before release. Mirror provenance is not equivalent to independently authenticated official evidence.
