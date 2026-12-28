import copy
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import generate_catalog


class AlloyCatalogueInvariantTests(unittest.TestCase):
    def setUp(self):
        self.catalogue = generate_catalog.make_catalog()

    def _mutated(self, mutate):
        data = copy.deepcopy(self.catalogue)
        mutate(data)
        return data

    def test_tier_one_alloy_must_use_two_distinct_metals(self):
        def duplicate_component(data):
            alloy = next(item for item in data["alloys"] if item["tier"] == 1)
            alloy["composition"][1]["metal"] = alloy["composition"][0]["metal"]

        with self.assertRaisesRegex(ValueError, "two different metals"):
            generate_catalog.validate(self._mutated(duplicate_component))

    def test_alloy_parts_must_be_positive_integers_not_booleans(self):
        invalid_values = (True, False, 1.5, 0, -1, "2")
        for value in invalid_values:
            with self.subTest(value=value):
                def set_invalid_parts(data):
                    data["alloys"][0]["composition"][0]["parts"] = value

                with self.assertRaisesRegex(ValueError, "positive integer"):
                    generate_catalog.validate(self._mutated(set_invalid_parts))

    def test_alloy_composition_components_must_have_exact_fields(self):
        def add_unknown_field(data):
            data["alloys"][0]["composition"][0]["unexpected"] = "value"

        with self.assertRaisesRegex(ValueError, "invalid composition component"):
            generate_catalog.validate(self._mutated(add_unknown_field))

    def test_alloy_composition_component_must_be_an_object(self):
        def replace_component(data):
            data["alloys"][0]["composition"][0] = "tin"

        with self.assertRaisesRegex(ValueError, "invalid composition component"):
            generate_catalog.validate(self._mutated(replace_component))


    def test_alloy_component_reference_must_be_a_string(self):
        def replace_reference(data):
            data["alloys"][0]["composition"][0]["metal"] = ["tin"]

        with self.assertRaisesRegex(ValueError, "invalid first-stage composition"):
            generate_catalog.validate(self._mutated(replace_reference))


if __name__ == "__main__":
    unittest.main()
