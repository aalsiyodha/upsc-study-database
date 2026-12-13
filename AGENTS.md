# Agent handover instructions
For any contributor or AI assistant working in this repository:
1. Read PROJECT_STATE.md, ARCHITECTURE.md, EXPERIMENTS.md and NEXT_STEPS.md before substantial work.
2. Inspect current branch, actual files, coverage and relevant CI; repository evidence overrides stale notes.
3. Follow user priorities and existing schema; distinguish implemented, planned and independently verified work.
4. At every material milestone, update all affected handover files in the same commit or a follow-up documentation commit. Record date, evidence links, counts, failures, next action and decisions. Keep notes concise and archive bulky logs.
5. Never store secrets or private personal data. Preserve upstream attribution and rights; do not fabricate official verification.
6. Before ending a session, leave a resumable checkpoint, including any pending workflow run IDs and blockers if applicable.
7. New conversations can resume with: Read AGENTS.md and the four handover files, check live repository state, and continue the highest-priority unfinished task.

## Mandatory release gate
Read [RELEASE_POLICY.md](RELEASE_POLICY.md) before changing or distributing any dataset. Every production update must follow the stable release workflow, update the changelog and compatibility metadata, preserve IDs and check the previous release. Never substitute Actions artifacts for stable releases. Keep ConceptMap™ branding versionless.

Preserve the optional stable-release resource contract in INTEGRATION.md. Validate identifier continuity, predecessor corrections, provenance, typed relationships and same-revision retrieval index before publishing. Do not put optional assets into manifest.resources.

## Mandatory intellectual property boundary
Read PUBLICATION_POLICY.md before any development or publication. Keep new proprietary ConceptMap™ work in a separate private repository; never use a public research branch as private storage. Obtain explicit maintainer approval for the exact output and licence before public publication, including artifacts and logs. Until private separation is verified, do not push new reserved work here. Existing public data and prior valid grants remain unaffected.

Preserve original authorship evidence, rights notices and exact release licence versions under RIGHTS_RECORDS.md. No automated enforcement or formal legal notice without explicit maintainer approval.

## Canonical provenance
Follow [the permanent stable release contract](docs/STABLE-RELEASE-CONTRACT.md). Internal workflows must only produce candidate artifacts; build-release.yml is the permanent provenance identity and stable-release.yml is the sole publisher. Do not add version-specific publishers or notifications. Run release contract tests before merge.

## Governing standard
[USDS v1.0](USDS.md) governs all database changes, reviews and publication. Apply its release gates and disclose incomplete implementation. Follow the rights and private-IP policies as well. Do not publish a stable update until the maintainer approves the exact candidate.

## Mandatory explanation release checklist
For every request to generate a new stable release, follow the USDS-06/07 integrated explanation amendment: reconcile latest approved GS/CSAT explanations and adjudications, include them in the same stable tag, validate bindings and coverage against the predecessor, and block approval if mandatory assets are missing or stale. Never treat a separate companion as completion. Disclose implementation gaps; do not claim automation or semantic verification without evidence.
