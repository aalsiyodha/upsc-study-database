# Architecture
Status: baseline contract inspected; future components below are proposals, not implemented claims.

## Database
Canonical JSON using schema/question.schema.json; source registry data/sources.json; coverage data/coverage.json. Existing question fields include id, year, paper, text, source, verification, options, answer status, marks and topics.
Proposed flow: official paper catalog + permitted upstream structured data -> immutable source snapshots/checksums -> parse/normalize -> deduplicate with paper identity and original numbering -> verify against official papers/keys -> publish validated JSON and optional JSONL/CSV.
Keep raw candidate content and verified releases distinct. Track source revisions, source rights and rejection reasons. Preserve booklet series, language, optional subject and paper number; extend schema where missing. Add exam identity and CAPF Paper I support without breaking existing IDs. Retain original wording, diagrams and options. No unofficial key may be presented as official.

## Mapping
Use versioned UPSC syllabus taxonomy with many-to-many question links, provenance, confidence and review state. Reuse existing reliable mappings when rights permit; prefer deterministic rules and lightweight models where useful. Do not overwrite source text.

## Study Lab (future separate application)
Minimal mobile-friendly test generation by year, subject, topic and paper; personal attempts, scoring, negative marking, progress and revision. Google sign-in and a low-cost backend are candidates, not final decisions. No ranking or complex social features for initial release. Keep public dataset independent of private student records.

## Operations
Prefer reproducible acquisition scripts and GitHub Actions with concise progress logs, manifest, validation and release gates. Never silently publish a partial or rights-uncertain corpus as complete. Document actual commands once verified.

## Structured-only audit and licensed collections
Implemented branch-local scripts/structured_acquire.py and reconcile_structured.py; pinned sources and checksums, exact stem/options/context fingerprints, evidence-only correction proposals. Public CI exports aggregate reports only; detailed content remains local. Extended schema separates licensed test series and official PYQs. The permission-gated importer stages under ignored private-imports/ and never auto-publishes. See docs/STRUCTURED_HARDENING.md and docs/TAGGING_AND_COLLECTIONS.md.
