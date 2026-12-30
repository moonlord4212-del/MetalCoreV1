# Arcon Weapon Station GUI Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [x]`) syntax for tracking.

**Goal:** Add the weapon-station block and a working seven-category GUI foundation without implementing weapon assembly or guessing component meanings.

**Architecture:** Add a dedicated block entity with one category blueprint slot and six generic component slots. A menu synchronizes the selected category and unlock bitmask; a custom screen draws the 230×236 GUI using vanilla drawing primitives because the original artwork archive is not present in the branch.

**Tech Stack:** Minecraft 1.20.1, Forge 47.2.0, Java 17, existing Python unittest/resource-generation/Gradle CI.

**Spec:** `docs/superpowers/specs/2026-12-30-arcon-weapon-station-gui-design.md`

## Global Constraints
- Stable block ID `weapon_station`; package `com.metalcore`; Java 17; Minecraft 1.20.1; Forge 47.2.0.
- Seven categories in this order: pistols, smg, rifles, snipers, shotguns, chemical, machineguns.
- Blueprint slot at (121,48); consume only a matching blueprint to unlock its category.
- Persist inventory, unlock bitmask and selected category; preserve unlock bitmask in dropped station item.
- Component slots are generic; do not assign module names/types or compatibility rules.
- GUI 230×236; component slots 18×18; result placeholder (38,107); disabled Create control (162,110), 58×18; inventory x=50+18*i, y=151/169/187; hotbar y=213.
- No weapon crafting, output item, module registrations, guessed silhouettes, sounds, or invented station recipe.
- Do not merge any PR without explicit user approval.

## Review Focus
- Wrong-category blueprint must not enter the slot or unlock the selected category.
- A repeated blueprint for an already-unlocked category must not be consumed.
- Block removal must drop all stored components and preserve unlock state on the dropped station item.
- A category with five slots must not expose a phantom sixth visible slot; six-slot categories must expose all six.
- Switching categories while a blueprint or component is in a slot must not lose or misroute items.

---

### Task 1: Contract tests, registry and persistent station block

**Files:**
- Create: `tests/test_weapon_station.py`
- Create: `src/main/java/com/metalcore/WeaponStationBlock.java`
- Create: `src/main/java/com/metalcore/WeaponStationBlockEntity.java`
- Modify: `src/main/java/com/metalcore/ModBlocks.java`
- Modify: `src/main/java/com/metalcore/ModBlockEntities.java`
- Modify: `src/main/java/com/metalcore/ModItems.java`
- Modify: `src/main/java/com/metalcore/ModCreativeTabs.java`
- Modify: `scripts/generate_catalog.py`
- Create: blockstate/model/item-model/loot-table JSON resources for `weapon_station`

**Interfaces:**
- `WeaponStationBlockEntity.getInventory(): ItemStackHandler` exposes seven slots (0 blueprint, 1–6 generic components).
- `WeaponStationBlockEntity.getContainerData(): ContainerData` synchronizes selected category and unlock bitmask.
- `WeaponStationBlockEntity.isBlueprint(ItemStack): boolean` identifies the seven blueprint IDs.
- `WeaponStationBlockEntity.getUnlockedMask(): int` returns the seven-bit unlock mask.

- [x] Add failing contract tests for registry IDs, blueprint categories, NBT persistence, drop preservation, and absence of weapon crafting.
- [x] Push tests first and confirm the CI run fails for the expected missing station support.
- [x] Register the custom block, block entity, seven single-stack blueprint items, Creative tab entries, model/blockstate and localization keys.
- [x] Implement versioned inventory/unlock persistence, matching blueprint consumption, duplicate-unlock protection and component drops.
- [x] Add the station loot table that copies the unlock bitmask into the dropped station item.
- [x] Run the targeted tests and full unit-test suite through GitHub Actions.

### Task 2: Menu and seven-category GUI

**Files:**
- Create: `src/main/java/com/metalcore/WeaponStationMenu.java`
- Create: `src/main/java/com/metalcore/WeaponStationScreen.java`
- Modify: `src/main/java/com/metalcore/ModMenuTypes.java`
- Modify: `src/main/java/com/metalcore/ArconClientEvents.java`
- Modify: `tests/test_weapon_station.py`

**Interfaces:**
- `WeaponStationMenu.clickMenuButton(Player, int): boolean` selects one of seven categories.
- `WeaponStationMenu.getSelectedCategory(): int` reads synchronized station data.
- `WeaponStationMenu.getUnlockedMask(): int` reads synchronized unlock state.
- `WeaponStationMenu.updateSlotPositions(): void` moves the six generic component slots to the active category's recorded coordinates and hides unused slots.

- [x] Add failing tests for all seven coordinate sets, GUI dimensions, inventory coordinates, blueprint prompt, and disabled Create control.
- [x] Implement category-specific slot positions, the locked/open states, blueprint slot filtering, item movement and server-side tab selection.
- [x] Draw the panel, tabs, frames, labels and disabled assembly control with vanilla `GuiGraphics`; no missing or invented PNGs.
- [x] Register the screen and run the full test suite.

### Task 3: Full CI and review

- [x] Run resource generation, full Python unit tests, Forge build, packaged-JAR validation and dedicated Forge server startup.
- [x] Inspect changed files and confirm no weapon recipe/module mapping was added.
- [x] Open/update a draft PR targeting the crusher feature branch; do not merge.
- [x] Report CI verification separately from Minecraft client/world QA.

## Completion Gate
The code block is complete only after tests and all CI gates pass. Minecraft client/world QA remains the sole outstanding task only after that point. Do not claim in-game verification from CI.


## Final CI result — 2026-12-30

- CI-verified implementation head: `d2c0c0d7e8747789d9234dc7c8de81a3617c9642`; the later plan-status update is documentation-only.
- CI run: [#52710300243](https://github.com/moonlord4212-del/MetalCoreV1/actions/runs/52710300243), success.
- 367 Python tests passed; resource generation passed; Forge build passed; packaged JAR validation passed; dedicated server reached `Done`; checksum and artifact upload succeeded.
- Artifact ID: `18223888392`, expires 2027-01-29.
- PR #94 is open, draft, unmerged, and stacked on PR #93.
- Only Minecraft client/world QA remains. Verify actual GUI rendering, tab switching, matching blueprint consumption/unlock, inventory movement, save/rejoin, and block-break/drop/re-place persistence.
