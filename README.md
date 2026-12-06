# UPSC Study Database

An application-independent, structured question bank and concept taxonomy for UPSC preparation. Built for developers, researchers, educational institutions and independent learning applications.

## Scope

- Civil Services Prelims: General Studies and CSAT.
- Civil Services Mains: General Studies, Essay and non-literature optionals.
- CAPF Paper I: separate candidate inventory and review export.
- Question metadata, source references, answers where applicable, and a reusable concept graph.

Coverage is version-dependent. Literature optionals and language papers are outside the current scope.

## Consume the data

Download the **study-lab-candidate** artifact from a successful [build workflow](https://github.com/aalsiyodha/upsc-study-database/actions/workflows/build-release.yml). Pin the build commit and check the resource hashes. CAPF review records are a separate artifact with their own restrictions.

| Resource | Description |
|---|---|
| questions.jsonl | Core question records |
| practice-questions.jsonl | Source-answer practice subset |
| scoring-questions.jsonl | More conservatively corroborated answers |
| concepts.json / concepts.jsonld | Concept hierarchy and SKOS-compatible relationships |
| concept-links.jsonl | Question-to-concept associations, including selected semantic candidates |
| semantic-microtopic-candidates.jsonl | Ranked suggestions, not validated labels |
| paper-inventory.json | Generated paper-level counts and answer availability |
| concept-coverage.csv / mapping-summary.json | Generated mapping coverage |
| answer-review.jsonl | Answer discrepancies |
| manifest.json / resources.json | Dataset metadata and integrity checks |

Read the generated reports for current coverage. A successful build does not imply complete official verification.

## Build with this database

Use it for question discovery, topic-based practice, printable papers, adaptive revision, research, or your own independent educational product. Keep your own questions, explanations, user data and application logic separate. Extend the taxonomy using namespaced identifiers and relationships to upstream concepts.

- [Integration guide](INTEGRATION.md)
- [Data dictionary](DATA_DICTIONARY.md)
- [Taxonomy and extension guide](TAXONOMY.md)
- [Question schema](schema/question.schema.json)
- [LLM-friendly overview](llms.txt)
- [Third-party notices](THIRD_PARTY_NOTICES.md)

## Quality and rights

Candidate classifications are not verified facts. Answer evidence distinguishes source-reported, corroborated, disputed and official status. Applications decide their own scoring policies and should preserve uncertainty. Original source rights and notices apply; final licensing of original contributions and redistribution clearance remain pending. No rights to external proprietary applications or OMR technology are granted.
