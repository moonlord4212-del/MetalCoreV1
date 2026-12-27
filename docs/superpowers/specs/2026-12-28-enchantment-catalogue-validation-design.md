# Enchantment Catalogue Validation — Design

**Date:** 2026-12-28  
**Status:** Approved for implementation by the user's instruction to proceed.

## Intent

Apply the shared catalogue-validation foundation to the next existing data family: the 295-entry enchantment catalogue. The source is already JSON, but it currently relies on a small set of tests and permissive Java parsing rather than one strict generator-time validation pass.

## Design

1. Add a reusable `load_catalogue_document(path, catalogue_name, required_root_fields)` helper. It reads UTF-8 JSON, requires an object root, and enforces the exact caller-supplied root field set. Existing `load_catalogue_entries` becomes a compatibility wrapper around it; mineral and crystal behavior must remain unchanged.
2. Keep `load_enchantment_catalogue(path=None)` in `scripts/generate_catalog.py`, because enchantment schema and rules belong to the enchantment family.
3. Enchantment loader validates:
   - exact root fields: `schema_version`, `release`, `max_level`, `enchantments`;
   - schema version exactly integer 1; non-empty historical release string; positive integer root max level; list of entries;
   - exact existing entry fields, stable unique IDs, and non-empty identity/category/effect/description strings;
   - category belongs to the categories explicitly supported by `ArconEnchantment.canEnchant`;
   - entry max level is a positive integer no greater than the root max level;
   - `values` is a list whose length equals entry max level; every value is a positive finite number;
   - `scale` is a positive finite number; `negative` is a real boolean.
4. The generator's localization pass consumes the validated catalogue rather than reading raw JSON itself. This ensures the standard build workflow validates the source before packaging.
5. Keep Java runtime registration, effect dispatch, category behavior, and all values unchanged. No effect whitelist is introduced: the effect key remains a non-empty stable string, and runtime effect coverage remains governed by existing code/tests.

## Compatibility

- Keep all 295 records and their order unchanged.
- Keep root `release: "0.4.9"` as historical metadata; do not rewrite it to 0.5.9.
- Keep `schema_version: 1`.
- Do not change any ID, name, category, effect, scale, level curve, polarity, description, Java class, registry ID, save data, recipe, asset, or gameplay behavior.
- Mineral schema v2 and crystal schema v1 must continue to pass unchanged.

## Non-goals

- No migration of metals, alloys, equipment statistics, or Java effect implementations.
- No changes to the enchantment catalogue schema or data values.
- No universal schema engine or runtime configuration framework.
- No cleanup of historical release metadata.

## Verification

Add tests for valid 295-entry loading, exact root and entry fields, stable ID/duplicate checks, malformed strings/categories/levels/values/scale/polarity, and source order/value preservation. Run the full Python suite, resource generation, Forge build, packaged-JAR validation and dedicated-server smoke test. These do not replace Minecraft client/world QA.
