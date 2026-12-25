import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class FishingRodEnchantmentsTests(unittest.TestCase):
    def test_multi_bobber_catalogue_curve_is_two_to_ten_then_fourteen(self):
        catalogue = json.loads(
            (ROOT / "src/main/resources/data/metalcore/catalog/enchantments.json").read_text(encoding="utf-8")
        )
        entries = [
            entry for entry in catalogue["enchantments"]
            if entry["category"] == "fishing_rod" and entry["effect"] == "multi_bobber"
        ]
        self.assertEqual(len(entries), 1)
        self.assertEqual(entries[0]["id"], "multi_bobber_rig")
        self.assertEqual(entries[0]["max_level"], 10)
        self.assertEqual(entries[0]["values"], [2, 3, 4, 5, 6, 7, 8, 9, 10, 14])
        self.assertIn("синхронизированы", entries[0]["description_ru"].lower())


    def test_multi_bobber_runtime_uses_real_hooks_and_shared_timing(self):
        helper_path = ROOT / "src/main/java/com/metalcore/ArconFishingRodEnchantments.java"
        self.assertTrue(helper_path.exists(), "fishing rod runtime helper must exist")
        helper = helper_path.read_text(encoding="utf-8")
        self.assertIn("FishingBobberCount.clamp", helper)
        self.assertIn("new FishingHook", helper)
        self.assertIn("getFishingLuckBonus", helper)
        self.assertIn("getFishingSpeedBonus", helper)
        self.assertIn("synchronizeBeforeTick", helper)
        self.assertIn("synchronizeAfterTick", helper)
        self.assertIn("retrieveRig", helper)

    def test_fishing_rod_and_hook_mixins_are_registered(self):
        mixins = json.loads((ROOT / "src/main/resources/metalcore.mixins.json").read_text(encoding="utf-8"))["mixins"]
        self.assertIn("FishingRodItemMixin", mixins)
        self.assertIn("FishingHookMixin", mixins)
        self.assertIn("FishingHookAccessor", mixins)

        rod_mixin = ROOT / "src/main/java/com/metalcore/mixin/FishingRodItemMixin.java"
        hook_mixin = ROOT / "src/main/java/com/metalcore/mixin/FishingHookMixin.java"
        accessor = ROOT / "src/main/java/com/metalcore/mixin/FishingHookAccessor.java"
        self.assertTrue(rod_mixin.exists())
        self.assertTrue(hook_mixin.exists())
        self.assertTrue(accessor.exists())

    def test_fishing_rod_mixin_preserves_vanilla_use_and_retrieves_the_rig(self):
        mixin = (ROOT / "src/main/java/com/metalcore/mixin/FishingRodItemMixin.java").read_text(encoding="utf-8")
        self.assertIn("@Redirect", mixin)
        self.assertIn("FishingHook;retrieve", mixin)
        self.assertIn("ArconFishingRodEnchantments.retrieveRig", mixin)
        self.assertIn("@Inject", mixin)
        self.assertIn("spawnAdditionalBobbers", mixin)

    def test_fishing_hook_mixin_synchronizes_bite_state_on_both_tick_edges(self):
        mixin = (ROOT / "src/main/java/com/metalcore/mixin/FishingHookMixin.java").read_text(encoding="utf-8")
        self.assertIn('method = "tick"', mixin)
        self.assertIn('at = @At("HEAD")', mixin)
        self.assertIn('at = @At("TAIL")', mixin)
        self.assertIn("synchronizeBeforeTick", mixin)
        self.assertIn("synchronizeAfterTick", mixin)

    def test_fishing_hook_accessor_exposes_only_required_bite_state(self):
        accessor = (ROOT / "src/main/java/com/metalcore/mixin/FishingHookAccessor.java").read_text(encoding="utf-8")
        for field in ("timeUntilLured", "timeUntilHooked", "nibble", "biting", "fishAngle", "DATA_BITING"):
            with self.subTest(field=field):
                self.assertIn(field, accessor)

    def test_fishing_rig_cleans_up_on_player_logout_and_master_removal(self):
        helper = (ROOT / "src/main/java/com/metalcore/ArconFishingRodEnchantments.java").read_text(encoding="utf-8")
        self.assertIn("PlayerLoggedOutEvent", helper)
        self.assertIn("cleanupPlayer", helper)
        self.assertIn("master.isRemoved()", helper)
        self.assertIn("cleanupRig", helper)


    def test_rig_retrieval_invokes_each_vanilla_hook_once_and_sums_damage(self):
        helper = (ROOT / "src/main/java/com/metalcore/ArconFishingRodEnchantments.java").read_text(encoding="utf-8")
        self.assertIn("FishingBobberCount.retrieveAndSum", helper)
        self.assertIn("hook.retrieve(rod)", helper)
        self.assertIn("if (!hook.isRemoved())", helper)
        self.assertIn("unregisterRig(rig)", helper)


if __name__ == "__main__":
    unittest.main()
