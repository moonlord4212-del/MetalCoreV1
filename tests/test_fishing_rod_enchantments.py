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


if __name__ == "__main__":
    unittest.main()
