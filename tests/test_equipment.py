import json
import re
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import generate_catalog


class Arcon041EquipmentTests(unittest.TestCase):
    def test_base_metal_ore_harvest_tier_matches_its_pickaxe(self):
        catalogue = generate_catalog.make_catalog()
        for metal in catalogue["metals"]:
            level = metal["equipment"]["harvest_level"]
            expected = {1: "stone", 2: "iron", 3: "diamond"}[level]
            self.assertEqual(metal["tool_tier"], expected, metal["id"])

    def test_java_equipment_adapter_uses_generated_profiles_not_metal_ids(self):
        java = (Path(__file__).resolve().parents[1] /
                "src/main/java/com/metalcore/MetalEquipment.java").read_text(encoding="utf-8")
        self.assertIn("GeneratedCatalog.METAL_EQUIPMENT.get(metal)", java)
        self.assertIn("return stats.harvestLevel();", java)
        self.assertNotIn("hashCode()", java)
        self.assertNotIn("STONE_TOOL_METALS", java)
        self.assertNotIn("DIAMOND_TOOL_METALS", java)
        self.assertNotIn("metal.equals", java)

    def test_generated_java_contains_one_explicit_equipment_entry_per_metal(self):
        catalogue = generate_catalog.make_catalog()
        old_java = generate_catalog.JAVA
        try:
            with tempfile.TemporaryDirectory() as directory:
                generate_catalog.JAVA = Path(directory) / "GeneratedCatalog.java"
                generate_catalog.make_java(catalogue)
                generated = generate_catalog.JAVA.read_text(encoding="utf-8")
                self.assertIn("Map<String, EquipmentStats> METAL_EQUIPMENT", generated)
                self.assertEqual(generated.count("Map.entry("), 99)
                for metal in catalogue["metals"]:
                    self.assertIn(f'Map.entry("{metal["id"]}"', generated)
        finally:
            generate_catalog.JAVA = old_java

    def test_all_99_metals_generate_nine_equipment_items(self):
        catalogue = generate_catalog.make_catalog()
        old_out, old_java = generate_catalog.OUT, generate_catalog.JAVA
        try:
            with tempfile.TemporaryDirectory() as temp:
                root = Path(temp)
                generate_catalog.OUT = root / "resources"
                generate_catalog.JAVA = root / "java" / "GeneratedCatalog.java"
                generate_catalog.gen_resources(catalogue)
                recipes = generate_catalog.OUT / "data/metalcore/recipes"
                models = generate_catalog.OUT / "assets/metalcore/models/item"
                parts = ("helmet", "chestplate", "leggings", "boots",
                         "sword", "pickaxe", "axe", "shovel", "hoe")
                for metal in catalogue["metals"]:
                    for part in parts:
                        item_id = f"{metal['id']}_{part}"
                        recipe_path = recipes / f"{item_id}.json"
                        model_path = models / f"{item_id}.json"
                        self.assertTrue(recipe_path.is_file(), item_id)
                        self.assertTrue(model_path.is_file(), item_id)
                        recipe = json.loads(recipe_path.read_text(encoding="utf-8"))
                        self.assertEqual(recipe["result"]["item"], f"metalcore:{item_id}")
                        if part in ("sword", "pickaxe", "axe", "shovel", "hoe"):
                            self.assertEqual(recipe["key"]["S"]["item"], "minecraft:stick")
                self.assertEqual(len(catalogue["metals"]), 99)
                self.assertEqual(len(catalogue["metals"]) * len(parts), 891)
        finally:
            generate_catalog.OUT, generate_catalog.JAVA = old_out, old_java


if __name__ == "__main__":
    unittest.main()
