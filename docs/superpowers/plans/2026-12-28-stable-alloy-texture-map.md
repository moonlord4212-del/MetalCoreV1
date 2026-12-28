# Stable-ID Alloy Texture Source Map Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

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

- [ ] Add the temporary exporter that reads the current pinned ZIP, invokes the existing parser, and prints the complete JSON document between `BEGIN_LEGACY_ALLOY_TEXTURE_MAP` and `END_LEGACY_ALLOY_TEXTURE_MAP`.
- [ ] Add a temporary CI step to run the exporter after catalogue generation.
- [ ] Open a draft PR to trigger CI; retrieve the exporter output from the completed workflow job log.
- [ ] Verify exactly 250 entries, source filenames 001–250, 250 unique registry IDs, and exact coverage of the current 250 alloy IDs.
- [ ] Commit the resulting JSON as `src/main/resources/data/metalcore/catalog/alloy_texture_sources.json`.
- [ ] Remove the temporary exporter and temporary workflow step.

### Task 2: Specify and test strict manifest loading

**Files:**
- Modify: `scripts/texture_overlays.py`
- Modify: `tests/test_texture_overlays.py`
- Create: `tests/test_alloy_texture_source_catalogue.py`

**Interfaces:**
- Produces: `load_alloy_texture_source_map(path: Path | None, alloys: list[dict]) -> dict[str, str]`.
- The returned dictionary maps archive filename to stable alloy registry ID.

- [ ] Test successful loading of the 250-entry manifest and exact coverage of the current alloy IDs.
- [ ] Test rejection of wrong schema/root fields, duplicate filenames, duplicate alloy IDs, missing/extra filenames, unknown IDs, and archive-hash mismatch.
- [ ] Run the focused tests and confirm they fail because the loader does not yet exist.

### Task 3: Switch texture overlays to stable IDs

**Files:**
- Modify: `scripts/texture_overlays.py`
- Modify: `tests/test_texture_overlays.py`

**Interfaces:**
- `apply_texture_overlays(..., metals, alloys)` keeps its existing public signature.
- Normal generation reads `alloy_texture_sources.json`; `spisok.txt` is retained only as a required archive entry/provenance record and is not parsed.

- [ ] Add a test that changes every metal and alloy RU/EN display name while preserving IDs and compositions, then verifies overlay generation still succeeds and produces the same 250 registry destinations.
- [ ] Run the focused test and confirm it fails under the current localized-name parser.
- [ ] Implement the strict manifest loader and replace runtime parsing with the manifest mapping.
- [ ] Keep exact archive roster checks and byte-for-byte PNG validation/writes unchanged.
- [ ] Run the focused tests and confirm they pass.

### Task 4: Full regression and final review

**Files:**
- Modify: `docs/architecture/arcon-metal-dependency-audit.md` only if a current branch copy exists and the note can be updated without changing historical audit meaning.
- Modify: `docs/architecture/arcon-metal-catalogue.md` only if the existing documentation needs a short reference to the separate texture-source manifest.

- [ ] Run `python -m unittest discover -s tests -v`.
- [ ] Run `python scripts/generate_catalog.py`.
- [ ] Run `gradle --no-daemon build`.
- [ ] Run `python scripts/validate_mod.py build/libs/Arcon-0.5.9.jar`.
- [ ] Verify CI's dedicated Forge server reaches `Done`, checksum generation succeeds, and the artifact uploads.
- [ ] Review the complete branch diff for any unintended changes to IDs, recipes, alloy definitions, archive bytes, or generated texture destinations.
- [ ] Keep the PR draft and unmerged. Report CI evidence and state clearly that Minecraft client/world QA has not been performed.

## Completion Contract

This block is complete only when the exact legacy mapping has been captured, strict manifest validation is implemented, localization-only edits no longer affect mapping, the full CI workflow passes on the final head, and the final branch review finds no Critical or Important issues. Minecraft client/world testing remains a separate verification step.
