import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import sys
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import generate_catalog


EXPECTED_STARTER_ORES = {
    "tin", "zinc", "aluminum", "lead", "lithium", "magnesium", "bismuth", "gallium", "iron", "copper",
    "sulfur", "graphite", "bauxite", "hematite", "magnetite", "pyrite",
}


class StarterOreGenerationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalogue = generate_catalog.make_catalog()
        generate_catalog.validate(cls.catalogue)

    def test_only_stone_tier_overworld_ores_are_starters(self):
        ores = [
            ore
            for group in ("metals", "mineral_dusts", "crystals")
            for ore in self.catalogue[group]
        ]
        starters = {
            ore["id"]
            for ore in ores
            if ore["world"] == "overworld" and ore["tool_tier"] == "stone"
        }
        self.assertEqual(starters, EXPECTED_STARTER_ORES)

    def test_starter_frequency_is_boosted_and_all_other_ores_are_unchanged(self):
        metal_rows = generate_catalog.rows(generate_catalog.METAL_ROWS)
        mineral_rows = generate_catalog.rows(generate_catalog.MINERAL_ROWS)
        crystal_rows = generate_catalog.rows(generate_catalog.CRYSTAL_ROWS)
        mineral_index = {row[0]: i for i, row in enumerate(mineral_rows)}
        crystal_index = {row[0]: i for i, row in enumerate(crystal_rows)}

        for ore in self.catalogue["metals"]:
            index = next(i for i, row in enumerate(metal_rows) if row[0] == ore["id"])
            base_attempts, base_rarity = 2 + index % 6, 3 + index % 19
            starter = ore["world"] == "overworld" and ore["tool_tier"] == "stone"
            self.assertEqual(ore["attempts"], base_attempts * (2 if starter else 1), ore["id"])
            expected_rarity = max(1, (base_rarity + 1) // 2) if starter else base_rarity
            self.assertEqual(ore["rarity"], expected_rarity, ore["id"])

        for ore in self.catalogue["mineral_dusts"]:
            if ore["id"] in mineral_index:
                index = mineral_index[ore["id"]]
                base_attempts, base_rarity = 2 + index % 5, 5 + index % 23
            else:
                base_id = ore["id"].split("_planetary_", 1)[1]
                index = mineral_index[base_id]
                base_attempts, base_rarity = 1 + index % 4, 7 + index % 21
            starter = ore["world"] == "overworld" and ore["tool_tier"] == "stone"
            self.assertEqual(ore["attempts"], base_attempts * (2 if starter else 1), ore["id"])
            expected_rarity = max(1, (base_rarity + 1) // 2) if starter else base_rarity
            self.assertEqual(ore["rarity"], expected_rarity, ore["id"])

        for ore in self.catalogue["crystals"]:
            if ore["id"] in crystal_index:
                index = crystal_index[ore["id"]]
                base_attempts, base_rarity = 1 + index % 4, 8 + index % 25
            else:
                base_id = ore["id"].split("_planetary_", 1)[1]
                index = crystal_index[base_id]
                base_attempts, base_rarity = 1 + index % 3, 10 + index % 23
            starter = ore["world"] == "overworld" and ore["tool_tier"] == "stone"
            self.assertEqual(ore["attempts"], base_attempts * (2 if starter else 1), ore["id"])
            expected_rarity = max(1, (base_rarity + 1) // 2) if starter else base_rarity
            self.assertEqual(ore["rarity"], expected_rarity, ore["id"])

    def test_generated_placed_features_use_the_balanced_frequency_values(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            output = Path(temp_dir)
            with patch.object(generate_catalog, "OUT", output):
                generate_catalog.gen_resources(self.catalogue)

            for group in ("metals", "mineral_dusts", "crystals"):
                for ore in self.catalogue[group]:
                    path = output / "data/metalcore/worldgen/placed_feature" / f"ore_{ore['id']}.json"
                    placed = json.loads(path.read_text(encoding="utf-8"))
                    placements = placed["placement"]
                    count = next(x["count"] for x in placements if x["type"] == "minecraft:count")
                    rarity = next(x["chance"] for x in placements if x["type"] == "minecraft:rarity_filter")
                    self.assertEqual(count, ore["attempts"], ore["id"])
                    self.assertEqual(rarity, ore["rarity"], ore["id"])


if __name__ == "__main__":
    unittest.main()
