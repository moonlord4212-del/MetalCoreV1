import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import generate_catalog


class Arcon040CatalogueTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalogue = generate_catalog.make_catalog()
        generate_catalog.validate(cls.catalogue)

    def test_resource_catalogue_has_expected_scale(self):
        data = self.catalogue
        self.assertGreaterEqual(len(data["metals"]), 90)
        self.assertGreaterEqual(len(data["mineral_dusts"]), 100)
        self.assertGreaterEqual(len(data["crystals"]), 100)
        self.assertGreaterEqual(len(data["metals"]) + len(data["mineral_dusts"]) + len(data["crystals"]), 300)

    def test_two_stage_alloy_catalogue(self):
        alloys = self.catalogue["alloys"]
        first = [a for a in alloys if a["tier"] == 1]
        second = [a for a in alloys if a["tier"] == 2]
        self.assertEqual(len(first), 400)
        self.assertEqual(len(second), 600)
        first_ids = {a["id"] for a in first}
        base_ids = {m["id"] for m in self.catalogue["metals"]}
        used_base_ids = {x["metal"] for alloy in first for x in alloy["composition"]}
        self.assertEqual(used_base_ids, base_ids)
        first_by_id = {a["id"]: a for a in first}
        for alloy in first:
            self.assertEqual(len(alloy["composition"]), 2)
            self.assertTrue(all(x["metal"] in {m["id"] for m in self.catalogue["metals"]} for x in alloy["composition"]))
        for alloy in second:
            self.assertEqual(len(alloy["composition"]), 2)
            self.assertEqual(len({x["alloy"] for x in alloy["composition"]}), 2)
            self.assertTrue(all(x["alloy"] in first_ids for x in alloy["composition"]))
            left = {x["metal"] for x in first_by_id[alloy["composition"][0]["alloy"]]["composition"]}
            right = {x["metal"] for x in first_by_id[alloy["composition"][1]["alloy"]]["composition"]}
            self.assertTrue(left.intersection(right), "synergy alloy inputs must share a base metal")

    def test_all_resource_ids_are_unique(self):
        ids = [x["id"] for group in ("metals", "mineral_dusts", "crystals", "alloys") for x in self.catalogue[group]]
        self.assertEqual(len(ids), len(set(ids)))

    def test_each_ore_has_a_valid_single_world_assignment(self):
        for group in ("metals", "mineral_dusts", "crystals"):
            for ore in self.catalogue[group]:
                self.assertIn(ore["world"], generate_catalog.WORLD)
                self.assertEqual(ore["biome_tag"], generate_catalog.WORLD[ore["world"]][0])
                self.assertEqual(ore["host_tag"], generate_catalog.WORLD[ore["world"]][1])

    def test_every_ore_uses_random_vein_sizes_one_through_eight_and_increased_frequency(self):
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp)
            with patch.object(generate_catalog, "OUT", output):
                generate_catalog.gen_resources(self.catalogue)
            for group in ("metals", "mineral_dusts", "crystals"):
                for ore in self.catalogue[group]:
                    ident = ore["id"]
                    base = output / "data/metalcore/worldgen/configured_feature"
                    selector = json.loads((base / f"ore_{ident}.json").read_text(encoding="utf-8"))
                    self.assertEqual(selector["type"], "minecraft:random_selector", ident)
                    features = selector["config"]["features"]
                    self.assertEqual(len(features), 7, ident)
                    self.assertEqual([x["chance"] for x in features], [1/8, 1/7, 1/6, 1/5, 1/4, 1/3, 1/2], ident)
                    self.assertEqual(selector["config"]["default"], f"metalcore:ore_{ident}_size_8", ident)
                    self.assertEqual([x["feature"] for x in features], [f"metalcore:ore_{ident}_size_{size}" for size in range(1, 8)], ident)
                    placed_base = output / "data/metalcore/worldgen/placed_feature"
                    for size in range(1, 9):
                        variant = json.loads((base / f"ore_{ident}_size_{size}.json").read_text(encoding="utf-8"))
                        self.assertEqual(variant["type"], "minecraft:ore", ident)
                        self.assertEqual(variant["config"]["size"], size, ident)
                        self.assertEqual(variant["config"]["targets"][0]["state"]["Name"], f"metalcore:{ident}_ore", ident)
                        placed_variant = json.loads((placed_base / f"ore_{ident}_size_{size}.json").read_text(encoding="utf-8"))
                        self.assertEqual(placed_variant["feature"], f"metalcore:ore_{ident}_size_{size}", ident)
                        self.assertEqual(placed_variant["placement"], [], ident)
                    placed = json.loads((placed_base / f"ore_{ident}.json").read_text(encoding="utf-8"))
                    placements = placed["placement"]
                    self.assertEqual(placements[0]["type"], "minecraft:count", ident)
                    self.assertEqual(placements[0]["count"], ore["attempts"], ident)
                    self.assertEqual(placements[2]["type"], "minecraft:rarity_filter", ident)
                    self.assertEqual(placements[2]["chance"], ore["rarity"], ident)
                    self.assertEqual((ore["vein_size_min"], ore["vein_size_max"]), (1, 8), ident)


    def test_every_base_metal_ore_smelt_directly_to_one_ingot(self):
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp)
            with patch.object(generate_catalog, "OUT", output):
                generate_catalog.gen_resources(self.catalogue)

            for metal in self.catalogue["metals"]:
                ident = metal["id"]
                recipe_path = output / "data/metalcore/recipes" / f"{ident}_ore_smelting.json"
                self.assertTrue(recipe_path.is_file(), f"missing intact ore smelting recipe: {ident}")
                recipe = json.loads(recipe_path.read_text(encoding="utf-8"))
                self.assertEqual(recipe["type"], "minecraft:smelting", ident)
                self.assertEqual(recipe["ingredient"], {"item": f"metalcore:{ident}_ore"}, ident)
                self.assertEqual(recipe["result"], f"metalcore:{ident}_ingot", ident)



if __name__ == "__main__":
    unittest.main()
