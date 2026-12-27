# Shared Catalogue Validation — Design

**Date:** 2026-12-28  
**Status:** Approved for implementation by the user's instruction to proceed.

## Intent

Reduce duplicated validation logic between the mineral-dust and crystal JSON catalogues so future data families can reuse proven checks without forcing unrelated catalogue schemas into one shape.

## Approaches considered

1. **Keep the loaders duplicated.** Lowest immediate change, but every future correction must be copied and can drift.
2. **Extract small shared validation functions.** Recommended and selected: common document, record, identity, and ore-property checks move into a focused Python module; each family loader retains its schema version, field list, and family-specific rules.
3. **Build a generic schema/configuration framework.** Rejected as premature: two catalogues do not justify a declarative validation engine or a new dependency.

## Design

Create `scripts/catalogue_validation.py` with three focused functions:

- `load_catalogue_entries(path, catalogue_name, schema_version)`: read JSON and validate the common root structure, exact root fields, expected schema version, catalogue name, and entries list.
- `validate_catalogue_entry(entry, path, catalogue_name, index, required_fields, string_fields, seen_ids)`: validate object shape, exact field set, non-empty string fields, stable ID format, and duplicate IDs; return the stable ID.
- `validate_ore_properties(entry, path, catalogue_name, ident)`: validate the shared ore fields: six-digit hex color, supported tool tier, positive integer attempts/rarity, and positive finite hardness/resistance.

Keep `load_mineral_catalogue` and `load_crystal_catalogue` in `scripts/generate_catalog.py`. They remain responsible for their own schema version, ordered field tuple, string-field list, output field order, and family-specific rules. In particular, only crystals validate `world` against the shared `WORLD` map. Mineral and crystal schema versions remain 2 and 1 respectively.

## Goals

- Preserve every existing catalogue value and generated output.
- Preserve strict rejection of unknown/missing fields, malformed IDs, duplicate IDs, invalid numbers and unsupported tool tiers.
- Keep family-specific validation in the family loader.
- Make shared validation independently testable.
- Keep the implementation small and dependency-free.

## Non-goals

- No changes to JSON schemas or schema versions.
- No changes to IDs, names, world-generation values, recipes, textures, models, registrations, Java code, save data, or gameplay behavior.
- No migration of metals, alloys, enchantments, or equipment in this block.
- No universal schema framework, plugin system, or runtime Minecraft configuration loader.

## Compatibility and verification

The existing mineral and crystal catalogue tests must remain green. Add direct tests for the shared validation functions, including malformed root documents, malformed entries, duplicate IDs, invalid colors/tiers, booleans masquerading as integers, and non-finite/non-positive numbers. The current workflow verifies the full unit suite, catalogue generation, Forge build, packaged JAR, and dedicated-server startup; it does not perform a byte-for-byte comparison against a separately archived pre-refactor generated-resource tree. A successful CI/server smoke test is not Minecraft client/world QA.
