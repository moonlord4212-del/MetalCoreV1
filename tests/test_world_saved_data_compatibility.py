import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
JAVA = ROOT / "src/main/java/com/metalcore"


def read_java(name):
    return (JAVA / name).read_text(encoding="utf-8")


class WorldSavedDataCompatibilityContractTests(unittest.TestCase):
    """Source-contract guards; these do not replace loading a historical world."""

    def test_world_saved_data_storage_ids_remain_stable(self):
        expected = {
            "ArconPlacedWoodData.java": "metalcore_player_placed_wood",
            "ArconPlacedDigData.java": "metalcore_player_placed_dig_blocks",
            "ArconHoeData.java": "metalcore_green_thumb_farmland",
        }
        for filename, storage_id in expected.items():
            source = read_java(filename)
            with self.subTest(filename=filename):
                self.assertIn(f'DATA_KEY = "{storage_id}"', source)
                self.assertIn("level.getDataStorage().computeIfAbsent(", source)

    def test_wood_and_dig_positions_use_matching_persisted_field_names(self):
        for filename in ("ArconPlacedWoodData.java", "ArconPlacedDigData.java"):
            source = read_java(filename)
            with self.subTest(filename=filename):
                self.assertIn('tag.getLongArray(POSITIONS_KEY)', source)
                self.assertIn('tag.putLongArray(POSITIONS_KEY', source)
                self.assertIn('private static final String POSITIONS_KEY = "positions"', source)

    def test_hoe_farmland_positions_and_levels_remain_paired_arrays(self):
        source = read_java("ArconHoeData.java")
        self.assertIn('private static final String POSITIONS_KEY = "positions"', source)
        self.assertIn('private static final String LEVELS_KEY = "levels"', source)
        self.assertIn("tag.getLongArray(POSITIONS_KEY)", source)
        self.assertIn("tag.getIntArray(LEVELS_KEY)", source)
        self.assertIn("tag.putLongArray(POSITIONS_KEY, positions)", source)
        self.assertIn("tag.putIntArray(LEVELS_KEY, levels)", source)
        self.assertIn("Math.min(positions.length, levels.length)", source)
        self.assertIn("if (levels[i] > 0)", source)

    def test_saved_data_mutations_mark_the_world_data_dirty(self):
        for filename in ("ArconPlacedWoodData.java", "ArconPlacedDigData.java", "ArconHoeData.java"):
            source = read_java(filename)
            with self.subTest(filename=filename):
                self.assertIn("setDirty()", source)

    def test_contract_documents_unversioned_formats_and_historical_world_limits(self):
        document = (ROOT / "docs/architecture/arcon-world-saved-data-contract.md").read_text(encoding="utf-8")
        for expected in (
            "metalcore_player_placed_wood",
            "metalcore_player_placed_dig_blocks",
            "metalcore_green_thumb_farmland",
            "no explicit data-version marker",
            "pre-existing player-placed",
            "no verified historical-world fixture",
            "not a real NBT round-trip test",
        ):
            with self.subTest(expected=expected):
                self.assertIn(expected, document)


if __name__ == "__main__":
    unittest.main()
