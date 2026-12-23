# MetalCore CI Quality Gates — Design

Date: 2026-12-23
Status: implementation authorized by the project owner as part of the standing instruction to autonomously prepare MetalCore development infrastructure.

## Intent
Reduce manual work and catch broken mod resources before a JAR is handed to the owner. The repository remains private; CI artifacts are build outputs, not public releases.

## Goals
- Keep the existing Forge 1.20.1 / Forge 47.2.0 / Java 17 / Gradle 8.1.1 target unchanged.
- Validate the packaged JAR after the real Gradle build.
- Catch malformed JSON, duplicate ZIP entries, missing required classes/resources, missing model textures, duplicate item registry IDs, and missing/mismatched en_us/ru_ru translation keys.
- Run the same checks for pull requests and main-branch pushes.
- Publish a downloadable CI artifact only for push/manual builds, with a SHA-256 checksum.
- Let Dependabot propose dependency and GitHub Actions updates as reviewable PRs; never auto-merge them.

## Non-goals
- No automatic merge to main.
- No public GitHub releases or public distribution.
- No automatic deployment to Minecraft.
- No claim that a passing CI build proves the game launches or behaves correctly.
- No changes to mod gameplay, registrations, textures, or dependencies.

## Approaches considered
1. Keep build-only CI: lowest maintenance, but catches only Gradle failures.
2. Add a repository-specific Python validator and CI integration: catches concrete packaging/resource defects without adding runtime dependencies. **Selected** because the project is small, checks can be deterministic, and the same validator can evolve with the resource catalogue.
3. Add a large third-party validation framework: more setup and dependency surface than the current project justifies.

## Design
- Add `scripts/validate_mod.py`, using only Python's standard library. It inspects the built JAR and source item registrations.
- Add `tests/test_validate_mod.py` using unittest and temporary fixture JARs.
- CI runs Gradle build, then validator, then writes a SHA-256 checksum and uploads JAR + checksum for push/manual events only.
- Add Dependabot weekly update PRs for Gradle and GitHub Actions.
- Keep CI permissions read-only and preserve PR review as the merge gate.

## Acceptance criteria
- Tests demonstrate the validator rejects each targeted defect and accepts a valid fixture.
- CI runs the validator after Gradle build and fails on validation errors.
- CI artifacts contain the JAR and checksum for push/manual builds, but PR builds do not upload distributables.
- Dependabot configuration is valid and requests weekly PRs.
- The PR remains open until its actual GitHub Actions check is observed passing.
