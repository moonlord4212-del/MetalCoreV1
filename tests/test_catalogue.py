import sys
import unittest
from pathlib import Path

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


if __name__ == "__main__":
    unittest.main()
