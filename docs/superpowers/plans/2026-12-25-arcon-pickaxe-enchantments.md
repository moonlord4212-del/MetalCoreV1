# Arcon 0.4.9 Pickaxe Enchantments Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox syntax.

**Goal:** Implement all ten existing Arcon pickaxe enchantments with server-safe runtime hooks and specific RU/EN book descriptions.

**Architecture:** Keep catalogue as source of truth. Add a pickaxe-scoped runtime helper, Forge break-speed event and a Block.getDrops return injection, and a DiggerItem mixin that redirects mining durability only for PickaxeItem. Preserve the existing unlimited vein-mining handler.

**Tech Stack:** Minecraft 1.20.1, Forge 47.2.0, Java 17, Python unittest, Gradle 8.1.1.

**Spec:** docs/superpowers/specs/2026-12-25-arcon-pickaxe-enchantments-design.md

## Global Constraints
- Only ten existing pickaxe enchantments are in scope.
- Do not change any other item category or crossbow/shears behavior.
- Keep six-directional vein mining unlimited and restricted to loaded chunks.
- Smelter is level I and incompatible with Silk Touch.
- Keep the explicit item allowlist and vanilla enchanting-table interface.
- Do not merge the PR without explicit user approval.

## Review Focus
- Silk Touch and Smelter must not both alter drops.
- Recursive vein mining must apply drop effects without recursively starting another vein search.
- Non-pickaxe DiggerItem subclasses must never receive pickaxe durability or speed effects.
- Missing smelting recipes must preserve the original drop.
- Unknown/third-party blocks must not cause unloaded chunk access or registry failures.

---

### Task 1: Pickaxe catalogue and runtime behavior

**Files:**
- Create: src/main/java/com/metalcore/ArconPickaxeEnchantments.java
- Create: src/main/java/com/metalcore/mixin/DiggerItemMixin.java
- Modify: src/main/java/com/metalcore/ArconEnchantmentEvents.java, src/main/java/com/metalcore/mixin/BlockDropResourcesMixin.java
- Modify: src/main/resources/data/metalcore/catalog/enchantments.json
- Modify: src/main/resources/metalcore.mixins.json
- Modify: build.gradle, .github/workflows/build.yml, scripts/validate_mod.py
- Test: tests/test_enchantments.py

**Interfaces:**
- ArconPickaxeEnchantments.modifyBreakSpeed(ItemStack, BlockState, Level, BlockPos, float): float
- ArconPickaxeEnchantments.shouldDamagePickaxe(ItemStack, LivingEntity): boolean
- ArconPickaxeEnchantments.modifyDrops(List<ItemStack>, Player, BlockState, BlockPos, boolean): List<ItemStack>

- [ ] Write and run the pickaxe tests first; verify the expected missing-helper failure.
- [ ] Implement the helper with all ten effects and exact scoped behavior in the design spec.
- [ ] Add Forge event hooks and the pickaxe-only mining durability redirect.
- [ ] Replace generic pickaxe descriptions with specific Russian and English descriptions; preserve IDs and value curves.
- [ ] Align release metadata to 0.4.9 and add the feature branch to CI.
- [ ] Run the complete Python suite, catalogue generation, Forge build, packaged-JAR validation and dedicated-server smoke test in CI.
- [ ] Commit the verified implementation and open a draft PR against feature/arcon-0.4.8-crossbow.

## Completion conditions
All tests and CI checks pass; all ten pickaxe effects have scoped runtime hooks; PR remains draft/unmerged; client/world testing is explicitly reported as outstanding.
