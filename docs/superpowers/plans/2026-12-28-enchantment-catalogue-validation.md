# Enchantment Catalogue Validation Implementation Plan

> **For agentic workers:** Follow the test-first sequence below. Do not merge the resulting PR.

**Goal:** Validate the existing 295-entry enchantment JSON using shared structural/identity checks and family-specific enchantment rules without changing any source data or game behavior.

**Architecture:** `catalogue_validation.py` provides generic JSON-root validation plus the existing shared stable-ID/record helpers. `generate_catalog.py` owns the enchantment-specific loader and calls it during resource generation.

**Spec:** `docs/superpowers/specs/2026-12-28-enchantment-catalogue-validation-design.md`

## Constraints
- Keep `schema_version: 1` and historical `release: "0.4.9"`.
- Preserve all 295 records, order, fields and values.
- Keep the category allowlist synchronized with the explicit switch in `ArconEnchantment.canEnchant`.
- Do not add a closed effect-key allowlist or alter Java runtime parsing/behavior.
- Do not change any registry IDs, balance, assets, recipes, save formats or gameplay behavior.
- PR stays draft/open/unmerged.

### Task 1 — RED tests
Files:
- Modify `tests/test_catalogue_validation.py` for the generic root-document helper.
- Create `tests/test_enchantment_catalogue_validation.py`.

Tests:
1. Generic document helper accepts arbitrary caller-specified exact root keys and rejects non-object roots, missing keys, extra keys, invalid JSON and missing files.
2. Current enchantment source loads all 295 records in the same order with unchanged source values.
3. Reject wrong/bool schema versions, empty release, invalid root max level, wrong entries type.
4. Reject malformed records, missing/extra fields, blank strings, invalid/duplicate IDs, unsupported categories.
5. Reject bool/non-integer/invalid max levels, values list length mismatch, bool/string/NaN/infinite/zero/negative values, invalid scale, and non-boolean polarity.
6. Confirm historical release remains 0.4.9 and schema version remains 1.
7. Run RED: `python -m unittest discover -s tests -p 'test_enchantment_catalogue_validation.py' -v`; expected missing loader/helper failure.

### Task 2 — implementation
Files:
- Modify `scripts/catalogue_validation.py`.
- Modify `scripts/generate_catalog.py`.

1. Implement `load_catalogue_document` with exact caller-supplied root fields and clear `ValueError` messages.
2. Refactor `load_catalogue_entries` to delegate root parsing to the new helper; preserve mineral/crystal semantics.
3. Implement `load_enchantment_catalogue(path=None)` with the family-specific checks in the design.
4. Add the enchantment source path constant.
5. Replace the generator localization block's direct JSON parse with `load_enchantment_catalogue()`.
6. Run focused tests for enchantments, shared validation, minerals and crystals.
7. Run full unit suite and resource generator.

### Final verification
CI must pass unit tests, catalogue/resource generation, Gradle setup, Forge build, JAR validation, dedicated Forge server startup, checksum, artifact upload and cleanup. Record exact commit/run. No Minecraft client/world QA is implied.
