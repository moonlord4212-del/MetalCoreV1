import json
import tempfile
import unittest
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from catalogue_validation import (
    load_catalogue_entries,
    validate_catalogue_entry,
    validate_ore_properties,
)


class CatalogueValidationTests(unittest.TestCase):
    def _write_payload(self, directory, payload):
        path = Path(directory) / "catalogue.json"
        path.write_text(json.dumps(payload, allow_nan=True), encoding="utf-8")
        return path

    @staticmethod
    def _valid_entry():
        return {
            "id": "test_mineral",
            "ru": "Тестовый минерал",
            "en": "Test mineral",
            "color": "#AABBCC",
            "attempts": 6,
            "rarity": 3,
            "tool_tier": "stone",
            "hardness": 2.8,
            "resistance": 4.0,
        }

    @staticmethod
    def _valid_payload():
        return {
            "schema_version": 1,
            "catalogue": "test_catalogue",
            "entries": [CatalogueValidationTests._valid_entry()],
        }

    def test_load_catalogue_entries_returns_records_from_valid_document(self):
        with tempfile.TemporaryDirectory() as temp:
            path = self._write_payload(temp, self._valid_payload())
            entries = load_catalogue_entries(path, "test_catalogue", 1)
        self.assertEqual(entries, [self._valid_entry()])

    def test_load_catalogue_entries_rejects_invalid_root_documents(self):
        cases = [
            ("root is not an object", []),
            ("missing root field", {"schema_version": 1, "catalogue": "test_catalogue"}),
            ("unknown root field", {
                "schema_version": 1, "catalogue": "test_catalogue",
                "entries": [], "extra": True,
            }),
            ("boolean schema version", {
                "schema_version": True, "catalogue": "test_catalogue", "entries": [],
            }),
            ("wrong schema version", {
                "schema_version": 2, "catalogue": "test_catalogue", "entries": [],
            }),
            ("wrong catalogue name", {
                "schema_version": 1, "catalogue": "other", "entries": [],
            }),
            ("entries are not a list", {
                "schema_version": 1, "catalogue": "test_catalogue", "entries": {},
            }),
        ]
        with tempfile.TemporaryDirectory() as temp:
            for label, payload in cases:
                with self.subTest(case=label):
                    path = self._write_payload(temp, payload)
                    with self.assertRaises(ValueError):
                        load_catalogue_entries(path, "test_catalogue", 1)

    def test_load_catalogue_entries_wraps_missing_file_and_invalid_json(self):
        with tempfile.TemporaryDirectory() as temp:
            missing = Path(temp) / "missing.json"
            with self.assertRaisesRegex(ValueError, "cannot read"):
                load_catalogue_entries(missing, "test_catalogue", 1)
            malformed = Path(temp) / "malformed.json"
            malformed.write_text("{", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "cannot read"):
                load_catalogue_entries(malformed, "test_catalogue", 1)

    def test_validate_catalogue_entry_accepts_valid_record_and_returns_stable_id(self):
        entry = self._valid_entry()
        seen_ids = set()
        ident = validate_catalogue_entry(
            entry, "minerals.json", "mineral_dusts", 0,
            tuple(entry), ("id", "ru", "en"), seen_ids,
        )
        self.assertEqual(ident, "test_mineral")
        self.assertEqual(seen_ids, {"test_mineral"})

    def test_validate_catalogue_entry_rejects_bad_shape_strings_ids_and_duplicates(self):
        required = tuple(self._valid_entry())
        string_fields = ("id", "ru", "en")
        cases = []
        cases.append(("non-object", None, set()))
        missing = self._valid_entry()
        del missing["en"]
        cases.append(("missing field", missing, set()))
        extra = self._valid_entry()
        extra["extra"] = "value"
        cases.append(("unknown field", extra, set()))
        blank = self._valid_entry()
        blank["ru"] = " "
        cases.append(("blank string", blank, set()))
        malformed_id = self._valid_entry()
        malformed_id["id"] = "Test Mineral"
        cases.append(("malformed ID", malformed_id, set()))
        duplicate = self._valid_entry()
        cases.append(("duplicate ID", duplicate, {"test_mineral"}))

        for label, entry, seen_ids in cases:
            with self.subTest(case=label), self.assertRaises(ValueError):
                validate_catalogue_entry(
                    entry, "minerals.json", "mineral_dusts", 0,
                    required, string_fields, seen_ids,
                )

    def test_validate_ore_properties_accepts_valid_values(self):
        validate_ore_properties(self._valid_entry(), "minerals.json", "mineral_dusts", "test_mineral")

    def test_validate_ore_properties_rejects_invalid_values(self):
        cases = [
            ("color", "red"),
            ("tool_tier", "obsidian"),
            ("attempts", True),
            ("attempts", 0),
            ("rarity", False),
            ("rarity", -1),
            ("hardness", True),
            ("hardness", "2.8"),
            ("hardness", float("nan")),
            ("hardness", float("inf")),
            ("hardness", 0),
            ("resistance", float("-inf")),
            ("resistance", -1),
        ]
        for field, invalid_value in cases:
            with self.subTest(field=field, value=invalid_value):
                entry = self._valid_entry()
                entry[field] = invalid_value
                with self.assertRaises(ValueError):
                    validate_ore_properties(entry, "minerals.json", "mineral_dusts", entry["id"])


if __name__ == "__main__":
    unittest.main()
