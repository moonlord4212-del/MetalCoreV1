# Arcon machine persistence contract

**Status:** Implemented guard baseline for Arcon 0.5.9.  
**Date:** 2026-12-28  
**Scope:** Existing machine BlockEntity save data only. This document does not authorize registry renames, gameplay changes, or a broad machine rewrite.

## Why this exists

Minecraft stores placed block entities and their state in world chunks. A later Arcon build must continue to recognize the same block-entity registry IDs and interpret the saved fields. If the code changes a field name or its meaning without a migration, the machine can lose its inventory, stored energy, progress, or fuel state when the chunk is loaded.

A save-format version is separate from the mod version and separate from the Forge registry ID. It describes the structure and meaning of one machine's persisted data.

## Current inventory

| Block entity registry ID | Persistent data | Save logic version | Compatibility behavior |
|---|---|---:|---|
| `metalcore:coal_generator` | `GeneratorLogicVersion`, `Fuel`, `BurnTicksRemaining`, `TotalBurnTicks`, `HeatTicks`, `OutputPower`, `OutputRampUpRemainder`, `RefuelGraceActive`, `RefuelGraceTicksRemaining`, `ShutdownTicksElapsed`, `ShutdownStartHeat`, `ShutdownStartPower` | 3 | Existing migration converts pre-v3 heat/burn timing using the historical v1/v2 scales. Preserve this logic and all field names unless a tested migration replaces them. |
| `metalcore:press` | `PressLogicVersion`, `Inventory`, `EnergyStored`, `Progress`, optional `ActiveRecipe` | 1 | Previous saves were legacy unversioned saves with no version marker; they are version 0. Version 0 already used the same field layout as version 1, so loading does not transform values. New saves write `PressLogicVersion: 1`. Unknown negative or future versions are rejected rather than silently interpreted as the current layout. |
| `metalcore:energy_cable` | No independent machine NBT state | — | The cable exposes a network capability; it does not persist energy or a private inventory. Do not introduce stored energy without a separate design and migration. |

### Transient generator output

The generator's `availableEnergy` is a per-tick extraction budget, not stored energy. It is intentionally not written to NBT and is reset to zero after loading. Persisting it would risk duplicating a one-tick energy budget across a world reload.

## Rules for future changes

1. Keep the existing BlockEntity registry IDs stable. A registry rename is a separate compatibility project and requires a complete reference inventory plus old-world load tests.
2. Keep every persisted key and its meaning stable by default. Renaming, removing, changing type, or changing units requires an explicit migration.
3. Increment only the affected machine's save logic version when its persisted schema or interpretation changes. Do not increment it for cosmetic changes or unrelated refactors.
4. For every version transition, document the old and new field meanings and add tests for the conversion. Do not use the mod release number as the save schema version.
5. Preserve unknown data only when the format and API support doing so safely; never silently drop fields that the current code does not understand.
6. Treat a missing press version marker as legacy version 0. Keep the v0 interpretation explicit until a real migration is required.
7. Do not add a generic base class or a shared migration framework until a second machine demonstrates the same concrete need.

## Verification boundary

The automated checks in `tests/test_save_compatibility.py` are source-contract guards. They verify that registered IDs remain present, persisted keys are paired between save and load, the generator's existing migration remains explicit, the press version marker and legacy-v0 behavior remain explicit, and the cable does not accidentally acquire untracked persistent state.

These are **not a real NBT round-trip test** and do not prove that a historical Minecraft world loads. The repository currently has no verified old-world save fixture. A real old-world fixture must be created from a known released build and tested through load → save → reload before claiming full old-world compatibility. Do not fabricate a fixture from guessed NBT.

Dedicated-server startup is also not a substitute for loading an old world containing these machines. Minecraft client/world QA remains a separate gate.
