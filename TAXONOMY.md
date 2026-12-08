# Taxonomy and extensions — ConceptMap™

Verified v0.0.5 snapshot: 7,605 canonical concepts, 38,526 candidate links, 17 explicit graph edges. 650 additional co-occurrence proposals remain separate. `taxonomy.json` contains canonical nodes and redirects; preserve IDs and resolve redirects before joins. See [ConceptMap™](ENGINE.md).

The canonical concept graph uses stable identifiers, hierarchy and SKOS-compatible relationships. JSON and JSON-LD exports allow consumers to traverse concepts without a proprietary backend. A question can have several concept associations. Parent relationships permit broad subject and topic queries; direct links permit targeted practice.

Mapping methods include upstream tag crosswalks, text evidence, reference reconciliation and semantic retrieval. All automated links remain candidates unless independently reviewed. Ranked suggestions are not equivalent to selected links.

## Independent extensions
Use a namespace owned by your organization for private questions and new concepts. Preserve existing public IDs, and attach your own broader, narrower, related, exactMatch or closeMatch relationships as appropriate. Do not overwrite upstream concepts. Keep private questions, explanations, and student records in your own storage.

## Optional learning resources
Applications can attach explanations or learning resources using a stable question or concept ID, answer revision or content hash, resource ID, language, provider and provenance. Resources can remain private. The core dataset does not require explanations, AI services, a specific test engine or OMR integration.

## Versions
Pin the data build and preserve test snapshots. Treat taxonomy changes as versioned updates; do not silently repurpose concept IDs. Consult generated coverage and review exports instead of fixed statistics.

B004 integrated candidate workflow: reacquire structured literature, gate and stage 22 subjects into temporary data/mains files, preserve IDs, map source-heading topics, reconstruct candidate paper/group/context hierarchy, export union coverage and SKOS JSON-LD, CASE-inspired profile and DCAT vocabulary metadata. No public publication or official validation implied. Optional group/choice rules inferred; review missing parts and marks. Full semantic optional benchmark, independent gold annotation, formal CASE/DCAT/SHACL validation, durable literature snapshot and taxonomy synonym curation remain pending. No OCR; Kashmiri and Hindi-medium acquisition deferred.

Stable release relationship-types.json defines direction and semantics; unknown observed types must not be inferred. Canonical shared concept IDs in optional related-question indexes are resolved and validated against the same revision. See INTEGRATION.md.
