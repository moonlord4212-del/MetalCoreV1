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

    def test_hostile_mobs_do_not_damage_other_hostile_mobs(self):
        handler = (JAVA / "HostileMobBehaviorHandler.java").read_text(encoding="utf-8")
        self.assertIn("LivingHurtEvent", handler)
        self.assertIn("event.getSource().getEntity()", handler)
        self.assertIn("event.getEntity() instanceof Monster", handler)
        self.assertIn("attacker instanceof Monster", handler)
        self.assertIn("event.setCanceled(true)", handler)

    def test_skeleton_melee_has_visible_swing_and_cooldown(self):
        handler = (JAVA / "HostileMobBehaviorHandler.java").read_text(encoding="utf-8")
        self.assertIn("mob.swing(InteractionHand.MAIN_HAND, true)", handler)
        self.assertIn("cooldown = 20", handler)
        self.assertIn("mob.doHurtTarget(target)", handler)


if __name__ == "__main__":
    unittest.main()
