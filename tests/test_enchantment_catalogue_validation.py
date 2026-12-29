import copy
import json
import math
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from catalogue_validation import load_catalogue_document
import generate_catalog

CATALOGUE_PATH = ROOT / "src/main/resources/data/metalcore/catalog/enchantments.json"


class EnchantmentCatalogueValidationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.payload = json.loads(CATALOGUE_PATH.read_text(encoding="utf-8"))

    def _write_payload(self, directory, payload):
        path = Path(directory) / "enchantments.json"
        path.write_text(json.dumps(payload, ensure_ascii=False, allow_nan=True), encoding="utf-8")
        return path

    def _load_payload(self, payload):
        with tempfile.TemporaryDirectory() as temp:
            path = self._write_payload(temp, payload)
            return generate_catalog.load_enchantment_catalogue(path)

    def test_generic_document_loader_accepts_caller_defined_root_fields(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "document.json"
            expected = {"schema_version": 1, "release": "0.4.9", "entries": []}
            path.write_text(json.dumps(expected), encoding="utf-8")
            self.assertEqual(
                load_catalogue_document(path, "example", ("schema_version", "release", "entries")),
                expected,
            )

    def test_current_enchantment_catalogue_preserves_all_69_active_records_and_order(self):
        loaded = generate_catalog.load_enchantment_catalogue()
        self.assertEqual(len(loaded), 69)
        self.assertEqual(loaded, self.payload["enchantments"])
        self.assertEqual(self.payload["schema_version"], 1)
        self.assertEqual(self.payload["release"], "0.4.9")

    def test_document_loader_rejects_non_object_missing_and_extra_root_fields(self):
        cases = [
            ("non-object root", []),
            ("missing field", {"schema_version": 1, "release": "0.4.9"}),
            ("extra field", {
                "schema_version": 1, "release": "0.4.9", "entries": [], "extra": True,
            }),
        ]
        with tempfile.TemporaryDirectory() as temp:
            for label, payload in cases:
                with self.subTest(case=label):
                    path = self._write_payload(temp, payload)
                    with self.assertRaises(ValueError):
                        load_catalogue_document(
                            path, "example", ("schema_version", "release", "entries")
                        )

    def test_document_loader_rejects_missing_file_and_invalid_json(self):
        with tempfile.TemporaryDirectory() as temp:
            missing = Path(temp) / "missing.json"
            with self.assertRaisesRegex(ValueError, "cannot read"):
                load_catalogue_document(missing, "example", ("entries",))
            malformed = Path(temp) / "malformed.json"
            malformed.write_text("{", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "cannot read"):
                load_catalogue_document(malformed, "example", ("entries",))

    def test_enchantment_loader_rejects_invalid_root_metadata(self):
        cases = [
            ("boolean schema version", "schema_version", True),
            ("wrong schema version", "schema_version", 2),
            ("blank historical release", "release", " "),
            ("boolean root max level", "max_level", True),
            ("zero root max level", "max_level", 0),
            ("entries not a list", "enchantments", {}),
        ]
        for label, field, value in cases:
            with self.subTest(case=label):
                payload = copy.deepcopy(self.payload)
                payload[field] = value
                with self.assertRaises(ValueError):
                    self._load_payload(payload)

    def test_enchantment_loader_rejects_unknown_root_fields(self):
        payload = copy.deepcopy(self.payload)
        payload["unexpected"] = "value"
        with self.assertRaises(ValueError):
            self._load_payload(payload)

    def test_enchantment_loader_rejects_malformed_record_shape_and_identity(self):
        cases = []
        non_object = copy.deepcopy(self.payload)
        non_object["enchantments"][0] = "not an object"
        cases.append(("non-object entry", non_object))

        missing = copy.deepcopy(self.payload)
        del missing["enchantments"][0]["description_en"]
        cases.append(("missing field", missing))

        extra = copy.deepcopy(self.payload)
        extra["enchantments"][0]["unexpected"] = "value"
        cases.append(("extra field", extra))

        blank = copy.deepcopy(self.payload)
        blank["enchantments"][0]["ru"] = " "
        cases.append(("blank name", blank))

        malformed_id = copy.deepcopy(self.payload)
        malformed_id["enchantments"][0]["id"] = "Not An ID"
        cases.append(("malformed ID", malformed_id))

        duplicate_id = copy.deepcopy(self.payload)
        duplicate_id["enchantments"][1]["id"] = duplicate_id["enchantments"][0]["id"]
        cases.append(("duplicate ID", duplicate_id))

        for label, payload in cases:
            with self.subTest(case=label), self.assertRaises(ValueError):
                self._load_payload(payload)

    def test_enchantment_loader_rejects_unsupported_category(self):
        payload = copy.deepcopy(self.payload)
        payload["enchantments"][0]["category"] = "trinket"
        with self.assertRaises(ValueError):
            self._load_payload(payload)

    def test_enchantment_loader_rejects_invalid_max_level(self):
        for value in (True, 0, -1, 11, "10"):
            with self.subTest(max_level=value):
                payload = copy.deepcopy(self.payload)
                payload["enchantments"][0]["max_level"] = value
                with self.assertRaises(ValueError):
                    self._load_payload(payload)

    def test_enchantment_loader_rejects_values_with_wrong_shape_or_length(self):
        cases = [
            ("not a list", "not a list"),
            ("too few values", [1.0]),
            ("too many values", [1.0] * 11),
        ]
        for label, values in cases:
            with self.subTest(case=label):
                payload = copy.deepcopy(self.payload)
                payload["enchantments"][0]["values"] = values
                with self.assertRaises(ValueError):
                    self._load_payload(payload)

    def test_enchantment_loader_rejects_invalid_numeric_values_and_scale(self):
        cases = [
            ("boolean level value", "values", [True] + [1.0] * 9),
            ("string level value", "values", ["1"] + [1.0] * 9),
            ("NaN level value", "values", [float("nan")] + [1.0] * 9),
            ("infinite level value", "values", [float("inf")] + [1.0] * 9),
            ("zero level value", "values", [0] + [1.0] * 9),
            ("negative level value", "values", [-1] + [1.0] * 9),
            ("boolean scale", "scale", True),
            ("string scale", "scale", "2"),
            ("NaN scale", "scale", float("nan")),
            ("infinite scale", "scale", float("inf")),
            ("zero scale", "scale", 0),
            ("negative scale", "scale", -1),
        ]
        for label, field, value in cases:
            with self.subTest(case=label):
                payload = copy.deepcopy(self.payload)
                payload["enchantments"][0][field] = value
                with self.assertRaises(ValueError):
                    self._load_payload(payload)

    def test_enchantment_loader_requires_real_boolean_polarity(self):
        for value in (0, 1, "false", None):
            with self.subTest(negative=value):
                payload = copy.deepcopy(self.payload)
                payload["enchantments"][0]["negative"] = value
                with self.assertRaises(ValueError):
                    self._load_payload(payload)


if __name__ == "__main__":
    unittest.main()
