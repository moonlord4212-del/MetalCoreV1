# Arcon Axe Enchantments — Implementation Plan (2026-12-29)

## Status
Implementation is in progress on feature/arcon-axe-enchantments, draft PR #89. Do not merge without explicit user approval.

## Completed in source
- [x] Reduce axe catalogue to the four approved enchantments; retain the approved chance curves.
- [x] Add server-side axe drop handling for extra logs, species bark and extra leaf loot-table rolls.
- [x] Register separate bark items for vanilla 1.20.1 tree species and Nether stems using existing Arcon icon temporarily.
- [x] Add persistent world SavedData for player-placed logs/leaves.
- [x] Add unlimited connected log/leaf traversal over already-loaded chunks.
- [x] Add Python regression tests and update JAR validator's catalogue count/runtime-class expectations.
- [x] Document the old-save provenance limitation.

## Remaining
- [ ] Pass the latest GitHub Actions run, including packaged-JAR validation and dedicated-server startup.
- [ ] Inspect the packaged JAR for all four enchantments, bark items/models/localizations, runtime classes and mixin registration.
- [ ] Resolve any CI findings and rerun the full workflow.
- [ ] Update private Notion Engineering Home with final implementation status and verification evidence.
- [ ] User/Kent Minecraft client/world QA: bonus quantities at each level, bark species mapping, leaf-specific loot tables, connected forest behavior, player-placed block protection, world save/reload and large forests.

## Important constraint
The provenance marker covers placements made after the update. Pre-existing player-placed logs/leaves in old saves cannot be reliably identified by Minecraft 1.20.1; the mechanic must not be treated as safe for established builds until that compatibility gap is resolved.
