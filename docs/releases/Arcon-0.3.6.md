# Arcon 0.3.6 — Ore generation and mining progression

## Scope
- Preserve the 200-entry metallic catalogue and every existing resource ID.
- Expand dust ores from 40 to 100 and crystal resources from 40 to 100.
- Keep dedicated item and ore textures, models, blockstates, loot tables, and EN/RU names for every resource.
- Generate 277 natural ore deposits: 77 non-synthetic elemental metal ores, 100 dust ores, and 100 crystal ores. Named alloys and synthetic elements remain registered materials but do not appear as geological deposits.

## World generation
Every generated ore receives a separate configured feature, placed feature, and Forge biome modifier. The features target stone and deepslate ore-replaceable blocks and are added to all Overworld biomes in the underground-ores generation step.

The catalogue stores the exact Y range, vein size, attempts per chunk, chunk rarity chance, and minimum tool tier for every generated ore.

- Metal ores: 1-in-1 chunk chance for the eight early metals; 1-in-10 for the remaining natural metal ores.
- Dust ores: 1-in-2 for the common group, 1-in-6 for the middle group, and 1-in-16 for rare minerals.
- Crystal ores: 1-in-3 for the common group, 1-in-8 for the middle group, and 1-in-24 for rare crystals.

- Early resources: broader height ranges and larger, more frequent veins.
- Mid-tier resources: narrower ranges, smaller veins, and fewer attempts.
- Rare resources: deep layers, small veins, and one attempt per chunk.
- 17 resources use iron-tier tools.
- 260 of 277 naturally generated ores require diamond-tier tools. Registered alloy ore blocks are also diamond-tier.
- Netherite tools satisfy diamond-tier requirements; no unsupported netherite-only mining tier is introduced.

## Mining and drops
- Ore block hardness and mining speed copy vanilla iron ore properties.
- Dust and crystal ores drop 1–3 items.
- Fortune is applied, then the final count is clamped to a maximum of 3.
- Silk Touch returns the ore block.
- Existing metal ore raw-chunk loot behavior is preserved.

## Expected generated output
- 1,600 item models
- 600 block models
- 600 blockstates
- 600 loot tables
- 1,800 metal-processing recipes
- 1,000 item textures
- 400 ore textures
- 831 worldgen JSON files (277 configured features, 277 placed features, 277 biome modifiers)

## Verification boundary
CI must pass unit tests, Forge compilation, packaged-JAR validation, and artifact upload. These checks do not substitute for launching Minecraft and testing actual ore generation, mining-tier restrictions, Fortune caps, and loot in a world.
