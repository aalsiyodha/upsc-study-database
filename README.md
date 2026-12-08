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

[**UPSC Study Lab**](https://upscstudylab.pages.dev/) is a free personal PYQ practice application built on the database foundation. It supports Prelims tests, printable papers, Mains practice and progress review. 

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

## Dataset downloads

Use [GitHub Releases](https://github.com/aalsiyodha/upsc-study-database/releases) for published stable packages. The current validated candidate is [build 48021621376](https://github.com/aalsiyodha/upsc-study-database/actions/runs/48021621376); download `c002-consumer-candidate` if a stable release is not yet available. Candidate artifacts expire.

Verify manifest hashes, pin the revision and follow [INTEGRATION.md](INTEGRATION.md) and [RENDERING.md](RENDERING.md). The six-file contract preserves question IDs, hierarchy, source wording and rendering metadata.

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

## Licensing and permissions

**Free for personal study, independent research and non-commercial applications. Commercial and institutional use of licensed material requires prior written permission.** Attribution is required; all rights not expressly granted are reserved. Unauthorized commercial use and circumvention of applicable licence conditions are prohibited. Permissions are subject to termination under the licence.

[Request commercial or institutional permission](mailto:conceptmapengine@gmail.com?subject=Licensing%20enquiry) · [Full licence terms](LICENSE.md) · [Third-party notices](THIRD_PARTY_NOTICES.md)


---

<div align="center">

**Data for learning. Freedom to build.**

</div>

## Stable dataset distribution
[GitHub Releases](https://github.com/aalsiyodha/upsc-study-database/releases) is the intended permanent distribution channel for approved stable datasets. Experimental builds remain in Actions. Each approved release provides synchronized machine-readable resources, revision, schema version, checksums, compatibility information and changelog. See [release policy](RELEASE_POLICY.md). Until the first approved release, the pinned build above remains a candidate only.

Stable releases also support optional, checksummed identifier, correction, relationship vocabulary and related-question resources without changing the six-file contract. See [integration](INTEGRATION.md).

## Public data and engine development
Approved basic educational datasets and integration resources remain publicly accessible without registration. ConceptMap™ Advanced is privately maintained and available only by separate authorization. See [licence](LICENSE.md).

## ConceptMap™ access
The designated basic mapping scripts are publicly reusable under the community licence; see [engine reuse](ENGINE.md#public-engine-reuse). For private ConceptMap™ Advanced access or separate licensing enquiries, [contact the maintainer](mailto:conceptmapengine@gmail.com?subject=ConceptMap%20Advanced%20access%20enquiry). Email: [conceptmapengine@gmail.com](mailto:conceptmapengine@gmail.com). Do not post confidential details in public issues.

## Contact and public contributions

For questions about UPSC Study Database, structured datasets, basic ConceptMap™ or ConceptMap™ Advanced, integration, licensing or partnerships, email conceptmapengine@gmail.com.

Report public data issues or propose improvements through [GitHub Issues](https://github.com/aalsiyodha/upsc-study-database/issues). Submit corrections, documentation, schema or basic mapping improvements through a fork and [pull request](https://github.com/aalsiyodha/upsc-study-database/pulls), following [CONTRIBUTING.md](CONTRIBUTING.md). All contributions are subject to maintainer review, validation, source rights and the publication policy. Do not submit secrets, restricted source material or private advanced resources.

