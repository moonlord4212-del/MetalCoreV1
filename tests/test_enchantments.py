import json
import sys
import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import generate_catalog
CATALOGUE=ROOT/"src/main/resources/data/metalcore/catalog/enchantments.json"
class ArconEnchantmentRosterTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.data=json.loads(CATALOGUE.read_text(encoding="utf-8")); cls.entries=cls.data["enchantments"]; cls.by_id={e["id"]:e for e in cls.entries}
 def test_active_catalogue_is_small_allowlisted_and_complete(self):
  self.assertEqual(len(self.entries),36); self.assertEqual(len(self.by_id),len(self.entries))
  self.assertEqual({e["category"] for e in self.entries},{"armor","shield","axe","fishing_rod","shovel","hoe","shears","pickaxe","melee"})
  for e in self.entries:
   self.assertTrue(e["ru"],e["id"]); self.assertTrue(e["en"],e["id"]); self.assertEqual(len(e["values"]),e["max_level"],e["id"]); self.assertIn(e["max_level"],(1,10),e["id"]); self.assertFalse(e["negative"],e["id"])
 def test_tool_categories_contain_only_the_approved_roster(self):
  expected={"axe":{"cutting_plan","bark_collector","forest_felling","lucky_harvest"},"fishing_rod":{"experienced_fisher","double_hook","multi_bobber_rig"},"shovel":{"earthmover","sifting"},"hoe":{"harvest","fertility","transplant","wide_tilling","gentle_harvest","green_thumb"},"shears":{"abundant_shearing","foliage_collector","bush_cutter"},"pickaxe":{"vein_miner","smelter","adaptive_mining"}}
  for cat,ids in expected.items(): self.assertEqual({e["id"] for e in self.entries if e["category"]==cat},ids)
 def test_armor_contains_only_the_eight_approved_positive_enchantments(self):
  self.assertEqual({e["id"] for e in self.entries if e["category"]=="armor"},{"vitality","regeneration","resilience","resistance","unyielding","swiftness_armor","agility","exhaustion_protection"})
  self.assertEqual(self.by_id["unyielding"]["ru"],"Тяжеловес"); self.assertEqual(self.by_id["swiftness_armor"]["ru"],"Форсаж"); self.assertEqual(self.by_id["agility"]["ru"],"Высота прыжка")
 def test_shield_contains_only_three_approved_arcon_enchantments_and_values(self):
  self.assertEqual({e["id"] for e in self.entries if e["category"]=="shield"},{"repulse","counterblow","light_grip"})
  self.assertEqual(self.by_id["repulse"]["values"],[5,8,12,17,23,30,39,50,64,80]); self.assertEqual(self.by_id["counterblow"]["values"],[0.5,0.75,1,1.5,2,2.5,3,4,5,6]); self.assertEqual(self.by_id["light_grip"]["values"],[5,8,12,17,23,30,39,50,64,80])
 def test_melee_mastery_changes_attack_speed_only_for_melee_enchantments(self):
  source=(ROOT/"src/main/java/com/metalcore/ArconEnchantmentEvents.java").read_text(encoding="utf-8")
  self.assertIn('arcon.spec().category().equals("melee")',source)
  self.assertIn('arcon.spec().effect().equals("attack_speed")',source)
  self.assertIn('MELEE_SPEED_MODIFIER',source)
  self.assertIn('mastery / 100.0D',source)
 def test_counterblow_preserves_fractional_damage_values(self):
  source=(ROOT/"src/main/java/com/metalcore/ArconEnchantmentEvents.java").read_text(encoding="utf-8")
  normalized = "".join(source.split())
  self.assertIn('getDouble("arcon_counterblow")',normalized)
  self.assertIn('putDouble("arcon_counterblow"',normalized)
  self.assertNotIn('putInt("arcon_counterblow"',normalized)
  self.assertNotIn('getInt("arcon_counterblow")',normalized)
 def test_mass_break_enchantments_are_level_one_and_capped_at_64(self):
  for ident in ("earthmover","bush_cutter"): self.assertEqual(self.by_id[ident]["max_level"],1); self.assertEqual(self.by_id[ident]["values"],[64])
  self.assertEqual(self.by_id["vein_miner"]["values"],[64])
 def test_forest_felling_runtime_enforces_hard_64_block_limit(self):
  source=(ROOT/"src/main/java/com/metalcore/ArconPlacedWoodData.java").read_text(encoding="utf-8")
  self.assertIn("MAX_FELLED_BLOCKS = 64",source)
  self.assertIn("visited.size() < MAX_FELLED_BLOCKS",source)
  self.assertIn("level.hasChunkAt(next)",source)
  self.assertIn("Block.dropResources(",source)
  self.assertIn("level.getBlockEntity(pos), player, tool",source)
  self.assertIn("level.destroyBlock(pos, false, player)",source)
 def test_shared_melee_category_accepts_swords_axes_and_tridents(self):
  source=(ROOT/"src/main/java/com/metalcore/ArconEnchantment.java").read_text(encoding="utf-8")
  tag=(ROOT/"src/main/resources/data/metalcore/tags/items/enchantable/melee.json").read_text(encoding="utf-8")
  self.assertIn("minecraft:wooden_sword",tag)
  self.assertIn("minecraft:trident",tag)
 def test_melee_active_entries_are_only_the_existing_confirmed_subset(self):
  self.assertEqual({e["id"] for e in self.entries if e["category"]=="melee"},{"bloodletter","vampirism","disarm","quick_blade"})
  self.assertEqual(self.by_id["bloodletter"]["ru"],"Кровотечение"); self.assertEqual(self.by_id["quick_blade"]["ru"],"Мастерство")
 def test_approved_entries_waiting_for_parameters_are_preserved_separately(self):
  p=json.loads((ROOT/"src/main/resources/data/metalcore/catalog/enchantments_pending.json").read_text(encoding="utf-8"))
  self.assertEqual({e["id"] for e in p["entries"]},{"berserk","immobilization","energy_wave","thunder_blade","experienced_fisher"})
  fisher=next(e for e in p["entries"] if e["id"]=="experienced_fisher")
  self.assertEqual(fisher["approved_parameters"]["bonus_percent_by_level"],[10,20,30,40,50,60,70,80,90,100])
  self.assertEqual(fisher["unresolved"],[])
  wave=next(e for e in p["entries"] if e["id"]=="energy_wave"); self.assertEqual(wave["known_parameters"]["level_1_chance_percent"],10); self.assertEqual(wave["known_parameters"]["level_10_chance_percent"],100); self.assertEqual(wave["known_parameters"]["level_10_damage_hearts"],4); self.assertEqual(wave["known_parameters"]["slow_duration_seconds_by_level"][-1],3.0)
 def test_bows_and_crossbows_are_outside_the_arcon_enchantment_system(self):
  self.assertFalse(any(e["category"] in {"bow","crossbow","ranged"} for e in self.entries))
  source=(ROOT/"src/main/java/com/metalcore/ArconEnchantment.java").read_text(encoding="utf-8")
  for category in ('case "bow"', 'case "crossbow"', 'case "ranged"'):
   self.assertNotIn(category,source)
  config=(ROOT/"src/main/resources/metalcore.mixins.json").read_text(encoding="utf-8")
  for mixin in ("BowItemMixin","CrossbowItemMixin","AbstractArrowMixin","VanillaRangedEnchantmentMixin"):
   self.assertNotIn(mixin,config)


 def test_removed_arcon_enchantments_are_not_preserved_as_legacy_placeholders(self):
  pending=json.loads((ROOT/"src/main/resources/data/metalcore/catalog/enchantments_pending.json").read_text(encoding="utf-8"))
  retired_melee={"berserk","immobilization","energy_wave","thunder_blade"}
  self.assertTrue(retired_melee.issubset({entry["id"] for entry in pending["entries"]}))
  self.assertTrue(retired_melee.isdisjoint(self.by_id))
  java_sources="\\n".join(path.read_text(encoding="utf-8") for path in (ROOT/"src/main/java").rglob("*.java"))
  self.assertNotIn("MissingMappingsEvent",java_sources)
  self.assertNotIn("legacy_enchantment_placeholder",java_sources)

 def test_multi_bobber_rig_uses_approved_count_and_synchronized_hook_group(self):
  self.assertEqual(self.by_id["multi_bobber_rig"]["values"],[2,3,4,5,6,7,8,9,10,14])
  runtime=(ROOT/"src/main/java/com/metalcore/ArconFishingRodEnchantments.java").read_text(encoding="utf-8")
  rod_mixin=(ROOT/"src/main/java/com/metalcore/mixin/FishingRodItemMixin.java").read_text(encoding="utf-8")
  hook_mixin=(ROOT/"src/main/java/com/metalcore/mixin/FishingHookMixin.java").read_text(encoding="utf-8")
  accessor=(ROOT/"src/main/java/com/metalcore/mixin/FishingHookAccessor.java").read_text(encoding="utf-8")
  config=(ROOT/"src/main/resources/metalcore.mixins.json").read_text(encoding="utf-8")
  self.assertIn('value(rod, "multi_bobber_rig")',runtime)
  self.assertIn("new FishingHook(player, level, luck, lure)",runtime)
  self.assertIn("GROUP_SEARCH_RADIUS = 64.0D",runtime)
  self.assertIn("findGroupHooks",runtime)
  self.assertIn("findOwnedHooks",runtime)
  self.assertIn("synchronizeGroupBite",runtime)
  self.assertIn("Math.max(rodDamage",runtime)
  self.assertIn("modifyFishingExperience",runtime)
  self.assertIn('value(rod, "experienced_fisher")',runtime)
  self.assertIn('level(rod, "double_hook")',runtime)
  self.assertIn("modifyFishingCatch",runtime)
  self.assertIn("@ModifyArg",hook_mixin)
  self.assertIn("arcon$applyExperiencedFisherBonus(int baseExperience)",hook_mixin)
  self.assertIn("arcon$getOwnerFishingRod()",hook_mixin)
  self.assertIn('method = "use"',rod_mixin)
  self.assertIn("synchronizeBite",hook_mixin)
  self.assertIn('method = "onClientRemoval"',hook_mixin)
  self.assertIn('@Accessor("nibble")',accessor)
  self.assertIn('@Accessor("DATA_BITING")',accessor)
  for mixin in ("FishingRodItemMixin","FishingHookMixin","FishingHookAccessor"):
   self.assertIn(mixin,config)
 def test_silk_touch_can_coexist_with_smelter_but_takes_drop_priority(self):
  events=(ROOT/"src/main/java/com/metalcore/ArconEnchantmentEvents.java").read_text(encoding="utf-8")
  enchantment=(ROOT/"src/main/java/com/metalcore/ArconEnchantment.java").read_text(encoding="utf-8")
  pickaxe=(ROOT/"src/main/java/com/metalcore/ArconPickaxeEnchantments.java").read_text(encoding="utf-8")
  self.assertNotIn('incomingId.equals("smelter")',events)
  self.assertNotIn('existingId.equals("silk_touch")',events)
  self.assertIn("ArconEnchantmentCompatibility.isArconCompatible(this, other)",enchantment)
  self.assertIn("if (silkTouching || hasSilkTouch(tool))",pickaxe)
  self.assertIn("if (isOreBlock(state))",pickaxe)
  self.assertIn("new ItemStack(state.getBlock().asItem())",pickaxe)
  self.assertIn('if (value(tool, "auto_smelt") > 0.0D)',pickaxe)
 def test_shield_runtime_contains_only_approved_effects(self):
  source=(ROOT/"src/main/java/com/metalcore/ArconEnchantmentEvents.java").read_text(encoding="utf-8")
  block=source.split("public static void onShieldBlock",1)[1].split("@SubscribeEvent",1)[0]
  movement=source.split("public static void onShieldMovementAndRecovery",1)[1].split("private static double meleeAttackSpeedBonus",1)[0]
  self.assertIn('"shield_repulse"',block)
  self.assertIn('"shield_counterblow"',block)
  self.assertIn('"shield_slow_save"',movement)
  self.assertIn(") * 4.0D",movement)
  for retired in ("shield_shockwave","shield_stop_sprint","shield_angle_penalty","shield_axe_disable_save","shield_drop"):
   self.assertNotIn(retired,source)
 def test_vanilla_armor_enchantments_are_universal_and_compatible(self):
  source=(ROOT/"src/main/java/com/metalcore/mixin/UniversalArmorEnchantmentMixin.java").read_text(encoding="utf-8")
  config=(ROOT/"src/main/resources/metalcore.mixins.json").read_text(encoding="utf-8")
  self.assertIn('method = "canEnchant"',source)
  self.assertIn('method = "canEnchant"',source)
  self.assertIn('method = "isCompatibleWith"',source)
  self.assertIn('ArconEnchantmentTargets.matches(stack, "armor")',source)
  compatibility=(ROOT/"src/main/java/com/metalcore/ArconEnchantmentCompatibility.java").read_text(encoding="utf-8")
  self.assertIn("isArmorEnchantment",compatibility)
  self.assertIn("enchantment instanceof ArconEnchantment arcon",compatibility)
  self.assertIn('arcon.spec().category().equals("armor")',compatibility)
  for slot in ("IRON_HELMET","IRON_CHESTPLATE","IRON_LEGGINGS","IRON_BOOTS"):
   self.assertIn("enchantment.category.canEnchant(Items."+slot+")",compatibility)
  self.assertNotIn("getSlotItems(",source)
  self.assertIn("UniversalArmorEnchantmentMixin",config)
 def test_armor_approved_attribute_effects_are_applied_from_all_armor_slots(self):
  source=(ROOT/"src/main/java/com/metalcore/ArconArmorEnchantments.java").read_text(encoding="utf-8")
  events=(ROOT/"src/main/java/com/metalcore/ArconEnchantmentEvents.java").read_text(encoding="utf-8")
  for effect in ("health","regeneration","knockback_resist","movement_speed","jump"):
   self.assertIn(f'"{effect}"',source)
  self.assertIn("entity.getArmorSlots()",source)
  self.assertIn("Attributes.MAX_HEALTH",source)
  self.assertIn("Attributes.KNOCKBACK_RESISTANCE",source)
  self.assertIn("Attributes.MOVEMENT_SPEED",source)
  self.assertIn("ArconArmorEnchantments.tick(entity)",events)
  self.assertIn("ArconArmorEnchantments.onJump(event)",events)
  self.assertIn("Math.sqrt(1.0D + bonus)",source)
  self.assertIn("ArconArmorEnchantments.onEffectAdded(event)",events)
  self.assertIn('"status_resistance"',source)
  self.assertIn('"exhaustion_save"',source)
  hunger=(ROOT/"src/main/java/com/metalcore/mixin/PlayerFoodExhaustionMixin.java").read_text(encoding="utf-8")
  self.assertIn("causeFoodExhaustion",hunger)
  self.assertIn("PlayerFoodExhaustionMixin", (ROOT/"src/main/resources/metalcore.mixins.json").read_text(encoding="utf-8"))
 def test_experienced_fisher_applies_ten_percent_per_level_to_fishing_xp(self):
  source=(ROOT/"src/main/java/com/metalcore/ArconFishingRodEnchantments.java").read_text(encoding="utf-8")
  mixin=(ROOT/"src/main/java/com/metalcore/mixin/FishingHookMixin.java").read_text(encoding="utf-8")
  catalogue=json.loads((ROOT/"src/main/resources/data/metalcore/catalog/enchantments.json").read_text(encoding="utf-8"))
  fisher=next(e for e in catalogue["enchantments"] if e["id"]=="experienced_fisher")
  self.assertEqual(fisher["values"],[10,20,30,40,50,60,70,80,90,100])
  self.assertIn("baseExperience * (1.0D + bonusPercent / 100.0D)",source)
  self.assertIn("Math.round",source)
  self.assertIn("@ModifyArg",mixin)
  self.assertIn("modifyFishingExperience(",mixin)
  self.assertIn("arcon$getOwnerFishingRod()",mixin)
  self.assertIn("arcon$getOwnerFishingRod()",mixin)
  self.assertIn("ExperienceOrb;<init>(Lnet/minecraft/world/level/Level;DDDI)V",mixin)
 def test_prospector_uses_five_to_fifty_percent_chance_on_gravel_with_shovels(self):
  source=(ROOT/"src/main/java/com/metalcore/ArconShovelEnchantments.java").read_text(encoding="utf-8")
  mixin=(ROOT/"src/main/java/com/metalcore/mixin/BlockDropResourcesMixin.java").read_text(encoding="utf-8")
  catalogue=json.loads((ROOT/"src/main/resources/data/metalcore/catalog/enchantments.json").read_text(encoding="utf-8"))
  prospector=next(e for e in catalogue["enchantments"] if e["id"]=="sifting")
  self.assertEqual(prospector["values"],[5,10,15,20,25,30,35,40,45,50])
  self.assertIn('ArconEnchantmentTargets.matches(tool, "shovel")',source)
  self.assertIn("state.is(Blocks.GRAVEL)",source)
  self.assertIn("bonusChance / 100.0D",source)
  self.assertIn("new ItemStack(Items.FLINT, drop.getCount())",source)
  self.assertIn("ArconShovelEnchantments.modifyDrops",mixin)
  self.assertIn('ArconEnchantmentTargets.matches(activeTool, "shovel")',mixin)

 def test_double_hook_scales_each_bobber_fish_catch_to_ten(self):
  source=(ROOT/"src/main/java/com/metalcore/ArconFishingRodEnchantments.java").read_text(encoding="utf-8")
  mixin=(ROOT/"src/main/java/com/metalcore/mixin/FishingHookMixin.java").read_text(encoding="utf-8")
  catalogue=json.loads((ROOT/"src/main/resources/data/metalcore/catalog/enchantments.json").read_text(encoding="utf-8"))
  enchantment=next(e for e in catalogue["enchantments"] if e["id"]=="double_hook")
  self.assertEqual(enchantment["values"],[1,2,3,4,5,6,7,8,9,10])
  self.assertIn('level(rod, "double_hook")',source)
  self.assertIn("Math.min(10, caught.getCount() * enchantmentLevel)",source)
  self.assertIn("Items.COD",source)
  self.assertIn("Items.SALMON",source)
  self.assertIn("Items.TROPICAL_FISH",source)
  self.assertIn("Items.PUFFERFISH",source)
  self.assertIn("modifyFishingCatch(",mixin)
  self.assertIn("ItemEntity;<init>(Lnet/minecraft/world/level/Level;DDDLnet/minecraft/world/item/ItemStack;)V",mixin)
 def test_silk_touch_and_fortune_are_compatible(self):
  source=(ROOT/"src/main/java/com/metalcore/ArconEnchantmentCompatibility.java").read_text(encoding="utf-8")
  config=(ROOT/"src/main/resources/metalcore.mixins.json").read_text(encoding="utf-8")
  self.assertIn('pair("minecraft:silk_touch", "minecraft:fortune")',source)
  self.assertIn('method = "isCompatibleWith"',(ROOT/"src/main/java/com/metalcore/mixin/UniversalArmorEnchantmentMixin.java").read_text(encoding="utf-8"))
  self.assertNotIn("PickaxeEnchantmentCompatibilityMixin",config)
 def test_silk_touch_returns_intact_ore_and_vein_miner_drops_at_origin(self):
  pickaxe=(ROOT/"src/main/java/com/metalcore/ArconPickaxeEnchantments.java").read_text(encoding="utf-8")
  events=(ROOT/"src/main/java/com/metalcore/ArconEnchantmentEvents.java").read_text(encoding="utf-8")
  silk=pickaxe.split("if (silkTouching || hasSilkTouch(tool))",1)[1].split('if (value(tool, "auto_smelt")',1)[0]
  self.assertIn("isOreBlock(state)",silk)
  self.assertIn("new ItemStack(state.getBlock().asItem())",silk)
  vein=events.split("public static void onBlockBreak",1)[1].split("private static boolean isArcon",1)[0]
  self.assertIn("visited.size() < 64",vein)
  self.assertIn("hasChunkAt(next)",vein)
  self.assertIn("Block.dropResources(state, level, start",vein)
  self.assertIn("level.destroyBlock(pos, false, player)",vein)
  self.assertNotIn("player.gameMode.destroyBlock(pos)",vein)
 def test_hoe_runtime_covers_area_tilling_harvest_bonuses_and_green_thumb(self):
  source=(ROOT/"src/main/java/com/metalcore/ArconHoeEnchantments.java").read_text(encoding="utf-8")
  data=(ROOT/"src/main/java/com/metalcore/ArconHoeData.java").read_text(encoding="utf-8")
  events=(ROOT/"src/main/java/com/metalcore/ArconEnchantmentEvents.java").read_text(encoding="utf-8")
  for effect in ("till_area","crop_growth","harvest_area","crop_yield","seed_yield","replant"):
   self.assertIn(f'"{effect}"',source)
  self.assertIn("ToolActions.HOE_TILL",source)
  self.assertIn("CropBlock.AGE",source)
  self.assertIn("ArconHoeData.mark",source)
  self.assertIn("ArconHoeData.getLevel",source)
  self.assertIn("ArconHoeData.clear",events)
  self.assertIn("CropGrowEvent.Post",events)
  self.assertIn("getLongArray",data)
  self.assertIn("getIntArray",data)
 def test_renamed_tool_effects_have_explicit_runtime_semantics(self):
  catalog=json.loads((ROOT/"src/main/resources/data/metalcore/catalog/enchantments.json").read_text(encoding="utf-8"))
  entries={entry["id"]:entry for entry in catalog["enchantments"]}
  self.assertEqual(entries["sifting"]["effect"],"flint_chance")
  self.assertEqual(entries["foliage_collector"]["effect"],"vegetation_yield")
 def test_shears_use_approved_bonus_effects_and_bounded_bush_cutter(self):
  source=(ROOT/"src/main/java/com/metalcore/ArconShearsEnchantments.java").read_text(encoding="utf-8")
  events=(ROOT/"src/main/java/com/metalcore/ArconEnchantmentEvents.java").read_text(encoding="utf-8")
  self.assertIn('value(tool, "shear_yield")',source)
  self.assertIn('value(tool, "vegetation_yield")',source)
  self.assertIn("isVegetation(state)",source)
  self.assertIn("MAX_CLEARED_LEAVES = 64",source)
  self.assertIn("BlockTags.LEAVES",source)
  self.assertIn("level.hasChunkAt(next)",source)
  self.assertIn("ArconPlacedWoodData.isPlayerPlaced",source)
  self.assertIn("destroyBlock(current, false)",source)
  self.assertIn("event.setCanceled(true)",events)
  self.assertIn("ArconShearsEnchantments.bonusDrops",events)
  self.assertIn("modifyDrops(Object target",source)
  self.assertIn("shouldDamageShears(ItemStack tool",source)
 def test_earthmover_is_bounded_loaded_only_and_protects_player_placed_blocks(self):
  source=(ROOT/"src/main/java/com/metalcore/ArconPlacedDigData.java").read_text(encoding="utf-8")
  events=(ROOT/"src/main/java/com/metalcore/ArconEnchantmentEvents.java").read_text(encoding="utf-8")
  self.assertIn("MAX_BLOCKS = 64",source)
  self.assertIn("Blocks.SAND",source)
  self.assertIn("Blocks.RED_SAND",source)
  self.assertIn("Blocks.GRAVEL",source)
  self.assertIn("Blocks.SOUL_SAND",source)
  self.assertIn("level.hasChunkAt(next)",source)
  self.assertIn("playerPlaced.contains(next.asLong())",source)
  self.assertIn("Block.dropResources(",source)
  self.assertIn("destroyBlock(pos, false, player)",source)
  self.assertIn("ArconPlacedDigData.breakConnected(event)",events)
  self.assertIn("ArconPlacedDigData.onBlockPlace(event)",events)
 def test_damage_over_time_ticks_twice_per_second_at_half_damage(self):
  source=(ROOT/"src/main/java/com/metalcore/ArconDamageOverTimeEffect.java").read_text(encoding="utf-8")
  self.assertIn("duration % 10 == 0",source)
  self.assertIn("magic(),0.5F",source.replace(" ",""))
 def test_vampirism_heals_from_actual_damage_percentage(self):
  source=(ROOT/"src/main/java/com/metalcore/ArconEnchantmentEvents.java").read_text(encoding="utf-8")
  block=source.split("public static void onMeleeLifesteal",1)[1].split("@SubscribeEvent",1)[0]
  self.assertIn('spec().effect().equals("lifesteal")',block)
  self.assertIn("event.getAmount() * percent / 100.0D",block)
  self.assertIn("LivingDamageEvent",source)
 def test_melee_bleeding_uses_catalogue_duration(self):
  source=(ROOT/"src/main/java/com/metalcore/ArconEnchantmentEvents.java").read_text(encoding="utf-8")
  self.assertIn("Math.round(value * 20.0D)",source)
 def test_melee_disarm_roll_drops_and_clears_target_main_hand(self):
  source=(ROOT/"src/main/java/com/metalcore/ArconEnchantmentEvents.java").read_text(encoding="utf-8")
  disarm=source.split('case "disarm" -> {',1)[1].split('case "magic_damage"',1)[0]
  self.assertIn("target.getRandom().nextDouble()",disarm)
  self.assertIn("target.spawnAtLocation(held.copy())",disarm)
  self.assertIn("EquipmentSlot.MAINHAND, ItemStack.EMPTY",disarm)
 def test_axe_runtime_has_server_side_bonus_drops_and_data_driven_leaf_loot(self):
  h=(ROOT/"src/main/java/com/metalcore/ArconAxeEnchantments.java").read_text(encoding="utf-8"); m=(ROOT/"src/main/java/com/metalcore/mixin/BlockDropResourcesMixin.java").read_text(encoding="utf-8")
  self.assertIn('arcon.spec().category().equals("axe")',h); self.assertIn('state.is(net.minecraft.tags.BlockTags.LOGS)',h); self.assertIn('state.is(net.minecraft.tags.BlockTags.LEAVES)',h); self.assertIn('getLootTable()',h); self.assertIn('ArconAxeEnchantments.modifyDrops',m)
 def test_pickaxe_runtime_keeps_the_three_approved_effects(self):
  h=(ROOT/"src/main/java/com/metalcore/ArconPickaxeEnchantments.java").read_text(encoding="utf-8"); self.assertIn('value(tool, "adaptive_mining")',h); self.assertIn("FluidTags.WATER",h); self.assertIn("if (!isRawMetalChunk(drop))",h)
 def test_shears_runtime_is_scoped_to_shears_and_server_side_drops(self):
  h=(ROOT/"src/main/java/com/metalcore/ArconShearsEnchantments.java").read_text(encoding="utf-8"); self.assertIn('ArconEnchantmentTargets.matches(tool, "shears")',h); self.assertIn('arcon.spec().category().equals("shears")',h); self.assertIn("if (level.isClientSide",h)
 def test_packaged_jar_validator_tracks_the_new_active_catalogue_count(self):
  v=(ROOT/"scripts/validate_mod.py").read_text(encoding="utf-8"); self.assertIn("len(enchantments)!=36",v); self.assertIn("expected 36 active Arcon enchantments",v)

 def test_enchantment_item_applicability_uses_shared_category_tags(self):
  source=(ROOT/"src/main/java/com/metalcore/ArconEnchantment.java").read_text(encoding="utf-8")
  targets=(ROOT/"src/main/java/com/metalcore/ArconEnchantmentTargets.java").read_text(encoding="utf-8")
  self.assertIn("return ArconEnchantmentTargets.matches(stack, spec.category());",source)
  for category in ("armor","shield","melee","pickaxe","axe","shovel","hoe","shears","fishing_rod"):
   self.assertIn(f'case "{category}" -> stack.is(',targets)
  self.assertIn("if (stack.isEmpty()) return false;",source)
  self.assertIn("return canEnchant(stack);",source.split("public boolean canApplyAtEnchantingTable",1)[1])
  for excluded in ('"bow"','"crossbow"','"ranged"'):
   self.assertNotIn(f'case {excluded}',targets)

 def test_enchantment_target_tags_include_vanilla_items_and_allow_addon_extension(self):
  categories=("armor","shield","melee","pickaxe","axe","shovel","hoe","shears","fishing_rod")
  for category in categories:
   path=ROOT/f"src/main/resources/data/metalcore/tags/items/enchantable/{category}.json"
   payload=json.loads(path.read_text(encoding="utf-8"))
   self.assertFalse(payload["replace"],category)
   self.assertTrue(payload["values"],category)
   self.assertTrue(all(isinstance(value,str) and ":" in value for value in payload["values"]),category)
  armor=json.loads((ROOT/"src/main/resources/data/metalcore/tags/items/enchantable/armor.json").read_text(encoding="utf-8"))
  melee=json.loads((ROOT/"src/main/resources/data/metalcore/tags/items/enchantable/melee.json").read_text(encoding="utf-8"))
  self.assertIn("minecraft:netherite_chestplate",armor["values"])
  self.assertIn("minecraft:trident",melee["values"])

 def test_generated_arcon_metal_equipment_is_added_to_matching_target_tags(self):
  values=generate_catalog.enchantment_target_tag_values({"metals":[{"id":"tin"},{"id":"titanium"}]})
  self.assertEqual(values["armor"],[
   "metalcore:tin_helmet","metalcore:tin_chestplate","metalcore:tin_leggings","metalcore:tin_boots",
   "metalcore:titanium_helmet","metalcore:titanium_chestplate","metalcore:titanium_leggings","metalcore:titanium_boots",
  ])
  self.assertEqual(values["melee"],[
   "metalcore:tin_sword","metalcore:tin_axe","metalcore:titanium_sword","metalcore:titanium_axe",
  ])
  for category, suffix in (("pickaxe","pickaxe"),("axe","axe"),("shovel","shovel"),("hoe","hoe")):
   self.assertEqual(values[category],["metalcore:tin_"+suffix,"metalcore:titanium_"+suffix])

 def test_enchantment_runtime_uses_shared_tags_instead_of_vanilla_item_classes(self):
  paths=(
   "ArconArmorEnchantments.java","ArconAxeEnchantments.java","ArconPickaxeEnchantments.java",
   "ArconFishingRodEnchantments.java","ArconShovelEnchantments.java",
   "ArconHoeEnchantments.java","ArconShearsEnchantments.java",
   "ArconEnchantmentEvents.java","mixin/BlockDropResourcesMixin.java",
  )
  for filename in paths:
   source=(ROOT/"src/main/java/com/metalcore"/filename).read_text(encoding="utf-8")
   self.assertIn("ArconEnchantmentTargets.matches",source,filename)
   for vanilla_type in ("ArmorItem","ShieldItem","PickaxeItem","AxeItem","ShovelItem","HoeItem","ShearsItem","FishingRodItem"):
    self.assertNotIn(f"instanceof {vanilla_type}",source,(filename,vanilla_type))

 
 def test_all_enchantment_compatibility_rules_are_centralized(self):
  policy=(ROOT/"src/main/java/com/metalcore/ArconEnchantmentCompatibility.java").read_text(encoding="utf-8")
  arcon=(ROOT/"src/main/java/com/metalcore/ArconEnchantment.java").read_text(encoding="utf-8")
  armor=(ROOT/"src/main/java/com/metalcore/mixin/UniversalArmorEnchantmentMixin.java").read_text(encoding="utf-8")
  config=(ROOT/"src/main/resources/metalcore.mixins.json").read_text(encoding="utf-8")
  self.assertIn("INCOMPATIBLE_PAIRS",policy)
  self.assertIn("EXPLICITLY_COMPATIBLE_PAIRS",policy)
  self.assertIn("isArconCompatible",policy)
  self.assertIn("ArconEnchantmentCompatibility.isArconCompatible(this, other)",arcon)
  self.assertIn("ArconEnchantmentCompatibility.compatibilityOverride(self, other)",armor)
  self.assertNotIn("PickaxeEnchantmentCompatibilityMixin",config)
  self.assertNotIn("PickaxeEnchantmentCompatibilityMixin.java",policy)

 def test_approved_silk_touch_exceptions_are_centralized(self):
  policy=(ROOT/"src/main/java/com/metalcore/ArconEnchantmentCompatibility.java").read_text(encoding="utf-8")
  self.assertIn('pair("minecraft:silk_touch", "minecraft:fortune")',policy)
  self.assertIn('pair("minecraft:silk_touch", "metalcore:smelter")',policy)
  self.assertIn("Boolean.TRUE",policy)
  self.assertIn("Boolean.FALSE",policy)
