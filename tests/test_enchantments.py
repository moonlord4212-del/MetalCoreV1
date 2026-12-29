import json
import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
CATALOGUE=ROOT/"src/main/resources/data/metalcore/catalog/enchantments.json"
class ArconEnchantmentRosterTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.data=json.loads(CATALOGUE.read_text(encoding="utf-8")); cls.entries=cls.data["enchantments"]; cls.by_id={e["id"]:e for e in cls.entries}
 def test_active_catalogue_is_small_allowlisted_and_complete(self):
  self.assertEqual(len(self.entries),69); self.assertEqual(len(self.by_id),len(self.entries))
  self.assertEqual({e["category"] for e in self.entries},{"armor","shield","axe","fishing_rod","shovel","hoe","shears","pickaxe","melee","bow","crossbow","ranged"})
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
  self.assertIn("case \"melee\" -> stack.getItem() instanceof SwordItem || stack.getItem() instanceof AxeItem || stack.getItem() instanceof TridentItem;",source)
 def test_melee_active_entries_are_only_the_existing_confirmed_subset(self):
  self.assertEqual({e["id"] for e in self.entries if e["category"]=="melee"},{"bloodletter","vampirism","disarm","quick_blade"})
  self.assertEqual(self.by_id["bloodletter"]["ru"],"Кровотечение"); self.assertEqual(self.by_id["quick_blade"]["ru"],"Мастерство")
 def test_approved_entries_waiting_for_parameters_are_preserved_separately(self):
  p=json.loads((ROOT/"src/main/resources/data/metalcore/catalog/enchantments_pending.json").read_text(encoding="utf-8"))
  self.assertEqual({e["id"] for e in p["entries"]},{"berserk","immobilization","energy_wave","thunder_blade","double_hook","experienced_fisher","sifting"})
  fisher=next(e for e in p["entries"] if e["id"]=="experienced_fisher")
  prospector=next(e for e in p["entries"] if e["id"]=="sifting")
  self.assertEqual(fisher["approved_parameters"]["bonus_percent_by_level"],[10,20,30,40,50,60,70,80,90,100])
  self.assertEqual(fisher["unresolved"],[])
  self.assertIn("chance scale by level",prospector["unresolved"])
  self.assertIn("do not interpret the 5–50 values as percentage chances",prospector["catalogue_values_status"])
  wave=next(e for e in p["entries"] if e["id"]=="energy_wave"); self.assertEqual(wave["known_parameters"]["level_1_chance_percent"],10); self.assertEqual(wave["known_parameters"]["level_10_chance_percent"],100); self.assertEqual(wave["known_parameters"]["level_10_damage_hearts"],4); self.assertEqual(wave["known_parameters"]["slow_duration_seconds_by_level"][-1],3.0)
 def test_ranged_shared_enchantments_are_registered_once(self):
  shared=[e for e in self.entries if e["category"]=="ranged"]; self.assertEqual(len(shared),25); self.assertEqual(len({e["effect"] for e in shared}),len(shared))
  self.assertEqual({e["id"] for e in self.entries if e["category"]=="bow"},{"quick_draw","impaler"})
  self.assertEqual({e["id"] for e in self.entries if e["category"]=="crossbow"},{"heavy_bolt","brace","siege_stance","shrapnel","explosive_bolt","shockwave_bolt"})
  self.assertFalse(any(e["id"].startswith("crossbow_") for e in self.entries))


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
  self.assertNotIn('value(rod, "experienced_fisher")',runtime)
  self.assertNotIn('value(rod, "double_hook")',runtime)
  self.assertNotIn("@ModifyArg",hook_mixin)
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
  self.assertIn("return true;",enchantment.split("protected boolean checkCompatibility",1)[1].split("@Override",1)[0])
  self.assertIn("if (silkTouching || hasSilkTouch(tool))",pickaxe)
  self.assertIn("if (isOreBlock(state))",pickaxe)
  self.assertIn("new ItemStack(state.getBlock().asItem())",pickaxe)
  self.assertIn('if (value(tool, "auto_smelt") > 0.0D)',pickaxe)
 def test_vanilla_ranged_roster_and_compatibility_are_explicit(self):
  d=json.loads((ROOT/"src/main/resources/data/metalcore/catalog/vanilla_ranged_enchantments.json").read_text(encoding="utf-8")); self.assertTrue(d["compatibility"]["all_listed_enchantments_compatible_with_each_other"])
  self.assertEqual({e["id"]:e["max_level"] for e in d["entries"]},{"minecraft:power":10,"minecraft:punch":10,"minecraft:flame":10,"minecraft:infinity":1,"minecraft:unbreaking":10,"minecraft:mending":1,"minecraft:vanishing_curse":1,"minecraft:multishot":10,"minecraft:piercing":10,"minecraft:quick_charge":10})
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
  self.assertIn('method = "isCompatibleWith"',source)
  self.assertNotIn('method = "checkCompatibility"',source)
  self.assertIn("stack.getItem() instanceof ArmorItem",source)
  self.assertIn("arcon$isArmorEnchantment(other)",source)
  self.assertIn("enchantment instanceof ArconEnchantment arcon",source)
  self.assertIn('arcon.spec().category().equals("armor")',source)
  for slot in ("IRON_HELMET","IRON_CHESTPLATE","IRON_LEGGINGS","IRON_BOOTS"):
   self.assertIn("enchantment.category.canEnchant(Items."+slot+")",source)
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
  self.assertIn("modifyFishingExperience(rod, baseExperience)",mixin)
  self.assertIn("ExperienceOrb;<init>(Lnet/minecraft/world/level/Level;DDDI)V",mixin)
 def test_prospector_waits_for_approved_chance_scale(self):
  source=ROOT/"src/main/java/com/metalcore/ArconShovelEnchantments.java"
  mixin=(ROOT/"src/main/java/com/metalcore/mixin/BlockDropResourcesMixin.java").read_text(encoding="utf-8")
  self.assertFalse(source.exists())
  self.assertNotIn("ArconShovelEnchantments.modifyDrops",mixin)
 def test_silk_touch_and_fortune_are_compatible(self):
  source=(ROOT/"src/main/java/com/metalcore/mixin/PickaxeEnchantmentCompatibilityMixin.java").read_text(encoding="utf-8")
  config=(ROOT/"src/main/resources/metalcore.mixins.json").read_text(encoding="utf-8")
  self.assertIn("Enchantments.SILK_TOUCH",source)
  self.assertIn("Enchantments.BLOCK_FORTUNE",source)
  self.assertIn('method = "isCompatibleWith"',source)
  self.assertIn("PickaxeEnchantmentCompatibilityMixin",config)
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
 def test_shared_distant_target_uses_projectile_start_for_both_weapons(self):
  source=(ROOT/"src/main/java/com/metalcore/ArconEnchantmentEvents.java").read_text(encoding="utf-8")
  block=source.split('if (effect.equals("damage_distance")) {',1)[1].split("\n            }",1)[0]
  self.assertIn('getPersistentData().getBoolean("arcon_bow_projectile")',block)
  self.assertIn('getPersistentData().getBoolean("arcon_crossbow_projectile")',block)
  self.assertIn("isBeyondStartDistance",block)
 def test_ranged_runtime_no_longer_references_removed_custom_vanilla_duplicates(self):
  bow=(ROOT/"src/main/java/com/metalcore/ArconBowEnchantments.java").read_text(encoding="utf-8")
  bow_mixin=(ROOT/"src/main/java/com/metalcore/mixin/BowItemMixin.java").read_text(encoding="utf-8")
  crossbow=(ROOT/"src/main/java/com/metalcore/ArconCrossbowEnchantments.java").read_text(encoding="utf-8")
  crossbow_mixin=(ROOT/"src/main/java/com/metalcore/mixin/CrossbowItemMixin.java").read_text(encoding="utf-8")
  for retired in ("infinity_arcon","flame_shot","knockback_arcon","experienced"):
   self.assertNotIn(retired,bow)
   self.assertNotIn(retired,bow_mixin)
  for retired in ("reload_speed","infinity","pierce_targets","experience"):
   self.assertNotIn(f'"{retired}"',crossbow)
  self.assertNotIn("tryLoadProjectiles",crossbow_mixin)
  self.assertNotIn("getChargeDuration",crossbow_mixin)
  self.assertIn('itemValue(crossbow, "recovery_speed")',crossbow)
  self.assertIn('itemValue(crossbow, "shot_delay")',crossbow)
 def test_vanilla_ranged_runtime_levels_and_compatibility_are_applied(self):
  source=(ROOT/"src/main/java/com/metalcore/mixin/VanillaRangedEnchantmentMixin.java").read_text(encoding="utf-8")
  config=(ROOT/"src/main/resources/metalcore.mixins.json").read_text(encoding="utf-8")
  for name in ("POWER_ARROWS","PUNCH_ARROWS","FLAMING_ARROWS","INFINITY_ARROWS","UNBREAKING","MENDING","VANISHING_CURSE","MULTISHOT","PIERCING","QUICK_CHARGE"):
   self.assertIn("Enchantments."+name,source)
  self.assertIn('method = "isCompatibleWith"',source)
  self.assertIn('method = "getMaxLevel"',source)
  self.assertIn('"VanillaRangedEnchantmentMixin"',config)
  max_level_body=source.split("private void arcon$overrideApprovedRangedLevel",1)[1]
  self.assertIn("cir.setReturnValue(10)",max_level_body)
  self.assertNotIn("self == Enchantments.UNBREAKING",max_level_body)
 def test_ranged_category_is_supported_by_registration_and_runtime(self):
  a=(ROOT/"src/main/java/com/metalcore/ArconEnchantment.java").read_text(encoding="utf-8"); c=(ROOT/"src/main/java/com/metalcore/ArconCrossbowEnchantments.java").read_text(encoding="utf-8"); e=(ROOT/"src/main/java/com/metalcore/ArconEnchantmentEvents.java").read_text(encoding="utf-8"); t=(ROOT/"src/main/java/com/metalcore/ModCreativeTabs.java").read_text(encoding="utf-8")
  self.assertIn('case "ranged" -> stack.getItem() instanceof BowItem || stack.getItem() instanceof CrossbowItem;',a); self.assertIn('arcon.spec().category().equals("ranged")',c); self.assertIn('spec.category().equals("ranged")',e); self.assertIn('"ranged"',t)
 def test_axe_runtime_has_server_side_bonus_drops_and_data_driven_leaf_loot(self):
  h=(ROOT/"src/main/java/com/metalcore/ArconAxeEnchantments.java").read_text(encoding="utf-8"); m=(ROOT/"src/main/java/com/metalcore/mixin/BlockDropResourcesMixin.java").read_text(encoding="utf-8")
  self.assertIn('arcon.spec().category().equals("axe")',h); self.assertIn('state.is(net.minecraft.tags.BlockTags.LOGS)',h); self.assertIn('state.is(net.minecraft.tags.BlockTags.LEAVES)',h); self.assertIn('getLootTable()',h); self.assertIn('ArconAxeEnchantments.modifyDrops',m)
 def test_pickaxe_runtime_keeps_the_three_approved_effects(self):
  h=(ROOT/"src/main/java/com/metalcore/ArconPickaxeEnchantments.java").read_text(encoding="utf-8"); self.assertIn('value(tool, "adaptive_mining")',h); self.assertIn("FluidTags.WATER",h); self.assertIn("if (!isRawMetalChunk(drop))",h)
 def test_shrapnel_remains_a_crossbow_only_enchantment(self):
  self.assertEqual(self.by_id["shrapnel"]["category"],"crossbow"); self.assertEqual(self.by_id["shrapnel"]["values"],list(range(3,13))); self.assertEqual(self.by_id["shrapnel"]["effect"],"shrapnel")
 def test_shears_runtime_is_scoped_to_shears_and_server_side_drops(self):
  h=(ROOT/"src/main/java/com/metalcore/ArconShearsEnchantments.java").read_text(encoding="utf-8"); self.assertIn("tool.getItem() instanceof ShearsItem",h); self.assertIn('arcon.spec().category().equals("shears")',h); self.assertIn("if (level.isClientSide",h)
 def test_packaged_jar_validator_tracks_the_new_active_catalogue_count(self):
  v=(ROOT/"scripts/validate_mod.py").read_text(encoding="utf-8"); self.assertIn("len(enchantments)!=69",v); self.assertIn("expected 69 active Arcon enchantments",v)
