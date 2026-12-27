# Mineral Catalogue Extraction Implementation Plan

> **For agentic workers:** Implement this plan task-by-task with test-first development. Steps use checkbox syntax.

**Goal:** Move the 24 natural mineral-dust IDs and display names into a versioned JSON source without changing any generated game resources or gameplay behavior.

**Architecture:** A small standard-library JSON loader validates the authored roster and returns the same row data that `make_catalog()` currently reads from `MINERAL_ROWS`. The existing Python generator remains the sole owner of derived generation policy and all output generation.

**Tech Stack:** Python 3.12, `json`, `pathlib`, `unittest`; Minecraft 1.20.1 / Forge 47.2.0 / Java 17.

**Spec:** `docs/superpowers/specs/2026-12-27-mineral-catalogue-pilot-design.md`

## Global Constraints

- Preserve all existing mineral IDs and their order.
- Preserve existing Forge registry IDs, generated resource paths, recipe IDs, localization keys, world-generation parameters, loot behavior and textures.
- Do not modify metals, crystals, alloys, enchantments, Java registration, save formats or gameplay.
- `build/generated/**` remains disposable output; do not hand-edit it.
- Keep the change on `refactor/arcon-mineral-catalogue-pilot`; PR remains draft and unmerged.

## Review Focus

- Unsupported schema version must fail with a clear error naming the source file.
- Duplicate IDs must fail before resource generation.
- Missing, blank or non-string names/IDs must fail validation.
- Unknown fields must fail validation rather than be silently ignored.
- Cosmetic name changes must not alter any non-localization generated output or `GeneratedCatalog.java`.

---

### Task 1: Extract the natural mineral roster

**Files:**
- Create: `src/main/resources/data/metalcore/catalog/mineral_dusts.json`
- Modify: `scripts/generate_catalog.py`
- Create: `tests/test_mineral_catalogue_source.py`
- Reference: `tests/test_catalogue.py`

**Interfaces:**
- Add `load_mineral_catalogue(path: Path = MINERAL_CATALOGUE_FILE) -> list[dict[str, str]]` in `scripts/generate_catalog.py`.
- The loader returns ordered records with exactly `id`, `ru`, and `en` string fields.
- `make_catalog()` uses the loader; all derived mineral properties continue to be computed by the existing formula and constants.

- [x] **Step 1: Write failing tests**

Add tests for the exact 24-entry roster/order, schema version 1, exact entry keys, loader output, malformed schema, duplicate IDs, blank fields and unknown fields.

Add a regression test that generates resources for the current catalogue, changes only the 24 mineral `ru`/`en` display strings, regenerates resources and confirms every generated file except the two language files and `data/metalcore/catalog/resources.json` is byte-identical. Generate `GeneratedCatalog.java` for both catalogues and assert it is byte-identical.

- [x] **Step 2: Run the new tests and confirm RED**

Run: `python -m unittest tests.test_mineral_catalogue_source -v`
Expected: fail because the authored JSON source and loader do not exist yet; no unrelated import or syntax error.

- [x] **Step 3: Add the versioned JSON source and loader**

Create `mineral_dusts.json` with `schema_version: 1`, `catalogue: mineral_dusts`, and the 24 ordered entries. Implement strict shape/type/ID/uniqueness validation. Replace only the `MINERAL_ROWS` read in `make_catalog()` with the loader; preserve the existing property derivation formula unchanged.

- [x] **Step 4: Run focused tests GREEN**

Run: `python -m unittest tests.test_mineral_catalogue_source -v`
Expected: all loader, roster and cosmetic-output-equivalence tests pass.

- [x] **Step 5: Run the complete repository verification**

Run: `python -m unittest discover -s tests -v`
Expected: all existing and new tests pass.

CI must additionally pass catalogue/resource generation, Forge build, packaged-JAR validation and dedicated Forge server startup. Report client/world QA as not performed.

- [x] **Step 6: Commit the isolated implementation**

Commit only the three task files and this plan/design documentation on the feature branch. Do not merge the PR.

## Completion evidence

- Completed 2026-12-27 on `refactor/arcon-mineral-catalogue-pilot`.
- TDD RED: run `52170447041` failed only because the new JSON source and loader were absent.
- TDD GREEN: run `52170592100` passed all 202 Python tests, resource generation, Forge build, packaged-JAR validation and dedicated-server startup; checksum and artifact upload succeeded.
- No Minecraft client/world QA was performed. PR #71 remains draft and unmerged.
