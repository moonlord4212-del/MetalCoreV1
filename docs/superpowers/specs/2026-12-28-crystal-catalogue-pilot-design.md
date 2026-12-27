# Arcon — crystal catalogue extraction pilot design

Date: 2026-12-28
Status: proposed implementation scope on a draft feature branch; no gameplay or balance changes authorized.

## Goal

Move all 24 crystal definitions out of the Python generator's pipe-delimited rows and index-based formulas into one versioned authored JSON source. Keep the existing generator as the only resource-generation pipeline and preserve every current generated resource, registry ID, recipe, world assignment, texture and gameplay value.

This is the second catalogue pilot. Unlike the mineral pilot, crystals span seven worlds and currently derive several gameplay values from their position in the list. The pilot should remove that accidental connection.

## Current behavior observed

- 24 stable crystal IDs are embedded in `CRYSTAL_ROWS` with RU/EN names and a world key.
- `make_catalog()` derives color, attempts, rarity, tool tier, hardness and resistance from the list index; the world also affects the tool tier of the first four crystals.
- The world key selects the existing shared `WORLD` definition, which supplies biome tag, host block tag and Y range.
- Each crystal has one logical ID and one item/ore identity, not one duplicate ID per planet.
- Each crystal generates item and block models/textures, ore loot table, smelting recipe, mining-tool tag membership, configured/placed worldgen features, biome modifier and localization.
- Existing tests cover roster identity, valid world mapping, ore worldgen structure, loot distribution and smelting.

## Chosen boundary

Move these per-crystal authored values into `crystals.json`:

- `id`: stable logical identity;
- `ru`, `en`: display names;
- `world`: one existing world key;
- `color`: current exact hex tint;
- `attempts`, `rarity`: current worldgen frequency values;
- `tool_tier`: current mining requirement;
- `hardness`, `resistance`: current ore-block properties only. In Minecraft these feed `BlockBehaviour.Properties.strength(hardness, resistance)`: hardness controls block breaking time; resistance controls resistance to explosions. They are not durability values for tools, weapons or armor.

The mining tier is also a property of the ore block's harvesting requirement, not an equipment statistic. The generator writes each crystal ore into exactly one vanilla `minecraft:needs_<tier>_tool` block tag. Java registers the ore block with `.requiresCorrectToolForDrops()`; the tag supplies the tier gate. No crystal tool/weapon/armor stats are defined by this catalogue. If crystal equipment is added later, its durability/armor/damage fields belong to the relevant equipment catalogue, not here.

## Runtime source-of-truth check

The current path is verified end-to-end:

1. `crystals.json` is loaded into the crystal entries by `make_catalog()`.
2. `make_java()` copies each ore's `hardness`, `resistance` and `tool_tier` into the generated `GeneratedCatalog.Ore` record.
3. `ModBlocks` iterates `GeneratedCatalog.ORES` and passes `ore.hardness()` and `ore.resistance()` directly to the shared block registration helper, which applies `.strength(hardness, resistance)`.
4. `gen_resources()` uses `ore.tool_tier` to populate the corresponding `needs_<tier>_tool` tag. The tag is generated from the same catalogue entry; there is no second Java-side crystal mining-level constant.

Therefore, changing these catalogue values changes the registered ore block's hardness/explosion resistance and/or its generated harvesting tier. There is no separate crystal-equipment source to synchronize.

Keep the following in the generator as shared rules:

- `WORLD` remains the single map from world key to biome tag, host tag and Y bounds;
- vein size remains the existing 1–8 shared policy;
- worldgen JSON layout, ore loot weights, smelting recipe shape, model/texture generation and registration naming remain unchanged.

This is intentional: changing the world of one crystal should move only its worldgen target/placement/biome selection. It must not silently change its mining tier or unrelated identity/assets/recipes.

## Required invariants

1. Preserve all 24 IDs and source order.
2. Preserve each crystal's exact current names, world, color, attempts, rarity, tool tier, hardness and resistance.
3. Preserve all generated output bytes at the baseline.
4. Changing only display names may change only RU/EN localization and the aggregate catalogue JSON; `GeneratedCatalog.java` and every other output remain byte-identical.
5. Changing one crystal's world changes only that crystal's worldgen host/height/biome files plus the aggregate catalogue JSON. It must not change its registry identity, model, texture, loot, smelting, tool tier or other crystals.
6. Reordering source entries may change the deliberate catalogue/creative ordering, but must not change any crystal's properties when matched by stable ID.
7. Invalid schema, fields, IDs, world keys, colors, numeric values and duplicates fail clearly before resource generation.

## Non-goals

No new crystals, no balancing, no changes to any crystal's current properties, no new world or planet, no changes to the `WORLD` definitions, no changes to Java registration, recipes, loot weights, textures, models, save data, metals, minerals, alloys, enchantments or generator decomposition.

## Acceptance

- TDD RED is confirmed by the new focused tests failing only because the source file/loader do not exist.
- TDD GREEN: focused tests and complete Python suite pass.
- Existing generator output is preserved; Forge build, packaged JAR validation and dedicated server startup pass in CI.
- Client/world QA remains explicitly unperformed unless separately run in Minecraft 1.20.1.
- PR stays draft, open and unmerged pending user approval.
