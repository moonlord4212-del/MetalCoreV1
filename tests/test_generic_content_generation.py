import json
import sys
import tempfile
import unittest
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import generate_catalog


class GenericContentGenerationTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.output = self.root / "build" / "generated" / "resources" / "catalog"
        self.old_root = generate_catalog.ROOT
        self.old_out = generate_catalog.OUT
        self.old_java = generate_catalog.CONTENT_JAVA
        generate_catalog.ROOT = self.root
        generate_catalog.OUT = self.output
        generate_catalog.CONTENT_JAVA = self.root / "GeneratedContentCatalog.java"
        self.addCleanup(self.restore_paths)

    def restore_paths(self):
        generate_catalog.ROOT = self.old_root
        generate_catalog.OUT = self.old_out
        generate_catalog.CONTENT_JAVA = self.old_java

    def content(self):
        return {
            "items": [{
                "id": "test_widget",
                "registry_id": "metalcore:test_widget",
                "ru": "Тестовый предмет",
                "en": "Test Widget",
                "creative_tab": "tools",
                "model": {"kind": "generated", "texture": "metalcore:item/test_widget"},
            }],
            "blocks": [{
                "id": "test_block",
                "registry_id": "metalcore:test_block",
                "ru": "Тестовый блок",
                "en": "Test Block",
                "creative_tab": "blocks",
                "hardness": 2.0,
                "resistance": 3.0,
                "model": {"kind": "cube_all", "texture": "metalcore:block/test_block"},
            }],
            "recipes": [{
                "id": "test_widget_recipe",
                "registry_id": "metalcore:test_widget_recipe",
                "type": "shaped",
                "pattern": ["I"],
                "key": {"I": "minecraft:iron_ingot"},
                "ingredients": ["minecraft:iron_ingot"],
                "output": "metalcore:test_widget",
                "count": 1,
            }],
            "assets": [{
                "id": "widget_texture",
                "target": "metalcore:test_widget",
                "role": "texture",
                "source": "assets/imports/test_widget.png",
                "resource": "metalcore:item/test_widget",
                "format": "png",
                "provenance": "test fixture",
                "license": "test",
                "version": "1",
                "scale": None,
                "pivot": None,
            }, {
                "id": "block_texture",
                "target": "metalcore:test_block",
                "role": "texture",
                "source": "assets/imports/test_block.png",
                "resource": "metalcore:block/test_block",
                "format": "png",
                "provenance": "test fixture",
                "license": "test",
                "version": "1",
                "scale": None,
                "pivot": None,
            }],
        }

    def test_generates_item_block_recipe_and_localization_from_one_source(self):
        for relative in ("assets/metalcore/lang/en_us.json", "assets/metalcore/lang/ru_ru.json"):
            path = self.output / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("{}", encoding="utf-8")
        for relative in ("assets/imports/test_widget.png", "assets/imports/test_block.png"):
            path = self.root / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            Image.new("RGBA", (16, 16), (120, 130, 140, 255)).save(path)

        generate_catalog.gen_generic_content_resources({"content": self.content()})

        item_model = json.loads((self.output / "assets/metalcore/models/item/test_widget.json").read_text())
        block_model = json.loads((self.output / "assets/metalcore/models/block/test_block.json").read_text())
        recipe = json.loads((self.output / "data/metalcore/recipes/test_widget_recipe.json").read_text())
        english = json.loads((self.output / "assets/metalcore/lang/en_us.json").read_text())
        russian = json.loads((self.output / "assets/metalcore/lang/ru_ru.json").read_text())

        self.assertEqual(item_model["textures"]["layer0"], "metalcore:item/test_widget")
        self.assertEqual(block_model["textures"]["all"], "metalcore:block/test_block")
        self.assertEqual(recipe["result"]["item"], "metalcore:test_widget")
        self.assertEqual(english["item.metalcore.test_widget"], "Test Widget")
        self.assertEqual(russian["block.metalcore.test_block"], "Тестовый блок")
        self.assertTrue((self.output / "assets/metalcore/textures/item/test_widget.png").is_file())
        self.assertTrue((self.output / "assets/metalcore/textures/block/test_block.png").is_file())

    def test_generates_forge_descriptors_from_the_same_content_records(self):
        generate_catalog.make_content_java({"content": self.content()})
        generated = generate_catalog.CONTENT_JAVA.read_text(encoding="utf-8")
        self.assertIn('new Item("test_widget", "tools")', generated)
        self.assertIn('new Block("test_block", "blocks", 2F, 3F)', generated)


if __name__ == "__main__":
    unittest.main()
