# Arcon Industrial Press Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add the industrial press with its supplied art, 3×3 inventory, output, progress UI, local energy buffer and server-authoritative 12-second processing.

**Architecture:** Add a dedicated `PressBlock` and `PressBlockEntity`, following the existing coal-generator registration and energy-cable network patterns. Add a dedicated menu/screen using the supplied PNGs unchanged, and pull energy from the rear-adjacent energy cable into a 1,200 FE local buffer. Use shapeless 3×3 recipes and keep the recipe catalogue data-driven.

**Tech Stack:** Minecraft 1.20.1, Forge 47.2.0, Java 17, Python unittest, generated catalogue resources.

**Spec:** `docs/superpowers/specs/2026-12-27-arcon-industrial-press-design.md`

## Global Constraints
- Mod ID `metalcore`; Java package `com.metalcore`; Java 17; Minecraft 1.20.1; Forge 47.2.0.
- Preserve all seven supplied PNG files byte-for-byte.
- Press buffer 1,200 FE; consumption 4 FE/tick continuously; processing 240 ticks per operation.
- Rear-only energy input; only `energy_cable` is accepted.
- Server owns energy, inventory, progress and output state.
- Current generator implements the user's 9/6/3 frequency tiers by ranking configured ore availability (`attempts / rarity`) and assigning 33 metals to each band; preserve unless reviewed with the user.
- Current 100+150 alloy pair list is deterministic output from the existing generator; preserve unless reviewed with the user.
- The generator and press accept only rear-facing energy-cable connections; all other pipe types are explicitly blocked from both machines.
- Press recipe matching uses stack quantities across the 3×3 grid; exact ingredient quantities are consumed. A single stack may supply multiple repeated ingredients.
- No PR merge without explicit user approval.

## Review Focus
- Press front orientation and rear cable side must agree in all horizontal directions.
- Energy stored in the press must survive cable disconnection and save/reload.
- Idle energy consumption is intentional; blocked output or invalid recipe must not consume input or advance a recipe.
- Menu synchronization must not let client state authoritatively advance machine processing.
- Full output slot, partial output stack, and changing recipes mid-progress must not duplicate or destroy items.

---

### Task 1: Register press block and preserve supplied assets

**Files:**
- Create: `src/main/java/com/metalcore/PressBlock.java`
- Modify: `src/main/java/com/metalcore/ModBlocks.java`
- Modify: `src/main/java/com/metalcore/ModCreativeTabs.java`
- Modify: `scripts/generate_catalog.py`
- Add/replace: `assets/reference/industrial/press_front.png`, `press_back.png`, `press_side.png`, `press_top.png`, `press_front_on.png`, `press_top_on.png`, `press_front_on.png.mcmeta`, `press_top_on.png.mcmeta`
- Test: `tests/test_press.py`

- [ ] Add failing tests for registry/tab membership, placement facing, and exact source texture preservation.
- [ ] Run the targeted tests and verify the failures are due to missing press support.
- [ ] Implement block registration and generated cube models/blockstates with correct front/back/top/side textures.
- [ ] Add a synchronized `lit` blockstate: static art while idle; supplied animated front/top sprite sheets while processing.
- [ ] Run the targeted tests and full Python suite.

### Task 2: Server-authoritative press machine, energy buffer and recipe processing

**Files:**
- Create: `src/main/java/com/metalcore/PressBlockEntity.java`
- Create: `src/main/java/com/metalcore/ModRecipes.java`
- Create: `src/main/java/com/metalcore/PressRecipe.java`
- Create: `src/main/java/com/metalcore/PressRecipeSerializer.java`
- Modify: `src/main/java/com/metalcore/ModBlockEntities.java`
- Modify: `src/main/java/com/metalcore/ModBlocks.java`
- Modify: `scripts/generate_catalog.py`
- Test: `tests/test_press.py`

- [ ] Add failing tests for 1,200 FE capacity, 4 FE/t continuous idle consumption, 240-tick processing, server-only ticking, output blocking, NBT persistence, and rear-only energy-cable input.
- [ ] Verify the tests fail for missing press block entity behavior.
- [ ] Implement energy pull from rear cable, local buffer, processing, output insertion and persistence.
- [ ] Keep recipe lookup shapeless across all 9 input slots. Do not generate any unapproved 9/6/3 cost mapping or alloy-pair catalogue.
- [ ] Run the targeted tests and full Python suite.

### Task 3: Menu, synchronized GUI and supplied art

**Files:**
- Create: `src/main/java/com/metalcore/PressMenu.java`
- Create: `src/main/java/com/metalcore/PressScreen.java`
- Modify: `src/main/java/com/metalcore/ModMenuTypes.java`
- Modify: `src/main/java/com/metalcore/ArconClientEvents.java`
- Modify: `scripts/generate_catalog.py`
- Add/replace: `assets/reference/industrial/press_panel.png`, `press_arrow_full.png`, `press_energy_fill.png`
- Test: `tests/test_press.py`

- [ ] Add failing tests for all slot coordinates, panel dimensions, progress direction, energy-fill direction and client screen registration.
- [ ] Verify the tests fail because press menu/screen/assets are missing.
- [ ] Implement 9 input slots, one output slot, vanilla inventory below the panel, left-to-right progress and bottom-to-top energy fill. Preserve panel art unchanged.
- [ ] Run the targeted tests and full Python suite.

### Task 4: Full CI and artifact

- [ ] Run catalogue/resource generation.
- [ ] Run Forge build, JAR validation and dedicated server smoke test.
- [ ] Review generated assets and packaged JAR entries.
- [ ] Open a draft PR stacked on PR #48; do not merge.
- [ ] Report in-game client QA separately from CI/server verification.

## Current Status — 2026-12-27

- Task 1: press registration, supplied static/animated art and idle/active blockstate implemented.
- Task 2: press block entity, 1,200 FE buffer, 4 FE/t consumption, 240-tick processing, rear-only energy input, NBT persistence, dedicated machine-only recipe type/serializer and stack-aware ingredient consumption implemented.
- Task 3: 3×3 input menu, output slot, supplied GUI panel, progress and energy textures integrated.
- Task 4: generated 599 machine-only recipes (99 base-metal plates + 250 alloy products + 250 alloy plates); all alloy and alloy-plate items/models/textures are registered and Creative-accessible. Pipe compatibility excludes fluid, gas and item pipes from generator and press.
- Latest CI run #52096537196 on commit `a9ed89f207c1563deeede3e171d0ed59afbb4d39` passed 172 tests, resource generation/validation, Forge build, packaged-JAR validation and dedicated Forge server startup. Artifact ID `17970962175`, expires 2027-01-26; digest `sha256:d611b5c4c949d0ad84ffc5ee800014eaf960e4769f1c5b78bc293a530779c079`.
- Client-side in-game QA is the remaining gate. The press survival crafting recipe is intentionally deferred; crusher and sound work are not included.

## Completion Gate
Code and CI tasks 1–4 are complete. Do not mark the press/generator milestone gameplay-verified until Minecraft client QA confirms generator fuel/heat/output, energy transfer through the cable network, plate/alloy processing, pipe exclusions, press GUI/animations/output/persistence, and AK first-/third-person visuals. Do not begin crusher or sound work until the user tests the generator and press together and directs continuation.
