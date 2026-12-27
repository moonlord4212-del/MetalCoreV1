import json
import tempfile
import unittest
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import generate_catalog


class MineralCataloguePropertyValidationTests(unittest.TestCase):
    def _write_payload(self, directory, entry):
        path = Path(directory) / "mineral_dusts.json"
        payload = {
            "schema_version": 2,
            "catalogue": "mineral_dusts",
            "entries": [entry],
        }
        path.write_text(json.dumps(payload), encoding="utf-8")
        return path

    def _valid_entry(self):
        return {
            "id": "test_mineral",
            "ru": "Тест",
            "en": "Test",
            "color": "#AABBCC",
            "attempts": 6,
            "rarity": 3,
            "tool_tier": "stone",
            "hardness": 2.8,
            "resistance": 4.0,
        }

    def test_valid_v2_record_is_accepted_before_invalid_cases(self):
        with tempfile.TemporaryDirectory() as temp:
            path = self._write_payload(temp, self._valid_entry())
            loaded = generate_catalog.load_mineral_catalogue(path)
        self.assertEqual(len(loaded), 1)
        self.assertEqual(loaded[0]["id"], "test_mineral")

    def test_each_invalid_property_is_rejected_by_its_own_validation(self):
        cases = [
            ("color", "red", "invalid color"),
            ("attempts", 0, "attempts"),
            ("rarity", True, "rarity"),
            ("tool_tier", "obsidian", "tool_tier"),
            ("hardness", float("nan"), "hardness"),
            ("resistance", -1, "resistance"),
        ]
        with tempfile.TemporaryDirectory() as temp:
            for field, invalid_value, expected_message in cases:
                with self.subTest(field=field):
                    entry = self._valid_entry()
                    entry[field] = invalid_value
                    path = self._write_payload(temp, entry)
                    with self.assertRaisesRegex(ValueError, expected_message):
                        generate_catalog.load_mineral_catalogue(path)


if __name__ == "__main__":
    unittest.main()
