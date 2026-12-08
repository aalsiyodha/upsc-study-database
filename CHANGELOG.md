# Dataset changelog

## Unreleased
- Introduce durable versioned release infrastructure; no stable dataset published yet.

Each release requires a version-specific changelog with additions, corrections, ID redirects, compatibility and known limitations.

- Add optional identifier registry, correction records, relationship vocabulary and synchronized Prelims GS related-question index to stable release preparation; core contract unchanged.

## v1.0.1
- Packaging-only correction using the same approved dataset build and unchanged core payloads.
- Add explicit release_revision (resolved tag commit) distinct from dataset_revision (validated build commit).
- Validate every declared optional resource before publication and verify draft downloads against local assets.
- No schema major change or question ID changes. Related-question index remains optional; stale source hashes are not bypassed.
- Consumers must verify the separate release and dataset revisions; legacy consumers equating them require an integration update.

## v1.0.0
- Planned initial stable six-file contract, schema 1.0.0; additive optional rendering metadata and markup audit.
- Preserve IDs, source wording and original answers; review external references before standalone practice. Candidate mappings and unresolved source layout are not independently verified.
- Publication requires successful main build and revision-specific source rights approval.
