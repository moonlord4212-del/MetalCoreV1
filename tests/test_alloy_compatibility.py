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


class AlloyCompatibilityMatrixTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.metals = generate_catalog.load_metal_catalogue()
        cls.rules = generate_catalog.load_alloy_compatibility_catalogue()

    def test_matrix_contains_only_the_approved_bounded_category_pairs(self):
        actual = {(r["left"], r["right"]) for r in self.rules}
        expected = {
            ("lightweight", "lightweight"),
            ("wear_resistant", "wear_resistant"),
            ("lightweight", "wear_resistant"),
            ("lightweight", "corrosion_resistant"),
            ("wear_resistant", "heat_resistant"),
            ("conductive", "corrosion_resistant"),
            ("magnetic", "wear_resistant"),
            ("structural", "heat_resistant"),
            ("structural", "corrosion_resistant"),
        }
        self.assertEqual(actual, expected)
        self.assertTrue(all(1 <= rule["max_candidates"] <= 100 for rule in self.rules))

    def test_every_metal_declares_known_alloy_properties(self):
        self.assertEqual(len(self.metals), 99)
        for metal in self.metals:
            with self.subTest(metal=metal["id"]):
                self.assertIsInstance(metal["alloy_tags"], list)
                self.assertEqual(len(metal["alloy_tags"]), len(set(metal["alloy_tags"])))
                self.assertTrue(set(metal["alloy_tags"]) <= generate_catalog.ALLOY_PROPERTY_TAGS)

    def test_candidate_generation_is_deterministic_bounded_and_does_not_register_content(self):
        first = generate_catalog.find_compatible_alloy_candidates(self.metals, self.rules)
        second = generate_catalog.find_compatible_alloy_candidates(list(reversed(self.metals)), self.rules)
        self.assertEqual(first, second)
        self.assertLessEqual(len(first), sum(rule["max_candidates"] for rule in self.rules))
        self.assertTrue(all(len(item["composition"]) == 2 for item in first))
        self.assertTrue(all(item["alloy_tags"] for item in first))
        self.assertTrue(all(item["matched_rules"] for item in first))
        registered_ids = {alloy["id"] for alloy in generate_catalog.make_catalog()["alloys"]}
        self.assertFalse(registered_ids.intersection(item["id"] for item in first))
        self.assertEqual(len(first), 113)
        self.assertEqual(len({tuple(x["metal"] for x in item["composition"]) for item in first}), len(first))

    def test_unrelated_categories_do_not_mix(self):
        materials = [
            {"id": "only_light", "alloy_tags": ["lightweight"]},
            {"id": "only_magnetic", "alloy_tags": ["magnetic"]},
        ]
        candidates = generate_catalog.find_compatible_alloy_candidates(materials, self.rules)
        self.assertEqual(candidates, [])

    def test_rule_limits_are_enforced_per_rule(self):
        rules = [dict(self.rules[0], max_candidates=1)]
        materials = [
            {"id": "a", "alloy_tags": ["lightweight"]},
            {"id": "b", "alloy_tags": ["lightweight"]},
            {"id": "c", "alloy_tags": ["lightweight"]},
            {"id": "d", "alloy_tags": ["lightweight"]},
        ]
        candidates = generate_catalog.find_compatible_alloy_candidates(materials, rules)
        self.assertEqual(len(candidates), 1)

    def test_invalid_property_tags_and_invalid_rule_limits_are_rejected(self):
        payload = json.loads(generate_catalog.ALLOY_COMPATIBILITY_FILE.read_text(encoding="utf-8"))
        payload["rules"][0]["max_candidates"] = 0
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "rules.json"
            path.write_text(json.dumps(payload), encoding="utf-8")
            with self.assertRaises(ValueError):
                generate_catalog.load_alloy_compatibility_catalogue(path)

        metals_payload = json.loads(generate_catalog.METAL_CATALOGUE_FILE.read_text(encoding="utf-8"))
        metals_payload["metals"][0]["alloy_tags"] = ["not_a_property"]
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "metals.json"
            path.write_text(json.dumps(metals_payload), encoding="utf-8")
            with self.assertRaises(ValueError):
                generate_catalog.load_metal_catalogue(path)

    def test_existing_250_alloy_catalogue_is_unchanged(self):
        catalogue = generate_catalog.make_catalog()
        self.assertEqual(len(catalogue["alloys"]), 250)
        self.assertEqual(sum(a["tier"] == 1 for a in catalogue["alloys"]), 100)
        self.assertEqual(sum(a["tier"] == 2 for a in catalogue["alloys"]), 150)
        self.assertTrue(all("alloy_tags" not in alloy for alloy in catalogue["alloys"]))


if __name__ == "__main__":
    unittest.main()
