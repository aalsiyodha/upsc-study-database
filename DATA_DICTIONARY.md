# Data dictionary

Each question is a JSON object. Consult schema/question.schema.json for the core contract. Unknown optional fields should be tolerated by consumers.

| Field | Meaning |
|---|---|
| id | Stable upstream question identifier; preserve on import |
| year, paper | Examination year and paper identifier |
| text, options | Question stem and ordered choices; choices absent for descriptive papers |
| passage, shared_stem, image_reference | Context where available; absence does not prove completeness |
| number, subject, paper_number, marks | Source metadata, when known |
| topics | Original classification labels |
| answer | Source answer letter, not necessarily an official key |
| answer_status, verification | Source and verification metadata |
| answer_check | Reconciliation status: official, cross_source_agrees, unverified, conflict or candidate_conflict |
| independent_answer_evidence, numbered_reference_evidence | Match-level corroboration evidence where available |
| practice_eligible | Suggested source-answer practice subset; not an accuracy guarantee |
| scoring_eligible | Conservative corroborated subset; not necessarily official |
| source | Provenance information |
| requires_review | Known review requirement |

Concept records have id, label, parent_id, aliases and optional level. Concept links carry question_id, concept_id, method, evidence, status and taxonomy_version. Semantic candidates additionally carry similarity scores; these are not calibrated probabilities.

Use manifest.json, resources.json, paper-inventory.json and mapping-summary.json for current statistics. Never infer accuracy from coverage. Mains descriptive questions have no MCQ answer key.

## Extended metadata
`origin_kind`, `collection_id`, `provider_question_id`, `rights`, `exam`, `language`, `booklet_series` distinguish official and authorized third-party collections. `facets` supports difficulty, cognitive skill, question format, knowledge type, places, entities, keywords, syllabus references and concept IDs. `tag_assignments` records per-tag evidence and review state. See docs/TAGGING_AND_COLLECTIONS.md. Legacy rows remain valid without these optional fields.
