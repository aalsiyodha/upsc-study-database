# Permanent stable dataset consumer contract

The stable publication entry point is **.github/workflows/stable-release.yml**. The
public build provenance identity is always **.github/workflows/build-release.yml**,
irrespective of release number or type. Internal experimental workflows do not publish
GitHub releases or dispatch consumer events.

## Maintainer procedure

1. For a normal build, run Build Study Lab candidate dataset on main. For an internal
   correction, migration or enrichment, its main-branch workflow must upload a
   `stable-input-candidate` artifact containing the five core payloads and manifest
   (candidate status), optionally revision-bound explanations.jsonl and
   eligibility-audit.json. Run the canonical build workflow on the exact same main
   revision with its successful internal run ID. It verifies provenance and the
   candidate contract and emits `c002-consumer-candidate`. Never rewrite a candidate
   revision to pretend it was generated at another commit.
2. Record revision- and canonical-run-specific redistribution approval in tracked
   rights-reviews/*.json and add the exact version heading to CHANGELOG.md.
3. Run Stable dataset release on main with canonical build run ID, new semantic tag,
   schema version and rights review path. First use publish=false for validation;
   use publish=true only after approval. Breaking changes require the existing
   explicit major-version migration gate. No old tag is rewritten.
4. The sole publisher validates predecessor, hashes, IDs, schema, rights, candidate
   and final draft download byte-for-byte before exposing the stable release.
   A successful publication sends repository_dispatch event
   `study-database-stable-release` with tag and dataset revision via the upstream
   STUDY_LAB_DISPATCH_TOKEN secret. Failed notification leaves the stable release
   valid; Study Lab's hourly fallback remains active. Never log credentials.

## Consumer procedure

Discover the latest non-draft, non-prerelease release via GitHub releases/latest.
Require distribution_status=stable; tag matches dataset_version; verify every
manifest resource byte length and SHA-256, schema compatibility, stable IDs and
predecessor chain. Check build_run_id refers to a successful completed canonical
build on main at dataset_revision; release_revision matches the tag commit and
dataset_revision is equal to or an ancestor of that commit. Validate optional
resources independently and stage atomically before promotion. Treat notifications
as hints, not as trust evidence. Poll as a fallback; do not downgrade or mutate
historical attempt snapshots.

Historical v1.2.0 is an immutable exception: eligibility-v120.yml at its actual
build/release revision. No future release requires a version-specific allowlist.

The explanation library cannot silently disappear: unchanged GS text/options/answer
can retain the validated prior explanations; changed GS core requires a matching
candidate explanation asset. Eligibility audit is release-specific, not carried
forward as fresh evidence. Related indexes are optional and never blindly rebound.
Retain previous third-party notices. Internal candidates are not public releases.

Historical version-specific publishers are retired; their original source and runs
remain in Git history. This contract does not grant third-party redistribution rights.
