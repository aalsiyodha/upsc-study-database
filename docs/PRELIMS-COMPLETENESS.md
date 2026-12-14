# Prelims completeness and fidelity — next stable candidate

Scope: GS I and CSAT, 2013–2026, nominally 100 and 80 questions respectively per year. Inventory counts are not verified booklet counts. Stable predecessor v1.2.0 remains immutable.

Priority raw-source deficits: 2014 GS (96), 2013 CSAT (79), 2019 CSAT (79), 2024 CSAT (76), 2026 CSAT (no records). Investigate excess GS records and same-content duplicates across all years, including apparent full-count papers.

Reconcile one explicitly identified official booklet per paper. Use independent PYQ indexes as discovery aids only; confirm stems, options, passages, diagrams and deleted-question status against primary evidence. Record booklet series, question number, source URL/hash and review status in reconciliation evidence. Do not invent missing content or infer keys by booklet position across different series. Preserve established canonical IDs; review duplicates before any consolidation and retain explicit redirects or historical identity records. Deleted questions remain accessible with appropriate scoring treatment. Preserve rights and provenance.

Before stable publication: demonstrate 28-paper booklet reconciliation, explain all exceptions, integrate corrected records into canonical main build, reconcile mappings and explanation resources, verify predecessor non-regression and rights clearance, then use the existing approved stable publisher. Do not label the inventory itself a completeness certificate.

Run the inventory locally with python scripts/audit_prelims_completeness.py; the new workflow uses the proposed database-local Windows runner. No hosted compute is requested by this workflow.
