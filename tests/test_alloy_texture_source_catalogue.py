import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import generate_catalog
from texture_overlays import (
    EXPECTED_ALLOY_ARCHIVE_SHA256,
    load_alloy_texture_source_map,
)


class AlloyTextureSourceCatalogueTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.alloys = generate_catalog.make_catalog()["alloys"]

    def _valid_payload(self):
        return {
            "schema_version": 1,
            "catalogue": "alloy_texture_sources",
            "archive_sha256": EXPECTED_ALLOY_ARCHIVE_SHA256,
            "entries": [
                {"source": f"alloy_{index:03d}.png", "alloy_id": alloy["id"]}
                for index, alloy in enumerate(self.alloys, start=1)
            ],
        }

    def _load_payload(self, payload):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "alloy_texture_sources.json"
            path.write_text(json.dumps(payload), encoding="utf-8")
            return load_alloy_texture_source_map(path, self.alloys)

    def test_loads_complete_one_to_one_mapping_for_current_alloy_catalogue(self):
        mapping = self._load_payload(self._valid_payload())
        self.assertEqual(len(mapping), 250)
        self.assertEqual(set(mapping), {f"alloy_{index:03d}.png" for index in range(1, 251)})
        self.assertEqual(set(mapping.values()), {alloy["id"] for alloy in self.alloys})
        self.assertEqual(len(set(mapping.values())), 250)

    def test_rejects_wrong_root_schema_or_unknown_fields(self):
        cases = []
        wrong_version = self._valid_payload()
        wrong_version["schema_version"] = 2
        cases.append(wrong_version)
        wrong_catalogue = self._valid_payload()
        wrong_catalogue["catalogue"] = "other"
        cases.append(wrong_catalogue)
        unknown_root = self._valid_payload()
        unknown_root["extra"] = True
        cases.append(unknown_root)
        missing_root = self._valid_payload()
        missing_root.pop("archive_sha256")
        cases.append(missing_root)
        boolean_version = self._valid_payload()
        boolean_version["schema_version"] = True
        cases.append(boolean_version)
        for payload in cases:
            with self.subTest(payload=payload.get("catalogue")):
                with self.assertRaises(ValueError):
                    self._load_payload(payload)

    def test_rejects_archive_hash_mismatch(self):
        payload = self._valid_payload()
        payload["archive_sha256"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "archive"):
            self._load_payload(payload)

    def test_rejects_duplicate_or_malformed_source_filenames(self):
        duplicate = self._valid_payload()
        duplicate["entries"][1]["source"] = duplicate["entries"][0]["source"]
        malformed = self._valid_payload()
        malformed["entries"][0]["source"] = "alloy_000.png"
        unknown_entry_field = self._valid_payload()
        unknown_entry_field["entries"][0]["extra"] = True
        missing_entry_field = self._valid_payload()
        missing_entry_field["entries"][0].pop("alloy_id")
        for payload in (duplicate, malformed, unknown_entry_field, missing_entry_field):
            with self.subTest(first=payload["entries"][0]["source"]):
                with self.assertRaises(ValueError):
                    self._load_payload(payload)

    def test_rejects_duplicate_unknown_or_missing_alloy_ids(self):
        duplicate = self._valid_payload()
        duplicate["entries"][1]["alloy_id"] = duplicate["entries"][0]["alloy_id"]
        unknown = self._valid_payload()
        unknown["entries"][0]["alloy_id"] = "not_registered"
        missing = self._valid_payload()
        missing["entries"].pop()
        for payload in (duplicate, unknown, missing):
            with self.subTest(count=len(payload["entries"])):
                with self.assertRaises(ValueError):
                    self._load_payload(payload)


if __name__ == "__main__":
    unittest.main()
