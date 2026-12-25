# Arcon 0.4.9 — Pickaxe Enchantments Design

## Intent
Implement the ten existing Arcon pickaxe enchantments for Minecraft 1.20.1 / Forge 47.2.0. Keep this release limited to pickaxes; do not begin axe, shovel, hoe, fishing-rod, armor, or melee work.

## Scope and non-goals
- Preserve the ten existing pickaxe IDs and level curves; add no enchantments and remove none.
- Preserve the existing unlimited connected-vein behavior of Жилоруб.
- Keep vanilla enchanting-table UI, Arcon book tab, uncapped anvil combining, and explicit item-category allowlist.
- Drills, bores, firearms, vehicles, axes, shovels, hoes, shears and fishing rods are outside this block.
- No changes to the crossbow, shears, armor, melee, assets, textures, models, or base tool stats.

## Pickaxe behavior
- Жилоруб (vein_mine): mine the complete six-directionally connected vein of the same ore block; no artificial block-count cap. Process only already-loaded chunks.
- Глубокая добыча (deep_mining): +5–50% pickaxe mining speed against ore blocks at Y <= 0.
- Крепкий наконечник (durability_save): 5–50% chance to prevent the one durability point spent by mining a block. Does not affect melee durability.
- Дробитель (crushed_ore): 5–50% chance to add one extra raw metal chunk when a metal ore yields a raw metal chunk.
- Плавитель (auto_smelt): level I; replace each drop with its furnace-recipe output where a smelting recipe exists. Incompatible with Silk Touch; if Silk Touch is active, do not smelt.
- Горный мастер (stone_speed): +5–50% mining speed when the block position cannot see the sky.
- Камнелом (stone_damage): +5–50% mining speed against base stone blocks.
- Минералог (mineral_yield): +5–50% chance to add one extra mineral-dust drop from MetalCore mineral ore.
- Обогатитель (ore_enrichment): 5–50% chance to add one matching metal nugget when mining MetalCore metal ore.
- Чистая порода (stone_mineral_byproduct): 5–50% chance to add one randomly selected MetalCore mineral dust when mining base stone.
- Independent percentage bonuses may stack. Existing catalogue value arrays remain unchanged.

## Implementation approach
Use a focused ArconPickaxeEnchantments runtime helper, Forge PlayerEvent.BreakSpeed and a redirect in Block.playerDestroy that reuses Block.getDrops and the vanilla post-break XP hook, and a DiggerItem mixin redirect scoped at runtime to PickaxeItem. Keep Жилоруб's current event handler but ensure its effects remain active on every recursively mined block without recursive vein expansion.

## Verification
Python unit tests cover catalogue completeness, specific RU/EN descriptions, runtime hook presence and scope, vein limits, smelting compatibility and mixin targeting. CI must also generate catalogue resources, compile Forge 47.2.0 on Java 17, validate the packaged JAR, and start a dedicated Forge server. This does not replace Minecraft client/world testing.
