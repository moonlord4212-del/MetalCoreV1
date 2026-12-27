# Shared Catalogue Validation Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [x]`) syntax for tracking.

**Goal:** Extract duplicated mineral/crystal JSON validation into a small reusable module while preserving family-specific rules and every generated game value.

**Architecture:** `scripts/catalogue_validation.py` owns common JSON-document, record-shape, stable-ID, and ore-property validation. `scripts/generate_catalog.py` keeps the mineral and crystal loaders, which supply their own schema versions and ordered field lists and retain the crystal-only world check.

**Tech Stack:** Python 3.12, standard library, unittest, existing Forge 1.20.1 / Java 17 build pipeline.

**Spec:** `docs/superpowers/specs/2026-12-28-shared-catalogue-validation-design.md`

## Global Constraints

- Do not change mineral schema version 2 or crystal schema version 1.
- Do not change any catalogue ID, display name, color, world-generation value, tool tier, hardness, resistance, recipe, asset, Java registration, save format, or gameplay behavior.
- Keep mineral and crystal schemas distinct; only crystal records validate `world` against `WORLD`.
- Preserve ordered output dictionaries using each family's ordered field tuple.
- Use only Python standard-library validation helpers; add no dependency.
- Keep PR draft/open/unmerged; never merge without explicit user approval.

## Review Focus

- JSON root with boolean schema version: reject it rather than treating `true` as integer 1.
- Entry with boolean attempts/rarity: reject it rather than treating booleans as integers.
- NaN, positive/negative infinity, zero and negative hardness/resistance: reject all.
- Crystal with unknown world: reject in the crystal loader; mineral records must not acquire a world requirement.
- Reordered entries: keep each record's properties tied to its stable ID and preserve current output field order.

---

### Task 1: Specify the shared validation API with failing tests

**Files:**
- Create: `tests/test_catalogue_validation.py`
- Test against: `scripts/catalogue_validation.py` (intentionally absent in the RED commit)

**Interfaces:**
- Produces: `load_catalogue_entries(path, catalogue_name, schema_version) -> list[dict]`
- Produces: `validate_catalogue_entry(entry, path, catalogue_name, index, required_fields, string_fields, seen_ids) -> str`
- Produces: `validate_ore_properties(entry, path, catalogue_name, ident) -> None`

- [x] **Step 1: Write tests for valid document loading and exact root validation.** Include a valid schema-v1 fixture; assert entries are returned unchanged. Assert invalid root type, missing/extra root keys, boolean/wrong schema version, wrong catalogue name, and non-list entries raise `ValueError`.
- [x] **Step 2: Run the new test module to verify RED.**

Run: `python -m unittest discover -s tests -p 'test_catalogue_validation.py' -v`

Expected: import failure because `catalogue_validation.py` does not yet exist.

- [x] **Step 3: Add tests for record shape and identity.** Assert non-object records, missing/extra fields, blank required strings, malformed stable IDs, and duplicate IDs raise `ValueError`; valid records return their ID.
- [x] **Step 4: Add tests for common ore properties.** Assert invalid hex colors, unsupported tool tiers, boolean/zero attempts and rarity, and boolean/string/non-finite/non-positive hardness/resistance raise `ValueError`; valid values are accepted.
- [x] **Step 5: Commit the tests only.**

```bash
git add tests/test_catalogue_validation.py
git commit -m "test: specify shared catalogue validation helpers"
```

### Task 2: Implement shared validation and connect both family loaders

**Files:**
- Create: `scripts/catalogue_validation.py`
- Modify: `scripts/generate_catalog.py`
- Test: `tests/test_catalogue_validation.py`
- Regression tests: `tests/test_mineral_catalogue_source.py`, `tests/test_mineral_catalogue_property_validation.py`, `tests/test_crystal_catalogue_source.py`

**Interfaces:**
- Consumes: the three function signatures produced by Task 1.
- Produces: mineral and crystal loaders using shared helpers while retaining their public signatures and returned record shapes.

- [x] **Step 1: Implement the three shared functions with the exact tested signatures.** Preserve descriptive `ValueError` messages including catalogue name and path. `load_catalogue_entries` validates root fields `schema_version`, `catalogue`, `entries`, checks schema version with exact integer type, and returns the original entry list. `validate_catalogue_entry` checks exact fields, required non-empty strings, the existing stable-ID regex `[a-z0-9]+(?:_[a-z0-9]+)*`, and duplicates. `validate_ore_properties` checks the existing color, tier, positive-integer, and positive-finite-number rules.
- [x] **Step 2: Refactor `load_mineral_catalogue` to call the shared helpers.** Keep schema version 2, the exact ordered field tuple, and the current result field order.
- [x] **Step 3: Refactor `load_crystal_catalogue` to call the shared helpers.** Keep schema version 1, the crystal-only non-empty `world` field and `WORLD` membership check, and the current result field order.
- [x] **Step 4: Run focused shared and family tests.**

Run: `python -m unittest discover -s tests -p 'test_*catalogue*.py' -v`

Expected: all focused tests pass, including the existing 24-mineral/24-crystal preservation and reorder tests. The CI full-suite run included these focused modules; a separate focused-only invocation was not run.

- [x] **Step 5: Run the complete repository test suite and resource generator.**

Run: `python -m unittest discover -s tests -v`

Expected: all repository unit tests pass.

Run: `python scripts/generate_catalog.py`

Expected: resource generation and validation complete successfully without changing authored catalogue values.

- [x] **Step 6: Commit implementation.**

```bash
git add scripts/catalogue_validation.py scripts/generate_catalog.py tests/test_catalogue_validation.py
git commit -m "refactor: share mineral and crystal catalogue validation"
```

## Final Verification

- CI must pass unit tests, catalogue/resource generation, Forge build, packaged-JAR validation, and dedicated Forge server startup.
- The CI run confirmed catalogue/resource generation succeeds; existing exact-value and reorder tests preserve the 24 mineral and 24 crystal records. No generated resource files are committed by this PR.
- State clearly that CI/server smoke testing is not Minecraft client/world QA.
- Keep PR draft/open/unmerged for user review.
