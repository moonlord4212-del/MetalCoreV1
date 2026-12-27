# Arcon — natural mineral catalogue pilot design

Date: 2026-12-27
Status: execution direction follows the user's instruction to continue architecture work; implementation remains isolated in draft PR #71.

## Intent

Move the 24 natural mineral-dust roster out of the 1,200-line catalogue generator into one small, versioned authored JSON file. This is the first real test of the catalogue identity policy: names become editable data while the mineral's stable ID continues to determine its existing registrations and generated resource paths.

## Approaches considered

1. Keep the roster embedded in Python. Lowest immediate change, but does not test the proposed separation of authored data from generator code.
2. Move the entire mineral generation algorithm and all derived values into JSON. More flexible on paper, but expands the first pilot and risks changing world generation, colors, loot or resource output before the boundary is proven.
3. **Chosen: move only the authored roster fields (id, Russian name, English name) into versioned JSON; leave deterministic generation policy in the existing generator.** This is the smallest reversible extraction. The existing generator remains the only generator and the output pipeline remains unchanged.

## Current behavior

`scripts/generate_catalog.py` stores mineral rows as pipe-delimited strings. `make_catalog()` turns each row into a record and derives the current Overworld tags, color, vein parameters, rarity, tool tier, hardness and resistance. `gen_resources()` then creates each mineral's dust item model, ore block model, loot table, smelting recipe, world-generation features, biome modifier and localization. `make_java()` publishes the mineral IDs in `GeneratedCatalog.MINERAL_DUSTS`. Existing tests already cover roster size, ore generation, loot distribution and smelting.

## Scope

- Add `src/main/resources/data/metalcore/catalog/mineral_dusts.json` with `schema_version: 1`, catalogue name and 24 explicit entries.
- Validate the file shape, required strings, stable ID format, uniqueness and supported schema version.
- Read its entries in `make_catalog()` and preserve the current derived values and ordering exactly.
- Add regression tests proving display-name-only edits do not change mineral IDs, generated paths, models, loot, recipes or world-generation data.
- Keep existing generator functions and all other catalogue families untouched.

## Non-goals

No changes to mineral gameplay, balance, world distribution, colors, loot probabilities, recipes, Forge registry IDs, textures, models, Java registration, save data, crystals, metals, alloys, enchantments or generator decomposition.

## Acceptance

The full existing Python test suite, new source/schema tests, resource generation, Forge build, packaged-JAR validation and dedicated-server startup must pass. Compare generated mineral outputs before/after cosmetic name changes. CI success is not Minecraft client/world QA; no in-game behavior claim is made by this pilot.