# Patch 3.4 — complete resource presentation and processing pass

## Goal
Turn the 200-entry metallic catalogue into a coherent, visually differentiated resource set. Use the exact user-approved reference binaries committed under `src/main/resources/assets/metalcore/textures/reference/`; never replace them with generated concept art or placeholders.

## Scope
- 200 metallic materials (89 elemental entries + 111 named alloys), preserving all established IDs.
- Per material: ingot, crafting nugget, raw chunk, dust, ore block, and storage block.
- Preserve the 10 separate dust-ore resources and expand the crystal catalogue from 10 to 20 types with 10 additional gemstone ores/crystals.
- Generate native 16×16 transparent item sprites from the approved ingot, raw-chunk, nugget, dust, and crystal masters. Recolor only; preserve silhouette, pixel placement, alpha and shading. Tint pale/white ingot edge pixels into the material palette without deleting pixels or changing the approved silhouette.
- Generate all 230 ore-block textures from the approved 1.20.1 lapis-ore master, recoloring only mineral pixels and preserving the stone base and fleck geometry.
- Storage blocks use the approved vanilla iron-block visual language; the original approved rendered reference is retained under docs/references. Tint the vanilla iron-block texture with the material palette so all six faces retain the vanilla block texture.
- Use one deterministic palette per material across ore flecks, raw chunks, ingots, nuggets, dust and storage blocks.
- Correct creative tabs: Ores, Ingots, Raw Metals, Nuggets, Metal Blocks, Dust, Crystals.
- Generate correct blockstates, models, loot tables, English/Russian translations, Forge tags and recipes.
- Metal ores drop matching raw chunks; dust ores drop dust; crystal ores drop crystals. Silk Touch returns the ore block; Fortune affects normal ore drops.
- Raw chunks can be crafted into matching dust; raw chunks and metal dust smelt/blast into their matching ingots. Include the two storage-block conversions and two nugget conversions for every metal.

## Explicit boundaries
- Do not add world generation in this patch; all ore blocks remain obtainable from Creative for the first full resource test.
- Do not invent geological claims for alloys. Alloy ore/raw registrations remain a gameplay abstraction until alloy acquisition/production is separately designed.
- Do not redesign any approved sprite silhouette or overwrite any reference master.
- Do not merge the existing draft PR automatically.

## Acceptance checks
- 200 unique catalogue IDs and all 1,260 item models.
- 430 block models, blockstates and loot tables.
- 830 item textures (800 metal forms, 10 extra dusts and 20 crystals), 230 ore-block textures, and 20 crystal textures.
- All item textures are 16×16 PNGs with transparent backgrounds; ingot outline cleanup does not alter the approved sprite silhouette.
- 1,800 processing/crafting recipes (9 per metal), plus no duplicate IDs or resource paths.
- Seven distinct creative tabs and complete RU/EN translations.
- CI unit tests, Forge build, JAR validation and artifact inspection pass.
- Report separately that Minecraft in-game testing has not occurred unless it is actually performed.
