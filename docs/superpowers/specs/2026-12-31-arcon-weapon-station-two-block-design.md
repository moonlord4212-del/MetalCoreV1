# Arcon two-block weapon station design

Date: 2026-12-31

## Intent
Convert the existing weapon station from one block to the supplied two-block 2x1x1 construction while preserving its existing blueprint categories, inventory, unlocked-category state, menu behavior, and save data. Use the supplied ORUZH.zip models and textures without mirroring the left/right front details.

## Approved behavior
- The station occupies two horizontally adjacent blocks, left and right when viewed from the front.
- The player places one station item; placement succeeds only when both positions are replaceable and valid.
- Both halves share one logical inventory and one block entity. The left half is the canonical owner; the other half resolves to it.
- Interacting with either half opens the same menu.
- Breaking either half removes the complete station and drops exactly one station item plus the stored inventory contents exactly once.
- A failed placement leaves the world unchanged and consumes no item.
- Horizontal orientation is supported in all four directions. The visual left/right arrangement must remain correct when rotated.
- Existing seven blueprint categories, consumed blueprint unlock flow, selected category, six component slots, and NBT persistence are retained. Weapon assembly remains unavailable.

## Compatibility and safeguards
- Preserve the existing registry ID `metalcore:weapon_station` and item ID.
- Existing single-block stations in saved worlds must remain loadable. Migration behavior must not silently delete inventory or unlocked categories; determine and test a safe upgrade path before implementation.
- Prevent duplicate block-entity creation, double drops, orphan halves, and recursive break callbacks.
- Keep the existing menu's access distance and validity checks anchored to the canonical half.
- No changes to weapon assembly, blueprint categories, recipes, or unrelated stations.

## Assets
Use the supplied `ORUZH.zip` block models, blockstate, and textures. Respect the archive's stated front orientation and do not mirror the two front automatic-weapon details.

## Approaches considered
1. Two independent block entities synchronized across halves: rejected because it duplicates state and complicates save/drop correctness.
2. One canonical block entity with a paired second half: selected because it preserves the existing inventory/menu state in one place and makes one-drop semantics tractable.
3. Replace the station with a multiblock entity framework: rejected as unnecessary scope for a fixed 2x1x1 structure.

## Acceptance checks
- Placement in each of four horizontal orientations creates exactly two correct halves.
- Placement fails atomically if the second position is blocked.
- Use on either half opens the same inventory and category state.
- Breaking either half removes both and drops one station item; inventory contents drop once.
- Save/reload preserves inventory, unlocked categories, and selected category.
- Existing one-block save compatibility is explicitly tested or documented with a safe migration.
- Automated tests and Forge build pass; in-game verification remains separate.
