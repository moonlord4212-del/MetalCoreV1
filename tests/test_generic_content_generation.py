import base64
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from io import BytesIO
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import generate_catalog
import content_pipeline


class GenericContentGenerationTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.output = self.root / "build" / "generated" / "resources" / "catalog"
        self.old_root = generate_catalog.ROOT
        self.old_out = generate_catalog.OUT
        self.old_java = generate_catalog.CONTENT_JAVA
        self.old_ref = generate_catalog.REF
        generate_catalog.ROOT = self.root
        generate_catalog.OUT = self.output
        generate_catalog.CONTENT_JAVA = self.root / "GeneratedContentCatalog.java"
        generate_catalog.REF = self.root / "reference"
        self.addCleanup(self.restore_paths)
        for relative in ("assets/imports/test_widget.png", "assets/imports/test_block.png"):
            source = self.root / relative
            source.parent.mkdir(parents=True, exist_ok=True)
            Image.new("RGBA", (16, 16), (1, 2, 3, 255)).save(source)

    def restore_paths(self):
        generate_catalog.ROOT = self.old_root
        generate_catalog.OUT = self.old_out
        generate_catalog.CONTENT_JAVA = self.old_java
        generate_catalog.REF = self.old_ref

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
                "sound": "metal",
                "tool_tier": None,
                "model": {"kind": "cube_all", "texture": "metalcore:block/test_block_surface"},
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
                "experience": None,
                "cookingtime": None,
            }, {
                "id": "test_block_press_recipe",
                "registry_id": "metalcore:test_block_press_recipe",
                "type": "press",
                "pattern": None,
                "key": None,
                "ingredients": ["metalcore:test_widget"],
                "output": "metalcore:test_block",
                "count": 1,
                "experience": None,
                "cookingtime": None,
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
                "replace": False,
            }, {
                "id": "block_texture",
                "target": "metalcore:test_block",
                "role": "texture",
                "source": "assets/imports/test_block.png",
                "resource": "metalcore:block/test_block_surface",
                "format": "png",
                "provenance": "test fixture",
                "license": "test",
                "version": "1",
                "scale": None,
                "pivot": None,
                "replace": False,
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
        press_recipe = json.loads((self.output / "data/metalcore/recipes/test_block_press_recipe.json").read_text())
        english = json.loads((self.output / "assets/metalcore/lang/en_us.json").read_text())
        russian = json.loads((self.output / "assets/metalcore/lang/ru_ru.json").read_text())

        self.assertEqual(item_model["textures"]["layer0"], "metalcore:item/test_widget")
        self.assertEqual(block_model["textures"]["all"], "metalcore:block/test_block_surface")
        self.assertEqual(recipe["result"]["item"], "metalcore:test_widget")
        self.assertEqual(press_recipe["type"], "metalcore:press")
        self.assertEqual(press_recipe["result"]["item"], "metalcore:test_block")
        self.assertEqual(english["item.metalcore.test_widget"], "Test Widget")
        self.assertEqual(russian["block.metalcore.test_block"], "Тестовый блок")
        self.assertTrue((self.output / "assets/metalcore/textures/item/test_widget.png").is_file())
        self.assertTrue((self.output / "assets/metalcore/textures/block/test_block_surface.png").is_file())

    def test_explicitly_replaces_model_for_existing_arcon_block(self):
        source = self.root / "assets/imports/coal_generator_model.json"
        source.parent.mkdir(parents=True, exist_ok=True)
        source.write_text(json.dumps({
            "parent": "minecraft:block/cube_all",
            "textures": {"all": "minecraft:block/iron_block"},
        }), encoding="utf-8")
        payload = {
            "schema_version": 1,
            "catalogue": "content",
            "materials": [],
            "items": [],
            "blocks": [],
            "recipes": [],
            "assets": [{
                "id": "coal_generator_model",
                "target": "metalcore:coal_generator",
                "role": "block_model",
                "source": "assets/imports/coal_generator_model.json",
                "resource": "metalcore:block/coal_generator",
                "format": "json",
                "provenance": "Supplied model",
                "license": None,
                "version": None,
                "scale": [1, 1, 1],
                "pivot": [8, 8, 8],
                "replace": True,
            }],
        }
        compiled = content_pipeline.compile_content_catalogue(
            payload, known_block_ids={"metalcore:coal_generator"}
        )
        lang = self.output / "assets/metalcore/lang"
        lang.mkdir(parents=True, exist_ok=True)
        (lang / "en_us.json").write_text("{}", encoding="utf-8")
        (lang / "ru_ru.json").write_text("{}", encoding="utf-8")
        destination = self.output / "assets/metalcore/models/block/coal_generator.json"
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(json.dumps({"parent": "minecraft:block/cube_all", "textures": {"all": "minecraft:block/stone"}}))
        generate_catalog.gen_generic_content_resources({"content": compiled})
        imported = json.loads(destination.read_text())
        self.assertEqual(imported["textures"]["all"], "minecraft:block/iron_block")

    def test_netherite_block_tier_uses_vanilla_diamond_harvest_tag(self):
        content = self.content()
        content["blocks"][0]["tool_tier"] = "netherite"
        for relative in ("assets/metalcore/lang/en_us.json", "assets/metalcore/lang/ru_ru.json"):
            path = self.output / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("{}", encoding="utf-8")
        for relative in ("assets/imports/test_widget.png", "assets/imports/test_block.png"):
            path = self.root / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            Image.new("RGBA", (16, 16), (120, 130, 140, 255)).save(path)
        generate_catalog.gen_generic_content_resources({"content": content})
        diamond_tag = json.loads((self.output / "data/minecraft/tags/blocks/needs_diamond_tool.json").read_text())
        self.assertIn("metalcore:test_block", diamond_tag["values"])
        self.assertFalse((self.output / "data/minecraft/tags/blocks/needs_netherite_tool.json").exists())

    def test_blockbench_item_model_can_replace_existing_ak47_model(self):
        png_buffer = BytesIO()
        Image.new("RGBA", (16, 16), (20, 40, 60, 255)).save(png_buffer, format="PNG")
        embedded_png = "data:image/png;base64," + base64.b64encode(png_buffer.getvalue()).decode("ascii")
        project = {
            "meta": {"format_version": "4.10", "model_format": "java_block"},
            "elements": [{
                "from": [2, 0, 2],
                "to": [14, 16, 14],
                "faces": {"north": {"uv": [0, 0, 16, 16], "texture": 0}},
            }],
            "textures": [{"uuid": "ak47-texture", "source": embedded_png}],
        }
        source = self.root / "assets/imports/ak47.bbmodel"
        source.parent.mkdir(parents=True, exist_ok=True)
        source.write_text(json.dumps(project), encoding="utf-8")
        payload = {
            "schema_version": 1,
            "catalogue": "content",
            "materials": [],
            "items": [],
            "blocks": [],
            "recipes": [],
            "assets": [{
                "id": "ak47_blockbench_model",
                "target": "metalcore:ak47",
                "role": "item_model",
                "source": "assets/imports/ak47.bbmodel",
                "resource": "metalcore:item/ak47",
                "format": "bbmodel",
                "provenance": "Supplied Blockbench model",
                "license": None,
                "version": "4.10",
                "scale": [1, 1, 1],
                "pivot": [8, 8, 8],
                "replace": True,
            }],
        }
        compiled = content_pipeline.compile_content_catalogue(
            payload, known_item_ids={"metalcore:ak47"}
        )
        lang = self.output / "assets/metalcore/lang"
        lang.mkdir(parents=True, exist_ok=True)
        (lang / "en_us.json").write_text("{}", encoding="utf-8")
        (lang / "ru_ru.json").write_text("{}", encoding="utf-8")
        model_path = self.output / "assets/metalcore/models/item/ak47.json"
        model_path.parent.mkdir(parents=True, exist_ok=True)
        model_path.write_text(json.dumps({"parent": "minecraft:item/generated"}), encoding="utf-8")
        generate_catalog.gen_generic_content_resources({"content": compiled})
        model = json.loads(model_path.read_text())
        self.assertEqual(model["elements"][0]["from"], [2, 0, 2])
        self.assertEqual(model["textures"]["layer0"], "metalcore:item/ak47")
        with Image.open(self.output / "assets/metalcore/textures/item/ak47.png") as imported:
            self.assertEqual(imported.getpixel((0, 0)), (20, 40, 60, 255))

    def test_rejects_unsupported_rotated_blockbench_groups(self):
        project = {
            "groups": [{
                "uuid": "group-uuid",
                "origin": [8, 8, 8],
                "rotation": [0, 45, 0],
            }],
            "outliner": [{
                "uuid": "group-uuid",
                "children": ["element-uuid"],
            }],
            "elements": [{"uuid": "element-uuid"}],
        }
        with self.assertRaisesRegex(ValueError, "rotated Blockbench group transforms are not supported"):
            generate_catalog.validate_blockbench_hierarchy(project, "assets/imports/test.bbmodel")

        project["groups"][0]["rotation"] = [0, 0, 0]
        generate_catalog.validate_blockbench_hierarchy(project, "assets/imports/test.bbmodel")

    def test_converts_single_axis_blockbench_element_rotation(self):
        png_buffer = BytesIO()
        Image.new("RGBA", (16, 16), (40, 80, 120, 255)).save(png_buffer, format="PNG")
        embedded_png = "data:image/png;base64," + base64.b64encode(png_buffer.getvalue()).decode("ascii")
        project = {
            "meta": {"format_version": "4.10", "model_format": "java_block"},
            "elements": [{
                "from": [0, 0, 0],
                "to": [16, 16, 16],
                "origin": [8, 8, 8],
                "rotation": [0, 22.5, 0],
                "rotation_axis": "y",
                "faces": {"north": {"uv": [0, 0, 16, 16], "texture": 0}},
            }],
            "textures": [{
                "uuid": "rotation-texture-uuid",
                "name": "rotation_texture",
                "source": embedded_png,
                "width": 16,
                "height": 16,
            }],
        }
        asset = {
            "source": "assets/imports/rotated.bbmodel",
            "target": "metalcore:test_block",
            "role": "block_model",
            "resource": "metalcore:block/test_block",
            "replace": False,
            "scale": [1, 1, 1],
            "pivot": [8, 8, 8],
        }
        source = self.root / asset["source"]
        source.parent.mkdir(parents=True, exist_ok=True)
        model = generate_catalog.convert_bbmodel_to_java_model(
            project, asset, source, self.output, set()
        )
        self.assertEqual(model["elements"][0]["rotation"], {
            "origin": [8, 8, 8],
            "axis": "y",
            "angle": 22.5,
        })

        project["elements"][0]["rotation"] = [22.5, 22.5, 0]
        with self.assertRaisesRegex(ValueError, "multi-axis element rotation is not supported"):
            generate_catalog.convert_bbmodel_to_java_model(
                project, asset, source, self.root / "second-output", set()
            )

        project["elements"][0]["rotation"] = [0, 15, 0]
        with self.assertRaisesRegex(ValueError, "element rotation must be -45, -22.5, 0, 22.5 or 45"):
            generate_catalog.convert_bbmodel_to_java_model(
                project, asset, source, self.root / "third-output", set()
            )

    def test_empty_blockbench_block_model_uses_cube_all_texture_binding(self):
        png_buffer = BytesIO()
        Image.new("RGBA", (16, 16), (40, 80, 120, 255)).save(png_buffer, format="PNG")
        embedded_png = "data:image/png;base64," + base64.b64encode(png_buffer.getvalue()).decode("ascii")
        project = {
            "meta": {"format_version": "4.10", "model_format": "java_block"},
            "elements": [],
            "textures": [{
                "uuid": "empty-block-texture",
                "name": "test_block",
                "source": embedded_png,
                "width": 16,
                "height": 16,
            }],
        }
        asset = {
            "source": "assets/imports/empty_block.bbmodel",
            "target": "metalcore:test_block",
            "role": "block_model",
            "resource": "metalcore:block/test_block",
            "replace": False,
            "scale": [1, 1, 1],
            "pivot": [8, 8, 8],
        }
        source = self.root / asset["source"]
        source.parent.mkdir(parents=True, exist_ok=True)
        model = generate_catalog.convert_bbmodel_to_java_model(
            project, asset, source, self.output, set()
        )
        self.assertEqual(model["parent"], "minecraft:block/cube_all")
        self.assertEqual(model["textures"], {"all": "metalcore:block/test_block"})

    def test_imports_blockbench_project_and_extracts_embedded_texture(self):
        content = self.content()
        content["blocks"][0]["model"] = {"kind": "custom", "texture": "metalcore:block/unused_placeholder"}
        png_buffer = BytesIO()
        Image.new("RGBA", (128, 128), (40, 80, 120, 255)).save(png_buffer, format="PNG")
        embedded_png = "data:image/png;base64," + base64.b64encode(png_buffer.getvalue()).decode("ascii")
        external_texture = self.root / "assets/imports/textures/external.png"
        external_texture.parent.mkdir(parents=True, exist_ok=True)
        Image.new("RGBA", (128, 128), (10, 20, 30, 255)).save(external_texture)
        project = {
            "meta": {"format_version": "4.10", "model_format": "java_block"},
            "resolution": {"width": 128, "height": 128},
            "elements": [{
                "from": [0, 0, 0],
                "to": [16, 16, 16],
                "faces": {
                    "north": {"uv": [0, 0, 128, 128], "texture": 0},
                    "south": {"uv": [0, 0, 128, 128], "texture": 1},
                },
            }],
            "textures": [{
                "uuid": "texture-uuid",
                "name": "test_block",
                "source": embedded_png,
                "width": 128,
                "height": 128,
            }, {
                "uuid": "external-texture-uuid",
                "name": "external",
                "source": None,
                "relative_path": "textures/external.png",
                "width": 128,
                "height": 128,
            }],
        }
        source = self.root / "assets/imports/test_block.bbmodel"
        source.parent.mkdir(parents=True, exist_ok=True)
        source.write_text(json.dumps(project), encoding="utf-8")
        content["assets"].append({
            "id": "test_block_blockbench_model",
            "target": "metalcore:test_block",
            "role": "block_model",
            "source": "assets/imports/test_block.bbmodel",
            "resource": "metalcore:block/test_block",
            "format": "bbmodel",
            "provenance": "Blockbench test fixture",
            "license": None,
            "version": "4.10",
            "scale": [2, 1, 1],
            "pivot": [8, 8, 8],
            "replace": False,
        })
        payload = {
            "schema_version": 1,
            "catalogue": "content",
            "materials": [],
            **content,
        }
        compiled = content_pipeline.compile_content_catalogue(payload)
        lang = self.output / "assets/metalcore/lang"
        lang.mkdir(parents=True, exist_ok=True)
        (lang / "en_us.json").write_text("{}", encoding="utf-8")
        (lang / "ru_ru.json").write_text("{}", encoding="utf-8")
        generate_catalog.gen_generic_content_resources({"content": compiled})
        model = json.loads((self.output / "assets/metalcore/models/block/test_block.json").read_text())
        self.assertEqual(model["textures"]["texture0"], "metalcore:block/test_block")
        self.assertEqual(model["textures"]["texture1"], "metalcore:block/test_block_texture_1")
        self.assertEqual(model["elements"][0]["faces"]["north"]["texture"], "#texture0")
        self.assertEqual(model["elements"][0]["faces"]["south"]["texture"], "#texture1")
        self.assertEqual(model["elements"][0]["faces"]["north"]["uv"], [0, 0, 16, 16])
        self.assertEqual(model["elements"][0]["faces"]["south"]["uv"], [0, 0, 16, 16])
        self.assertEqual(model["elements"][0]["from"], [-8, 0, 0])
        self.assertEqual(model["elements"][0]["to"], [24, 16, 16])
        with Image.open(self.output / "assets/metalcore/textures/block/test_block.png") as imported:
            self.assertEqual(imported.getpixel((0, 0)), (40, 80, 120, 255))
        with Image.open(self.output / "assets/metalcore/textures/block/test_block_texture_1.png") as imported:
            self.assertEqual(imported.getpixel((0, 0)), (10, 20, 30, 255))

    def test_imports_custom_blockbench_exported_json_and_connects_blockstate(self):
        content = self.content()
        content["blocks"][0]["model"]["kind"] = "custom"
        content["blocks"][0]["model"]["texture"] = "metalcore:block/unused_placeholder"
        model_source = self.root / "assets/imports/test_block_model.json"
        texture_source = self.root / "assets/imports/test_block.png"
        model_source.parent.mkdir(parents=True, exist_ok=True)
        texture_source.parent.mkdir(parents=True, exist_ok=True)
        model_source.write_text(json.dumps({
            "parent": "minecraft:block/cube_all",
            "textures": {"all": "metalcore:block/test_block_surface"},
        }), encoding="utf-8")
        Image.new("RGBA", (16, 16), (90, 100, 110, 255)).save(texture_source)
        content["assets"].append({
            "id": "test_block_model",
            "target": "metalcore:test_block",
            "role": "block_model",
            "source": "assets/imports/test_block_model.json",
            "resource": "metalcore:block/test_block",
            "format": "json",
            "provenance": "test fixture",
            "license": "test",
            "version": "1",
            "scale": [1, 1, 1],
            "pivot": [8, 8, 8],
            "replace": False,
        })
        lang = self.output / "assets/metalcore/lang"
        lang.mkdir(parents=True, exist_ok=True)
        (lang / "en_us.json").write_text("{}", encoding="utf-8")
        (lang / "ru_ru.json").write_text("{}", encoding="utf-8")
        widget_texture = self.root / "assets/imports/test_widget.png"
        widget_texture.parent.mkdir(parents=True, exist_ok=True)
        Image.new("RGBA", (16, 16), (120, 130, 140, 255)).save(widget_texture)

        compiled = content_pipeline.compile_content_catalogue({
            "schema_version": 1,
            "catalogue": "content",
            "materials": [],
            **content,
        })
        generate_catalog.gen_generic_content_resources({"content": compiled})

        state = json.loads((self.output / "assets/metalcore/blockstates/test_block.json").read_text())
        imported = json.loads((self.output / "assets/metalcore/models/block/test_block.json").read_text())
        self.assertEqual(state["variants"][""]["model"], "metalcore:block/test_block")
        self.assertEqual(imported["textures"]["all"], "metalcore:block/test_block_surface")
        self.assertTrue((self.output / "assets/metalcore/models/item/test_block.json").is_file())

    def test_rejects_imported_model_with_missing_metalcore_texture(self):
        content = self.content()
        content["items"][0]["model"]["kind"] = "custom"
        model_source = self.root / "assets/imports/test_widget_model.json"
        model_source.parent.mkdir(parents=True, exist_ok=True)
        model_source.write_text(json.dumps({
            "parent": "minecraft:item/generated",
            "textures": {"layer0": "metalcore:item/not_imported"},
        }), encoding="utf-8")
        content["assets"].append({
            "id": "test_widget_model",
            "target": "metalcore:test_widget",
            "role": "item_model",
            "source": "assets/imports/test_widget_model.json",
            "resource": "metalcore:item/test_widget",
            "format": "json",
            "provenance": "test fixture",
            "license": "test",
            "version": "1",
            "scale": None,
            "pivot": None,
                "replace": False,
        })
        lang = self.output / "assets/metalcore/lang"
        lang.mkdir(parents=True, exist_ok=True)
        (lang / "en_us.json").write_text("{}", encoding="utf-8")
        (lang / "ru_ru.json").write_text("{}", encoding="utf-8")
        texture_source = self.root / "assets/imports/test_widget.png"
        texture_source.parent.mkdir(parents=True, exist_ok=True)
        Image.new("RGBA", (16, 16), (120, 130, 140, 255)).save(texture_source)
        block_texture = self.root / "assets/imports/test_block.png"
        Image.new("RGBA", (16, 16), (90, 100, 110, 255)).save(block_texture)
        with self.assertRaisesRegex(ValueError, "references missing texture"):
            generate_catalog.gen_generic_content_resources({"content": content})

    def test_validates_imported_model_resource_identifiers(self):
        generate_catalog.validate_minecraft_model({
            "parent": "block/cube_all",
            "textures": {"all": "block/stone"},
        }, "valid_resources.json")

        invalid_models = [
            {"parent": "metalcore:block/../outside", "elements": []},
            {"textures": {"layer0": "metalcore:item/../outside"}, "elements": []},
        ]
        for model in invalid_models:
            with self.assertRaises(ValueError):
                generate_catalog.validate_minecraft_model(model, "invalid_resources.json")

    def test_validates_imported_model_overrides(self):
        valid_model = {
            "parent": "minecraft:item/generated",
            "overrides": [{
                "predicate": {"minecraft:custom_model_data": 1},
                "model": "minecraft:item/stone",
            }],
        }
        generate_catalog.validate_minecraft_model(valid_model, "valid_overrides.json")

        invalid_models = [
            {"parent": "minecraft:item/generated", "overrides": [{"predicate": [], "model": "minecraft:item/stone"}]},
            {"parent": "minecraft:item/generated", "overrides": [{"predicate": {"minecraft:pulling": True}, "model": "minecraft:item/stone"}]},
            {"parent": "minecraft:item/generated", "overrides": [{"predicate": {1: 1}, "model": "minecraft:item/stone"}]},
            {"parent": "minecraft:item/generated", "overrides": [{"predicate": {}, "model": ""}]},
        ]
        for model in invalid_models:
            with self.assertRaisesRegex(ValueError, "override"):
                generate_catalog.validate_minecraft_model(model, "invalid_overrides.json")

    def test_validates_imported_model_display_transforms(self):
        valid_model = {
            "parent": "minecraft:item/generated",
            "display": {
                "gui": {"rotation": [0, 0, 0], "translation": [0, 0, 0], "scale": [1, 1, 1]},
                "firstperson_righthand": {"rotation": [0, -90, 25]},
            },
        }
        generate_catalog.validate_minecraft_model(valid_model, "valid_display.json")

        invalid_models = [
            {"parent": "minecraft:item/generated", "display": {"gui": "bad"}},
            {"parent": "minecraft:item/generated", "display": {"gui": {"rotation": [0, 0]}}},
            {"parent": "minecraft:item/generated", "display": {"unknown_transform": {}}},
        ]
        for model in invalid_models:
            with self.assertRaisesRegex(ValueError, "display"):
                generate_catalog.validate_minecraft_model(model, "invalid_display.json")

    def test_validates_imported_model_element_rotation_angles(self):
        valid_model = {
            "elements": [{
                "from": [0, 0, 0],
                "to": [16, 16, 16],
                "rotation": {"origin": [8, 8, 8], "axis": "y", "angle": -22.5},
                "faces": {"north": {"texture": "minecraft:block/stone"}},
            }],
        }
        generate_catalog.validate_minecraft_model(valid_model, "valid_rotation.json")

        invalid_model = {
            "elements": [{
                "from": [0, 0, 0],
                "to": [16, 16, 16],
                "rotation": {"origin": [8, 8, 8], "axis": "y", "angle": 15},
                "faces": {"north": {"texture": "minecraft:block/stone"}},
            }],
        }
        with self.assertRaisesRegex(ValueError, "rotation angle must be -45, -22.5, 0, 22.5 or 45"):
            generate_catalog.validate_minecraft_model(invalid_model, "invalid_rotation.json")

    def test_validates_imported_model_texture_slots_and_aliases(self):
        valid_model = {
            "textures": {
                "all": "minecraft:block/stone",
                "side": "#all",
            },
            "elements": [{
                "from": [0, 0, 0],
                "to": [16, 16, 16],
                "faces": {"north": {"texture": "#side"}},
            }],
        }
        generate_catalog.validate_minecraft_model(valid_model, "valid_texture_slots.json")

        invalid_models = [
            {"textures": {"all": "#missing"}, "elements": []},
            {"textures": {"all": "#side", "side": "#all"}, "elements": []},
            {
                "textures": {"all": "minecraft:block/stone"},
                "elements": [{
                    "from": [0, 0, 0],
                    "to": [16, 16, 16],
                    "faces": {"north": {"texture": "#missing"}},
                }],
            },
        ]
        for model in invalid_models:
            with self.assertRaisesRegex(ValueError, "texture"):
                generate_catalog.validate_minecraft_model(model, "invalid_texture_slots.json")

    def test_validates_imported_model_render_flags(self):
        base_element = {
            "from": [0, 0, 0],
            "to": [16, 16, 16],
            "faces": {"north": {"texture": "minecraft:block/stone"}},
        }
        invalid_models = [
            {
                "elements": [{
                    **base_element,
                    "faces": {"north": {"texture": "minecraft:block/stone", "tintindex": "bad"}},
                }],
            },
            {
                "elements": [{**base_element, "shade": "true"}],
            },
            {
                "elements": [{
                    **base_element,
                    "rotation": {"origin": [8, 8, 8], "axis": "y", "angle": 22.5, "rescale": "true"},
                }],
            },
            {"ambientocclusion": "true", "elements": []},
            {"gui_light": "up", "elements": []},
        ]
        for model in invalid_models:
            with self.assertRaises(ValueError):
                generate_catalog.validate_minecraft_model(model, "invalid_render_flags.json")

    def test_validates_imported_model_element_bounds(self):
        valid_model = {
            "elements": [{
                "from": [-16, 0, 0],
                "to": [32, 16, 16],
                "faces": {"north": {"texture": "minecraft:block/stone"}},
            }],
        }
        generate_catalog.validate_minecraft_model(valid_model, "valid_bounds.json")

        invalid_models = [
            {
                "elements": [{
                    "from": [-17, 0, 0],
                    "to": [16, 16, 16],
                    "faces": {"north": {"texture": "minecraft:block/stone"}},
                }],
            },
            {
                "elements": [{
                    "from": [0, 0, 0],
                    "to": [33, 16, 16],
                    "faces": {"north": {"texture": "minecraft:block/stone"}},
                }],
            },
            {
                "elements": [{
                    "from": [8, 0, 0],
                    "to": [4, 16, 16],
                    "faces": {"north": {"texture": "minecraft:block/stone"}},
                }],
            },
        ]
        for model in invalid_models:
            with self.assertRaisesRegex(ValueError, "coordinates"):
                generate_catalog.validate_minecraft_model(model, "invalid_bounds.json")

    def test_rejects_imported_model_with_missing_metalcore_parent(self):
        content = self.content()
        content["items"][0]["model"]["kind"] = "custom"
        model_source = self.root / "assets/imports/test_widget_model.json"
        model_source.parent.mkdir(parents=True, exist_ok=True)
        model_source.write_text(json.dumps({
            "parent": "metalcore:block/missing_parent",
            "textures": {"layer0": "metalcore:item/test_widget"},
        }), encoding="utf-8")
        content["assets"].append({
            "id": "test_widget_model",
            "target": "metalcore:test_widget",
            "role": "item_model",
            "source": "assets/imports/test_widget_model.json",
            "resource": "metalcore:item/test_widget",
            "format": "json",
            "provenance": "test fixture",
            "license": "test",
            "version": "1",
            "scale": None,
            "pivot": None,
            "replace": False,
        })
        lang = self.output / "assets/metalcore/lang"
        lang.mkdir(parents=True, exist_ok=True)
        (lang / "en_us.json").write_text("{}", encoding="utf-8")
        (lang / "ru_ru.json").write_text("{}", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "references missing parent model"):
            generate_catalog.gen_generic_content_resources({"content": content})

    def test_rejects_imported_model_with_missing_metalcore_override(self):
        content = self.content()
        content["items"][0]["model"]["kind"] = "custom"
        model_source = self.root / "assets/imports/test_widget_model.json"
        model_source.parent.mkdir(parents=True, exist_ok=True)
        model_source.write_text(json.dumps({
            "parent": "minecraft:item/generated",
            "overrides": [{
                "predicate": {"minecraft:custom_model_data": 1},
                "model": "metalcore:item/missing_override_model",
            }],
        }), encoding="utf-8")
        content["assets"].append({
            "id": "test_widget_model",
            "target": "metalcore:test_widget",
            "role": "item_model",
            "source": "assets/imports/test_widget_model.json",
            "resource": "metalcore:item/test_widget",
            "format": "json",
            "provenance": "test fixture",
            "license": "test",
            "version": "1",
            "scale": None,
            "pivot": None,
            "replace": False,
        })
        lang = self.output / "assets/metalcore/lang"
        lang.mkdir(parents=True, exist_ok=True)
        (lang / "en_us.json").write_text("{}", encoding="utf-8")
        (lang / "ru_ru.json").write_text("{}", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "missing override model"):
            generate_catalog.gen_generic_content_resources({"content": content})

    def test_rejects_imported_model_parent_cycles(self):
        content = self.content()
        content["items"][0]["model"]["kind"] = "custom"
        model_source = self.root / "assets/imports/test_widget_model.json"
        model_source.parent.mkdir(parents=True, exist_ok=True)
        model_source.write_text(json.dumps({
            "parent": "metalcore:item/test_widget",
        }), encoding="utf-8")
        content["assets"].append({
            "id": "test_widget_model",
            "target": "metalcore:test_widget",
            "role": "item_model",
            "source": "assets/imports/test_widget_model.json",
            "resource": "metalcore:item/test_widget",
            "format": "json",
            "provenance": "test fixture",
            "license": "test",
            "version": "1",
            "scale": None,
            "pivot": None,
            "replace": False,
        })
        lang = self.output / "assets/metalcore/lang"
        lang.mkdir(parents=True, exist_ok=True)
        (lang / "en_us.json").write_text("{}", encoding="utf-8")
        (lang / "ru_ru.json").write_text("{}", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "model parent cycle"):
            generate_catalog.gen_generic_content_resources({"content": content})

    def test_refuses_to_overwrite_an_existing_legacy_item_model(self):
        model_path = self.output / "assets/metalcore/models/item/test_widget.json"
        model_path.parent.mkdir(parents=True, exist_ok=True)
        model_path.write_text('{"parent":"minecraft:item/generated"}', encoding="utf-8")
        lang = self.output / "assets/metalcore/lang"
        lang.mkdir(parents=True, exist_ok=True)
        (lang / "en_us.json").write_text("{}", encoding="utf-8")
        (lang / "ru_ru.json").write_text("{}", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "collides with existing Arcon item"):
            generate_catalog.gen_generic_content_resources({"content": self.content()})

    def test_material_profile_generates_full_chain_textures_recipes_and_ore_data(self):
        for name in (
            "ingot_16x16.png", "nugget_16x16.png", "raw_chunk_16x16.png",
            "ore_16x16.png", "crystal_16x16.png",
        ):
            path = generate_catalog.REF / name
            path.parent.mkdir(parents=True, exist_ok=True)
            Image.new("RGBA", (16, 16), (120, 130, 140, 255)).save(path)
        lang = self.output / "assets/metalcore/lang"
        lang.mkdir(parents=True, exist_ok=True)
        (lang / "en_us.json").write_text("{}", encoding="utf-8")
        (lang / "ru_ru.json").write_text("{}", encoding="utf-8")

        imported_texture = self.root / "assets/imports/testium_ingot.png"
        imported_texture.parent.mkdir(parents=True, exist_ok=True)
        Image.new("RGBA", (16, 16), (1, 2, 3, 255)).save(imported_texture)
        payload = {
            "schema_version": 1,
            "catalogue": "content",
            "materials": [{
                "id": "testium",
                "kind": "metal",
                "ru": "Тестиум",
                "en": "Testium",
                "color": "#91A7B8",
                "forms": ["ore", "raw_chunk", "ingot", "nugget", "storage_block", "dust", "plate"],
                "recipes": ["ore_smelting", "raw_chunk_smelting", "raw_chunk_blasting", "nugget_conversion", "storage_block_conversion", "dust", "plate"],
                "composition": None,
                "ore": {
                    "world": "overworld",
                    "attempts": 6,
                    "rarity": 2,
                    "tool_tier": "stone",
                    "hardness": 3.0,
                    "resistance": 3.0,
                },
                "plate_input_count": 6,
                "component_plate_count": 3,
            }],
            "items": [],
            "blocks": [],
            "recipes": [],
            "assets": [{
                "id": "testium_ingot_texture",
                "target": "metalcore:testium_ingot",
                "role": "texture",
                "source": "assets/imports/testium_ingot.png",
                "resource": "metalcore:item/testium_ingot",
                "format": "png",
                "provenance": "test fixture",
                "license": None,
                "version": None,
                "scale": None,
                "pivot": None,
                "replace": False,
            }],
        }
        compiled = content_pipeline.compile_content_catalogue(
            payload, world_definitions=generate_catalog.WORLD
        )
        data = {
            "metals": [], "mineral_dusts": [], "crystals": [], "alloys": [],
            "content": compiled,
        }
        generate_catalog.make_textures(data)
        generate_catalog.gen_generic_content_resources({"content": compiled})

        self.assertTrue((self.output / "assets/metalcore/textures/item/testium_ingot.png").is_file())
        self.assertTrue((self.output / "assets/metalcore/textures/item/testium_plate.png").is_file())
        self.assertTrue((self.output / "assets/metalcore/textures/block/testium_ore.png").is_file())
        with Image.open(self.output / "assets/metalcore/textures/item/testium_ingot.png") as imported:
            self.assertEqual(imported.getpixel((0, 0)), (1, 2, 3, 255))
        self.assertTrue((self.output / "assets/metalcore/models/item/testium_ingot.json").is_file())
        self.assertTrue((self.output / "assets/metalcore/models/block/testium_ore.json").is_file())
        self.assertTrue((self.output / "data/metalcore/recipes/testium_ore_smelting.json").is_file())
        self.assertTrue((self.output / "data/metalcore/recipes/testium_plate.json").is_file())
        self.assertTrue((self.output / "data/metalcore/worldgen/configured_feature/ore_testium.json").is_file())
        tool_tag = json.loads((self.output / "data/minecraft/tags/blocks/needs_stone_tool.json").read_text())
        self.assertIn("metalcore:testium_ore", tool_tag["values"])
        ore_loot = json.loads((self.output / "data/metalcore/loot_tables/blocks/testium_ore.json").read_text())
        entries = ore_loot["pools"][0]["entries"]
        silk_entry = next(entry for entry in entries if entry["name"] == "metalcore:testium_ore")
        normal_entry = next(entry for entry in entries if entry["name"] == "metalcore:raw_testium_chunk")
        self.assertEqual(silk_entry["conditions"][0]["condition"], "minecraft:match_tool")
        self.assertEqual(silk_entry["conditions"][0]["predicate"]["enchantments"][0]["enchantment"], "minecraft:silk_touch")
        self.assertEqual(normal_entry["conditions"][0]["condition"], "minecraft:inverted")

    def test_imported_texture_cannot_overwrite_existing_legacy_resource(self):
        source = self.root / "assets/imports/test_widget.png"
        source.parent.mkdir(parents=True, exist_ok=True)
        Image.new("RGBA", (16, 16), (1, 2, 3, 255)).save(source)
        lang = self.output / "assets/metalcore/lang"
        lang.mkdir(parents=True, exist_ok=True)
        (lang / "en_us.json").write_text("{}", encoding="utf-8")
        (lang / "ru_ru.json").write_text("{}", encoding="utf-8")
        payload = {
            "schema_version": 1,
            "catalogue": "content",
            "materials": [],
            "items": [self.content()["items"][0]],
            "blocks": [],
            "recipes": [],
            "assets": [{
                "id": "test_widget_texture",
                "target": "metalcore:test_widget",
                "role": "texture",
                "source": "assets/imports/test_widget.png",
                "resource": "metalcore:item/test_widget",
                "format": "png",
                "provenance": "test fixture",
                "license": None,
                "version": None,
                "scale": None,
                "pivot": None,
                "replace": False,
            }],
        }
        compiled = content_pipeline.compile_content_catalogue(payload)
        destination = self.output / "assets/metalcore/textures/item/test_widget.png"
        destination.parent.mkdir(parents=True, exist_ok=True)
        Image.new("RGBA", (16, 16), (9, 8, 7, 255)).save(destination)
        with self.assertRaisesRegex(ValueError, "collides with existing Arcon resource"):
            generate_catalog.gen_generic_content_resources({"content": compiled})
        with Image.open(destination) as preserved:
            self.assertEqual(preserved.getpixel((0, 0)), (9, 8, 7, 255))

    def test_generates_seven_thousand_forge_item_descriptors(self):
        items = [{
            "registry_id": f"metalcore:generated_item_{index:05d}",
            "creative_tab": "tools",
        } for index in range(14000)]
        blocks = [{
            "registry_id": f"metalcore:generated_block_{index:05d}",
            "creative_tab": "blocks",
            "hardness": 3.0,
            "resistance": 6.0,
            "sound": "metal",
            "tool_tier": "iron",
        } for index in range(7000)]
        generate_catalog.make_content_java({"content": {"items": items, "blocks": blocks}})
        generated = generate_catalog.CONTENT_JAVA.read_text(encoding="utf-8")
        self.assertEqual(generated.count('new Item("'), 14000)
        self.assertIn('new Item("generated_item_00000", "tools")', generated)
        self.assertIn('new Item("generated_item_13999", "tools")', generated)
        self.assertEqual(generated.count("private static void addItems"), 70)
        self.assertIn("addItems69", generated)
        self.assertEqual(generated.count('new Block("'), 7000)
        self.assertEqual(generated.count("private static void addBlocks"), 35)
        self.assertIn('new Block("generated_block_06999", "blocks", 3F, 6F, "metal", "iron")', generated)
        self.assertIn("addBlocks34", generated)
        self.assertIn("return List.copyOf(values);", generated)
        javac = shutil.which("javac")
        if javac is None:
            self.skipTest("JDK compiler is not available in this environment")
        classes = self.root / "classes"
        classes.mkdir()
        subprocess.run(
            [javac, "-d", str(classes), str(generate_catalog.CONTENT_JAVA)],
            check=True, capture_output=True, text=True,
        )
        self.assertTrue((classes / "com/metalcore/GeneratedContentCatalog.class").is_file())


    def test_display_name_edits_do_not_change_registry_ids_or_generated_resource_paths(self):
        content = self.content()

        snapshot_number = 0

        def generate_snapshot():
            nonlocal snapshot_number
            snapshot_number += 1
            # Each run gets a clean output directory. The generator intentionally
            # rejects registry IDs that already exist in its destination.
            snapshot_output = self.root / f"snapshot_{snapshot_number}"
            generate_catalog.OUT = snapshot_output
            generate_catalog.CONTENT_JAVA = snapshot_output / "GeneratedContentCatalog.java"
            for relative in ("assets/metalcore/lang/en_us.json", "assets/metalcore/lang/ru_ru.json"):
                path = snapshot_output / relative
                path.parent.mkdir(parents=True, exist_ok=True)
                if not path.exists():
                    path.write_text("{}", encoding="utf-8")
            for relative in ("assets/imports/test_widget.png", "assets/imports/test_block.png"):
                path = self.root / relative
                path.parent.mkdir(parents=True, exist_ok=True)
                if not path.exists():
                    Image.new("RGBA", (16, 16), (1, 2, 3, 255)).save(path)
            compiled = content_pipeline.compile_content_catalogue({
                "schema_version": 1,
                "catalogue": "content",
                "materials": [],
                **content,
            })
            generate_catalog.gen_generic_content_resources({"content": compiled})
            generate_catalog.make_content_java({"content": compiled})
            paths = sorted(
                str(path.relative_to(snapshot_output))
                for path in snapshot_output.rglob("*")
                if path.is_file()
            )
            java = generate_catalog.CONTENT_JAVA.read_text(encoding="utf-8")
            english = json.loads((snapshot_output / "assets/metalcore/lang/en_us.json").read_text(encoding="utf-8"))
            russian = json.loads((snapshot_output / "assets/metalcore/lang/ru_ru.json").read_text(encoding="utf-8"))
            recipes = {
                path.relative_to(snapshot_output).as_posix(): path.read_bytes()
                for path in snapshot_output.rglob("*.json")
                if path.relative_to(snapshot_output).as_posix().startswith("data/metalcore/recipes/")
            }
            return paths, java, english, russian, recipes

        first_paths, first_java, first_en, first_ru, first_recipes = generate_snapshot()
        content["items"][0]["ru"] = "Новое название предмета"
        content["items"][0]["en"] = "Renamed Test Widget"
        content["blocks"][0]["ru"] = "Новое название блока"
        content["blocks"][0]["en"] = "Renamed Test Block"
        second_paths, second_java, second_en, second_ru, second_recipes = generate_snapshot()

        self.assertEqual(second_paths, first_paths)
        self.assertEqual(second_java, first_java)
        self.assertEqual(second_recipes, first_recipes, "cosmetic renames must not alter recipe IDs or recipe data")
        self.assertNotEqual(second_en["item.metalcore.test_widget"], first_en["item.metalcore.test_widget"])
        self.assertNotEqual(second_ru["block.metalcore.test_block"], first_ru["block.metalcore.test_block"])
        self.assertEqual(second_en["item.metalcore.test_widget"], "Renamed Test Widget")
        self.assertEqual(second_ru["block.metalcore.test_block"], "Новое название блока")

    def test_asset_reference_edits_do_not_change_registry_ids_or_generated_java(self):
        content = self.content()

        def generate_snapshot(name, records):
            output = self.root / name
            java_path = output / "GeneratedContentCatalog.java"
            for relative in ("assets/metalcore/lang/en_us.json", "assets/metalcore/lang/ru_ru.json"):
                path = output / relative
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text("{}", encoding="utf-8")
            compiled = content_pipeline.compile_content_catalogue({
                "schema_version": 1,
                "catalogue": "content",
                "materials": [],
                **records,
            })
            generate_catalog.OUT = output
            generate_catalog.CONTENT_JAVA = java_path
            generate_catalog.gen_generic_content_resources({"content": compiled})
            generate_catalog.make_content_java({"content": compiled})
            item_model = json.loads((output / "assets/metalcore/models/item/test_widget.json").read_text())
            block_model = json.loads((output / "assets/metalcore/models/block/test_block.json").read_text())
            return {
                "java": java_path.read_text(encoding="utf-8"),
                "item_registry": compiled["items"][0]["registry_id"],
                "block_registry": compiled["blocks"][0]["registry_id"],
                "item_texture": item_model["textures"]["layer0"],
                "block_texture": block_model["textures"]["all"],
                "paths": {
                    path.relative_to(output).as_posix()
                    for path in output.rglob("*")
                    if path.is_file()
                },
                "recipes": {
                    path.relative_to(output).as_posix(): path.read_bytes()
                    for path in output.rglob("*.json")
                    if path.relative_to(output).as_posix().startswith("data/metalcore/recipes/")
                },
            }

        first = generate_snapshot("asset_snapshot_before", content)
        changed = self.content()
        changed["items"][0]["model"]["texture"] = "metalcore:item/test_widget_alt"
        changed["blocks"][0]["model"]["texture"] = "metalcore:block/test_block_alt"
        changed["assets"][0]["source"] = "assets/imports/test_widget_alt.png"
        changed["assets"][0]["resource"] = "metalcore:item/test_widget_alt"
        changed["assets"][1]["source"] = "assets/imports/test_block_alt.png"
        changed["assets"][1]["resource"] = "metalcore:block/test_block_alt"
        Image.new("RGBA", (16, 16), (90, 80, 70, 255)).save(self.root / "assets/imports/test_widget_alt.png")
        Image.new("RGBA", (16, 16), (60, 50, 40, 255)).save(self.root / "assets/imports/test_block_alt.png")
        second = generate_snapshot("asset_snapshot_after", changed)

        self.assertEqual(second["item_registry"], first["item_registry"])
        self.assertEqual(second["block_registry"], first["block_registry"])
        self.assertEqual(second["java"], first["java"])
        self.assertEqual(second["recipes"], first["recipes"], "asset changes must not alter recipe IDs or recipe data")
        self.assertNotEqual(second["item_texture"], first["item_texture"])
        self.assertNotEqual(second["block_texture"], first["block_texture"])
        self.assertIn("assets/metalcore/textures/item/test_widget_alt.png", second["paths"])
        self.assertIn("assets/metalcore/textures/block/test_block_alt.png", second["paths"])
        self.assertNotIn("assets/metalcore/textures/item/test_widget.png", second["paths"])
        self.assertNotIn("assets/metalcore/textures/block/test_block_surface.png", second["paths"])

    def test_generates_forge_descriptors_from_the_same_content_records(self):
        generate_catalog.make_content_java({"content": self.content()})
        generated = generate_catalog.CONTENT_JAVA.read_text(encoding="utf-8")
        self.assertIn('new Item("test_widget", "tools")', generated)
        self.assertIn('new Block("test_block", "blocks", 2F, 3F, "metal", null)', generated)


if __name__ == "__main__":
    unittest.main()
