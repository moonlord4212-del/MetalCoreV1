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
        stone = generate_catalog.STONE_TOOL_METALS
        diamond = generate_catalog.DIAMOND_TOOL_METALS
        for metal in catalogue["metals"]:
            expected = "stone" if metal["id"] in stone else ("diamond" if metal["id"] in diamond else "iron")
            self.assertEqual(metal["tool_tier"], expected, metal["id"])
            self.assertEqual(
                {"stone": 1, "iron": 2, "diamond": 3}[metal["tool_tier"]],
                {"stone": 1, "iron": 2, "diamond": 3}[expected],
            )

    def test_java_pickaxe_tier_mapping_matches_catalogue_groups(self):
        java = (Path(__file__).resolve().parents[1] /
                "src/main/java/com/metalcore/MetalEquipment.java").read_text(encoding="utf-8")
        for metal in generate_catalog.STONE_TOOL_METALS | generate_catalog.DIAMOND_TOOL_METALS:
            self.assertIn(f'"{metal}"', java, metal)
        level_method = java.split("public int getLevel()", 1)[1].split("}", 1)[0]
        self.assertIn("return s.harvestLevel;", level_method)
        self.assertNotIn("metal.equals", level_method)
        self.assertIn("STONE_TOOL_METALS.contains(metal)", java)
        self.assertIn("DIAMOND_TOOL_METALS.contains(metal)", java)
        stone_match = re.search(r"STONE_TOOL_METALS = java.util.Set.of\((.*?)\);", java, re.S)
        diamond_match = re.search(r"DIAMOND_TOOL_METALS = java.util.Set.of\((.*?)\);", java, re.S)
        self.assertIsNotNone(stone_match)
        self.assertIsNotNone(diamond_match)
        stone_ids = set(re.findall(r'"([a-z0-9_]+)"', stone_match.group(1)))
        diamond_ids = set(re.findall(r'"([a-z0-9_]+)"', diamond_match.group(1)))
        self.assertEqual(stone_ids, generate_catalog.STONE_TOOL_METALS)
        self.assertEqual(diamond_ids, generate_catalog.DIAMOND_TOOL_METALS)
        stats_harvest_levels = re.findall(r"new Stats\(([^,]+),", java)
        self.assertTrue(stats_harvest_levels)
        self.assertEqual(set(stats_harvest_levels), {"harvestLevel(metal)"})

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
