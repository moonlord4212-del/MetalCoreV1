# MetalCore CI Quality Gates Implementation Plan

> **For agentic workers:** Implement each task in order. Steps use checkbox syntax for tracking.

**Goal:** Add deterministic package/resource validation to MetalCore CI and make build artifacts easier to verify.

**Architecture:** A standard-library Python validator inspects the built JAR and registered item IDs; unittest covers the validator; GitHub Actions runs it after Gradle.

**Tech Stack:** Python 3 standard library, unittest, GitHub Actions, Gradle 8.1.1.

**Spec:** `docs/superpowers/specs/2026-12-23-metalcore-ci-quality-gates-design.md`

## Global Constraints
- Minecraft 1.20.1, Forge 47.2.0, Java 17, Gradle 8.1.1.
- Keep mod ID `metalcore` and package `com.metalcore`.
- Do not add runtime or build dependencies.
- Do not modify gameplay code or publish publicly.
- PR checks must not upload distributable artifacts.
- Never auto-merge or enable scheduled routines without owner approval.

## Review Focus
- Malformed JSON inside the JAR must fail with a useful path.
- Duplicate ZIP entries must fail rather than silently selecting one.
- Item model texture references must resolve to packaged PNG files.
- Registered item IDs must be unique and have matching model and locale keys.
- en_us and ru_ru key sets must match exactly.
- Missing core mod classes or metadata must fail validation.

---

### Task 1: Validator tests and implementation

**Files:**
- Create: `tests/test_validate_mod.py`
- Create: `scripts/validate_mod.py`

**Interfaces:**
- CLI: `python scripts/validate_mod.py <jar-path> --source-root src/main`
- Exit code 0 on success; non-zero with actionable diagnostics on failure.
- Validator checks JAR structure, JSON syntax, item registration uniqueness, model texture existence, required classes/metadata, and locale parity.

- [x] Write unittest cases using temporary source trees and fixture JARs for a valid package and each defect listed in Review Focus.
- [x] Run tests and confirm they fail because the validator module/entry point does not exist.
- [x] Implement the minimal standard-library validator.
- [x] Run `python -m unittest discover -s tests -v`; all 9 tests pass locally and in CI.
- [x] Run validator against the existing downloaded baseline JAR; it passes.

### Task 2: CI integration and checksums

**Files:**
- Modify: `.github/workflows/build.yml`

- [x] Add Python setup.
- [x] Run unit tests, Gradle build, then `python scripts/validate_mod.py build/libs/MetalCore-0.1.0.jar --source-root src/main`.
- [x] Generate `MetalCore-0.1.0.jar.sha256` using `sha256sum`.
- [x] Upload JAR and checksum only for push/manual events; keep PR artifacts disabled.
- [x] Keep permissions read-only and existing concurrency behavior.
- [x] Validate YAML syntax and inspect the resulting workflow diff.

### Task 3: CI verification and handoff

- [x] Open PR #2 from `automation/quality-gates` to `main`.
- [x] Observe the actual PR workflow run and inspect all job steps; run #8 succeeded.
- [ ] Re-run CI after final documentation-only scope adjustment.
- [ ] Merge only after the latest PR check succeeds.
- [ ] Report exact files, branch/PR, CI evidence, artifact behavior, and the separate requirement for an in-game Minecraft test.
