# Stable-ID Alloy Texture Source Map Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [x]`) syntax for tracking.

**Goal:** Replace localized-name-based alloy texture matching with a validated, versioned mapping from the 250 approved archive filenames to the existing stable alloy registry IDs.

**Architecture:** Capture the current 250 mappings once using the existing parser, then store them in `alloy_texture_sources.json`. Normal builds validate that manifest against the pinned archive and current alloy ID roster; they do not parse `spisok.txt` or consult RU/EN names.

**Tech Stack:** Python 3.12, standard-library JSON/ZIP handling, existing Pillow texture validation, GitHub Actions, Forge 1.20.1 / Java 17.

**Spec:** `docs/superpowers/specs/2026-12-28-stable-alloy-texture-map-design.md`

## Global Constraints

- Preserve all 250 current source-file-to-registry-ID assignments exactly.
- Preserve the pinned archive SHA-256 `39e6b62b47172d609e2f9b75c7a9fec78c0c742e40b13cc229e4091bbdaca454`.
- Preserve all texture bytes and generated destinations.
- Do not change alloy IDs, compositions, names, families, colors, tiers, recipes, registrations, or balance.
- Normal builds must not use localized names to identify texture destinations.
- Keep the PR draft and unmerged; do not merge without explicit user approval.
- Distinguish CI/server verification from Minecraft client/world QA.

## Review Focus

- Manifest contains a duplicate source filename: reject rather than silently overwrite.
- Manifest maps two source files to one alloy ID: reject rather than let one texture replace another.
- Manifest contains an unknown or missing registry ID after alloy catalogue changes: fail with a clear error.
- Archive SHA changes while the manifest still declares the old archive: fail before writing textures.
- RU/EN display names change while IDs remain stable: all 250 texture destinations and bytes must remain unchanged.

---

### Task 1: Capture the current mapping exactly

**Files:**
- Create temporarily: `scripts/export_legacy_alloy_texture_map.py`
- Modify temporarily: `.github/workflows/build.yml`

**Interfaces:**
- Consumes: `generate_catalog.make_catalog()` and the current `texture_overlays._build_alloy_mapping(spisok_text, metals, alloys)`.
- Produces: a machine-readable JSON document printed between fixed log markers, containing schema version 1, catalogue name, pinned archive SHA-256, and 250 sorted `{source, alloy_id}` entries.

- [x] Add the temporary exporter that reads the current pinned ZIP, invokes the existing parser, and prints the complete JSON document between `BEGIN_LEGACY_ALLOY_TEXTURE_MAP` and `END_LEGACY_ALLOY_TEXTURE_MAP`.
- [x] Add a temporary CI step to run the exporter after catalogue generation.
- [x] Open a draft PR to trigger CI; retrieve the exporter output from the completed workflow job log.
- [x] Verify exactly 250 entries, source filenames 001–250, 250 unique registry IDs, and exact coverage of the current 250 alloy IDs.
- [x] Commit the resulting JSON as `src/main/resources/data/metalcore/catalog/alloy_texture_sources.json`.
- [x] Remove the temporary exporter and temporary workflow step.

### Task 2: Specify and test strict manifest loading

**Files:**
- Modify: `scripts/texture_overlays.py`
- Modify: `tests/test_texture_overlays.py`
- Create: `tests/test_alloy_texture_source_catalogue.py`

**Interfaces:**
- Produces: `load_alloy_texture_source_map(path: Path | None, alloys: list[dict]) -> dict[str, str]`.
- The returned dictionary maps archive filename to stable alloy registry ID.

- [x] Test successful loading of the 250-entry manifest and exact coverage of the current alloy IDs.
- [x] Test rejection of wrong schema/root fields, duplicate filenames, duplicate alloy IDs, missing/extra filenames, unknown IDs, and archive-hash mismatch.
- [x] Run the focused tests and confirm they fail because the loader does not yet exist.

### Task 3: Switch texture overlays to stable IDs

**Files:**
- Modify: `scripts/texture_overlays.py`
- Modify: `tests/test_texture_overlays.py`

**Interfaces:**
- `apply_texture_overlays(..., metals, alloys)` keeps its existing public signature.
- Normal generation reads `alloy_texture_sources.json`; `spisok.txt` is retained only as a required archive entry/provenance record and is not parsed.

- [x] Add a test that changes every metal and alloy RU/EN display name while preserving IDs and compositions, then verifies overlay generation still succeeds and produces the same 250 registry destinations.
- [x] Run the focused test and confirm it fails under the current localized-name parser.
- [x] Implement the strict manifest loader and replace runtime parsing with the manifest mapping.
- [x] Keep exact archive roster checks and byte-for-byte PNG validation/writes unchanged.
- [x] Run the focused tests and confirm they pass.

### Task 4: Full regression and final review

**Files:**
- Modify: `docs/architecture/arcon-metal-dependency-audit.md` only if a current branch copy exists and the note can be updated without changing historical audit meaning.
- Modify: `docs/architecture/arcon-metal-catalogue.md` only if the existing documentation needs a short reference to the separate texture-source manifest.

- [x] Run `python -m unittest discover -s tests -v`.
- [x] Run `python scripts/generate_catalog.py`.
- [x] Run `gradle --no-daemon build`.
- [x] Run `python scripts/validate_mod.py build/libs/Arcon-0.5.9.jar`.
- [x] Verify CI's dedicated Forge server reaches `Done`, checksum generation succeeds, and the artifact uploads.
- [x] Review the complete branch diff for any unintended changes to IDs, recipes, alloy definitions, archive bytes, or generated texture destinations.
- [x] Keep the PR draft and unmerged. Report CI evidence and state clearly that Minecraft client/world QA has not been performed.

## Completion Contract

This block is complete only when the exact legacy mapping has been captured, strict manifest validation is implemented, localization-only edits no longer affect mapping, the full CI workflow passes on the final head, and the final branch review finds no Critical or Important issues. Minecraft client/world testing remains a separate verification step.


## Execution Record

- Implemented in draft PR [#86](https://github.com/moonlord4212-del/MetalCoreV1/pull/86), branch `refactor/arcon-stable-alloy-texture-map`, based on PR #84. It remains open/draft/unmerged.
- The one-time legacy exporter ran against the pinned archive and existing parser. Its output was validated at 250 ordered source filenames, 250 unique alloy registry IDs, and exact current catalogue coverage before being committed as the manifest. The temporary exporter and temporary CI step were removed.
- Code head `6efe953283f1554d8f1829c98e9fe8c422df210c` passed workflow run [#52263809570](https://github.com/moonlord4212-del/MetalCoreV1/actions/runs/52263809570), run #890: Python tests, resource generation, Gradle setup, Forge build, packaged-JAR validation, dedicated Forge server reaching `Done`, SHA-256 generation, artifact upload, and cleanup.
- Artifact ID `18037661566`, ZIP size 2,466,573 bytes, ZIP SHA-256 `fcca67e11009bf480ff41cea8437f0909d9f9aa034bc6d107bf292d060557605`. The downloaded artifact was inspected: its JAR checksum file and independently computed JAR SHA-256 both equal `112e098e14a5c80f0c3ef38f1872c6dce7697a4e35fd75866e698ebfa2f519a4`.
- Manual whole-branch review found no Critical or Important issue. No independent reviewer was available in this session.
- Minecraft client/world QA has not been performed. The remaining gameplay check is to load the pack in Minecraft and visually confirm the alloy item and plate textures resolve to the intended alloys.
- A documentation-only progress update to this plan follows the verified code head; its own CI result is tracked on the PR and in Engineering Home.
