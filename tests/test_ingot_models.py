import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import generate_catalog


class IngotModelSmokeTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.original_out = generate_catalog.OUT
        generate_catalog.OUT = Path(self.temp.name)

    def tearDown(self):
        generate_catalog.OUT = self.original_out
        self.temp.cleanup()

    def model(self, item_id):
        generate_catalog.item_model(item_id)
        path = Path(self.temp.name) / "assets/metalcore/models/item" / f"{item_id}.json"
        return json.loads(path.read_text(encoding="utf-8"))

    def test_every_catalogued_metal_ingot_uses_vanilla_generated_model(self):
        metal_ids = [row[0] for row in generate_catalog.rows(generate_catalog.METAL_ROWS)]
        for metal_id in metal_ids:
            item_id = f"{metal_id}_ingot"
            with self.subTest(item=item_id):
                self.assertEqual(self.model(item_id), {
                    "parent": "minecraft:item/generated",
                    "textures": {"layer0": f"metalcore:item/{item_id}"},
                })

    def test_other_generated_items_keep_the_same_parent_and_texture_shape(self):
        self.assertEqual(self.model("tin_nugget"), {
            "parent": "minecraft:item/generated",
            "textures": {"layer0": "metalcore:item/tin_nugget"},
        })


if __name__ == "__main__":
    unittest.main()
