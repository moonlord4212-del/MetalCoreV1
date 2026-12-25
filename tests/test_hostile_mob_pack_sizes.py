import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
JAVA = ROOT / "src/main/java/com/metalcore"
MODIFIER = JAVA / "HostileMobPackSizeBiomeModifier.java"
REGISTRATION = JAVA / "ModBiomeModifiers.java"
MIXIN = JAVA / "mixin/MobSpawnGroupMixin.java"
MIXIN_CONFIG = ROOT / "src/main/resources/metalcore.mixins.json"
DATA = ROOT / "src/main/resources/data/metalcore/forge/biome_modifier/hostile_mob_pack_sizes.json"


class HostileMobPackSizeContractTests(unittest.TestCase):
    def test_biome_modifier_datapack_entry_has_registered_type(self):
        data = json.loads(DATA.read_text(encoding="utf-8"))
        self.assertEqual(data, {"type": "metalcore:hostile_mob_pack_sizes"})

    def test_modifier_targets_only_monsters_after_all_standard_biome_modifiers(self):
        source = MODIFIER.read_text(encoding="utf-8")
        self.assertIn("phase != Phase.AFTER_EVERYTHING", source)
        self.assertIn("getSpawner(MobCategory.MONSTER)", source)
        self.assertNotIn("MobCategory.CREATURE", source)
        self.assertNotIn("MobCategory.AMBIENT", source)
        self.assertNotIn("MobCategory.WATER_CREATURE", source)

    def test_hostile_spawn_entries_become_six_to_seven_without_changing_weights_or_types(self):
        source = MODIFIER.read_text(encoding="utf-8")
        self.assertIn("MIN_PACK_SIZE = 6", source)
        self.assertIn("MAX_PACK_SIZE = 7", source)
        self.assertIn("new SpawnerData(original.type, original.getWeight(), MIN_PACK_SIZE, MAX_PACK_SIZE)", source)
        self.assertIn("iterator.set(", source)

    def test_vanilla_four_mob_cap_is_raised_only_for_natural_hostile_spawns(self):
        source = MIXIN.read_text(encoding="utf-8")
        config = json.loads(MIXIN_CONFIG.read_text(encoding="utf-8"))
        self.assertIn('"getMaxSpawnClusterSize"', source)
        self.assertIn('"isMaxGroupSizeReached"', source)
        self.assertIn("cir.setReturnValue(7)", source)
        self.assertIn("cir.setReturnValue(count >= 7)", source)
        self.assertIn("MobCategory.MONSTER", source)
        self.assertIn("MobSpawnType.NATURAL", source)
        self.assertIn('"MobSpawnGroupMixin"', config["mixins"])

    def test_custom_biome_modifier_codec_is_registered_on_mod_event_bus(self):
        source = REGISTRATION.read_text(encoding="utf-8")
        main = (JAVA / "MetalCore.java").read_text(encoding="utf-8")
        self.assertIn("BIOME_MODIFIER_SERIALIZERS", source)
        self.assertIn('register("hostile_mob_pack_sizes"', source)
        self.assertIn("SERIALIZERS.register(modBus)", source)
        self.assertIn("ModBiomeModifiers.register(modBus)", main)


if __name__ == "__main__":
    unittest.main()
