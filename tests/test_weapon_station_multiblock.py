import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
JAVA = ROOT / "src/main/java/com/metalcore"
ASSETS = ROOT / "src/main/resources/assets/metalcore"


def source(name):
    path = JAVA / name
    return path.read_text(encoding="utf-8") if path.exists() else ""


class WeaponStationMultiblockContracts(unittest.TestCase):
    def test_weapon_station_declares_facing_and_left_right_part_properties(self):
        block = source("WeaponStationBlock.java")
        self.assertIn("EnumProperty<Part> PART", block)
        self.assertIn('enum Part', block)
        self.assertIn("Part.LEFT", block)
        self.assertIn("Part.RIGHT", block)

    def test_placement_checks_both_positions_before_committing_the_pair(self):
        block = source("WeaponStationBlock.java")
        self.assertIn("getStateForPlacement", block)
        self.assertIn("canBeReplaced", block)
        self.assertIn("isUnobstructed", block)
        self.assertIn("getOtherHalfPos", block)
        self.assertIn("setPlacedBy", block)
        self.assertIn("PART", block)

    def test_both_halves_resolve_to_one_canonical_block_entity_and_menu(self):
        block = source("WeaponStationBlock.java")
        self.assertIn("getMainPos", block)
        self.assertIn("Part.LEFT", block)
        self.assertIn("getBlockEntity(mainPos)", block)
        self.assertIn("NetworkHooks.openScreen", block)

    def test_breaking_either_half_removes_pair_and_drops_once(self):
        block = source("WeaponStationBlock.java")
        for marker in ("REMOVING_PAIR", "getOtherHalfPos", "dropContents", "getInventoryForDrops"):
            with self.subTest(marker=marker):
                self.assertIn(marker, block)

    def test_existing_station_nbt_keys_are_preserved(self):
        entity = source("WeaponStationBlockEntity.java")
        for marker in (
            'tag.put("Inventory", inventory.serializeNBT())',
            'tag.putInt("UnlockedCategories", unlockedMask)',
            'tag.putInt("SelectedCategory", selectedCategory)',
            'tag.getInt("UnlockedCategories")',
        ):
            with self.subTest(marker=marker):
                self.assertIn(marker, entity)

    def test_supplied_models_and_blockstate_are_packaged_under_project_namespace(self):
        state_path = ASSETS / "blockstates/weapon_station.json"
        left_path = ASSETS / "models/block/weapon_station_left.json"
        right_path = ASSETS / "models/block/weapon_station_right.json"
        self.assertTrue(state_path.is_file())
        self.assertTrue(left_path.is_file())
        self.assertTrue(right_path.is_file())
        state = json.loads(state_path.read_text(encoding="utf-8"))
        self.assertEqual(len(state["variants"]), 8)
        self.assertEqual(
            {v["model"] for v in state["variants"].values()},
            {"metalcore:block/weapon_station_left", "metalcore:block/weapon_station_right"},
        )
        for path in (left_path, right_path):
            model = json.loads(path.read_text(encoding="utf-8"))
            for texture in model["textures"].values():
                self.assertTrue(texture.startswith("metalcore:block/"))

    def test_block_entity_exists_only_for_canonical_left_half(self):
        block = source("WeaponStationBlock.java")
        self.assertIn("state.getValue(PART) == Part.LEFT", block)
        self.assertIn("return null", block)


if __name__ == "__main__":
    unittest.main()
