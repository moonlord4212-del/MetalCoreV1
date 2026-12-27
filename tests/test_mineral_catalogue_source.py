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
        self.assertEqual(payload["schema_version"], 1)
        self.assertEqual(payload["catalogue"], "mineral_dusts")
        self.assertEqual(len(payload["entries"]), 24)
        self.assertEqual(
            [(entry.get("id"), entry.get("ru"), entry.get("en")) for entry in payload["entries"]],
            EXPECTED,
        )
        self.assertTrue(all(set(entry) == {"id", "ru", "en"} for entry in payload["entries"]))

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
        valid = {"schema_version": 1, "catalogue": "mineral_dusts", "entries": [{"id": "test_mineral", "ru": "Тест", "en": "Test"}]}
        with tempfile.TemporaryDirectory() as temp:
            unsupported = copy.deepcopy(valid)
            unsupported["schema_version"] = 2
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


if __name__ == "__main__":
    unittest.main()