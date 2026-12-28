import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import generate_catalog


class MetalCatalogueSourceTests(unittest.TestCase):
    def setUp(self):
        self.source = generate_catalog.METAL_CATALOGUE_FILE

    def read_payload(self):
        return json.loads(self.source.read_text(encoding="utf-8"))

    def write_payload(self, payload, directory):
        path = Path(directory) / "metals.json"
        path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
        return path

    def test_catalogue_contains_existing_materials_without_a_fixed_roster_size(self):
        catalogue = generate_catalog.load_metal_catalogue()
        ids = [entry["id"] for entry in catalogue]
        self.assertEqual(len(ids), len(set(ids)))
        for ident in ("iron", "copper", "gold", "tin", "zinc"):
            self.assertIn(ident, ids)

    def test_each_metal_owns_identity_localization_generation_and_equipment_reference(self):
        required = {
            "id", "ru", "en", "genitive_ru", "adjective_ru", "color",
            "catalogue_order", "dust", "vanilla_base", "ore_enabled",
            "world", "attempts", "rarity", "hardness", "resistance",
            "plate_ingot_cost", "equipment_profile", "alloy_tags",
        }
        for entry in generate_catalog.load_metal_catalogue():
            with self.subTest(metal=entry["id"]):
                self.assertEqual(set(entry), required)
                self.assertEqual(set(entry["adjective_ru"]), {"base", "plural", "feminine"})
                self.assertTrue(entry["ru"].strip())
                self.assertTrue(entry["en"].strip())
                self.assertTrue(entry["genitive_ru"].strip())

    def test_catalogue_order_is_explicit_and_independent_of_json_record_order(self):
        payload = self.read_payload()
        expected = [entry["id"] for entry in sorted(payload["metals"], key=lambda item: item["catalogue_order"])]
        payload["metals"].reverse()
        with tempfile.TemporaryDirectory() as directory:
            path = self.write_payload(payload, directory)
            actual = generate_catalog.load_metal_catalogue(path)
        self.assertEqual([entry["id"] for entry in actual], expected)

    def test_adding_a_metal_is_data_only_and_does_not_require_a_python_roster_edit(self):
        payload = self.read_payload()
        source = copy.deepcopy(payload["metals"][0])
        source.update({
            "id": "testium",
            "ru": "Тестиум",
            "en": "Testium",
            "genitive_ru": "тестиума",
            "adjective_ru": {"base": "тестиумовый", "plural": "тестиумовые", "feminine": "тестиумовая"},
            "catalogue_order": max(item["catalogue_order"] for item in payload["metals"]) + 1,
            "color": "#12ABEF",
            "vanilla_base": False,
            "ore_enabled": True,
            "plate_ingot_cost": 3,
            "equipment_profile": source["equipment_profile"],
        })
        payload["metals"].append(source)
        with tempfile.TemporaryDirectory() as directory:
            path = self.write_payload(payload, directory)
            output = Path(directory) / "generated"
            java_output = Path(directory) / "GeneratedCatalog.java"
            with patch.object(generate_catalog, "METAL_CATALOGUE_FILE", path), patch.object(generate_catalog, "OUT", output), patch.object(generate_catalog, "JAVA", java_output):
                catalogue = generate_catalog.make_catalog()
                generate_catalog.validate(catalogue)
                generate_catalog.main()
            added = next(item for item in catalogue["metals"] if item["id"] == "testium")
            self.assertEqual(added["ru"], "Тестиум")
            self.assertEqual(added["equipment_profile"], source["equipment_profile"])
            self.assertEqual(added["plate_ingot_cost"], 3)
            self.assertEqual(added["color"], "#12ABEF")
            for relative in (
                "assets/metalcore/textures/item/testium_ingot.png",
                "assets/metalcore/textures/item/testium_dust.png",
                "assets/metalcore/textures/item/testium_plate.png",
                "assets/metalcore/textures/item/testium_helmet.png",
                "assets/metalcore/textures/item/testium_pickaxe.png",
                "assets/metalcore/textures/block/testium_ore.png",
                "data/metalcore/worldgen/configured_feature/ore_testium.json",
                "assets/metalcore/models/item/testium_ingot.json",
            ):
                self.assertTrue((output / relative).is_file(), f"missing data-driven output: {relative}")
            generated_java = java_output.read_text(encoding="utf-8")
            self.assertIn('"testium"', generated_java)
            self.assertIn("VANILLA_BASE_METALS", generated_java)
            full_manifest = json.loads((output / "data/metalcore/catalog/claude_full_texture_manifest.json").read_text(encoding="utf-8"))
            self.assertEqual(full_manifest["metal_ids_without_archive"], ["testium"])
            texture_manifest = json.loads((output / "data/metalcore/catalog/claude_texture_manifest.json").read_text(encoding="utf-8"))
            self.assertEqual(texture_manifest["catalogue_ids_without_dust_archive"], ["testium"])

    def test_new_metal_properties_remain_attached_to_id_when_source_records_are_reordered(self):
        payload = self.read_payload()
        expected = {
            item["id"]: (item["color"], item["attempts"], item["rarity"], item["hardness"],
                         item["resistance"], item["plate_ingot_cost"], item["equipment_profile"])
            for item in payload["metals"]
        }
        payload["metals"].reverse()
        with tempfile.TemporaryDirectory() as directory:
            path = self.write_payload(payload, directory)
            with patch.object(generate_catalog, "METAL_CATALOGUE_FILE", path):
                actual_catalogue = generate_catalog.make_catalog()
        actual = {
            item["id"]: (item["color"], item["attempts"], item["rarity"], item["hardness"],
                         item["resistance"], item["plate_ingot_cost"], item["equipment_profile"])
            for item in actual_catalogue["metals"]
        }
        self.assertEqual(actual, expected)

    def test_invalid_or_duplicate_metal_entries_are_rejected(self):
        mutations = []
        payload = self.read_payload()
        invalid = copy.deepcopy(payload)
        invalid["metals"][0]["id"] = "Bad ID"
        mutations.append(invalid)

        invalid = copy.deepcopy(payload)
        invalid["metals"][1]["id"] = invalid["metals"][0]["id"]
        mutations.append(invalid)

        invalid = copy.deepcopy(payload)
        del invalid["metals"][0]["equipment_profile"]
        mutations.append(invalid)

        invalid = copy.deepcopy(payload)
        invalid["metals"][0]["attempts"] = True
        mutations.append(invalid)

        invalid = copy.deepcopy(payload)
        invalid["metals"][0]["color"] = "not-a-color"
        mutations.append(invalid)

        invalid = copy.deepcopy(payload)
        invalid["metals"][0]["plate_ingot_cost"] = 4
        mutations.append(invalid)

        for index, invalid in enumerate(mutations):
            with self.subTest(case=index), tempfile.TemporaryDirectory() as directory:
                path = self.write_payload(invalid, directory)
                with self.assertRaises(ValueError):
                    generate_catalog.load_metal_catalogue(path)

    def test_metal_equipment_profiles_are_referenced_from_the_metal_entry(self):
        catalogue = generate_catalog.make_catalog()
        profile_ids = {metal["equipment_profile"] for metal in catalogue["metals"]}
        profiles = generate_catalog.load_metal_equipment_catalogue()["profiles"]
        for metal in catalogue["metals"]:
            with self.subTest(metal=metal["id"]):
                self.assertIn(metal["equipment_profile"], profiles)
        self.assertEqual(profile_ids, set(profiles))

    def test_vanilla_base_metals_keep_arcon_processing_without_duplicate_ore_chains(self):
        catalogue = generate_catalog.make_catalog()
        vanilla = {metal["id"] for metal in catalogue["metals"] if metal["vanilla_base"]}
        no_ore = {metal["id"] for metal in catalogue["metals"] if not metal["ore_enabled"]}
        self.assertEqual(vanilla, {"iron", "copper", "gold"})
        self.assertEqual(no_ore, {"iron", "copper", "gold"})
        for metal in catalogue["metals"]:
            if metal["id"] in vanilla:
                self.assertTrue(metal["dust"])
                self.assertIn(metal["plate_ingot_cost"], (3, 6, 9))


if __name__ == "__main__":
    unittest.main()
