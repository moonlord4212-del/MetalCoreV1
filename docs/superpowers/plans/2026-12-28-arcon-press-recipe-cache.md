# Arcon Press Recipe Cache Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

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

- [ ] Add failing source-contract tests for input invalidation, output-slot isolation, manager replacement, preserved recipe filtering and runtime-only cache state.
- [ ] Run `python -m unittest tests.test_press`; expected: the new cache contract tests fail because no cache exists.
- [ ] Add runtime-only cache fields and resolve the current manager once per refresh.
- [ ] Invalidate on any input slot mutation and after NBT load; do not invalidate for output-slot mutation.
- [ ] Reuse cached consumption plan and result in the server tick; retain copies at mutable ItemStack boundaries.
- [ ] Run `python -m unittest tests.test_press` and `python -m unittest discover -s tests -v`.
- [ ] Commit the tested implementation.

## Final verification
- Run the full repository CI workflow: Python tests, resource generation, Gradle Forge build, JAR validation and dedicated Forge server startup.
- Inspect the workflow result and published artifact/checksum if upload completes.
- Report source-contract coverage separately from actual Minecraft client/world QA.
- Perform a separate whole-branch self-review if no independent reviewer is available; disclose that limitation.
- Keep the PR open/draft and do not merge.
