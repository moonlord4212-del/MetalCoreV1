# Arcon — agent and contributor instructions

## Source of truth
- This repository is authoritative for code, assets, Gradle configuration, build workflows, and release artifacts.
- Durable project decisions are maintained in the private Notion Engineering Home. Do not copy source code or full chat transcripts into Notion.
- Project context: https://app.notion.com/p/43fe1977555e8103be78dc853c8ace26

## Fixed technical target
- Minecraft 1.20.1; Forge 47.2.0; Java 17; Gradle 8.1.1 in CI.
- Mod ID: `metalcore`; Java package: `com.metalcore`.
- Project/release name: Arcon; current target artifact: `build/libs/Arcon-0.4.6.jar`.
- There is no Gradle Wrapper. Do not assume `./gradlew` exists.

## Preserved Arcon resource foundation (0.4.0–0.4.2)
- Do not migrate old 0.3.x catalogues, IDs, counts, recipes, tabs, or worldgen records automatically. Arcon 0.4.3 must continue from the verified 0.4.2 baseline and preserve its accepted resource catalogues, recipes, tabs, and world generation.
- Preserve the six material Creative tabs: Руда, Слитки, Сплавы, Блоки, Пыль, Кристаллы. Arcon 0.4.3 adds one separate Книги зачарований tab; do not create per-category enchantment tabs.
- Base-metal ore drops a raw chunk only; chunks smelt to their matching ingots.
- Each base metal has ingot, nugget, plate, and storage block. Nine nuggets make an ingot; nine ingots make a storage block; two identical ingots make that metal's plate.
- Mineral-dust ores drop mineral dust. Crystal ores drop crystals. No raw-chunk-to-dust or dust-to-ingot recipe.
- Metal dusts are made only by dedicated recipes from selected base-metal ingots.
- Every ore has a specific world/planet, host tag, Y range, vein size, attempts, rarity, and mining tier.
- Planet-exclusive ores use dedicated biome tags. Addon datapacks must add biome IDs unique to that dimension and host blocks to the matching planet tags.
- Alloys are Creative-only material entries with explicit composition ratios. No alloy recipes, press, UI, production, or alloy use in recipes in 0.4.0.
- Catalogues are extensible. Counts are current starting content, not immutable targets.
- Use only the approved 16x16 shape templates in assets/reference. Do not silently substitute unrelated old infographic assets.

## Current release line — Arcon 0.4.6

- Active review branch: `feature/arcon-0.4.4-bow-accuracy`; Draft PR #18 is the consolidated Arcon 0.4.6 bow-enchantment review.
- Arcon 0.4.6 preserves the 295-entry catalogue and adds runtime hooks for all 32 bow enchantments. The implementation uses bow-only projectile tagging, Forge bow events, common BowItem/AbstractArrow mixins, and registered damage-over-time effects.
- At commit `82e85b9dc679d46a0312f27e9e27fa37a79818ad`, GitHub Actions runs #51746134211 (push) and #51746139510 (pull request) passed unit tests, catalogue generation, Forge compilation, packaged-JAR validation, and dedicated-server startup. Actual Minecraft client/world gameplay testing remains outstanding; do not equate CI/server startup with in-game QA.

## Historical release line — Arcon 0.4.3

- Active branch: `feature/arcon-0.4.3-enchantment-system`.
- Draft PR: [#14](https://github.com/moonlord4212-del/MetalCoreV1/pull/14), based on `fix/arcon-0.4.2-gameplay-qa` at `b24de5daa066771fe96562df77fde337b5388a3b`.
- Continue from 0.4.2. Do not use the abandoned `feature/arcon-4.0.0-foundation` line.
- The catalogue contains 295 unique enchantment registrations across 11 item categories. Registration, localization, Creative book display, anvil handling, enchanting-level handling and a subset of gameplay hooks exist; many of the 295 effects remain data-only or partial. Never describe all entries as fully functional.
- The physical crossbow bolt uses `BoltItem` and `ArconBoltEntity`; shrapnel creates separate bolt entities. The in-flight renderer and actual client gameplay behavior require separate visual/in-game verification.
- Keep the PR draft and do not merge or publish a release without explicit user approval.

## Preserved broader gameplay constraints
- No raider system.
- No jewelry/rings/amulets as an equipment system.
- No fuel or durability-wear system for vehicles.
- No chunk-loaded effects while no player is present.
- Machine status colors: gray = off; green = active; white = missing energy/materials; red = error.
- Smart station: 2×2×1, public, no tiers, consumes blueprints, FIFO queue of 10.
- Storage cell capacity: 2,000,000.
- Chunk anchor radii: 1 / 3 / 5 chunks.
- Mob perception prioritizes hearing over vision.

## Development and verification
1. Inspect current source, build configuration, assets, and repository history before changing code.
2. Keep the catalogue generator as the single source for generated registrations/resources. Do not hand-maintain duplicate JSON.
3. Add tests for catalogue integrity, generated resource completeness, and recipe/worldgen constraints.
4. Use APIs for Minecraft 1.20.1 / Forge 47.2.0 only; verify version-specific assumptions.
5. Diagnose the first real failure. Do not suppress or bypass errors.
6. Never commit credentials, tokens, passwords, private keys, or local machine data.

Run:
```bash
python -m pip install -r requirements-build.txt
python -m unittest discover -s tests -v
python scripts/generate_catalog.py
gradle --no-daemon build
python scripts/validate_mod.py build/libs/Arcon-0.4.6.jar
```

A successful CI build proves compilation and packaging, not an in-game launch. Report separately whether the mod compiled, packaged, launched, and was tested in a Minecraft world.

## Git and review
- Work on feature branches; do not change main directly.
- Keep pull requests open for review. Never merge without explicit user approval.
- Do not change repository visibility, permissions, collaborators, secrets, or billing settings without explicit approval.
