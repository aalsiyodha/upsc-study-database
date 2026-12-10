# Dataset release policy

Stable dataset versions are published through versioned GitHub Releases, never through expiring Actions artifacts. Experimental builds stay in Actions; release candidates use pre-releases. ConceptMap™ branding remains versionless.

A stable release requires a successful standard build from main, structural validation, source-specific redistribution clearance and explicit maintainer approval. Stable describes the distribution contract, not a claim of perfect mapping or official answer accuracy. Never publish restricted CAPF or other uncleared content.

The synchronized six-file package remains unchanged in shape. The release manifest adds dataset_version, schema_version, dataset_revision, compatibility (previous release, breaking flag and changes), and SHA-256/byte counts for all five payloads. Publish CHANGELOG.md separately with the package. Preserve IDs, redirects, prior releases and historical answer snapshots. Do not overwrite existing release assets. Breaking changes require a new major schema version and documented migration; additive compatible improvements use minor versions, corrections use patch versions. Initial release may have no predecessor. Consumers pin exact versions and verify all files before atomically switching; never fall back to experimental builds automatically.

Use the manually approved stable-release workflow with a successful main build run ID and dataset tag. The workflow must reject mismatched revisions, invalid checksums, missing files, unapproved rights and existing tags. Before publishing, compare the previous stable package for removed IDs, redirected concepts, core-field changes and contract compatibility; document changes explicitly. Until the first approved release exists, the Releases page is not a production download source. See INTEGRATION.md for candidate fallback.

## Optional stable-release resources (schema 1)
The core six-file interface and manifest.resources remain unchanged. Discover additive assets in manifest.optional_resources (each contains SHA-256, bytes, dataset_revision and schema_version). Verify before use; older consumers may ignore this section.
- identifiers.json: exam IDs, canonical subject scope IDs and paper type IDs derived from existing hierarchy scopes; paper instance IDs are unchanged. Scope is the paper/syllabus subject, not a classification of every GS question. Source labels are aliases, not identity keys.
- corrections.json: predecessor revision and changed question IDs/fields, additions, removals and concept redirects. Old values remain in the previous immutable release. Initial release has no predecessor.
- relationship-types.json: meanings and direction of recognized relationship types; unknown observed types are explicitly listed and must not be inferred. Candidate relationships are not verified equivalence or prerequisites.
- question-relationships.json: optional candidate Prelims GS retrieval index, revision- and corpus-hash-bound to the six-file package; retains scores, canonical shared concepts and model provenance. No CAPF, no claim of all-paper coverage. Scores are uncalibrated. Existing mapping methods remain available in question-mappings.jsonl.


## Downstream release notification
After approved stable publication succeeds, the release workflow sends a `study-database-stable-release` repository_dispatch event to Study Lab. This is an optional notification, not a dependency of the release contract. Configure `STUDY_LAB_DISPATCH_TOKEN` in this repository's Actions secrets with a fine-grained token restricted to the Study Lab repository and Contents: write. Never commit credentials. Missing or failed notification logs a warning without invalidating a published release; Study Lab independently checks the stable Releases API weekly (Sunday) and on manual dispatch. No notifications for candidates, drafts or validation-only runs. Other consumers may continue independent polling or configure their own notifications.

## Public output approval
PUBLICATION_POLICY.md governs future intellectual property. Publish only explicitly approved public outputs and their designated licence. A stable release approval must cover the precise assets, including optional resources; never add reserved engine source, advanced overlays or private diagnostics to a public build or release. Private engine separation is pending; no new proprietary development on public branches.

## Rights evidence gate
Before approved publication, retain the exact applicable licence version and SHA-256, asset rights notices, contributor grants, source clearance and maintainer approval with the release records, following RIGHTS_RECORDS.md. Do not publish uncleared assets. This is a mandatory review policy; automated enforcement of this new evidence gate is not yet implemented.


## Eligibility policy
See [ELIGIBILITY.md](ELIGIBILITY.md). Revalidate eligibility after source corrections in every candidate build. The dedicated v1.2.0 main migration workflow validates the immutable predecessor and preserves content and licence bytes before publication; its optional eligibility-audit.json is an approved public metadata report.

## Governing standard
[USDS v1.0](USDS.md) is normative for future releases. Canonical main-build provenance and sole stable base publication are required; separately pinned non-latest companions are allowed. Existing historical releases are immutable. USDS gate automation is phased; do not claim a gate passed without evidence.

## Mandatory integrated explanations (future stable releases)
GS and CSAT explanation resources are mandatory assets of every future stable release, under the same tag and revision, discovered in `manifest.optional_resources` without breaking the six-file interface. Do not issue a separate explanation add-on as a substitute. Before candidate approval, reconcile the latest reviewed adjudications and source corrections, validate ID/content bindings, official/editorial separation, rights, coverage and predecessor non-regression, and record exact status counts. A missing mandatory asset or unexplained regression blocks publication; documented ambiguity is allowed with truthful status. The canonical build and sole stable publisher must enforce this rule; automation is pending until implemented and tested. Retain historical companions unchanged.
