import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import generate_catalog


def legacy_java_hash(value):
    """Test-only transcription of Java String.hashCode for the old ASCII metal IDs."""
    result = 0
    for character in value:
        result = (31 * result + ord(character)) & 0xFFFFFFFF
    return result - 0x100000000 if result >= 0x80000000 else result


LEGACY_STONE_METALS = {
    "iron", "copper", "tin", "zinc", "aluminum", "lead", "lithium", "magnesium",
    "potassium", "sodium", "calcium", "bismuth", "gallium", "indium", "silicon", "boron",
}
LEGACY_DIAMOND_METALS = {
    "titanium", "cobalt", "chromium", "vanadium", "zirconium", "niobium", "tungsten",
    "iridium", "osmium", "platinum", "rhenium", "tantalum", "ruthenium", "rhodium",
    "hafnium", "scandium", "yttrium", "uranium", "thorium", "neptunium", "plutonium",
    "americium", "curium", "berkelium", "californium", "einsteinium", "fermium",
    "mendelevium", "nobelium", "lawrencium", "actinium", "protactinium", "polonium",
    "rutherfordium", "dubnium", "seaborgium", "bohrium", "hassium",
}


def legacy_equipment_stats(metal):
    """Characterize the exact pre-migration MetalEquipment.java behavior."""
    harvest = 1 if metal in LEGACY_STONE_METALS else 3 if metal in LEGACY_DIAMOND_METALS else 2

    if metal == "aluminum":
        return {
            "harvest_level": harvest, "enchantability": 14, "armor_multiplier": 10,
            "durability": 160, "mining_speed": 6.0, "attack_bonus": 0.8,
            "toughness": 0.0, "knockback": 0.0, "defense": [1, 5, 4, 1],
        }
    if metal in {"titanium", "cobalt", "chromium", "vanadium", "zirconium", "niobium"}:
        return {
            "harvest_level": harvest, "enchantability": 19, "armor_multiplier": 30,
            "durability": 900, "mining_speed": 8.0, "attack_bonus": 2.5,
            "toughness": 1.5, "knockback": 0.05, "defense": [3, 8, 5, 4],
        }
    if metal in {"tungsten", "iridium", "osmium", "platinum", "rhenium", "tantalum"}:
        return {
            "harvest_level": harvest, "enchantability": 22, "armor_multiplier": 38,
            "durability": 1500, "mining_speed": 9.0, "attack_bonus": 3.5,
            "toughness": 2.5, "knockback": 0.10, "defense": [3, 8, 6, 4],
        }

    hashed = abs(legacy_java_hash(metal))
    variation = hashed % 3 - 1
    return {
        "harvest_level": harvest,
        "enchantability": 10 + hashed % 4,
        "armor_multiplier": 13 + hashed % 3,
        "durability": 250 + (hashed % 3) * 80,
        "mining_speed": 5.5 + (hashed % 4) * 0.35,
        "attack_bonus": 1.0 + (hashed % 3) * 0.2,
        "toughness": 0.0,
        "knockback": 0.0,
        "defense": [max(1, 2 + variation), 6, 5, 2],
    }


class MetalEquipmentCatalogueTests(unittest.TestCase):
    def setUp(self):
        self.metal_ids = [entry["id"] for entry in generate_catalog.load_metal_catalogue()]
        self.source = generate_catalog.METAL_EQUIPMENT_CATALOGUE_FILE
        self.metal_source = generate_catalog.METAL_CATALOGUE_FILE

    def load_source(self):
        return generate_catalog.load_metal_equipment_catalogue()

    def read_metals(self):
        return json.loads(self.metal_source.read_text(encoding="utf-8"))

    def test_all_current_metals_preserve_every_legacy_equipment_value(self):
        profiles = self.load_source()["profiles"]
        metals = generate_catalog.load_metal_catalogue()
        referenced = {metal["equipment_profile"] for metal in metals}
        self.assertEqual(referenced, set(profiles))
        for metal in metals:
            actual = profiles[metal["equipment_profile"]]
            self.assertEqual(actual, legacy_equipment_stats(metal["id"]), metal["id"])

    def test_profiles_are_shared_without_implicit_default(self):
        profiles = self.load_source()["profiles"]
        referenced = {metal["equipment_profile"] for metal in generate_catalog.load_metal_catalogue()}
        self.assertLess(len(profiles), len(self.metal_ids))
        self.assertEqual(referenced, set(profiles))

    def test_catalogue_order_does_not_change_profile_ownership(self):
        payload = self.read_metals()
        expected = {entry["id"]: entry["equipment_profile"] for entry in payload["metals"]}
        payload["metals"].reverse()
        payload["metals"].reverse()
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "metals.json"
            path.write_text(json.dumps(payload), encoding="utf-8")
            actual = generate_catalog.load_metal_catalogue(path)
        self.assertEqual({entry["id"]: entry["equipment_profile"] for entry in actual}, expected)

    def test_metal_records_select_profiles_by_stable_id(self):
        payload = self.read_metals()
        tin = next(entry for entry in payload["metals"] if entry["id"] == "tin")
        self.assertIn("equipment_profile", tin)
        self.assertNotIn("assignments", payload)
        self.assertNotIn("equipment", tin)
        self.assertIn(tin["equipment_profile"], self.load_source()["profiles"])

    def test_renaming_metal_id_preserves_its_selected_profile(self):
        payload = self.read_metals()
        tin = next(entry for entry in payload["metals"] if entry["id"] == "tin")
        profile_id = tin["equipment_profile"]
        tin["id"] = "tin_revised"
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "metals.json"
            path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
            old_path = generate_catalog.METAL_CATALOGUE_FILE
            try:
                generate_catalog.METAL_CATALOGUE_FILE = path
                catalogue = generate_catalog.make_catalog()
            finally:
                generate_catalog.METAL_CATALOGUE_FILE = old_path
        revised = next(entry for entry in catalogue["metals"] if entry["id"] == "tin_revised")
        self.assertEqual(revised["equipment_profile"], profile_id)
        self.assertEqual(revised["equipment"], legacy_equipment_stats("tin"))

    def test_missing_profile_reference_is_rejected(self):
        payload = self.read_metals()
        del payload["metals"][0]["equipment_profile"]
        self.assert_invalid_metal(payload)

    def test_unknown_profile_reference_is_rejected(self):
        payload = self.read_metals()
        payload["metals"][0]["equipment_profile"] = "missing_profile"
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "metals.json"
            path.write_text(json.dumps(payload), encoding="utf-8")
            old_path = generate_catalog.METAL_CATALOGUE_FILE
            try:
                generate_catalog.METAL_CATALOGUE_FILE = path
                with self.assertRaises(ValueError):
                    generate_catalog.make_catalog()
            finally:
                generate_catalog.METAL_CATALOGUE_FILE = old_path

    def test_duplicate_metal_id_is_rejected(self):
        payload = self.read_metals()
        payload["metals"][1]["id"] = payload["metals"][0]["id"]
        self.assert_invalid_metal(payload)

    def test_duplicate_or_unused_profile_is_rejected(self):
        payload = json.loads(self.source.read_text(encoding="utf-8"))
        payload["profiles"].append(copy.deepcopy(payload["profiles"][0]))
        self.assert_invalid_profile(payload)

        payload = json.loads(self.source.read_text(encoding="utf-8"))
        payload["profiles"].append({**payload["profiles"][0], "id": "unused_profile"})
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "metal_equipment.json"
            path.write_text(json.dumps(payload), encoding="utf-8")
            old_path = generate_catalog.METAL_EQUIPMENT_CATALOGUE_FILE
            try:
                generate_catalog.METAL_EQUIPMENT_CATALOGUE_FILE = path
                with self.assertRaises(ValueError):
                    generate_catalog.make_catalog()
            finally:
                generate_catalog.METAL_EQUIPMENT_CATALOGUE_FILE = old_path

    def test_wrong_schema_and_extra_root_field_are_rejected(self):
        payload = json.loads(self.source.read_text(encoding="utf-8"))
        payload["schema_version"] = 2
        self.assert_invalid_profile(payload)

        payload = json.loads(self.source.read_text(encoding="utf-8"))
        payload["surprise"] = True
        self.assert_invalid_profile(payload)

    def test_invalid_profile_values_are_rejected(self):
        mutations = [
            ("harvest_level", 0), ("harvest_level", True), ("enchantability", -1),
            ("armor_multiplier", 0), ("durability", 0), ("mining_speed", float("inf")),
            ("attack_bonus", -0.1), ("toughness", float("nan")), ("knockback", -0.1),
            ("defense", [1, 2, 3]), ("defense", [1, 2, True, 4]),
        ]
        for field, value in mutations:
            with self.subTest(field=field, value=value):
                payload = json.loads(self.source.read_text(encoding="utf-8"))
                payload["profiles"][0][field] = value
                self.assert_invalid_profile(payload)

    def test_profile_and_metal_record_fields_are_exact(self):
        payload = json.loads(self.source.read_text(encoding="utf-8"))
        payload["profiles"][0]["unexpected"] = "no"
        self.assert_invalid_profile(payload)

        payload = self.read_metals()
        payload["metals"][0]["unexpected"] = "no"
        self.assert_invalid_metal(payload)

    def assert_invalid_profile(self, payload):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "invalid_metal_equipment.json"
            path.write_text(json.dumps(payload), encoding="utf-8")
            with self.assertRaises(ValueError):
                generate_catalog.load_metal_equipment_catalogue(path)

    def assert_invalid_metal(self, payload):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "invalid_metals.json"
            path.write_text(json.dumps(payload), encoding="utf-8")
            with self.assertRaises(ValueError):
                generate_catalog.load_metal_catalogue(path)


if __name__ == "__main__":
    unittest.main()
