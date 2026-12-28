# Arcon press recipe lookup cache — design

Date: 2026-12-28
Base: PR #84 head `f6253819e12197bf9180e5bd96e7bf873d34165b`
Status: approved for implementation by the user in chat on 2026-12-28.

## Intent
Reduce repeated recipe-manager work in the press server tick. Today every press tick copies the 3×3 input grid and scans all matching crafting recipes, even while the inputs are unchanged. Cache the resolved press recipe and its derived processing data until the inputs or active recipe manager change.

## Approaches
1. Cache the matched press recipe, consumption plan and assembled result; invalidate on input inventory changes and recipe-manager replacement. This preserves current recipe ordering and the existing search/filter semantics. **Selected**: smallest runtime change with explicit invalidation.
2. Cache only the recipe and recompute its plan/result every tick. Lower implementation complexity, but leaves repeated matching and assembly work in the hot path.
3. Replace the lookup with a dedicated recipe type/search API. Rejected for this block: it risks changing recipe-book/JEI discovery and the existing behavior where vanilla crafting recipes are searched then filtered to PressRecipe.

## Design
- Keep the existing `RecipeType.CRAFTING` search, `PressRecipe.class` filter, and first-match selection order.
- Resolve once into runtime-only fields: manager identity, resolved flag (including negative/no-recipe results), selected recipe, consumption plan, and assembled output.
- Re-resolve when any of the nine input slots changes, or when `level.getRecipeManager()` returns a different manager after a datapack reload.
- Output-slot changes do not invalidate the recipe cache because they do not affect recipe matching.
- Copy mutable result data when it is produced and when inserted; do not expose or mutate the cached consumption array.
- Cache fields are not serialized. Existing NBT fields, machine IDs, recipes, energy, processing duration, output rules and progress semantics remain unchanged.
- Preserve the existing 240-tick processing duration and all energy rules.

## Non-goals
No energy-network topology cache, recipe-type redesign, balance changes, recipe catalogue changes, registry changes, save migration, GUI changes or claims of runtime benchmark gains.

## Verification boundary
Python source-contract tests guard the cache invalidation and persistence boundary. CI must also compile/package the Forge mod and start the dedicated server. These checks do not replace Minecraft client/world QA or establish a measured TPS improvement.
