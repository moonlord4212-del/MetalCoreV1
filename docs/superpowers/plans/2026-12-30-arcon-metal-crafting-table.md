# Implementation Plan: Arcon Metal Crafting Table

## Spec

`docs/superpowers/specs/2026-12-30-arcon-metal-crafting-table-design.md`

## Tasks

- [x] Add stable block, block-entity, menu, and client-screen registrations.
- [x] Implement the persistent 3×3 crafting grid and NBT save/load.
- [x] Implement recipe lookup through the standard crafting recipe type.
- [x] Consume recipe ingredients and return recipe remainder items.
- [x] Keep the result transient and recompute it after grid changes.
- [x] Drop stored grid contents when the block is broken.
- [x] Add the approved eight-iron-plates plus central vanilla crafting-table recipe.
- [x] Add the block to the existing industrial Creative tab.
- [x] Add source-contract and generated-resource tests.
- [ ] Run full CI: unit tests, resource generation, Forge compilation, packaged-JAR validation, and dedicated-server startup.
- [ ] Review the built JAR and CI artifact.
- [ ] Complete Minecraft client/world QA; CI cannot verify GUI interaction or in-world persistence.

## Status

Implementation is committed to `feature/arcon-0.6.3-metal-crafting-table`, stacked on the open weapon-station branch. No pull request has been merged. Visuals use the vanilla crafting-table GUI and an existing Arcon block texture until the original archive is available.
