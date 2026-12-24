# Arcon 4.0.0 — implementation plan

Status: implementation in progress. This document describes the new 4.0 line; it is not evidence of a completed build.

## Baseline and isolation

- Start from `main` commit `0f8ed54f5a70d60186b97332750c7dba20e0a4e6`.
- Do not inherit the unmerged 0.3.6 branch or PR #10 catalogue, generated content, recipes, or worldgen records.
- Preserve the technical target: Minecraft 1.20.1, Forge 47.2.0, Java 17, mod ID `metalcore`, package `com.metalcore`.
- Public project name and artifact: Arcon 4.0.0 / `Arcon-4.0.0.jar`.
- Implement only on `feature/arcon-4.0.0-foundation`; do not merge to `main` without explicit approval.

## Product requirements

### Six Creative tabs, exactly

1. `Руда`: all natural metal, mineral-dust, and crystal ore blocks, plus raw metal chunks.
2. `Слитки`: base-metal ingots, nuggets, and base-metal plates.
3. `Сплавы`: alloy material items only.
4. `Блоки`: base-metal storage blocks.
5. `Пыль`: metal dusts and mineral dusts.
6. `Кристаллы`: crystal items.

No extra tabs for ore families, chunks, nuggets, plates, or alloys.

### Natural deposits and drops

- Three natural ore families: base-metal ores, mineral-dust ores, and crystal ores.
- Base-metal ore drops only its matching raw metal chunk; chunk smelts to its matching ingot in furnace and blast furnace.
- Mineral-dust ore drops its matching mineral dust.
- Crystal ore drops its matching crystal.
- No raw-chunk-to-dust recipe and no dust-to-ingot recipe.
- Each ore receives its own world/planet, host block, Y range, vein size, attempts/rarity, and mining tier.
- Vanilla targets: Overworld, Nether, and End. Third-party planetary dimensions are supported through explicit planet biome tags that addon datapacks can populate. Do not silently target shared vanilla biomes for a planet.
- A planet-exclusive ore must only be included by that planet's biome tag.

### Base-metal chain

For every custom base metal:
- ore block, raw chunk, ingot, nugget, base plate, and storage block;
- raw chunk -> ingot by furnace/blast furnace;
- 1 ingot -> 9 nuggets; 9 nuggets -> 1 ingot;
- 9 ingots -> 1 storage block; 1 storage block -> 9 ingots;
- 2 identical ingots -> 1 plate of that metal;
- metal dust exists only for selected eligible metals and is made by its own dedicated ingot recipe.

### Dust and crystals

- Mineral dusts come only from dedicated mineral-dust ores.
- Metal dusts come only from dedicated recipes for selected base metals.
- Crystals come only from their dedicated crystal ores.
- Both dust subtypes are recipe ingredients; no additional processing chain is added in this phase.
- Catalogue sizes are design choices, not inherited constraints. All catalogues must be data-driven and extensible.

### Alloys — registry only in 4.0.0

- Each alloy has a meaningful name and explicit composition/ratio metadata.
- Register one alloy material item per alloy in `Сплавы`.
- Alloy items are Creative-only in this phase.
- No alloy recipes, press block, UI, production mechanics, or alloy use in other recipes yet.
- Never create alloys from arbitrary mixed ingot counts. Future production must use explicit plate compositions.

## Implementation architecture

- One authoritative machine-readable catalogue drives item/block registrations, names, recipes, loot tables, models, blockstates, and worldgen data.
- Validate uniqueness, complete EN/RU translations, recipe inputs/outputs, loot targets, world assignments, Y ranges, host blocks, and feature/tag references before packaging.
- Generate resources deterministically; generated output must be reproducible and checked into the build process rather than hand-maintained copies.
- Keep item/block textures 16x16. Use approved silhouette references where their exact source files are available; do not treat old infographic/catalogue quantities as requirements.
- Third-party planet integration must be explicit and data-driven. Document how addon datapacks add biome IDs to the correct planet tag.

## Acceptance gates

1. Catalogue validation: no duplicate IDs, every ore assigned to exactly one world/planet, all worldgen parameters valid, all recipes have intended inputs/outputs, and alloy recipes are absent.
2. Resource validation: every registered item/block has its model, texture, blockstate/loot where applicable, and EN/RU translations.
3. Recipe validation: exact 9/1 nugget and storage conversions, exact 2-ingot plate recipes, per-metal smelting/blasting, and dedicated eligible metal-dust recipes.
4. Worldgen validation: one configured/placed feature and biome modifier per ore; planet tags remain isolated.
5. CI: Python tests, Forge Gradle build, packaged-JAR validation, SHA-256, artifact upload.
6. Report separately whether the mod was compiled, packaged, launched, and tested in a Minecraft world. CI alone is not an in-game test.

## Explicitly postponed

- Alloy crafting recipes and press mechanics.
- Press tiers, speed/output coefficients, and waste rules.
- Any additional industrial processing chain for dusts or crystals.
- Automatic migration or compatibility with old 0.3.x catalogues.
