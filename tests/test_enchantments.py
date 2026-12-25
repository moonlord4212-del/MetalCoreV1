import json
import re
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
CATALOGUE = ROOT / "src/main/resources/data/metalcore/catalog/enchantments.json"


class Arcon049EnchantmentCatalogueTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(CATALOGUE.read_text(encoding="utf-8"))
        cls.entries = cls.data["enchantments"]
        cls.by_id = {entry["id"]: entry for entry in cls.entries}

    def test_release_catalogue_has_unique_complete_entries(self):
        self.assertEqual(self.data["release"], "0.4.9")
        self.assertEqual(len(self.entries), 290)
        self.assertEqual(len(self.by_id), len(self.entries))
        for entry in self.entries:
            self.assertTrue(entry["ru"], entry["id"])
            self.assertTrue(entry["en"], entry["id"])
            self.assertTrue(entry["effect"], entry["id"])
            self.assertEqual(len(entry["values"]), entry["max_level"], entry["id"])
            self.assertIn(entry["max_level"], (1, 10), entry["id"])

    def test_every_requested_item_category_is_represented(self):
        categories = {entry["category"] for entry in self.entries}
        self.assertEqual(categories, {
            "armor", "shield", "bow", "crossbow", "melee",
            "pickaxe", "axe", "hoe", "shears", "fishing_rod"
        })

    def test_shield_catalogue_has_27_entries(self):
        self.assertEqual(sum(e["category"] == "shield" for e in self.entries), 27)

    def test_bow_catalogue_has_32_entries(self):
        self.assertEqual(sum(e["category"] == "bow" for e in self.entries), 32)

    def test_crossbow_catalogue_has_37_entries(self):
        self.assertEqual(sum(e["category"] == "crossbow" for e in self.entries), 37)

    def test_melee_catalogue_has_50_beneficial_and_50_harmful_candidates(self):
        self.assertEqual(sum(e["category"] == "melee" for e in self.entries), 100)

    def test_shield_effects_have_gameplay_event_hooks(self):
        events = (ROOT / "src/main/java/com/metalcore/ArconEnchantmentEvents.java").read_text(encoding="utf-8")
        for effect in (
            "shield_repulse", "shield_shockwave", "shield_stop_sprint", "shield_sprint_lock",
            "shield_counterblow", "shield_angle_penalty", "shield_side_angle_penalty",
            "shield_projectile_durability", "shield_melee_durability_save",
            "shield_axe_disable_save", "shield_recovery", "shield_recovery_penalty",
            "shield_strong_hit_delay", "shield_drop", "shield_knockback_resist",
            "shield_knockback_penalty", "shield_projectile_knockback_save"
        ):
            with self.subTest(effect=effect):
                self.assertIn('"' + effect + '"', events)

    def test_counterblow_is_consumed_on_the_next_melee_hit(self):
        events = (ROOT / "src/main/java/com/metalcore/ArconEnchantmentEvents.java").read_text(encoding="utf-8")
        self.assertIn('getInt("arcon_counterblow")', events)
        self.assertIn('getPersistentData().remove("arcon_counterblow")', events)

    def test_shield_effects_are_implemented_or_explicitly_deferred(self):
        events = (ROOT / "src/main/java/com/metalcore/ArconEnchantmentEvents.java").read_text(encoding="utf-8")
        shield = [entry for entry in self.entries if entry["category"] == "shield"]
        self.assertEqual(len(shield), 27)
        deferred_client_effects = set()
        effects = {entry["effect"] for entry in shield}
        self.assertEqual(effects - deferred_client_effects, {
            "shield_repulse", "shield_angle", "shield_knockback_resist", "shield_recovery",
            "shield_projectile_durability", "shield_slow_penalty", "shield_durability_penalty",
            "shield_angle_penalty", "shield_recovery_penalty", "shield_knockback_penalty",
            "shield_melee_durability_save", "shield_shockwave", "shield_cracks",
            "shield_strong_hit_delay", "shield_drop", "shield_projectile_penalty",
            "shield_counterblow", "shield_axe_disable_save", "shield_slow_save",
            "shield_stop_sprint", "shield_projectile_knockback_save",
            "shield_attack_speed_penalty", "shield_sprint_lock",
            "shield_axe_disable_penalty", "shield_side_angle_penalty",
            "shield_turn_penalty", "shield_turn_after_block"
        })
        client = (ROOT / "src/main/java/com/metalcore/ArconClientEvents.java").read_text(encoding="utf-8")
        network = (ROOT / "src/main/java/com/metalcore/ArconNetwork.java").read_text(encoding="utf-8")
        all_sources = events + client + network
        for effect in effects - deferred_client_effects:
            with self.subTest(effect=effect):
                self.assertIn('"' + effect + '"', all_sources)

    def test_shield_cracks_only_adds_wear_after_a_heavy_block(self):
        events = (ROOT / "src/main/java/com/metalcore/ArconEnchantmentEvents.java").read_text(encoding="utf-8")
        self.assertIn('case "shield_cracks" -> {', events)
        self.assertIn("event.getOriginalBlockedDamage() >= 6.0F", events)

    def test_solid_body_resists_projectile_knockback_only(self):
        events = (ROOT / "src/main/java/com/metalcore/ArconEnchantmentEvents.java").read_text(encoding="utf-8")
        self.assertIn("boolean projectileKnockback", events)
        self.assertIn("&& projectileKnockback", events)

    def test_shield_block_switch_has_no_duplicate_effect_cases(self):
        events = (ROOT / "src/main/java/com/metalcore/ArconEnchantmentEvents.java").read_text(encoding="utf-8")
        handler = events.split("public static void onShieldBlock", 1)[1].split(
            "private static void damageShield", 1
        )[0]
        labels = re.findall(r'case "([^"]+)" ->', handler)
        self.assertEqual(len(labels), len(set(labels)), "duplicate shield effect case")

    def test_wide_guard_has_an_extended_angle_hurt_hook(self):
        events = (ROOT / "src/main/java/com/metalcore/ArconEnchantmentEvents.java").read_text(encoding="utf-8")
        self.assertIn("onWideShieldGuard", events)
        self.assertIn("EventPriority.HIGHEST", events)
        self.assertIn('event.setCanceled(true)', events)

    def test_counterblow_is_consumed_on_the_next_melee_hit(self):
        events = (ROOT / "src/main/java/com/metalcore/ArconEnchantmentEvents.java").read_text(encoding="utf-8")
        self.assertIn('getInt("arcon_counterblow")', events)
        self.assertIn('getPersistentData().remove("arcon_counterblow")', events)

    def test_shield_book_descriptions_are_specific_in_both_languages(self):
        for entry in (e for e in self.entries if e["category"] == "shield"):
            self.assertGreater(len(entry["description_ru"]), 40, entry["id"])
            self.assertGreater(len(entry["description_en"]), 40, entry["id"])
            self.assertNotIn("Увеличивает shield", entry["description_ru"], entry["id"])
            self.assertNotIn("Снижает shield", entry["description_ru"], entry["id"])
            self.assertNotIn("increases shield ", entry["description_en"].lower(), entry["id"])
            self.assertNotIn("decreases shield ", entry["description_en"].lower(), entry["id"])

    def test_shield_overload_scales_mouse_turning_on_both_axes(self):
        mixin = ROOT / "src/main/java/com/metalcore/mixin/MouseHandlerMixin.java"
        self.assertTrue(mixin.exists())
        source = mixin.read_text(encoding="utf-8")
        self.assertIn('method = "turnPlayer"', source)
        self.assertIn("accumulatedDX", source)
        self.assertIn("accumulatedDY", source)
        self.assertIn("ArconClientEvents.getTurnMultiplier", source)

    def test_bad_balance_is_sent_to_the_client_after_a_real_shield_block(self):
        events = (ROOT / "src/main/java/com/metalcore/ArconEnchantmentEvents.java").read_text(encoding="utf-8")
        network = ROOT / "src/main/java/com/metalcore/ArconNetwork.java"
        self.assertTrue(network.exists())
        self.assertIn('"shield_turn_after_block"', events)
        self.assertIn("event.getBlockedDamage() > 0.0F", events)
        self.assertIn("ArconNetwork.sendTurnPenalty", events)
        self.assertIn("PLAY_TO_CLIENT", network.read_text(encoding="utf-8"))

    def test_shield_mouse_turn_mixin_is_registered_for_the_packaged_mod(self):
        config = ROOT / "src/main/resources/metalcore.mixins.json"
        self.assertTrue(config.exists())
        self.assertIn("MouseHandlerMixin", config.read_text(encoding="utf-8"))
        build = (ROOT / "build.gradle").read_text(encoding="utf-8")
        self.assertIn("MixinConfigs", build)
        self.assertIn("metalcore.mixins.json", build)
        main = (ROOT / "src/main/java/com/metalcore/MetalCore.java").read_text(encoding="utf-8")
        self.assertIn("ArconNetwork.register()", main)

    def test_bad_balance_book_description_states_the_one_second_duration(self):
        entry = self.by_id["bad_balance"]
        self.assertIn("1 секунды", entry["description_ru"])
        self.assertIn("1 second", entry["description_en"])
        self.assertNotIn("требует отдельной", entry["description_ru"].lower())

    def test_smelter_is_level_one_only(self):
        self.assertEqual(self.by_id["smelter"]["max_level"], 1)

    def test_multi_bobber_progression_matches_approved_values(self):
        self.assertEqual(self.by_id["multi_bobber_rig"]["values"], [2, 3, 4, 5, 6, 7, 8, 9, 10, 14])

    def test_shrapnel_progression_is_three_to_twelve_projectiles(self):
        self.assertEqual(self.by_id["shrapnel"]["values"], list(range(3, 13)))

    def test_shrapnel_is_a_crossbow_enchantment_with_approved_progression(self):
        shrapnel = self.by_id["shrapnel"]
        self.assertEqual(shrapnel["category"], "crossbow")
        self.assertEqual(shrapnel["effect"], "shrapnel")
        self.assertEqual(shrapnel["values"], list(range(3, 13)))

    def test_bolt_item_and_physical_projectile_are_present(self):
        items = (ROOT / "src/main/java/com/metalcore/ModItems.java").read_text(encoding="utf-8")
        entities = (ROOT / "src/main/java/com/metalcore/ModEntities.java").read_text(encoding="utf-8")
        self.assertIn('register("bolt"', items)
        self.assertIn("new BoltItem", items)
        self.assertIn("ARCON_BOLT", entities)
        self.assertTrue((ROOT / "src/main/java/com/metalcore/ArconBoltEntity.java").exists())
        generator = (ROOT / "scripts/generate_catalog.py").read_text(encoding="utf-8")
        self.assertIn("models/item/bolt.json", generator)
        self.assertIn("item.metalcore.bolt", generator)

    def test_shrapnel_spawns_physical_bolts_with_half_damage(self):
        events = (ROOT / "src/main/java/com/metalcore/ArconEnchantmentEvents.java").read_text(encoding="utf-8")
        self.assertIn("instanceof ArconBoltEntity", events)
        self.assertIn("arcon_shrapnel_child", events)
        self.assertIn("arrow.getBaseDamage() * 0.5D", events)
        self.assertIn("server.addFreshEntity", events)
        self.assertIn("event.setCanceled(true)", events)

    def test_anvil_allows_repeated_arcon_book_to_book_combinations(self):
        events = (ROOT / "src/main/java/com/metalcore/ArconEnchantmentEvents.java").read_text(encoding="utf-8")
        self.assertNotIn("|| left.getItem() == Items.ENCHANTED_BOOK) return;", events)
        self.assertIn("leftIsBook && !rightIsBook", events)
        self.assertIn("!leftIsBook && !arcon.canEnchant(left)", events)


    def test_bow_impaler_applies_approved_pierce_target_level_to_arrows(self):
        impaler = self.by_id["impaler"]
        self.assertEqual(impaler["category"], "bow")
        self.assertEqual(impaler["effect"], "pierce_targets")
        self.assertEqual(impaler["values"], list(range(1, 11)))
        events = (ROOT / "src/main/java/com/metalcore/ArconEnchantmentEvents.java").read_text(encoding="utf-8")
        projectile_hook = events.split("public static void onProjectileJoin", 1)[1].split(
            "@SubscribeEvent", 1
        )[0]
        self.assertIn('arcon.spec().effect().equals("pierce_targets")', projectile_hook)
        self.assertIn('arcon.spec().category().equals("bow")', projectile_hook)
        self.assertIn("arrow.setPierceLevel", projectile_hook)
        self.assertIn("Math.min(10, Math.max(0, pierceLevel))", projectile_hook)
        self.assertIn("!crossbowShot", projectile_hook)

    def test_bow_accuracy_reduces_random_arrow_deviation_without_changing_speed(self):
        accuracy = self.by_id["accuracy"]
        self.assertEqual(accuracy["category"], "bow")
        self.assertEqual(accuracy["effect"], "accuracy")
        self.assertEqual(accuracy["values"], list(range(5, 51, 5)))
        self.assertIn("случайное угловое отклонение", accuracy["description_ru"])
        self.assertIn("random angular deviation", accuracy["description_en"])

        events = (ROOT / "src/main/java/com/metalcore/ArconEnchantmentEvents.java").read_text(encoding="utf-8")
        projectile_hook = events.split("public static void onProjectileJoin", 1)[1].split(
            "@SubscribeEvent", 1
        )[0]
        self.assertIn('arcon.spec().category().equals("bow")', projectile_hook)
        self.assertIn('arcon.spec().effect().equals("accuracy")', projectile_hook)
        self.assertIn("!crossbowShot", projectile_hook)
        self.assertIn("reduceArrowDeviation(arrow, player, arcon.spec().value(level))", projectile_hook)

        helper = events.split("private static void reduceArrowDeviation", 1)[1].split(
            "@SubscribeEvent", 1
        )[0]
        self.assertIn("Math.acos(dot)", helper)
        self.assertIn("angle * (1.0D - reduction)", helper)
        self.assertIn("Math.sqrt(speedSqr)", helper)
        self.assertIn("arrow.setDeltaMovement", helper)

    def test_approved_bow_power_progression(self):
        self.assertEqual(self.by_id["power"]["values"], [1, 1.5, 2, 2.5, 3, 3.5, 4, 4.5, 5, 5.5])

    def test_packaged_jar_validator_checks_bolt_localizations(self):
        validator = (ROOT / "scripts/validate_mod.py").read_text(encoding="utf-8")
        self.assertIn('"item.metalcore.bolt"', validator)
        self.assertIn('"Crossbow Bolt"', validator)
        self.assertIn('"Арбалетный болт"', validator)

    def test_silk_touch_smelter_pair_is_the_only_explicit_tool_exclusion(self):
        # The vanilla Silk Touch enchantment is deliberately not duplicated in this mod catalogue.
        self.assertNotIn("silk_touch", self.by_id)
        self.assertEqual(self.by_id["smelter"]["category"], "pickaxe")

    def test_enchantment_book_tab_offers_level_one_and_max_level_books(self):
        tabs = (ROOT / "src/main/java/com/metalcore/ModCreativeTabs.java").read_text(encoding="utf-8")
        self.assertIn("enchantment.getMaxLevel()", tabs)
        self.assertIn("ENCHANTMENT_CATEGORY_ORDER", tabs)
        self.assertIn("ArconEnchantment.Spec::negative", tabs)

    def test_every_enchantment_has_localized_natural_language_descriptions(self):
        for entry in self.entries:
            self.assertTrue(entry.get("description_ru", "").strip(), entry["id"])
            self.assertTrue(entry.get("description_en", "").strip(), entry["id"])
            self.assertNotEqual(entry["description_ru"], entry["ru"], entry["id"])
            self.assertNotEqual(entry["description_en"], entry["en"], entry["id"])

    def test_tooltip_generator_emits_each_book_description(self):
        generator = (ROOT / "scripts/generate_catalog.py").read_text(encoding="utf-8")
        events = (ROOT / "src/main/java/com/metalcore/ArconEnchantmentEvents.java").read_text(encoding="utf-8")
        self.assertIn("description_key=\"tooltip.metalcore.enchantment.description.\"", generator)
        self.assertIn("enchantment[\"description_ru\"]", generator)
        self.assertIn("enchantment[\"description_en\"]", generator)
        self.assertIn("\"tooltip.metalcore.enchantment.description.\" + spec.id()", events)

    def test_enchantment_book_tooltips_expose_category_polarity_and_value(self):
        events = (ROOT / "src/main/java/com/metalcore/ArconEnchantmentEvents.java").read_text(encoding="utf-8")
        generator = (ROOT / "scripts/generate_catalog.py").read_text(encoding="utf-8")
        self.assertIn("onEnchantmentBookTooltip", events)
        self.assertIn("tooltip.metalcore.enchantment.category", events)
        self.assertIn("tooltip.metalcore.enchantment.polarity", events)
        self.assertIn("tooltip.metalcore.enchantment.value", events)
        self.assertIn('"tooltip.metalcore.enchantment.category"', generator)
        self.assertIn('"tooltip.metalcore.enchantment.negative"', generator)
        self.assertIn('"fishing_rod": ("Fishing rods", "Удочки")', generator)

    def test_all_32_bow_enchantments_have_specific_descriptions(self):
        bow = [entry for entry in self.entries if entry["category"] == "bow"]
        self.assertEqual(len(bow), 32)
        for entry in bow:
            with self.subTest(enchantment=entry["id"]):
                self.assertGreater(len(entry["description_ru"]), 45)
                self.assertGreater(len(entry["description_en"]), 45)
                self.assertNotIn("Увеличивает " + entry["effect"] + ".", entry["description_ru"])
                self.assertNotIn("Increases " + entry["effect"] + ".", entry["description_en"])

    def test_bow_runtime_hooks_are_registered_and_bow_scoped(self):
        events = (ROOT / "src/main/java/com/metalcore/ArconEnchantmentEvents.java").read_text(encoding="utf-8")
        helper = (ROOT / "src/main/java/com/metalcore/ArconBowEnchantments.java").read_text(encoding="utf-8")
        bow_mixin = (ROOT / "src/main/java/com/metalcore/mixin/BowItemMixin.java").read_text(encoding="utf-8")
        arrow_mixin = (ROOT / "src/main/java/com/metalcore/mixin/AbstractArrowMixin.java").read_text(encoding="utf-8")
        runtime = events + helper + bow_mixin + arrow_mixin
        for mechanic in (
            "quick_draw", "light_hand", "rapid_fire", "reaction", "steady_hand",
            "preservation", "lucky_shot", "experienced", "infinity_arcon",
            "knockback_arcon", "stun", "interrupt_dash", "long_range",
            "distance_damage", "stabilization", "weightlessness", "black_microhole",
            "armor_penetration", "damage_distance", "damage_bonus", "damage_armored",
            "damage_full_health", "accuracy", "pierce_targets", "acid", "poison",
            "wither", "bleed", "freeze", "lightning", "fire", "slow"
        ):
            with self.subTest(mechanic=mechanic):
                self.assertIn(mechanic, runtime)
        self.assertIn("arcon_bow_projectile", helper)
        self.assertIn("motion.x * motion.x + motion.z * motion.z > 0.04D", helper)
        self.assertIn("ArconBowEnchantments.applySlow(target, 100.0D)", events)
        self.assertIn("arrow.setKnockback(Math.min(2,k))", helper)
        self.assertIn("Math.pow(1.1D,k-2)", helper)
        self.assertIn("arcon_bow_cooldown_fraction", helper)
        self.assertIn('if (!spec.category().equals("bow"))', events)
        self.assertIn("ArconCrossbowEnchantments.onBoltSpawn", events)
        self.assertIn("if (!crossbowShot)", events)
        self.assertIn("onBowProjectileImpact", events)
        self.assertIn("onBowExperienceDrop", events)
        self.assertIn("onBowKnockback", events)

    def test_bow_common_mixins_are_registered(self):
        config = json.loads((ROOT / "src/main/resources/metalcore.mixins.json").read_text(encoding="utf-8"))
        self.assertIn("BowItemMixin", config["mixins"])
        self.assertIn("AbstractArrowMixin", config["mixins"])
        self.assertIn("MouseHandlerMixin", config["client"])

    def test_bow_damage_over_time_effects_are_registered_and_generated(self):
        effects = (ROOT / "src/main/java/com/metalcore/ArconMobEffects.java").read_text(encoding="utf-8")
        damage = (ROOT / "src/main/java/com/metalcore/ArconDamageOverTimeEffect.java").read_text(encoding="utf-8")
        generator = (ROOT / "scripts/generate_catalog.py").read_text(encoding="utf-8")
        for effect in ("BOW_POISON", "BOW_WITHER", "BOW_BLEEDING"):
            self.assertIn(effect, effects)
        self.assertIn("duration % 20 == 0", damage)
        self.assertIn("1.0F", damage)
        for asset in ('"bow_poison"', '"bow_wither"', '"bow_bleeding"'):
            self.assertIn(asset, generator)

    def test_arcon_049_build_and_validator_versions_match(self):
        build = (ROOT / "build.gradle").read_text(encoding="utf-8")
        workflow = (ROOT / ".github/workflows/build.yml").read_text(encoding="utf-8")
        validator = (ROOT / "scripts/validate_mod.py").read_text(encoding="utf-8")
        self.assertIn("version = '0.4.9'", build)
        self.assertIn("Arcon-0.4.9.jar", workflow)
        self.assertIn('enchant_data.get("release") != "0.4.9"', validator)


    def test_enchanting_table_uses_the_explicit_arcon_item_allowlist(self):
        source = (ROOT / "src/main/java/com/metalcore/ArconEnchantment.java").read_text(encoding="utf-8")
        self.assertIn(
            "public boolean canApplyAtEnchantingTable(ItemStack stack) {\n        return canEnchant(stack);",
            source,
        )
        allowlist = source.split("public boolean canEnchant(ItemStack stack)", 1)[1].split(
            "public boolean canApplyAtEnchantingTable", 1
        )[0]
        self.assertIn('case "shears" -> stack.getItem() instanceof ShearsItem;', allowlist)
        self.assertIn('case "pickaxe" -> stack.getItem() instanceof PickaxeItem;', allowlist)
        self.assertIn("default -> false;", allowlist)
        self.assertNotIn("return true;", allowlist)

    def test_enchanting_table_eligibility_does_not_globally_unlock_durable_items(self):
        source = (ROOT / "src/main/java/com/metalcore/ArconEnchantment.java").read_text(encoding="utf-8")
        self.assertIn("EnchantmentCategory.BREAKABLE", source)
        self.assertIn("return canEnchant(stack);", source)
        self.assertIn("case \"shears\" -> stack.getItem() instanceof ShearsItem;", source)
        self.assertIn("default -> false;", source)


    def test_shears_effects_have_runtime_hooks_and_specific_descriptions(self):
        shears = [entry for entry in self.entries if entry["category"] == "shears"]
        self.assertEqual(len(shears), 15)
        source = (ROOT / "src/main/java/com/metalcore/ArconShearsEnchantments.java").read_text(encoding="utf-8")
        mixin = (ROOT / "src/main/java/com/metalcore/mixin/ShearsItemMixin.java").read_text(encoding="utf-8")
        for effect in {entry["effect"] for entry in shears}:
            with self.subTest(effect=effect):
                self.assertIn('"' + effect + '"', source)
        self.assertIn('method = "interactLivingEntity"', mixin)
        self.assertIn("onShearsBlockBreak", (ROOT / "src/main/java/com/metalcore/ArconEnchantmentEvents.java").read_text(encoding="utf-8"))
        self.assertIn("modifyDrops", mixin)
        self.assertIn("shouldDamageShears", mixin)
        self.assertIn("modifyBreakSpeed", source)
        for entry in shears:
            with self.subTest(enchantment=entry["id"]):
                self.assertGreater(len(entry["description_ru"]), 45)
                self.assertGreater(len(entry["description_en"]), 45)

    def test_shears_runtime_is_scoped_to_shears_and_server_side_drops(self):
        source = (ROOT / "src/main/java/com/metalcore/ArconShearsEnchantments.java").read_text(encoding="utf-8")
        self.assertIn("tool.getItem() instanceof ShearsItem", source)
        self.assertIn('arcon.spec().category().equals("shears")', source)
        self.assertIn("if (level.isClientSide", source)
        self.assertIn("BlockTags.LEAVES", source)


    def test_crossbow_runtime_hooks_cover_all_37_catalogue_effects(self):
        crossbow = [entry for entry in self.entries if entry["category"] == "crossbow"]
        self.assertEqual(len(crossbow), 37)
        runtime = (
            (ROOT / "src/main/java/com/metalcore/ArconCrossbowEnchantments.java").read_text(encoding="utf-8")
            + (ROOT / "src/main/java/com/metalcore/ArconEnchantmentEvents.java").read_text(encoding="utf-8")
            + (ROOT / "src/main/java/com/metalcore/mixin/CrossbowItemMixin.java").read_text(encoding="utf-8")
        )
        for effect in {entry["effect"] for entry in crossbow}:
            with self.subTest(effect=effect):
                self.assertIn('"' + effect + '"', runtime)
        for entry in crossbow:
            with self.subTest(enchantment=entry["id"]):
                self.assertGreater(len(entry["description_ru"]), 40)
                self.assertGreater(len(entry["description_en"]), 40)

    def test_bolt_is_in_vanilla_arrow_ammunition_tag(self):
        generator = (ROOT / "scripts/generate_catalog.py").read_text(encoding="utf-8")
        self.assertIn('data/minecraft/tags/items/arrows.json', generator)
        self.assertIn('"metalcore:bolt"', generator)

    def test_crossbow_mixins_and_projectile_hooks_are_registered(self):
        mixins = json.loads((ROOT / "src/main/resources/metalcore.mixins.json").read_text(encoding="utf-8"))
        self.assertIn("CrossbowItemMixin", mixins["mixins"])
        helper = (ROOT / "src/main/java/com/metalcore/ArconCrossbowEnchantments.java").read_text(encoding="utf-8")
        mixin = (ROOT / "src/main/java/com/metalcore/mixin/CrossbowItemMixin.java").read_text(encoding="utf-8")
        self.assertIn("modifyChargeDuration", helper)
        self.assertIn('arcon.spec().effect().equals(effect)', helper)
        self.assertIn('method = "getChargeDuration"', mixin)
        self.assertIn('method = "tryLoadProjectiles"', mixin)
        self.assertIn('method = "performShooting"', mixin)


    def test_axe_catalogue_has_six_approved_effects_and_specific_descriptions(self):
        axes = [entry for entry in self.entries if entry["category"] == "axe"]
        self.assertEqual(len(axes), 6)
        self.assertEqual({entry["id"] for entry in axes}, {
            "lumberjack", "cutting_plan", "clearance", "sharp_edge",
            "bark_collector", "precise_chop",
        })
        for entry in axes:
            with self.subTest(enchantment=entry["id"]):
                self.assertGreater(len(entry["description_ru"]), 55)
                self.assertGreater(len(entry["description_en"]), 55)
                self.assertNotIn("Увеличивает " + entry["effect"] + ".", entry["description_ru"])
                self.assertNotIn("Increases " + entry["effect"] + ".", entry["description_en"])

    def test_axe_runtime_covers_all_six_effects_and_is_item_scoped(self):
        helper = (ROOT / "src/main/java/com/metalcore/ArconAxeEnchantments.java").read_text(encoding="utf-8")
        events = (ROOT / "src/main/java/com/metalcore/ArconEnchantmentEvents.java").read_text(encoding="utf-8")
        mixin = (ROOT / "src/main/java/com/metalcore/mixin/DiggerItemMixin.java").read_text(encoding="utf-8")
        drops = (ROOT / "src/main/java/com/metalcore/mixin/BlockDropResourcesMixin.java").read_text(encoding="utf-8")
        damage = (ROOT / "src/main/java/com/metalcore/ArconEnchantment.java").read_text(encoding="utf-8")
        runtime = helper + events + mixin + drops + damage
        for effect in ("tree_fell", "wood_yield", "leaf_clear", "damage_bonus", "bark_yield", "durability_save"):
            with self.subTest(effect=effect):
                self.assertIn('"' + effect + '"', runtime)
        self.assertIn("instanceof AxeItem", helper)
        self.assertIn('arcon.spec().category().equals("axe")', helper)
        self.assertIn("onAxeBlockBreak", events)
        self.assertIn("shouldDamageAxe", mixin)
        self.assertIn("ArconAxeEnchantments.modifyDrops", drops)

    def test_axe_tree_effects_only_process_loaded_connected_blocks(self):
        helper = (ROOT / "src/main/java/com/metalcore/ArconAxeEnchantments.java").read_text(encoding="utf-8")
        self.assertIn("BlockTags.LOGS", helper)
        self.assertIn("BlockTags.LEAVES", helper)
        self.assertIn("Direction.values()", helper)
        self.assertIn("hasChunkAt(next)", helper)
        self.assertIn("player.gameMode.destroyBlock(log)", helper)
        self.assertIn("level.destroyBlock(leaf, false)", helper)
        self.assertIn('Math.min(10.0D, value(tool, "tree_fell"))', helper)

    def test_bark_is_registered_localized_and_has_no_decoration_recipe_yet(self):
        items = (ROOT / "src/main/java/com/metalcore/ModItems.java").read_text(encoding="utf-8")
        tabs = (ROOT / "src/main/java/com/metalcore/ModCreativeTabs.java").read_text(encoding="utf-8")
        generator = (ROOT / "scripts/generate_catalog.py").read_text(encoding="utf-8")
        self.assertIn('register("bark")', items)
        self.assertIn('ModItems.get("bark").get()', tabs)
        self.assertIn('models/item/bark.json', generator)
        self.assertIn('ru["item.metalcore.bark"]="Кора"', generator)
        self.assertIn('en["item.metalcore.bark"]="Bark"', generator)
        self.assertNotIn('recipes/bark', generator)

    def test_pickaxe_catalogue_has_exactly_ten_existing_entries(self):
        pickaxes = [entry for entry in self.entries if entry["category"] == "pickaxe"]
        self.assertEqual(len(pickaxes), 10)
        self.assertEqual(
            {entry["id"] for entry in pickaxes},
            {
                "vein_miner", "deep_mining", "reinforced_tip", "crusher_tool", "smelter",
                "mountain_master", "rockbreaker", "mineralogist", "enricher", "pure_ore",
            },
        )

    def test_pickaxe_descriptions_are_specific_russian_and_english(self):
        pickaxes = [entry for entry in self.entries if entry["category"] == "pickaxe"]
        for entry in pickaxes:
            with self.subTest(enchantment=entry["id"]):
                self.assertGreater(len(entry["description_ru"]), 45)
                self.assertGreater(len(entry["description_en"]), 45)
                self.assertNotIn("Увеличивает " + entry["effect"] + ".", entry["description_ru"])
                self.assertNotIn("Increases " + entry["effect"] + ".", entry["description_en"])

    def test_pickaxe_runtime_covers_every_catalogue_effect(self):
        helper = (ROOT / "src/main/java/com/metalcore/ArconPickaxeEnchantments.java").read_text(encoding="utf-8")
        events = (ROOT / "src/main/java/com/metalcore/ArconEnchantmentEvents.java").read_text(encoding="utf-8")
        mixin = (ROOT / "src/main/java/com/metalcore/mixin/DiggerItemMixin.java").read_text(encoding="utf-8")
        runtime = helper + events + mixin
        for effect in (
            "vein_mine", "deep_mining", "durability_save", "crushed_ore", "auto_smelt",
            "stone_speed", "stone_damage", "mineral_yield", "ore_enrichment",
            "stone_mineral_byproduct",
        ):
            with self.subTest(effect=effect):
                self.assertIn('"' + effect + '"', runtime)
        self.assertIn("instanceof PickaxeItem", helper)
        self.assertIn('arcon.spec().category().equals("pickaxe")', helper)

    def test_pickaxe_speed_effects_are_position_and_block_scoped(self):
        helper = (ROOT / "src/main/java/com/metalcore/ArconPickaxeEnchantments.java").read_text(encoding="utf-8")
        events = (ROOT / "src/main/java/com/metalcore/ArconEnchantmentEvents.java").read_text(encoding="utf-8")
        self.assertIn("modifyBreakSpeed", helper)
        self.assertIn("pos.getY() <= 0", helper)
        self.assertIn("canSeeSky", helper)
        self.assertIn("BASE_STONE_OVERWORLD", helper)
        self.assertIn("onPickaxeBreakSpeed", events)
        self.assertIn("event.getPosition().orElse(null)", events)

    def test_pickaxe_drop_effects_are_server_side_and_smelter_uses_furnace_recipes(self):
        helper = (ROOT / "src/main/java/com/metalcore/ArconPickaxeEnchantments.java").read_text(encoding="utf-8")
        mixin = (ROOT / "src/main/java/com/metalcore/mixin/BlockDropResourcesMixin.java").read_text(encoding="utf-8")
        self.assertIn("modifyDrops", helper)
        self.assertIn("RecipeType.SMELTING", helper)
        self.assertIn("getRecipeManager()", helper)
        self.assertIn("getDrops(", mixin)
        self.assertIn('method = "getDrops(', mixin)
        self.assertIn("Enchantments.SILK_TOUCH", mixin)
        self.assertIn("CallbackInfoReturnable<List<ItemStack>>", mixin)
        self.assertIn("tool.isEmpty() ? player.getMainHandItem() : tool", mixin)

    def test_pickaxe_durability_save_only_redirects_pickaxe_mining(self):
        helper = (ROOT / "src/main/java/com/metalcore/ArconPickaxeEnchantments.java").read_text(encoding="utf-8")
        mixin = (ROOT / "src/main/java/com/metalcore/mixin/DiggerItemMixin.java").read_text(encoding="utf-8")
        self.assertIn("shouldDamagePickaxe", helper)
        self.assertIn("tool.getItem() instanceof PickaxeItem", helper)
        self.assertIn('method = "mineBlock"', mixin)
        self.assertIn("shouldDamagePickaxe", mixin)
        self.assertIn("stack.hurtAndBreak(amount, user, onBroken)", mixin)

    def test_pickaxe_vein_miner_keeps_unlimited_connected_vein_behavior(self):
        events = (ROOT / "src/main/java/com/metalcore/ArconEnchantmentEvents.java").read_text(encoding="utf-8")
        vein = events.split("public static void onBlockBreak", 1)[1].split(
            "private static boolean isArcon", 1
        )[0]
        self.assertIn("VEIN_GUARD", vein)
        self.assertIn("Queue<BlockPos>", vein)
        self.assertIn("Direction.values()", vein)
        self.assertIn("hasChunkAt(next)", vein)
        self.assertIn("player.gameMode.destroyBlock(pos)", vein)
        self.assertNotIn("visited.size() > 11", vein)
        self.assertNotIn("Math.min(11", vein)

    def test_pickaxe_smelter_is_incompatible_with_silk_touch_at_enchantment_level(self):
        source = (ROOT / "src/main/java/com/metalcore/ArconEnchantment.java").read_text(encoding="utf-8")
        self.assertIn('spec.id().equals("smelter")', source)
        self.assertIn('otherId.equals("silk_touch")', source)
        self.assertIn("return !silkSmelterPair;", source)




    def test_hoe_catalogue_has_six_complete_level_curves(self):
        hoes = {entry["id"]: entry for entry in self.entries if entry["category"] == "hoe"}
        self.assertEqual(set(hoes), {
            "harvest", "fertility", "transplant", "wide_tilling", "gentle_harvest", "green_thumb"
        })
        self.assertEqual(hoes["harvest"]["values"], list(range(1, 11)))
        self.assertEqual(hoes["wide_tilling"]["values"], list(range(1, 11)))
        self.assertEqual(hoes["fertility"]["values"], list(range(5, 51, 5)))
        self.assertEqual(hoes["gentle_harvest"]["values"], list(range(5, 51, 5)))
        self.assertEqual(hoes["transplant"]["values"], list(range(10, 101, 10)))
        self.assertEqual(hoes["green_thumb"]["values"], list(range(2, 21, 2)))

    def test_hoe_runtime_is_connected_to_harvest_tilling_drops_and_growth(self):
        helper_path = ROOT / "src/main/java/com/metalcore/ArconHoeEnchantments.java"
        self.assertTrue(helper_path.exists())
        helper = helper_path.read_text(encoding="utf-8")
        events = (ROOT / "src/main/java/com/metalcore/ArconEnchantmentEvents.java").read_text(encoding="utf-8")
        drops = (ROOT / "src/main/java/com/metalcore/mixin/BlockDropResourcesMixin.java").read_text(encoding="utf-8")
        hoe_mixin = (ROOT / "src/main/java/com/metalcore/mixin/HoeItemMixin.java").read_text(encoding="utf-8")
        crop_mixin = (ROOT / "src/main/java/com/metalcore/mixin/CropBlockMixin.java").read_text(encoding="utf-8")
        mixins = json.loads((ROOT / "src/main/resources/metalcore.mixins.json").read_text(encoding="utf-8"))["mixins"]
        for effect in ("harvest_area", "crop_yield", "replant", "till_area", "seed_yield", "crop_growth"):
            with self.subTest(effect=effect):
                self.assertIn('"' + effect + '"', helper)
        self.assertIn("applyHarvestArea", events)
        self.assertIn("processPendingReplants", events)
        self.assertIn("ArconHoeEnchantments.modifyDrops", drops)
        self.assertIn("ToolActions.HOE_TILL", helper)
        self.assertIn("CropBlock", crop_mixin)
        self.assertIn("HoeItemMixin", mixins)
        self.assertIn("CropBlockMixin", mixins)
        self.assertIn("hasAreaTilling", hoe_mixin)

    def test_hoe_area_operations_only_process_loaded_crop_or_tillable_blocks(self):
        helper = (ROOT / "src/main/java/com/metalcore/ArconHoeEnchantments.java").read_text(encoding="utf-8")
        self.assertIn("level.hasChunkAt(pos)", helper)
        self.assertIn("instanceof CropBlock", helper)
        self.assertIn("getToolModifiedState", helper)
        self.assertIn("player.gameMode.destroyBlock(pos)", helper)
        self.assertIn("HARVEST_GUARD", helper)
        self.assertIn("entry.cropState.canSurvive", helper)
        self.assertIn("consumeSeed(player, entry.seed)", helper)



if __name__ == "__main__":
    unittest.main()
