# Arcon 0.4.9 — Multi-bobber fishing implementation plan

> **For agentic workers:** Use the native inline execution workflow; complete each task and verification before starting the next.

**Goal:** Implement «Многопоплавковая оснастка» so each of 2–14 real bobbers yields independently while sharing synchronized bite timing.

**Architecture:** Keep the vanilla first FishingHook as the master, spawn additional vanilla FishingHook entities, synchronize their bite timers/state from the master, and intercept vanilla rod retrieval to retrieve every hook in the rig. The catalogue remains the source of bobber counts.

**Tech Stack:** Minecraft 1.20.1, Forge 47.2.0, Java 17, Mixin, Python unittest, GitHub Actions.

**Spec:** `docs/superpowers/specs/2026-12-25-arcon-multi-bobber-design.md`

## Global Constraints

- Keep the feature on `feature/arcon-0.4.9-fishing-rod-enchantments`; do not merge.
- Keep the change limited to the multi-bobber enchantment.
- Preserve vanilla fishing loot generation and per-hook Forge fishing events.
- Use actual FishingHook entities; no multiplied drops from a single hook.
- Do not modify textures or other resources.
- Distinguish CI/server startup from in-world gameplay verification.

## Review Focus

- No enchantment or level zero must preserve exactly one vanilla bobber.
- Levels I–IX must produce the exact catalogue counts 2–10; level X must produce 14.
- Retrieving with no catch must still remove every bobber and clear the rig.
- A removed master hook or player logout must not leave secondary hooks orphaned.
- Multiple fishing rods/players must not share or cross-contaminate rig state.

---

### Task 1: Test the catalogue-driven bobber count

**Files:**
- Create: `src/main/java/com/metalcore/FishingBobberCount.java`
- Create: `tests/java/com/metalcore/FishingBobberCountTest.java`
- Modify: `tests/test_fishing_rod_enchantments.py`
- Modify: `.github/workflows/build.yml`

**Interfaces:**
- Produces: `FishingBobberCount.clamp(int catalogueValue)` returning a count from 1 through 14.

- [x] Write the Java test first: values 0, 1, 2, 10, and 14 clamp to 1, 1, 2, 10, and 14; values above 14 clamp to 14.
- [x] Add Python catalogue assertions for `multi_bobber` values `[2,3,4,5,6,7,8,9,10,14]`.
- [x] Run the Java test and Python test to verify RED before production code.
- [x] Implement the pure Java clamp helper and add a CI step to compile/run the Java test with JDK 17.
- [x] Run both tests and the full Python suite.
- [x] Commit this task.

### Task 2: Spawn and synchronize the rig

**Files:**
- Create: `src/main/java/com/metalcore/ArconFishingRodEnchantments.java`
- Create: `src/main/java/com/metalcore/mixin/FishingHookAccessor.java`
- Create: `src/main/java/com/metalcore/mixin/FishingHookMixin.java`
- Create: `src/main/java/com/metalcore/mixin/FishingRodItemMixin.java`
- Modify: `src/main/resources/metalcore.mixins.json`
- Modify: `tests/test_fishing_rod_enchantments.py`

**Interfaces:**
- Consumes: `FishingBobberCount.clamp(int)`.
- Produces: server-side rig creation, per-hook synchronized bite state, and `retrieveRig(FishingHook, ItemStack)`.

- [x] Add failing tests for mixin registration, FishingRodItem cast integration, FishingHook synchronization hooks, and cleanup paths.
- [x] Verify RED.
- [x] Implement actual additional FishingHook entities and a per-player rig registry.
- [x] Synchronize bite countdown/state from master to secondary hooks without sharing catch results.
- [x] Clean up secondary hooks when the master disappears and on player logout.
- [x] Run the full Python suite and Forge CI build/server smoke test.
- [x] Commit this task.

### Task 3: Retrieve every bobber independently

**Files:**
- Modify: `src/main/java/com/metalcore/ArconFishingRodEnchantments.java`
- Modify: `src/main/java/com/metalcore/mixin/FishingRodItemMixin.java`
- Modify: `tests/test_fishing_rod_enchantments.py`

- [x] Add failing tests that require one vanilla retrieve call per active hook, independent loot processing, summed rod damage, and rig cleanup.
- [x] Verify RED.
- [x] Redirect the vanilla FishingRodItem retrieval call to retrieve each hook separately and sum returned rod damage.
- [x] Preserve the rest of vanilla FishingRodItem.use behavior (sound, game event, and rod damage application).
- [x] Run the full Python suite and Forge CI build/server smoke test.
- [x] Commit this task.

### Task 4: Final review and draft PR

- [x] Review the complete branch diff against the design.
- [x] Run the full CI workflow: Python tests, Java helper test, catalogue generation, Forge compilation, JAR validation, dedicated-server startup, checksum, artifact upload.
- [x] Open a draft PR targeting the verified hoe branch.
- [x] Report any implementation rulings and all deferred gameplay QA.
- [x] Do not merge.
