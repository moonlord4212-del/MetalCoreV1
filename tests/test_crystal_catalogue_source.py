import copy
import json
import re
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import sys
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import generate_catalog

CATALOGUE_PATH = ROOT / "src/main/resources/data/metalcore/catalog/crystals.json"
EXPECTED = [tuple(row) for row in json.loads(r'''[["amethyst","Аметист","Amethyst","overworld","#E5D767",4,5,"iron",4,6],["ruby","Рубин","Ruby","overworld","#B267E5",5,6,"iron",4.6,6.9],["sapphire","Сапфир","Sapphire","overworld","#67E58D",6,7,"iron",5.2,7.8],["topaz","Топаз","Topaz","overworld","#E56867",7,8,"iron",5.8,8.7],["emeraldine","Изумрудный кристалл","Emerald Crystal","overworld","#678AE5",8,9,"diamond",6.4,9.6],["garnet","Гранат","Garnet","overworld","#AFE567",4,10,"diamond",4,6],["opal","Опал","Opal","overworld","#E567D4",5,11,"diamond",4.6,6.9],["tourmaline","Турмалин","Tourmaline","overworld","#67E5D1",6,12,"diamond",5.2,7.8],["zircon","Циркон","Zircon","overworld","#E5AD67",7,13,"diamond",5.8,8.7],["quartz_crystal","Горный хрусталь","Clear Quartz","overworld","#8867E5",8,14,"diamond",6.4,9.6],["void_crystal","Пустотный кристалл","Void Crystal","end","#6BE567",4,15,"diamond",4,6],["energy_crystal","Энергокристалл","Energy Crystal","end","#E56790",5,16,"diamond",4.6,6.9],["xenocrystal","Ксенокристалл","Xenocrystal","end","#67B4E5",6,17,"diamond",5.2,7.8],["luminite","Люминит","Luminite","end","#D9E567",7,18,"diamond",5.8,8.7],["heliodor","Гелиодор","Heliodor","moon","#CC67E5",8,5,"diamond",6.4,9.6],["selenite","Селенит","Selenite","moon","#67E5A7",4,6,"diamond",4,6],["mars_opal","Марсианский опал","Martian Opal","mars","#E58267",5,7,"diamond",4.6,6.9],["red_beryl","Красный берилл","Red Beryl","mars","#6770E5",6,8,"diamond",5.2,7.8],["sulfur_crystal","Серный кристалл","Sulfur Crystal","venus","#95E567",7,9,"diamond",5.8,8.7],["obsidian_crystal","Обсидиановый кристалл","Obsidian Crystal","nether","#E567BA",8,10,"diamond",6.4,9.6],["ice_crystal","Ледяной кристалл","Ice Crystal","moon","#67DFE5",4,11,"diamond",4,6],["iridescent_crystal","Иридесцентный кристалл","Iridescent Crystal","mercury","#E5C767",5,12,"diamond",4.6,6.9],["plasma_crystal","Плазменный кристалл","Plasma Crystal","mercury","#A267E5",6,13,"diamond",5.2,7.8],["deep_core_crystal","Глубинный кристалл","Deep Core Crystal","mars","#67E57D",7,14,"diamond",5.8,8.7]]''')]


class CrystalCatalogueSourceTests(unittest.TestCase):
    def _loader(self):
        loader = getattr(generate_catalog, "load_crystal_catalogue", None)
        self.assertIsNotNone(loader, "generate_catalog.load_crystal_catalogue is not implemented")
        return loader

    def _write_payload(self, directory, payload, filename="crystals.json"):
        path = Path(directory) / filename
        path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
        return path

    @staticmethod
    def _signature(entry):
        return tuple(entry[field] for field in (
            "id", "ru", "en", "world", "color", "attempts", "rarity",
            "tool_tier", "hardness", "resistance"
        ))

    def test_authored_file_has_v1_schema_and_exact_ordered_crystal_properties(self):
        self.assertTrue(CATALOGUE_PATH.is_file(), "authored crystal catalogue file is missing")
        payload = json.loads(CATALOGUE_PATH.read_text(encoding="utf-8"))
        self.assertEqual(set(payload), {"schema_version", "catalogue", "entries"})
        self.assertEqual(payload["schema_version"], 1)
        self.assertEqual(payload["catalogue"], "crystals")
        self.assertEqual(
            [self._signature(entry) for entry in payload["entries"]],
            EXPECTED,
        )
        self.assertEqual(len(payload["entries"]), 24)

    def test_make_catalog_combines_authored_crystals_with_existing_world_definitions(self):
        loaded = self._loader()(CATALOGUE_PATH)
        self.assertEqual([self._signature(entry) for entry in loaded], EXPECTED)
        catalogue = generate_catalog.make_catalog()
        self.assertEqual([self._signature(entry) for entry in catalogue["crystals"]], EXPECTED)
        for crystal in catalogue["crystals"]:
            biome, host, y_min, y_max = generate_catalog.WORLD[crystal["world"]]
            self.assertEqual((crystal["biome_tag"], crystal["host_tag"], crystal["y_min"], crystal["y_max"]),
                             (biome, host, y_min, y_max))

    def test_loader_rejects_malformed_schema_and_entries(self):
        loader = self._loader()
        valid = {
            "schema_version": 1,
            "catalogue": "crystals",
            "entries": [{
                "id": "test_crystal", "ru": "Тест", "en": "Test",
                "world": "overworld", "color": "#AABBCC", "attempts": 4,
                "rarity": 5, "tool_tier": "iron", "hardness": 4.0, "resistance": 6.0
            }]
        }
        cases = []
        bad = copy.deepcopy(valid); bad["schema_version"] = 2; cases.append(("schema_version", bad, "schema_version"))
        bad = copy.deepcopy(valid); bad["catalogue"] = "minerals"; cases.append(("catalogue", bad, "catalogue"))
        bad = copy.deepcopy(valid); del bad["entries"][0]["en"]; cases.append(("missing field", bad, "missing fields"))
        bad = copy.deepcopy(valid); bad["entries"][0]["extra"] = 1; cases.append(("unknown field", bad, "unknown fields"))
        bad = copy.deepcopy(valid); bad["entries"][0]["id"] = "Test Crystal"; cases.append(("invalid ID", bad, "stable id"))
        bad = copy.deepcopy(valid); bad["entries"].append(copy.deepcopy(bad["entries"][0])); cases.append(("duplicate ID", bad, "duplicate"))
        bad = copy.deepcopy(valid); bad["entries"][0]["world"] = "pluto"; cases.append(("unknown world", bad, "world"))
        bad = copy.deepcopy(valid); bad["entries"][0]["color"] = "red"; cases.append(("invalid color", bad, "color"))
        bad = copy.deepcopy(valid); bad["entries"][0]["attempts"] = True; cases.append(("boolean attempts", bad, "attempts"))
        bad = copy.deepcopy(valid); bad["entries"][0]["hardness"] = "4"; cases.append(("string hardness", bad, "hardness"))
        bad = copy.deepcopy(valid); bad["entries"][0]["tool_tier"] = "creative"; cases.append(("invalid tool tier", bad, "tool_tier"))
        bad = copy.deepcopy(valid); bad["entries"][0]["ru"] = " "; cases.append(("blank name", bad, "ru"))
        with tempfile.TemporaryDirectory() as temp:
            for label, payload, message in cases:
                with self.subTest(case=label), self.assertRaisesRegex(ValueError, re.escape(message)):
                    loader(self._write_payload(temp, payload))

    def test_cosmetic_name_changes_leave_non_localization_outputs_identical(self):
        original = generate_catalog.make_catalog()
        payload = json.loads(CATALOGUE_PATH.read_text(encoding="utf-8"))
        for entry in payload["entries"]:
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
            source = self._write_payload(temp, payload)
            output = Path(temp) / "resources"
            java_output = Path(temp) / "GeneratedCatalog.java"
            with patch.object(generate_catalog, "CRYSTAL_CATALOGUE_FILE", source), \
                 patch.object(generate_catalog, "OUT", output), \
                 patch.object(generate_catalog, "JAVA", java_output):
                renamed = generate_catalog.make_catalog()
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

    def test_changing_one_crystals_world_changes_only_its_worldgen_files(self):
        original = generate_catalog.make_catalog()
        payload = json.loads(CATALOGUE_PATH.read_text(encoding="utf-8"))
        target = next(x for x in payload["entries"] if x["id"] == "amethyst")
        target["world"] = "moon"

        def snapshot(output):
            return {
                path.relative_to(output).as_posix(): path.read_bytes()
                for path in output.rglob("*")
                if path.is_file()
                and path.relative_to(output).as_posix() != "data/metalcore/catalog/resources.json"
            }

        with tempfile.TemporaryDirectory() as temp:
            source = self._write_payload(temp, payload)
            output = Path(temp) / "resources"
            java_output = Path(temp) / "GeneratedCatalog.java"
            with patch.object(generate_catalog, "CRYSTAL_CATALOGUE_FILE", source), \
                 patch.object(generate_catalog, "OUT", output), \
                 patch.object(generate_catalog, "JAVA", java_output):
                changed = generate_catalog.make_catalog()
                generate_catalog.gen_resources(original)
                generate_catalog.make_java(original)
                baseline = snapshot(output)
                baseline_java = java_output.read_bytes()
                generate_catalog.gen_resources(changed)
                generate_catalog.make_java(changed)
                after = snapshot(output)
                after_java = java_output.read_bytes()

        changed_paths = {path for path in baseline if baseline[path] != after.get(path)}
        expected_paths = {
            *(f"data/metalcore/worldgen/configured_feature/ore_amethyst_size_{size}.json" for size in range(1, 9)),
            "data/metalcore/worldgen/placed_feature/ore_amethyst.json",
            "data/metalcore/forge/biome_modifier/ore_amethyst.json",
        }
        self.assertEqual(changed_paths, expected_paths)
        self.assertEqual(after_java, baseline_java)

    def test_reordering_authored_entries_does_not_change_properties_attached_to_stable_ids(self):
        loader = self._loader()
        payload = json.loads(CATALOGUE_PATH.read_text(encoding="utf-8"))
        reordered = copy.deepcopy(payload)
        reordered["entries"].reverse()
        with tempfile.TemporaryDirectory() as temp:
            original_path = self._write_payload(temp, payload, "original.json")
            reordered_path = self._write_payload(temp, reordered, "reordered.json")
            original = {entry["id"]: self._signature(entry) for entry in loader(original_path)}
            after = {entry["id"]: self._signature(entry) for entry in loader(reordered_path)}
        self.assertEqual(after, original)


if __name__ == "__main__":
    unittest.main()
