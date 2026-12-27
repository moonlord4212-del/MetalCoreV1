# Crystal Catalogue Extraction Implementation Plan

> Test-first plan for the second catalogue pilot.

**Goal:** Move all 24 crystal records and their current per-crystal properties to a versioned JSON source without changing generated resources or gameplay.

**Architecture:** A strict `load_crystal_catalogue()` reads authored records. `make_catalog()` combines each record with the existing shared `WORLD` mapping to derive biome/host/Y values. The existing generator remains the sole output pipeline.

**Spec:** `docs/superpowers/specs/2026-12-28-crystal-catalogue-pilot-design.md`

## Global constraints

- Preserve all current crystal IDs, order, names, world assignments, colors, attempts, rarity, tool tiers, hardness and resistance.
- Preserve existing Forge registry IDs, generated paths, models, textures, loot, smelting and worldgen output.
- Do not change `WORLD`, vein-size policy, other catalogue families or runtime Java code.
- Keep generated `build/generated/**` disposable.
- Keep PR draft and unmerged.

## Task 1 — Characterize the crystal source

- [ ] Add exact roster/property snapshot tests for all 24 crystals.
- [ ] Add strict loader schema tests: unsupported schema, wrong catalogue, missing/unknown fields, blank/non-string values, duplicate/invalid IDs, invalid world, invalid color, invalid numeric values.
- [ ] Add cosmetic-rename output-equivalence test.
- [ ] Add one-world-change test proving only the corresponding worldgen host/height/biome files and aggregate catalogue JSON change.
- [ ] Add source-order test proving each crystal's properties remain attached to its stable ID when entries are reordered.
- [ ] Run focused tests and confirm RED only for missing JSON source/loader.

## Task 2 — Extract authored data

- [ ] Add `src/main/resources/data/metalcore/catalog/crystals.json`, schema version 1, with the exact current 24 records and explicit per-crystal properties.
- [ ] Implement strict loader validation.
- [ ] Replace only the `CRYSTAL_ROWS`/index-derived crystal construction in `make_catalog()`.
- [ ] Keep `WORLD` as the shared world-to-biome/host/Y mapping.
- [ ] Do not change resource writers or runtime behavior.

## Task 3 — Verify equivalence

- [ ] Run focused crystal catalogue tests GREEN.
- [ ] Run all Python tests and catalogue/resource generation.
- [ ] Confirm generated output equivalence and inspect the changed-file diff.
- [ ] Run Forge build, JAR validation and dedicated-server startup in CI.
- [ ] Report that Minecraft client/world QA has not been performed.

## Completion evidence

To be filled only after the final commit and CI run are verified.
