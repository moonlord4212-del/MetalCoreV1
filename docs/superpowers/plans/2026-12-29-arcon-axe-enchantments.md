# Arcon Axe Enchantments — Implementation Plan (2026-12-29)

## Status
Implementation is in progress on feature/arcon-axe-enchantments, draft PR #89. Do not merge without explicit user approval.

## Completed in source
- [x] Reduce axe catalogue to the four approved enchantments; retain the approved chance curves.
- [x] Add server-side axe drop handling for extra logs, species bark and extra leaf loot-table rolls.
- [x] Register separate bark items for vanilla 1.20.1 tree species and Nether stems using existing Arcon icon temporarily.
- [x] Add persistent world SavedData for player-placed logs/leaves.
- [x] Add connected log/leaf traversal over already-loaded chunks with the approved 64-block cap per activation.
- [x] Enforce the 64-block cap in the actual BFS traversal, counting the initially broken block.
- [x] Generate drops for additional felled blocks with the held axe passed into the loot table, then remove blocks without duplicate drops.
- [x] Add regression assertions for the cap, loaded-chunk boundary and held-tool loot context.
- [x] Add Python regression tests and update JAR validator's catalogue count/runtime-class expectations.
- [x] Document the old-save provenance limitation.

## Remaining
- [x] Pass the latest GitHub Actions run #52460957664: unit tests, resource generation, Forge build, packaged-JAR validation, dedicated-server startup, SHA-256 and artifact upload.
- [x] Inspect the packaged JAR: all four enchantments, ten bark models, required runtime classes, mixin registration, content/enchantment catalogues and bolt icon are present; embedded SHA-256 matches the downloaded JAR.
- [ ] Resolve any CI findings and rerun the full workflow on the latest head, including the held-tool loot-context fix.
- [x] Update private Notion Engineering Home with final implementation status and verification evidence.
- [ ] User/Kent Minecraft client/world QA: bonus quantities at each level, bark species mapping, leaf-specific loot tables, connected forest behavior, player-placed block protection, world save/reload and large forests.

## Important constraint
The provenance marker covers placements made after the update. Pre-existing player-placed logs/leaves in old saves cannot be reliably identified by Minecraft 1.20.1; the mechanic must not be treated as safe for established builds until that compatibility gap is resolved.
