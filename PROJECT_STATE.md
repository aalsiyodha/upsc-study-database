# Project state
Last documented: 2026-12-06

## Purpose
Build a reusable provenance-first UPSC previous-year-question database; a separate future UPSC Study Lab will consume it for personal test generation and study tracking.

## Verified repository baseline
- README, data/sources.json, data/coverage.json and schema/question.schema.json exist.
- Coverage reports 2,839 imported records, 9 incomplete rejected, 0 officially verified.
- CSAT 2011–2025; GS I 2011–2026 plus sparse older records. Several year counts are below or above expected paper totals. Counts are not proof of completeness or uniqueness.
- Mains and optionals explicitly not imported in coverage. CAPF Paper I not represented in current schema or coverage.
- UPSC official catalog pending; TestBook and Atlas rights review pending; SearchUPSC code-only MIT.
- No verified deployment or working LMS claimed here.

## Decisions
Dataset first; minimal personal test-based LMS later. Prelims, mains, all optionals and CAPF Paper I acquisition are priorities. Preserve source provenance and original text; keep answer verification and topic mapping separate. Do not assume MIT code licenses cover content.

## Resume
Read AGENTS.md, ARCHITECTURE.md, EXPERIMENTS.md and NEXT_STEPS.md, then inspect live branch and coverage before changing anything. Update this snapshot after material changes.
