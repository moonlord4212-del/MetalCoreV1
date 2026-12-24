# Arcon 0.4.0 — corrective implementation plan

Status: implementation in progress. This document replaces the earlier incomplete 4.0.0 proof-of-concept plan for this release branch.

## Release identity and technical target
- Release/artifact: `Arcon-0.4.0` / `build/libs/Arcon-0.4.0.jar`.
- Minecraft 1.20.1, Forge 47.2.0, Java 17, mod ID `metalcore`, package `com.metalcore`.
- Work only on `feature/arcon-0.4.0-catalogue-correction`; do not merge without explicit approval.

## Corrected catalogue scope
- 90 base metals, each with a dedicated ore, raw chunk, ingot, nugget, base-metal plate, and storage block.
- 120 mineral-dust ores and 120 crystal ores, including planetary variants.
- 75 metal dusts generated only from eligible ingots; mineral dusts only from their dedicated ores.
- 330 natural ore blocks in total: 90 metal + 120 mineral-dust + 120 crystal.
- 1,000 named alloy material items: 400 first-stage alloys from explicit base-metal plate compositions and 600 second-stage synergistic alloys combining two different first-stage alloy plates. Every entry stores a defined composition and ratio.
- Exactly six Creative tabs: Руда, Слитки, Сплавы, Блоки, Пыль, Кристаллы.

## Recipes and exclusions
- Raw metal chunk -> matching ingot by furnace and blast furnace.
- 1 ingot -> 9 nuggets; 9 nuggets -> 1 ingot.
- 9 ingots -> 1 storage block; 1 storage block -> 9 ingots.
- 2 identical ingots -> 1 matching base-metal plate.
- Eligible ingots -> their dedicated metal-dust recipe.
- Mineral dust and crystal drops come from their dedicated ores.
- No raw-chunk-to-dust or dust-to-ingot recipe.
- Alloy items are Creative-only. No alloy recipes, press block, UI, production mechanics, or alloy use in other recipes in this release.

## Planetary generation
- Every ore has exactly one world assignment, host-block tag, Y range, vein size, attempts, rarity, and mining tier.
- Vanilla worlds use vanilla biome/host tags. Moon, Mars, Venus, Mercury, and other modded planets use isolated Arcon biome and host tags.
- Third-party planet datapacks must add biome IDs exclusive to that dimension and matching host blocks to the corresponding tags. Empty planet tags intentionally do not generate ores until a compatible planet datapack populates them.

## Validation gates
1. Catalogue integrity: unique IDs, 90+ metals, 100+ mineral dust ores, 100+ crystal ores, exactly 400/600 alloy tiers, valid explicit compositions, and unique alloy pairs.
2. Resource integrity: every item/block has models, textures, loot/blockstates where applicable, and matching EN/RU translations.
3. Recipe integrity: exact conversions and no alloy recipes.
4. Worldgen integrity: one configured feature, placed feature, and biome modifier per ore; isolated planetary tags.
5. CI: Python tests, resource generation, Forge compilation, packaged-JAR validation, SHA-256, artifact upload.
6. In-game verification remains separate from CI; do not claim launch or gameplay verification without a Minecraft client test.
