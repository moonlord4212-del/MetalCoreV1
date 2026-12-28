# Arcon Press Recipe Cache Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [x]`) syntax for tracking.

**Goal:** Stop repeating the press recipe-manager search and recipe-derived calculations while its input inventory and recipe manager remain unchanged.

**Architecture:** Keep the existing crafting-recipe query and PressRecipe filter. Cache the matched recipe, consumption plan and assembled result in runtime-only block-entity fields; invalidate on input-slot mutation or recipe-manager replacement.

**Tech Stack:** Minecraft 1.20.1, Forge 47.2.0, Java 17, Python 3.12 unittest, Gradle 8.1.1.

**Spec:** `docs/superpowers/specs/2026-12-28-arcon-press-recipe-cache-design.md`

## Global Constraints
- Preserve mod ID `metalcore`, package `com.metalcore`, Minecraft 1.20.1, Forge 47.2.0 and Java 17.
- Preserve current `RecipeType.CRAFTING` search, PressRecipe filtering and first-match order.
- Preserve all recipes, recipe IDs, inventory semantics, progress rules, energy rules and 240-tick processing duration.
- Do not add cache data to NBT or change save formats.
- Do not merge any PR without explicit user approval.
- Keep this branch stacked on PR #84 head `f6253819e12197bf9180e5bd96e7bf873d34165b`.

## Review Focus
- Input mutation through insertion, extraction, quick-move and machine consumption must invalidate the cache.
- Output-slot changes must not invalidate recipe matching.
- A datapack reload that replaces the RecipeManager must cause a fresh lookup, including after a cached no-recipe result.
- Cached output ItemStack must not be mutated when inserted or merged.
- A missing recipe must remain negatively cached without resetting or changing current machine behavior.

---

### Task 1: Cache press recipe resolution and derived processing data

**Files:**
- Modify: `src/main/java/com/metalcore/PressBlockEntity.java`
- Modify: `tests/test_press.py`
- Add: `docs/superpowers/specs/2026-12-28-arcon-press-recipe-cache-design.md`
- Add: `docs/superpowers/plans/2026-12-28-arcon-press-recipe-cache.md`

**Interfaces:**
- The press inventory's `onContentsChanged(int slot)` invalidates only when `slot < INPUT_SLOTS`.
- `refreshRecipeCache(Level level)` resolves the cached recipe against the current manager and input inventory.
- `invalidateRecipeCache()` marks the cache unresolved and clears cached recipe-derived values.
- The server tick consumes only the cached recipe, plan and result after refresh.

- [x] Add failing source-contract tests for input invalidation, output-slot isolation, manager replacement, preserved recipe filtering and runtime-only cache state.
- [x] Run `python -m unittest tests.test_press`; expected: the new cache contract tests fail because no cache exists.
- [x] Add runtime-only cache fields and resolve the current manager once per refresh.
- [x] Invalidate on any input slot mutation and after NBT load; do not invalidate for output-slot mutation.
- [x] Reuse cached consumption plan and result in the server tick; retain copies at mutable ItemStack boundaries.
- [x] Run `python -m unittest tests.test_press` and `python -m unittest discover -s tests -v`.
- [x] Commit the tested implementation.

## Final verification
- Run the full repository CI workflow: Python tests, resource generation, Gradle Forge build, JAR validation and dedicated Forge server startup.
- Inspect the workflow result and published artifact/checksum if upload completes.
- Report source-contract coverage separately from actual Minecraft client/world QA.
- Perform a separate whole-branch self-review if no independent reviewer is available; disclose that limitation.
- Keep the PR open/draft and do not merge.


## Execution record — 2026-12-28

- RED proof: workflow run [#52257942323](https://github.com/moonlord4212-del/MetalCoreV1/actions/runs/52257942323) ran 285 tests and failed on the missing cache contract as expected.
- Final implementation head: `f2b0ed58a525302cc53f27f198abd196863b30ad`.
- GREEN/full CI: workflow run [#52258696581](https://github.com/moonlord4212-del/MetalCoreV1/actions/runs/52258696581) passed all 285 unit tests, catalogue/resource generation, Gradle setup, Forge build, packaged-JAR validation, dedicated Forge server startup reaching `Done`, SHA-256 generation and artifact upload.
- Artifact: `Arcon-0.5.9.zip`, ID `18034752386`, 2,465,423 bytes, expires 2027-01-27 08:43:58 UTC. ZIP SHA-256 verified against GitHub's artifact digest: `135d6c67cff71f0833f674b4c992681f8156841b76ba7710edf81c74ed490e3a`.
- JAR SHA-256 in the archive verified locally against the included checksum: `8dcdcbf3540358dda8f57ad505c82c840bd8282520c07aa4407c40596eb9cb0e`.
- Manual whole-branch review: no Critical or Important issue found in the changed code. No independent reviewer was available in this session; this is not an independent review.
- Verification boundary: CI and dedicated-server startup passed. No Minecraft client/world QA or measured TPS benchmark has been performed. The source-level optimization is the removal of per-tick recipe enumeration, input-container copying, consumption-plan calculation and result assembly when inputs and RecipeManager are unchanged.
- PR #85 remains open/draft/unmerged. Do not merge without explicit user approval.
