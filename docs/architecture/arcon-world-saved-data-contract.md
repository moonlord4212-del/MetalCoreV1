# Arcon world SavedData persistence contract

**Status:** Source inventory and compatibility guard baseline; no runtime format changes.
**Date:** 2026-12-29
**Scope:** World-level SavedData owned by Arcon. Machine BlockEntity NBT is documented separately in [arcon-machine-persistence-contract.md](arcon-machine-persistence-contract.md).

## Why this exists

Minecraft stores SavedData separately for each world dimension. Arcon must keep each storage key and each payload field stable so an update can continue reading data written by an earlier build. A change to the meaning or layout of saved fields needs an explicit, tested migration; the mod release number is not a data version.

## Current inventory

| Storage key | Owner | Persisted fields | Current load behavior |
|---|---|---|---|
| `metalcore_player_placed_wood` | `ArconPlacedWoodData` | `positions`: long array of packed block positions | Reads `positions` with `getLongArray`; a missing field behaves as an empty array. No explicit data-version marker. |
| `metalcore_player_placed_dig_blocks` | `ArconPlacedDigData` | `positions`: long array of packed block positions | Reads `positions` with `getLongArray`; a missing field behaves as an empty array. No explicit data-version marker. |
| `metalcore_green_thumb_farmland` | `ArconHoeData` | `positions`: long array; `levels`: integer array, paired by index | Reads only up to the shorter array length and retains entries whose level is positive. No explicit data-version marker. |

All three stores are loaded through `ServerLevel#getDataStorage().computeIfAbsent` and call `setDirty()` when tracked data changes. The arrays are the persisted format; Java collection types are only the in-memory representation.

The projectile `ArconBoltEntity` extends vanilla `AbstractArrow` and currently adds no custom persisted fields. Its entity registry identity and vanilla projectile persistence are separate from these SavedData contracts.

Machine BlockEntity formats are tracked separately:
- Coal generator: `metalcore:coal_generator`, save logic version 3, with explicit conversion for historical v1/v2 timing scales.
- Industrial press: `metalcore:press`, save logic version 1; an unversioned save is treated as legacy version 0 because the field layout is unchanged.
- Energy cable: `metalcore:energy_cable`, no independent machine NBT state.

## Compatibility rules

1. Keep the three SavedData storage keys stable. Renaming a key makes existing world data appear absent and can silently reset the associated tracking.
2. Keep the persisted field names and types stable: `positions` remains a long array; farmland `levels` remains an integer array paired with `positions` by the same index.
3. Never sort, filter, or rewrite one farmland array independently of the other. The index is the association between a farmland position and its enchantment level.
4. A change to the field layout or meaning requires an explicit data-version marker, a deterministic migration/default for each supported older version, and regression tests.
5. Do not introduce a generic SavedData migration framework until a second concrete format demonstrates that shared machinery is needed.
6. Source-contract tests protect names and read/write symmetry. They do not prove that Minecraft can load a real historical world.

## Known old-world limitations

- Forest-felling protection records player placements observed after this tracking system is installed. Pre-existing player-placed logs and leaves have no marker, so the current data cannot reliably distinguish them from naturally generated tree blocks.
- Earthmover protection has the same provenance limit for pre-existing player-placed sand, red sand, gravel, and soul sand. The old world does not contain a trustworthy marker for those placements.
- Green Thumb reads only positions and levels present in its SavedData. No backfill for farmland created before tracking was identified; its previous enchantment level cannot be reconstructed from the current payload if no entry exists.
- There is no verified historical-world fixture and no real NBT load → save → reload test for these three stores. A clean new-world server startup is not old-world compatibility evidence.

Do not fabricate an old-world fixture from guessed NBT. A valid fixture must be produced by a known earlier Arcon build and then tested through load, save, and reload. Until that exists, describe the above as source-level compatibility contracts and known limitations, not proven historical-world compatibility.


## Removed enchantment registry decision — 2026-12-29

The user explicitly chose **not** to preserve removed Arcon enchantments for old saves. Do not add inert placeholder enchantments, registry remapping, or a `MissingMappingsEvent` compatibility handler for them. The 33 removed bow/crossbow enchantments and the four unfinished melee enchantments are not part of the active registry. If these mechanics are wanted later, design and implement them again as new work; do not restore the retired registry identities for save compatibility.

This is an intentional compatibility break. This project does not promise that old enchanted items retain those removed enchantments after loading under this version. No replacement behavior or automatic migration is to be added unless the user explicitly changes this decision.

## Verification boundary

`tests/test_world_saved_data_compatibility.py` checks stable storage keys, persisted field names, paired-array handling, and this contract's documented limitations. It is a source-contract guard only. No gameplay, registry, save-format, or runtime code is changed by this documentation/test block.
