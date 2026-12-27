# Metal equipment profiles — design

**Date:** 2026-12-28  
**Status:** Approved for implementation after the user's direction to proceed with the balance-preserving architecture block.

## Goal

Remove the technical metal ID's Java `String.hashCode()` from equipment balance and establish one authored source for the equipment progression values used by every one of the 99 existing metals.

Preserve every current value exactly. This is a source-of-truth migration, not a balance pass.

## Current behavior being preserved

The current `MetalEquipment.java` contains:
- a stone-harvest set and a diamond-harvest set, with iron as the default;
- a special profile for aluminum;
- a shared advanced profile for titanium, cobalt, chromium, vanadium, zirconium and niobium;
- a shared top profile for tungsten, iridium, osmium, platinum, rhenium and tantalum;
- a fallback profile whose values are calculated from the Java hash of the metal ID.

The fallback hash is a hidden balance dependency. The Python generator separately duplicates the harvest-tier ID sets. Both problems are removed by this block.

## Authored source

Add `src/main/resources/data/metalcore/catalog/metal_equipment.json`, schema version 1.

Root fields are exact:
- `schema_version`: integer 1;
- `catalogue`: `metal_equipment`;
- `profiles`: a list of named stat profiles;
- `assignments`: a list mapping each metal stable ID to one profile ID.

Each profile owns exactly:
- `id`;
- `harvest_level`;
- `enchantability`;
- `armor_multiplier`;
- `durability`;
- `mining_speed`;
- `attack_bonus`;
- `toughness`;
- `knockback`;
- `defense`, exactly four integer values in helmet/chestplate/leggings/boots order.

Each assignment owns exactly:
- `metal`: the existing stable metal ID;
- `profile`: an existing profile ID.

The file contains one explicit assignment for every current metal ID and no others. Profiles may be shared; a new progression variation requires a new named profile and an explicit assignment. No default profile, hash fallback, list-position lookup or implicit inheritance is allowed.

## Runtime and generator flow

`metal_equipment.json` → strict Python loader → `make_catalog()` → generated `GeneratedCatalog.METAL_EQUIPMENT` map → `MetalEquipment` Forge adapter.

- The generator derives the ore's existing `tool_tier` from the profile's `harvest_level` (1=stone, 2=iron, 3=diamond), eliminating the duplicate Python harvest sets.
- The generated Java map contains one resolved profile per metal stable ID.
- `MetalEquipment` only adapts those immutable generated values to Minecraft's `ArmorMaterial` and `Tier` interfaces. It no longer calculates stats or decides metal groups.
- Missing metal/profile lookups fail clearly during generation or lookup; no silent fallback is permitted.

## Validation

Reject:
- wrong schema/catalogue metadata or extra/missing root fields;
- malformed profile/assignment objects or extra/missing fields;
- invalid/duplicate profile IDs;
- missing/duplicate/unknown metal assignments;
- references to missing profiles and unused profiles;
- booleans where numbers are expected, non-finite or negative numeric values, invalid integer fields, and defense arrays not containing exactly four non-negative integers;
- any mismatch between the assignment metal roster and the current 99-metal roster.

Family-specific checks stay in `load_metal_equipment_catalogue()`; shared helpers are reused only where their semantics match.

## Compatibility guarantees

- Preserve all 99 existing metal IDs, registration IDs, names, recipes, loot, textures, models, worldgen and generated resources.
- Preserve all current equipment values, including all hash-derived fallback results, by transcribing the current Java behavior into explicit profiles and assignments.
- Preserve current ore harvest tiers exactly.
- Do not change item attributes, armor material names, repair ingredients, recipes, saves, registry identity or gameplay behavior.
- Do not change metal ore generation properties or extract the full metal catalogue in this block.
- No save migration is expected because this changes only where existing equipment values are authored; registry IDs and persisted item identities remain unchanged.

## Verification

Tests must characterize the old Java algorithm for all 99 existing IDs and compare every loaded profile value to it. Also test roster completeness, strict validation, assignment order independence, and that changing an assignment's metal key while retaining its profile retains the same stats.

CI must pass unit tests, catalogue/resource generation, Forge compilation, packaged-JAR validation and dedicated-server startup. This is not Minecraft client/world QA or performance testing.
