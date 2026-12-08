<div align="center">

# UPSC Study Database

**A shared foundation for UPSC learning applications.**

Structured previous-year questions, answer evidence and an extensible concept graph : independent of any particular app or learning platform.

[Project website](https://aalsiyodha.github.io/upsc-study-database/) · [Explore the data](#data-catalog) · [Integration guide](INTEGRATION.md) · [Taxonomy](TAXONOMY.md) · [For AI agents](llms.txt)

[![Dataset build](https://github.com/aalsiyodha/upsc-study-database/actions/workflows/build-release.yml/badge.svg)](https://github.com/aalsiyodha/upsc-study-database/actions/workflows/build-release.yml)
![Format](https://img.shields.io/badge/formats-JSONL%20%7C%20CSV%20%7C%20JSON--LD-475569)
![Taxonomy](https://img.shields.io/badge/taxonomy-SKOS-475569)
[![Community license](https://img.shields.io/badge/license-community%20%26%20institutional-475569)](LICENSE.md)

</div>

---

## One foundation. Many possibilities.

UPSC Study Database separates **educational data** from the products built around it. Developers, educators and researchers can use a common question corpus and vocabulary, then design their own learning experiences.

```mermaid
flowchart TD
    A[Question corpus] --> D[UPSC Study Database]
    B[Answer evidence] --> D
    C[Concept taxonomy] --> D
    D --> E[Practice applications]
    D --> F[Institutional question banks]
    D --> G[Research and analytics]
    D --> H[AI learning tools]
```

| Questions | Knowledge graph | Evidence |
| :--- | :--- | :--- |
| Structured stems, options, years, papers and marks | Subjects, topics, microtopics and related concepts | Source references, answer corroboration and review status |

## Built on this foundation

[**UPSC Study Lab**](https://upscstudylab.pages.dev/) is a free personal PYQ practice application built on the database foundation. It supports Prelims tests, printable papers, Mains practice and progress review. Migration to the full v0.0.5 corpus and advanced ConceptMap™ integration is not yet confirmed.

## Examination coverage

| Examination | Included scope |
| :--- | :--- |
| Civil Services Prelims | General Studies and CSAT |
| Civil Services Mains | General Studies I–IV and Essay |
| Optional subjects | Non-literature and 22 literature optional subjects (candidate coverage) |
| CAPF | Paper I, separate review dataset |

Coverage evolves with each build. Kashmiri literature and compulsory language papers are outside the current scope; literature coverage is incomplete. Consult the generated inventory for exact coverage.

## ConceptMap™ — the database mapping engine

ConceptMap™ is the existing offline syllabus mapping and cross-reference pipeline: lexical and semantic retrieval, canonical concept IDs, hierarchy, alias reconciliation and evidence-bearing candidate mappings. It is independent of student-facing adaptive learning. [Engine guide](ENGINE.md).

## Version 0.0.5 — validated main snapshot

The [verified main build](https://github.com/aalsiyodha/upsc-study-database/actions/runs/47818559014) passed all 41 steps on 7 December 2026: 35,756 question records, 1,296 papers, 7,605 taxonomy concepts, 38,526 candidate associations, 27,504 mapped records (76.9%) and 25,969 microtopic-mapped records (72.6%). The six-file package is 6.44 MB compressed; coverage is not accuracy. [RC1 build](https://github.com/aalsiyodha/upsc-study-database/actions/runs/47811975637) · [Six-file package](https://github.com/aalsiyodha/upsc-study-database/actions/runs/47812290717) · [Validation](https://github.com/aalsiyodha/upsc-study-database/actions/runs/47812761439) · [RC2 review overlays](https://github.com/aalsiyodha/upsc-study-database/actions/runs/47816901621). RC2 contains 650 proposed co-occurrence relationships and 674 structurally checked but unreviewed Hindi variants; neither is silently promoted into the canonical package. Further Hindi acquisition is deferred. These are candidate artifacts, not redistribution clearance; Actions artifacts expire.

New integrations can use the six-file `c002-consumer-candidate` package: `questions.jsonl`, `taxonomy.json`, `question-mappings.jsonl`, `knowledge-graph.jsonl`, `papers.json`, `manifest.json`. Legacy consumers retain the original `study-lab-candidate` artifact. See [consumer contract](docs/C003-C004.md). Independent semantic accuracy and application runtime compatibility remain unverified.

## Quick start

**1. Get the data.** Open the [validated main build](https://github.com/aalsiyodha/upsc-study-database/actions/runs/47818559014) and download `c002-consumer-candidate` for new integrations or `study-lab-candidate` for legacy/evidence. CAPF review records are separately available as `capf-review-candidate` where produced.

**2. Verify and pin.** Record the build commit and validate the file hashes in `manifest.json` (six-file package) or `resources.json` (legacy).

**3. Build your own application.** Join questions to concept associations using their IDs. Select an answer policy appropriate to your product. The [integration guide](INTEGRATION.md) describes the consumer contract and safeguards.

## Data catalog — legacy/evidence resources

The six-file interface above is preferred for new integrations.

| Resource | What it provides |
| :--- | :--- |
| `questions.jsonl` | Core structured question records |
| `practice-questions.jsonl` | Source-answer practice subset |
| `scoring-questions.jsonl` | Conservatively corroborated answer subset |
| `concepts.json` / `concepts.jsonld` | Concept hierarchy and SKOS-compatible relationships |
| `concept-links.jsonl` | Question-to-concept associations |
| `semantic-microtopic-candidates.jsonl` | Ranked candidate classifications |
| `paper-inventory.json` | Paper-level inventory and answer availability |
| `mapping-summary.json` / `concept-coverage.csv` | Mapping coverage |
| `answer-review.jsonl` | Answer discrepancies requiring review |
| `manifest.json` / `resources.json` | Dataset metadata and integrity hashes |

Snapshot figures above refer only to the pinned validated build; consult generated manifests for subsequent revisions.

## A reusable vocabulary

Concepts are addressed by stable identifiers. For example, an application can associate its own question with `pol.union.pm` (Prime Minister) or `in.const.art.74` (Article 74) and connect it to relevant PYQs.

```json
{
  "question_id": "example.org:question:001",
  "concept_id": "pol.union.pm",
  "method": "institutional_review",
  "status": "reviewed"
}
```

This is an illustrative downstream extension, not a record from the corpus. Private question banks and explanations can remain in their owners' applications. See the [taxonomy and extension guide](TAXONOMY.md).

## Documentation

| Guide | For |
| :--- | :--- |
| [Integration](INTEGRATION.md) | Application developers |
| [Data dictionary](DATA_DICTIONARY.md) | Data engineers and researchers |
| [Taxonomy](TAXONOMY.md) | Curriculum designers and classification systems |
| [Question schema](schema/question.schema.json) | Validation and ingestion |
| [LLM-readable overview](llms.txt) / [Detailed guide](llms-full.txt) | AI coding agents |
| [ConceptMap™ engine](ENGINE.md) | Mapping and retrieval developers |
| [Third-party notices](THIRD_PARTY_NOTICES.md) | Source attribution and rights |

## Quality and provenance

The dataset is an integration candidate. Automated classifications and source-reported answers are not necessarily independently verified; known disagreements and uncertainty are retained. Descriptive Mains questions do not have MCQ answer keys.

## License and attribution

Free, non-commercial independent applications may use the project's original contributions with attribution and no prior approval. Before launching or converting an application to a paid, advertising-supported or otherwise monetized product, obtain written permission from the maintainer. Independent developers are welcome to request a royalty-free arrangement. Coaching institutes, companies and other institutions require a separate written licensing agreement, which may involve fees, revenue sharing, data-sharing partnerships or a fee waiver. Commercial resale of the database also requires written permission.

See the [Community and Institutional Use License](LICENSE.md) for full terms, scope and existing rights. Third-party material retains its own terms; CAPF review records are not cleared for redistribution.

Contact: [conceptmapengine@gmail.com](mailto:conceptmapengine@gmail.com) for licensing and partnerships; [GitHub Issues](https://github.com/aalsiyodha/upsc-study-database/issues) for public data issues.

---

<div align="center">

**Data for learning. Freedom to build.**

</div>

## Stable dataset distribution
[GitHub Releases](https://github.com/aalsiyodha/upsc-study-database/releases) is the intended permanent distribution channel for approved stable datasets. Experimental builds remain in Actions. Each approved release provides synchronized machine-readable resources, revision, schema version, checksums, compatibility information and changelog. See [release policy](RELEASE_POLICY.md). Until the first approved release, the pinned build above remains a candidate only.

Stable releases also support optional, checksummed identifier, correction, relationship vocabulary and related-question resources without changing the six-file contract. See [integration](INTEGRATION.md).

## Public data and engine development
Approved basic educational datasets and integration resources remain publicly accessible without registration. Future proprietary ConceptMap™ development and advanced outputs are reserved unless expressly approved and separately licensed. See [publication policy](PUBLICATION_POLICY.md) and [licence](LICENSE.md). Prior valid grants and upstream rights remain unaffected.

## ConceptMap™ access
The designated basic mapping scripts are publicly reusable under the community licence; see [engine reuse](ENGINE.md#public-engine-reuse). For private ConceptMap™ Advanced access or separate licensing enquiries, [contact the maintainer](mailto:conceptmapengine@gmail.com?subject=ConceptMap%20Advanced%20access%20enquiry). Email: [conceptmapengine@gmail.com](mailto:conceptmapengine@gmail.com). Do not post confidential details in public issues.

## Contact and public contributions

For questions about UPSC Study Database, structured datasets, basic ConceptMap™ or ConceptMap™ Advanced, integration, licensing or partnerships, email conceptmapengine@gmail.com.

Report public data issues or propose improvements through [GitHub Issues](https://github.com/aalsiyodha/upsc-study-database/issues). Submit corrections, documentation, schema or basic mapping improvements through a fork and [pull request](https://github.com/aalsiyodha/upsc-study-database/pulls), following [CONTRIBUTING.md](CONTRIBUTING.md). All contributions are subject to maintainer review, validation, source rights and the publication policy. Do not submit secrets, restricted source material or private advanced resources.

The public community licence v2.0 reserves ungranted rights and includes prospective termination, attribution preservation and enforcement provisions. Prior valid grants and independently lawful uses remain unaffected. See [rights records](RIGHTS_RECORDS.md).
