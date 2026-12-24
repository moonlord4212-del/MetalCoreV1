# Arcon 0.3.5

## Mineral resource expansion
- 200 metallic materials retained from Arcon 0.3.4.
- Dust ores: 40 total (30 added).
- Crystal resources: 40 total (20 added).
- New ore blocks drop their matching mineral dust or crystal; Silk Touch and Fortune behavior retained.
- Explicit EN/RU names for every resource.
- Approved 16x16 master textures are recolored into real item/ore PNG assets during the Gradle build.
- World generation remains excluded; all ore blocks are available in Creative.

## Expected generated content
- 1,360 item models
- 480 block models, blockstates, and loot tables
- 1,800 recipes
- 880 item textures
- 280 ore textures

## Compatibility
- Display name/archive: Arcon 0.3.5.
- Internal mod ID metalcore and Java package com.metalcore remain unchanged.

## Verification
CI must pass validator tests, Forge build, packaged-JAR validation and artifact upload. CI does not prove in-game rendering; a Minecraft client test remains separate.
