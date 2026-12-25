import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
JAVA = ROOT / "src/main/java/com/metalcore"


class HostileMobSourceContractTests(unittest.TestCase):
    def test_runner_is_a_registered_entity_and_only_natural_spawns_roll(self):
        entities = (JAVA / "ModEntities.java").read_text(encoding="utf-8")
        handler = (JAVA / "HostileMobBehaviorHandler.java").read_text(encoding="utf-8")
        runner = (JAVA / "ArconRunnerZombie.java").read_text(encoding="utf-8")
        client = (JAVA / "ArconClientEvents.java").read_text(encoding="utf-8")
        self.assertIn('register("runner_zombie"', entities)
        self.assertIn("extends Zombie", runner)
        self.assertIn("MobSpawnType.NATURAL", handler)
        self.assertIn("event.setSpawnCancelled(true)", handler)
        self.assertIn("ZombieRenderer::new", client)
        loot = ROOT / "src/main/resources/data/metalcore/loot_tables/entities/runner_zombie.json"
        self.assertTrue(loot.is_file())
        self.assertIn("minecraft:rotten_flesh", loot.read_text(encoding="utf-8"))
        self.assertNotIn('getPersistentData().putBoolean("ArconRunner"', handler)

    def test_runner_replacement_does_not_reroll_on_chunk_join(self):
        handler = (JAVA / "HostileMobBehaviorHandler.java").read_text(encoding="utf-8")
        self.assertIn("MobSpawnEvent.FinalizeSpawn", handler)
        self.assertIn("zombie instanceof ArconRunnerZombie", handler)
        self.assertNotIn("getRandom().nextFloat() < 0.20F", handler)

    def test_sound_investigation_uses_position_and_does_not_set_combat_target(self):
        hearing = (JAVA / "MobHearingHandler.java").read_text(encoding="utf-8")
        self.assertIn("PlayLevelSoundEvent.AtEntity", hearing)
        self.assertIn("PlayLevelSoundEvent.AtPosition", hearing)
        self.assertIn("InvestigateSoundGoal", hearing)
        self.assertIn("getNavigation().moveTo", hearing)
        self.assertNotIn("setTarget(player)", hearing)

    def test_mob_hearing_has_full_72_block_radius_without_visual_or_los_caps(self):
        hearing = (JAVA / "MobHearingHandler.java").read_text(encoding="utf-8")
        self.assertIn("MAX_HEARING_RADIUS = 72.0D", hearing)
        self.assertIn("AABB search = new AABB(position, position).inflate(MAX_HEARING_RADIUS)", hearing)
        self.assertIn("double hearingRange = MAX_HEARING_RADIUS;", hearing)
        self.assertNotIn("Attributes.FOLLOW_RANGE", hearing)
        self.assertNotIn("HEARING_MULTIPLIER", hearing)
        self.assertNotIn(".clip(", hearing)
        self.assertNotIn("hasLineOfSight", hearing)

    def test_spawn_egg_family_tags_are_disjoint_and_include_modded_runner(self):
        import json

        tag_root = ROOT / "src/main/resources/data/metalcore/tags/entity_types/mob_families"
        expected = {
            "zombies": {
                "minecraft:zombie",
                "minecraft:husk",
                "minecraft:drowned",
                "minecraft:zombie_villager",
                "metalcore:runner_zombie",
            },
            "skeletons": {
                "minecraft:skeleton",
                "minecraft:stray",
                "minecraft:wither_skeleton",
            },
            "cows": {"minecraft:cow", "minecraft:mooshroom"},
            "spiders": {"minecraft:spider", "minecraft:cave_spider"},
            "horses": {
                "minecraft:horse",
                "minecraft:donkey",
                "minecraft:mule",
                "minecraft:skeleton_horse",
                "minecraft:zombie_horse",
            },
            "guardians": {"minecraft:guardian", "minecraft:elder_guardian"},
            "piglins": {
                "minecraft:piglin",
                "minecraft:piglin_brute",
                "minecraft:zombified_piglin",
            },
            "hoglins": {"minecraft:hoglin", "minecraft:zoglin"},
            "llamas": {"minecraft:llama", "minecraft:trader_llama"},
            "illagers": {
                "minecraft:pillager",
                "minecraft:vindicator",
                "minecraft:evoker",
                "minecraft:illusioner",
            },
            "slimes": {"minecraft:slime", "minecraft:magma_cube"},
            "cats": {"minecraft:cat", "minecraft:ocelot"},
            "golems": {"minecraft:iron_golem", "minecraft:snow_golem"},
        }
        seen = set()
        for family, members in expected.items():
            path = tag_root / f"{family}.json"
            self.assertTrue(path.is_file(), f"Missing family tag: {family}")
            data = json.loads(path.read_text(encoding="utf-8"))
            actual = set(data["values"])
            self.assertEqual(members, actual, family)
            self.assertFalse(seen.intersection(actual), f"Overlapping family: {family}")
            seen.update(actual)

    def test_spawn_egg_mixin_redirects_both_use_paths_and_preserves_family(self):
        mixin = JAVA / "mixin/SpawnEggItemMixin.java"
        helper = JAVA / "MobFamilySpawnEggs.java"
        self.assertTrue(mixin.is_file())
        self.assertTrue(helper.is_file())
        mixin_source = mixin.read_text(encoding="utf-8")
        helper_source = helper.read_text(encoding="utf-8")
        config = (ROOT / "src/main/resources/metalcore.mixins.json").read_text(encoding="utf-8")
        self.assertIn('method = "useOn"', mixin_source)
        self.assertIn('method = "use"', mixin_source)
        self.assertIn("MobFamilySpawnEggs", mixin_source)
        self.assertIn("Lnet/minecraft/world/entity/Entity;", mixin_source)
        self.assertNotIn("Lnet/minecraft/world/entity/Mob;", mixin_source)
        self.assertIn('"SpawnEggItemMixin"', config)
        self.assertIn("originalType.is(family)", helper_source)
        self.assertIn("level.getRandom().nextInt(candidates.size())", helper_source)
        self.assertIn("return originalType", helper_source)

    def test_skeleton_melee_has_visible_swing_and_cooldown(self):
        handler = (JAVA / "HostileMobBehaviorHandler.java").read_text(encoding="utf-8")
        self.assertIn("mob.swing(InteractionHand.MAIN_HAND, true)", handler)
        self.assertIn("cooldown = 20", handler)
        self.assertIn("mob.doHurtTarget(target)", handler)


if __name__ == "__main__":
    unittest.main()
