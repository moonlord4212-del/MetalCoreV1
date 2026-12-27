import copy
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import sys
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import generate_catalog

CATALOGUE_PATH = ROOT / "src/main/resources/data/metalcore/catalog/mineral_dusts.json"
EXPECTED = [
    ("sulfur", "Сера", "Sulfur"),
    ("graphite", "Графит", "Graphite"),
    ("bauxite", "Боксит", "Bauxite"),
    ("hematite", "Гематит", "Hematite"),
    ("magnetite", "Магнетит", "Magnetite"),
    ("pyrite", "Пирит", "Pyrite"),
    ("fluorite", "Флюорит", "Fluorite"),
    ("apatite", "Апатит", "Apatite"),
    ("barite", "Барит", "Barite"),
    ("calcite", "Кальцит", "Calcite"),
    ("borax", "Бура", "Borax"),
    ("sylvite", "Сильвин", "Sylvite"),
    ("rutile", "Рутил", "Rutile"),
    ("ilmenite", "Ильменит", "Ilmenite"),
    ("zircon_sand", "Цирконовый минерал", "Zircon Mineral"),
    ("monazite", "Монацит", "Monazite"),
    ("celestite", "Целестин", "Celestite"),
    ("cryolite", "Криолит", "Cryolite"),
    ("perchlorate", "Перхлорат", "Perchlorate"),
    ("vanadinite", "Ванадинит", "Vanadinite"),
    ("cinnabar", "Киноварь", "Cinnabar"),
    ("realgar", "Реальгар", "Realgar"),
    ("molybdenite", "Молибденит", "Molybdenite"),
    ("chromite", "Хромит", "Chromite"),
]


class MineralCatalogueSourceTests(unittest.TestCase):
    def _loader(self):
        loader = getattr(generate_catalog, "load_mineral_catalogue", None)
        self.assertIsNotNone(loader, "generate_catalog.load_mineral_catalogue is not implemented")
        return loader

    def _write_payload(self, directory, payload):
        path = Path(directory) / "mineral_dusts.json"
        path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
        return path

    def test_authored_file_has_v1_schema_and_exact_ordered_roster(self):
        self.assertTrue(CATALOGUE_PATH.is_file(), "authored mineral catalogue file is missing")
        payload = json.loads(CATALOGUE_PATH.read_text(encoding="utf-8"))
        self.assertEqual(set(payload), {"schema_version", "catalogue", "entries"})
        self.assertEqual(payload["schema_version"], 2)
        self.assertEqual(payload["catalogue"], "mineral_dusts")
        self.assertEqual(len(payload["entries"]), 24)
        self.assertEqual(
            [(entry.get("id"), entry.get("ru"), entry.get("en")) for entry in payload["entries"]],
            EXPECTED,
        )
        self.assertTrue(all(set(entry) == {"id", "ru", "en", "color", "attempts", "rarity", "tool_tier", "hardness", "resistance"} for entry in payload["entries"]))

    def test_make_catalog_uses_the_authored_names_without_reordering(self):
        loaded = self._loader()(CATALOGUE_PATH)
        self.assertEqual([(entry["id"], entry["ru"], entry["en"]) for entry in loaded], EXPECTED)
        catalogue = generate_catalog.make_catalog()
        self.assertEqual(
            [(entry["id"], entry["ru"], entry["en"]) for entry in catalogue["mineral_dusts"]],
            EXPECTED,
        )

    def test_loader_rejects_unsupported_schema_duplicate_ids_and_unknown_fields(self):
        loader = self._loader()
        valid = {"schema_version": 2, "catalogue": "mineral_dusts", "entries": [{"id": "test_mineral", "ru": "Тест", "en": "Test", "color": "#AABBCC", "attempts": 6, "rarity": 3, "tool_tier": "stone", "hardness": 2.8, "resistance": 4.0}]}
        with tempfile.TemporaryDirectory() as temp:
            unsupported = copy.deepcopy(valid)
            unsupported["schema_version"] = 3
            with self.subTest(case="unsupported schema"), self.assertRaisesRegex(ValueError, "schema_version"):
                loader(self._write_payload(temp, unsupported))
            duplicate = copy.deepcopy(valid)
            duplicate["entries"].append(copy.deepcopy(duplicate["entries"][0]))
            with self.subTest(case="duplicate id"), self.assertRaisesRegex(ValueError, "duplicate"):
                loader(self._write_payload(temp, duplicate))
            unknown = copy.deepcopy(valid)
            unknown["entries"][0]["texture"] = "test_mineral"
            with self.subTest(case="unknown entry field"), self.assertRaisesRegex(ValueError, "unknown"):
                loader(self._write_payload(temp, unknown))
            blank = copy.deepcopy(valid)
            blank["entries"][0]["ru"] = "  "
            with self.subTest(case="blank display name"), self.assertRaisesRegex(ValueError, "ru"):
                loader(self._write_payload(temp, blank))
            missing = copy.deepcopy(valid)
            del missing["entries"][0]["en"]
            with self.subTest(case="missing entry field"), self.assertRaisesRegex(ValueError, "missing fields"):
                loader(self._write_payload(temp, missing))
            non_string = copy.deepcopy(valid)
            non_string["entries"][0]["id"] = 42
            with self.subTest(case="non-string stable id"), self.assertRaisesRegex(ValueError, "field id"):
                loader(self._write_payload(temp, non_string))
            invalid_id = copy.deepcopy(valid)
            invalid_id["entries"][0]["id"] = "Test Mineral"
            with self.subTest(case="invalid stable id"), self.assertRaisesRegex(ValueError, "invalid stable id"):
                loader(self._write_payload(temp, invalid_id))

    def test_cosmetic_name_changes_leave_non_localization_outputs_identical(self):
        original = generate_catalog.make_catalog()
        renamed = copy.deepcopy(original)
        for entry in renamed["mineral_dusts"]:
            entry["ru"] += " (переименовано)"
            entry["en"] += " (renamed)"

        def snapshot(output):
            return {
                path.relative_to(output).as_posix(): path.read_bytes()
                for path in output.rglob("*")
                if path.is_file()
                and path.relative_to(output).as_posix() not in {
                    "assets/metalcore/lang/ru_ru.json",
                    "assets/metalcore/lang/en_us.json",
                    "data/metalcore/catalog/resources.json",
                }
            }

        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp) / "resources"
            java_output = Path(temp) / "GeneratedCatalog.java"
            with patch.object(generate_catalog, "OUT", output), patch.object(generate_catalog, "JAVA", java_output):
                generate_catalog.gen_resources(original)
                generate_catalog.make_java(original)
                baseline_resources = snapshot(output)
                baseline_java = java_output.read_bytes()
                generate_catalog.gen_resources(renamed)
                generate_catalog.make_java(renamed)
                renamed_resources = snapshot(output)
                renamed_java = java_output.read_bytes()

        self.assertEqual(renamed_resources, baseline_resources)
        self.assertEqual(renamed_java, baseline_java)

    EXPECTED_PROPERTIES = {
    "sulfur": {
        "color": "#D16872",
        "attempts": 6,
        "rarity": 3,
        "tool_tier": "stone",
        "hardness": 2.8,
        "resistance": 4
    },
    "graphite": {
        "color": "#6891D1",
        "attempts": 7,
        "rarity": 4,
        "tool_tier": "stone",
        "hardness": 3.25,
        "resistance": 4.7
    },
    "bauxite": {
        "color": "#AFD168",
        "attempts": 8,
        "rarity": 5,
        "tool_tier": "stone",
        "hardness": 3.6999999999999997,
        "resistance": 5.4
    },
    "hematite": {
        "color": "#D168CE",
        "attempts": 9,
        "rarity": 6,
        "tool_tier": "stone",
        "hardness": 4.15,
        "resistance": 6.1
    },
    "magnetite": {
        "color": "#68D1B5",
        "attempts": 10,
        "rarity": 7,
        "tool_tier": "stone",
        "hardness": 4.6,
        "resistance": 6.8
    },
    "pyrite": {
        "color": "#D19668",
        "attempts": 6,
        "rarity": 8,
        "tool_tier": "stone",
        "hardness": 2.8,
        "resistance": 4
    },
    "fluorite": {
        "color": "#7868D1",
        "attempts": 7,
        "rarity": 9,
        "tool_tier": "iron",
        "hardness": 3.25,
        "resistance": 4.7
    },
    "apatite": {
        "color": "#77D168",
        "attempts": 8,
        "rarity": 10,
        "tool_tier": "iron",
        "hardness": 3.6999999999999997,
        "resistance": 5.4
    },
    "barite": {
        "color": "#D16895",
        "attempts": 9,
        "rarity": 11,
        "tool_tier": "iron",
        "hardness": 4.15,
        "resistance": 6.1
    },
    "calcite": {
        "color": "#68B4D1",
        "attempts": 10,
        "rarity": 12,
        "tool_tier": "iron",
        "hardness": 4.6,
        "resistance": 6.8
    },
    "borax": {
        "color": "#D1CF68",
        "attempts": 6,
        "rarity": 13,
        "tool_tier": "iron",
        "hardness": 2.8,
        "resistance": 4
    },
    "sylvite": {
        "color": "#B068D1",
        "attempts": 7,
        "rarity": 14,
        "tool_tier": "iron",
        "hardness": 3.25,
        "resistance": 4.7
    },
    "rutile": {
        "color": "#68D192",
        "attempts": 8,
        "rarity": 3,
        "tool_tier": "iron",
        "hardness": 3.6999999999999997,
        "resistance": 5.4
    },
    "ilmenite": {
        "color": "#D17368",
        "attempts": 9,
        "rarity": 4,
        "tool_tier": "iron",
        "hardness": 4.15,
        "resistance": 6.1
    },
    "zircon_sand": {
        "color": "#687BD1",
        "attempts": 10,
        "rarity": 5,
        "tool_tier": "iron",
        "hardness": 4.6,
        "resistance": 6.8
    },
    "monazite": {
        "color": "#9AD168",
        "attempts": 6,
        "rarity": 6,
        "tool_tier": "iron",
        "hardness": 2.8,
        "resistance": 4
    },
    "celestite": {
        "color": "#D168B8",
        "attempts": 7,
        "rarity": 7,
        "tool_tier": "iron",
        "hardness": 3.25,
        "resistance": 4.7
    },
    "cryolite": {
        "color": "#68D1CB",
        "attempts": 8,
        "rarity": 8,
        "tool_tier": "iron",
        "hardness": 3.6999999999999997,
        "resistance": 5.4
    },
    "perchlorate": {
        "color": "#D1AC68",
        "attempts": 9,
        "rarity": 9,
        "tool_tier": "iron",
        "hardness": 4.15,
        "resistance": 6.1
    },
    "vanadinite": {
        "color": "#8E68D1",
        "attempts": 10,
        "rarity": 10,
        "tool_tier": "iron",
        "hardness": 4.6,
        "resistance": 6.8
    },
    "cinnabar": {
        "color": "#68D16F",
        "attempts": 6,
        "rarity": 11,
        "tool_tier": "iron",
        "hardness": 2.8,
        "resistance": 4
    },
    "realgar": {
        "color": "#D16880",
        "attempts": 7,
        "rarity": 12,
        "tool_tier": "iron",
        "hardness": 3.25,
        "resistance": 4.7
    },
    "molybdenite": {
        "color": "#689ED1",
        "attempts": 8,
        "rarity": 13,
        "tool_tier": "iron",
        "hardness": 3.6999999999999997,
        "resistance": 5.4
    },
    "chromite": {
        "color": "#BDD168",
        "attempts": 9,
        "rarity": 14,
        "tool_tier": "iron",
        "hardness": 4.15,
        "resistance": 6.1
    }
}

    def test_authored_file_owns_all_existing_gameplay_properties(self):
        payload = json.loads(CATALOGUE_PATH.read_text(encoding="utf-8"))
        self.assertTrue(all(
            set(entry) == {"id", "ru", "en", "color", "attempts", "rarity", "tool_tier", "hardness", "resistance"}
            for entry in payload["entries"]
        ))
        actual = {
            entry["id"]: {field: entry[field] for field in ("color", "attempts", "rarity", "tool_tier", "hardness", "resistance")}
            for entry in payload["entries"]
        }
        self.assertEqual(actual, self.EXPECTED_PROPERTIES)

    def test_reordering_source_keeps_every_property_attached_to_stable_id(self):
        payload = json.loads(CATALOGUE_PATH.read_text(encoding="utf-8"))
        with tempfile.TemporaryDirectory() as temp:
            reordered_path = self._write_payload(temp, {
                **payload,
                "entries": list(reversed(payload["entries"])),
            })
            with patch.object(generate_catalog, "MINERAL_CATALOGUE_FILE", reordered_path):
                reordered = generate_catalog.make_catalog()["mineral_dusts"]
        actual = {
            entry["id"]: {field: entry[field] for field in ("color", "attempts", "rarity", "tool_tier", "hardness", "resistance")}
            for entry in reordered
        }
        self.assertEqual(actual, self.EXPECTED_PROPERTIES)

    def test_loader_rejects_invalid_mineral_gameplay_properties(self):
        loader = self._loader()
        valid_entry = {
            "id": "test_mineral", "ru": "Тест", "en": "Test",
            "color": "#AABBCC", "attempts": 6, "rarity": 3,
            "tool_tier": "stone", "hardness": 2.8, "resistance": 4.0,
        }
        valid = {"schema_version": 1, "catalogue": "mineral_dusts", "entries": [valid_entry]}
        cases = [
            ("invalid color", "color", "red"),
            ("invalid attempts", "attempts", 0),
            ("invalid rarity", "rarity", True),
            ("invalid tool tier", "tool_tier", "obsidian"),
            ("invalid hardness", "hardness", float("nan")),
            ("invalid resistance", "resistance", -1),
        ]
        with tempfile.TemporaryDirectory() as temp:
            for label, field, value in cases:
                payload = copy.deepcopy(valid)
                payload["entries"][0][field] = value
                with self.subTest(case=label), self.assertRaises(ValueError):
                    loader(self._write_payload(temp, payload))


if __name__ == "__main__":
    unittest.main()