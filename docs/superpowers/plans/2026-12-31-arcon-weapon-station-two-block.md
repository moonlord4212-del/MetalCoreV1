# Two-block weapon station implementation plan

Date: 2026-12-31
Design: `docs/superpowers/specs/2026-12-31-arcon-weapon-station-two-block-design.md`

## Task 1 — Asset inventory and contract tests
- Inspect the exact files in ORUZH.zip and map model texture variables, blockstate variants, and front orientation.
- Add contract tests for the 2x1x1 state properties, placement, paired-half cleanup, one-drop semantics, and preserved NBT/menu identifiers.
- Run the targeted tests and confirm they fail for the expected missing multiblock behavior before production edits.

## Task 2 — Two-block state and placement
- Add a horizontal half property (LEFT/RIGHT) to WeaponStationBlock alongside FACING.
- Calculate the world-space right/left offset from FACING consistently with the supplied model orientation.
- Override placement validation and placement handling so both target positions are checked before either state is committed.
- Consume one item only for successful placement; ensure offhand and creative behavior match vanilla placement semantics.
- Add the partner half atomically and create the single canonical block entity on the left half.

## Task 3 — Shared interaction and lifecycle
- Resolve either half to the canonical left-half position before opening the existing WeaponStationBlockEntity menu.
- Keep menu validity anchored to the canonical position and accept interaction from either half.
- Add guarded paired removal so breaking either half removes the partner without recursive duplicate drops.
- Drop the single station item and inventory contents exactly once; account for creative destruction and explosion/removal paths.
- Prevent block-entity creation on the non-owning half and clean up stale/orphan states safely.

## Task 4 — Assets and rendering
- Add the supplied blockstate and model JSON under the registered `metalcore:weapon_station` asset paths.
- Copy supplied textures unchanged and preserve the archive's left/right orientation (no mirrored front details).
- Verify all model texture references resolve and all four FACING rotations display the correct pair.

## Task 5 — Save compatibility and automated verification
- Preserve existing NBT keys and data format for the canonical block entity.
- Define and test safe behavior for old single-block station saves; do not silently discard inventory or unlocked-category state.
- Run targeted Python contracts, full Python suite, generated-resource checks, Forge compilation/build, packaged JAR checks, and dedicated Forge server startup via CI.
- Review the complete branch diff and report deferred items. In-game placement, all four rotations, interaction, break/drop, and save/reload checks remain required after the user installs the JAR.

## Commit boundaries
- Keep all work on `feature/arcon-weapon-station-two-block`.
- No merge and no PR merge without explicit user permission.
- Keep unrelated metal crafting table changes out of this branch; only its own texture task is a later separate block.
