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
        self.metal_ids = [row[0] for row in generate_catalog.rows(generate_catalog.METAL_ROWS)]
        self.source = generate_catalog.METAL_EQUIPMENT_CATALOGUE_FILE

    def load_source(self):
        return generate_catalog.load_metal_equipment_catalogue()

    def test_all_99_metals_preserve_every_legacy_equipment_value(self):
        catalogue = self.load_source()
        self.assertEqual(set(catalogue["assignments"]), set(self.metal_ids))
        self.assertEqual(len(catalogue["assignments"]), 99)

        for metal in self.metal_ids:
            profile_id = catalogue["assignments"][metal]
            actual = catalogue["profiles"][profile_id]
            self.assertEqual(actual, legacy_equipment_stats(metal), metal)

    def test_profiles_are_shared_without_implicit_default(self):
        catalogue = self.load_source()
        self.assertLess(len(catalogue["profiles"]), len(self.metal_ids))
        self.assertEqual(
            {profile_id for profile_id in catalogue["assignments"].values()},
            set(catalogue["profiles"]),
        )

    def test_assignment_order_does_not_change_profile_ownership(self):
        payload = json.loads(self.source.read_text(encoding="utf-8"))
        expected = {entry["metal"]: entry["profile"] for entry in payload["assignments"]}
        payload["assignments"].reverse()
        payload["profiles"].reverse()
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "metal_equipment.json"
            path.write_text(json.dumps(payload), encoding="utf-8")
            actual = generate_catalog.load_metal_equipment_catalogue(path)
        self.assertEqual(actual["assignments"], expected)

    def test_assignments_use_only_stable_id_and_profile_not_display_names(self):
        payload = json.loads(self.source.read_text(encoding="utf-8"))
        tin_assignment = next(entry for entry in payload["assignments"] if entry["metal"] == "tin")
        self.assertEqual(set(tin_assignment), {"metal", "profile"})
        self.assertEqual(
            self.load_source()["profiles"][tin_assignment["profile"]],
            legacy_equipment_stats("tin"),
        )

    def test_renaming_metal_id_and_updating_assignment_preserves_its_profile(self):
        payload = json.loads(self.source.read_text(encoding="utf-8"))
        assignment = next(entry for entry in payload["assignments"] if entry["metal"] == "tin")
        original_profile_id = assignment["profile"]
        assignment["metal"] = "tin_revised"

        old_rows = generate_catalog.METAL_ROWS
        old_path = generate_catalog.METAL_EQUIPMENT_CATALOGUE_FILE
        try:
            revised_rows = []
            for line in old_rows.splitlines():
                parts = line.split("|")
                if parts[0] == "tin":
                    parts[0] = "tin_revised"
                revised_rows.append("|".join(parts))
            generate_catalog.METAL_ROWS = "\\n".join(revised_rows)
            with tempfile.TemporaryDirectory() as directory:
                path = Path(directory) / "metal_equipment.json"
                path.write_text(json.dumps(payload), encoding="utf-8")
                generate_catalog.METAL_EQUIPMENT_CATALOGUE_FILE = path
                catalogue = generate_catalog.make_catalog()
        finally:
            generate_catalog.METAL_ROWS = old_rows
            generate_catalog.METAL_EQUIPMENT_CATALOGUE_FILE = old_path

        revised_metal = next(item for item in catalogue["metals"] if item["id"] == "tin_revised")
        self.assertEqual(revised_metal["equipment_profile"], original_profile_id)
        self.assertEqual(revised_metal["equipment"], legacy_equipment_stats("tin"))

    def test_unknown_or_missing_metal_assignment_is_rejected(self):
        payload = json.loads(self.source.read_text(encoding="utf-8"))
        payload["assignments"].pop()
        self.assert_invalid(payload)

        payload = json.loads(self.source.read_text(encoding="utf-8"))
        payload["assignments"][0]["metal"] = "not_a_real_metal"
        self.assert_invalid(payload)

    def test_duplicate_assignment_and_unknown_profile_are_rejected(self):
        payload = json.loads(self.source.read_text(encoding="utf-8"))
        payload["assignments"][1]["metal"] = payload["assignments"][0]["metal"]
        self.assert_invalid(payload)

        payload = json.loads(self.source.read_text(encoding="utf-8"))
        payload["assignments"][0]["profile"] = "missing_profile"
        self.assert_invalid(payload)

    def test_duplicate_or_unused_profile_is_rejected(self):
        payload = json.loads(self.source.read_text(encoding="utf-8"))
        payload["profiles"].append(copy.deepcopy(payload["profiles"][0]))
        self.assert_invalid(payload)

        payload = json.loads(self.source.read_text(encoding="utf-8"))
        payload["profiles"].append({
            **payload["profiles"][0], "id": "unused_profile"
        })
        self.assert_invalid(payload)

    def test_wrong_schema_and_extra_root_field_are_rejected(self):
        payload = json.loads(self.source.read_text(encoding="utf-8"))
        payload["schema_version"] = 2
        self.assert_invalid(payload)

        payload = json.loads(self.source.read_text(encoding="utf-8"))
        payload["surprise"] = True
        self.assert_invalid(payload)

    def test_invalid_profile_values_are_rejected(self):
        mutations = [
            ("harvest_level", 0),
            ("harvest_level", True),
            ("enchantability", -1),
            ("armor_multiplier", 0),
            ("durability", 0),
            ("mining_speed", float("inf")),
            ("attack_bonus", -0.1),
            ("toughness", float("nan")),
            ("knockback", -0.1),
            ("defense", [1, 2, 3]),
            ("defense", [1, 2, True, 4]),
        ]
        for field, value in mutations:
            with self.subTest(field=field, value=value):
                payload = json.loads(self.source.read_text(encoding="utf-8"))
                payload["profiles"][0][field] = value
                self.assert_invalid(payload)

    def test_profile_and_assignment_fields_are_exact(self):
        payload = json.loads(self.source.read_text(encoding="utf-8"))
        payload["profiles"][0]["unexpected"] = "no"
        self.assert_invalid(payload)

        payload = json.loads(self.source.read_text(encoding="utf-8"))
        payload["assignments"][0]["unexpected"] = "no"
        self.assert_invalid(payload)

    def assert_invalid(self, payload):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "invalid_metal_equipment.json"
            path.write_text(json.dumps(payload), encoding="utf-8")
            with self.assertRaises(ValueError):
                generate_catalog.load_metal_equipment_catalogue(path)


if __name__ == "__main__":
    unittest.main()
