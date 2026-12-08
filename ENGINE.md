# ConceptMap™ — UPSC Study Database mapping engine

ConceptMap™ is the descriptive name for the existing general-purpose offline mapping and cross-reference pipeline. It is not a new model, separate service, adaptive learning engine or independently certified classifier.

## Pipeline
Source reconciliation and preserved IDs → syllabus hierarchy and aliases → lexical retrieval and subject/paper-constrained semantic ranking → conservative candidate selection → canonical redirects → question/concept links and cross-reference indexes → structural validation and versioned export.

Implementation: scripts/map_concepts.py, scripts/semantic_map.py, scripts/b004_map.py, scripts/b004_semantic.py, scripts/b004_synonyms.py, scripts/build_relationships.py, scripts/b004_hierarchy.py, scripts/b004_interop.py and scripts/c002_exports.py. RC2 co-occurrence proposals are generated separately by scripts/rc2_hardening.py.

## Verified snapshot — 2026-12-07
Main build [47818559014](https://github.com/aalsiyodha/upsc-study-database/actions/runs/47818559014), commit `564169ae192dfc1b2e26872cb0f77d03e5310d6b`, 41/41 steps passed. 35,756 records, 1,296 papers, 7,605 concepts, 38,526 associations; 27,504 mapped records (76.9%), 25,969 microtopic mapped (72.6%), 17 explicit graph edges. [RC2 overlays](https://github.com/aalsiyodha/upsc-study-database/actions/runs/47816901621): 650 unreviewed co-occurrence proposals and 674 structurally aligned Hindi GS candidates (41.0% of 1,643). These overlays are not included in the six-file package.

Coverage is not accuracy. The small authored challenge (30 positives, two negatives) yielded semantic top-1 9/30 and hybrid top-5 21/30; no independent gold or learning effectiveness claim. Co-occurrence is not equivalence or prerequisite. Use source rights and review safeguards.

ConceptMap™ is application-independent; personal learning, private pedagogy, adaptive recommendations and commercial entitlements belong in downstream products. See [integration](INTEGRATION.md), [taxonomy](TAXONOMY.md) and [license](LICENSE.md).

ConceptMap™ is the project’s descriptive engine branding; the ™ symbol does not indicate registered trademark status.

## Future development and publication
ConceptMap™ branding remains versionless. Future proprietary implementation and advanced resources are reserved and must be developed privately unless expressly approved for public distribution. Existing public code remains accessible; separation is pending. See PUBLICATION_POLICY.md.

## Public engine reuse
The designated public basic engine scripts are [map_concepts.py](scripts/map_concepts.py), [semantic_map.py](scripts/semantic_map.py), [build_relationships.py](scripts/build_relationships.py) and supporting [build_release.py](scripts/build_release.py). See LICENSE.md for their explicit community reuse grant. They are offline pipeline components, not a packaged SDK; semantic components require their Python/model dependencies and the appropriate input files. The six-file export can be consumed without running the mapping pipeline. Advanced access inquiries: [contact the maintainer](https://github.com/aalsiyodha/upsc-study-database/issues/new?title=ConceptMap%20Advanced%20access%20enquiry); no access is automatic.
