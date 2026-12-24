# MetalCore 0.1.0 — patch 3.4

## Resource catalogue
- 200 metallic materials: 89 elemental entries and 111 named alloys.
- Existing IDs preserved; standalone vanilla copper, iron, and gold remain excluded.
- Every material has six registered forms: ingot, crafting nugget, raw chunk, dust, ore block, and storage block.
- The separate 10 dust ores remain; the crystal catalogue expands from 10 to 20 types with 10 new gemstone ores and crystals.

## Visual resources
All generated sprites are derived from immutable, repository-stored approved PNG masters:
- Ore blocks: Minecraft Java 1.20.1 lapis-ore texture; only mineral pixels are recolored.
- Ingots: Minecraft Java 1.20.1 iron-ingot sprite; pale outline pixels are tinted into the material palette without changing the sprite silhouette.
- Raw chunks: Minecraft Java 1.16.5 gold-nugget sprite.
- Crafting nuggets: Minecraft Java 1.12.2 gold-nugget sprite.
- Metal dust: Minecraft Java 1.20.1 redstone-dust sprite.
- Crystals: approved 16×16 crystal-cluster sprite.
- Storage blocks: vanilla iron-block texture with deterministic per-material tint; the approved rendered storage-block reference is retained under docs.

A deterministic palette is shared by every form of the same material.

## Gameplay and organization
- Seven creative tabs: Ores, Ingots, Raw Metals, Nuggets, Metal Blocks, Dust, Crystals.
- Metal ore drops its matching raw chunk; dust ore drops dust; crystal ore drops a crystal.
- Silk Touch returns the ore block; Fortune affects normal ore drops.
- Raw chunks can be crafted into dust.
- Raw chunks and metal dust smelt or blast into their matching ingots.
- Every metal has crafting conversions between ingots and nuggets, and between ingots and storage blocks.
- Forge tags, English/Russian translations, item/block models, blockstates, and loot tables are generated from the catalogue.

## Expected generated content
- 1,260 item models
- 430 block models
- 430 blockstates
- 430 loot tables
- 830 item textures
- 230 ore textures
- 1,800 recipes

## Known boundaries
- World generation is not included; ore blocks are available from Creative for initial testing.
- Alloy ore/raw forms are a gameplay abstraction. Real alloy composition and production chains are not yet modeled.
- CI build/package validation does not replace testing inside a running Minecraft 1.20.1 client.
