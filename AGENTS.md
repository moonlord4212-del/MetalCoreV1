# Arcon — Agent and Contributor Instructions

## Source of truth
- This repository is authoritative for source code, assets, Gradle configuration, build workflows, and release artifacts.
- Keep durable project context and decisions in the private Notion page linked below; do not copy source files or full chat transcripts into Notion.
- Project context: [MetalCore — Engineering Home](https://app.notion.com/p/43fe1977555e8103be78dc853c8ace26).

## Fixed technical target
- Minecraft: 1.20.1
- Forge: 47.2.0
- Java: 17
- Gradle in CI: 8.1.1
- Mod ID: `metalcore`
- Java package: `com.metalcore`
- Display name: Arcon; internal mod ID remains metalcore and Java package remains com.metalcore for compatibility.
- Current target artifact: build/libs/Arcon-0.3.6.jar.

There is currently no Gradle Wrapper in the repository. CI installs Gradle 8.1.1 explicitly. Do not assume `./gradlew` or `gradlew.bat` exists.

## Current baseline
The `main` branch remains a small smoke-test baseline with tin, zinc, and silver ingots and one MetalCore creative tab. The patch 3.4 branch contains the 200-entry metallic-material catalogue and its resource forms. Patch 3.5 expands the independent mineral-dust and crystal resource families on top of that branch.

A successful CI build proves compilation and packaging only. It does not prove that Minecraft launches, the mod loads, items appear in-game, or textures render correctly. Report these verification levels separately.

## Product constraints
Preserve these established decisions unless the user explicitly changes them:
- The long-term direction is industrialization, automation, tactical combat, vehicles, and endgame systems.
- No raider system.
- No jewelry/rings/amulets as a gameplay equipment system.
- No fuel or durability-wear system for vehicles.
- No chunk-loaded effects while no player is present.
- Machine status colors: gray = off; green = active; white = missing energy/materials; red = error.
- Smart station: 2×2×1, public, no tiers, consumes blueprints, FIFO queue of 10.
- Storage cell capacity: 2,000,000.
- Chunk anchor radii: 1 / 3 / 5 chunks.
- Mob perception prioritizes hearing over vision.
- The approved expanded resource-catalogue target is 200 distinct metallic materials: elemental metals plus named alloys. The current patch 3.3 feature branch implements 89 elemental entries and 111 alloy entries (200 unique IDs). Preserve the 20 existing metal IDs. Standalone vanilla copper, iron, and gold are excluded; alloy families containing these elements remain distinct alloy entries. Do not implement duplicate IDs; verify registry IDs and resource names for uniqueness before generating content.
- Alloys are not naturally occurring ores. The current generic ore/raw registrations for alloy entries are a provisional game abstraction, not a claim about geology; realistic alloy production recipes and acquisition remain a separate design pass.

## Development workflow
1. Inspect the current code, assets, build configuration, and repository history before changing anything.
2. For non-trivial features, establish the design and implementation plan before coding. Preserve accepted decisions and identify unresolved product choices rather than guessing.
3. Prefer test-first implementation. Add focused automated checks for registries, generated data, and resource consistency as the project grows.
4. Diagnose the first real failure before changing code. Do not hide or bypass errors.
5. Keep changes small and coherent. Avoid duplicate item/block registrations, translation keys, model files, textures, and data definitions.
6. Use official Forge/Minecraft documentation for version-specific APIs; do not assume APIs from other Minecraft or Forge versions.
7. Do not add dependencies or change Forge/Gradle versions without checking compatibility and documenting the reason.
8. Never commit credentials, tokens, passwords, private keys, or local machine data.

## Build and verification
With Gradle 8.1.1 and JDK 17 installed, run:

```bash
gradle --no-daemon build
python -m unittest discover -s tests -v
python scripts/validate_mod.py build/libs/Arcon-0.3.6.jar --source-root src/main
```

Expected distributable:
```
build/libs/Arcon-0.3.6.jar
```

GitHub Actions workflow: `.github/workflows/build.yml`.
CI runs validator unit tests, builds the mod, validates the packaged JAR, and creates a SHA-256 checksum. The current workflow uploads the JAR and checksum as an artifact on pull-request, push, and manual runs (30-day retention). Patch 3.3 PR run #51510835879 confirmed this behavior and uploaded artifact `MetalCore-0.1.0-patch3.3` (artifact ID `17737186883`), expiring 2027-01-23.

Before claiming completion:
- inspect the actual Gradle/CI result;
- confirm the expected JAR exists;
- inspect the JAR contents when resources or registrations changed;
- state whether a Minecraft client/server launch was tested separately;
- never call a compile-only result an in-game test.

## Git and review
- Work on a feature branch; do not make unreviewed changes directly on `main`.
- Open a pull request with a concise summary and verification evidence.
- Merge only after required checks pass. If checks cannot be run or are unavailable, leave the PR open and explain the exact blocker.
- Do not change repository visibility, permissions, collaborators, secrets, or billing settings without explicit user approval.


## Patch 3.4 — full resource forms and visual masters
- All 200 catalogue entries receive ingot, crafting nugget, raw chunk, dust, ore block, and storage block forms.
- Preserve the separate 10 dust ores; expand the crystal catalogue from 10 to 20 types with 10 additional gemstone ores/crystals.
- Approved source masters are immutable repository assets: lapis ore 1.20.1, redstone dust 1.20.1, iron ingot 1.20.1, raw gold-nugget form 1.16.5, crafting nugget form 1.12.2, and the approved 16×16 crystal cluster. The approved storage-block render is retained in `docs/superpowers/references/`.
- Generated textures must preserve each reference silhouette and pixel layout. The ingot pass removes only pale border pixels connected to the outside edge. Ore generation recolors mineral pixels only and preserves the stone base.
- One deterministic palette per material is shared across its ore flecks, raw chunk, ingot, nugget, dust, and tinted storage block.
- Seven creative tabs: Ores, Ingots, Raw Metals, Nuggets, Metal Blocks, Dust, Crystals.
- Metal ores drop raw chunks; dust ores drop dust; crystal ores drop crystals. Silk Touch returns the ore block; Fortune affects normal ore drops.
- Raw chunks can be crafted into matching dust; raw chunks and metal dust smelt/blast into their matching ingots. Each metal has the two storage-block conversions and two nugget conversions.
- Expected generated content: 1,260 item models, 430 block models, 430 blockstates, 430 loot tables, 1,800 recipes, 830 item textures, and 230 ore textures.
- World generation is deliberately excluded from patch 3.4; ore blocks are available from Creative for the initial full-resource test. Generic alloy ore/raw drops remain a gameplay abstraction, not a geological claim.
- CI deliverable name for this patch: `MetalCore-0.1.0-patch3.4`. Do not merge the draft PR without the user's approval.


## Arcon 0.3.5 — expanded mineral resources
- Display/archive name: Arcon; keep internal mod ID metalcore and Java package com.metalcore unchanged for compatibility.
- Preserve all 200 metallic materials and their existing item/block IDs.
- Expand dust-ore resources from 10 to 40 and crystal resources from 20 to 40.
- Every dust ore has its own ore block, dust drop, 16x16 generated texture, item/block model, loot table, and explicit English/Russian names.
- Every crystal resource has its own ore block, crystal drop, 16x16 generated texture, item/block model, loot table, and explicit English/Russian names.
- Approved source masters remain immutable: lapis ore, redstone dust, and crystal cluster. New textures are generated by recoloring those exact masters; no generic placeholder assets or missing texture references are allowed.
- Expected output: 1,360 item models, 480 block models, 480 blockstates, 480 loot tables, 1,800 metal-processing recipes, 880 item textures, and 280 ore textures.
- Ore world generation remains out of scope; ores are registered and available in Creative for initial in-game verification.
- CI build/package validation is not an in-game test.


## Arcon 0.3.6 — world generation and mining progression
- Preserve the 200 metallic materials and expand both independent mineral families to exactly 100 entries: 100 dust ores and 100 crystal ores.
- Every resource retains its dedicated ore block, drop item, EN/RU names, generated 16x16 texture, model, blockstate, and loot table.
- World generation is configured individually for 277 natural ore types: 77 non-synthetic elemental metal ores, 100 dust ores, and 100 crystal ores. Named alloys and synthetic elements do not generate as geological deposits.
- Each generated ore has its own configured feature, placed feature, and Forge biome modifier. Features target both stone and deepslate ore-replaceable blocks and are added to all Overworld biomes at the underground-ores step.
- Per-resource height, vein size, and attempts are explicit in the catalogue. Common resources use broader height ranges and larger/more frequent veins; rare resources use narrow/deep ranges, smaller veins, and fewer attempts.
- Tool progression: 20 early resources require iron-tier tools; the other 257 natural worldgen ores require diamond-tier tools. All remaining registered metal ore blocks are also diamond-tier. Netherite tools satisfy diamond-tier requirements. No unsupported netherite-only tier is claimed.
- Ore hardness and mining speed copy vanilla iron ore properties; no custom slowdown is added.
- Dust and crystal drops roll 1–3 items. Fortune is applied and then clamped to a hard maximum of 3. Silk Touch still returns the ore block.
- Expected generated content: 1,600 item models, 600 block models, 600 blockstates, 600 loot tables, 1,800 metal-processing recipes, 1,000 item textures, 400 ore textures, and 831 worldgen JSON files (277 configured features, 277 placed features, 277 biome modifiers).
- Build and packaged-JAR validation do not prove an in-game Minecraft test. Verify world generation, mining tiers, and drops in a client/world before calling them gameplay-tested.
