import json
import sys
import tempfile
import time
import tracemalloc
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import content_pipeline
import material_pipeline


def document():
    return {
        "schema_version": 1,
        "catalogue": "content",
        "materials": [],
        "items": [{
            "id": "test_widget",
            "registry_id": "metalcore:test_widget",
            "ru": "Тестовый предмет",
            "en": "Test Widget",
            "creative_tab": "tools",
            "model": {"kind": "generated", "texture": "metalcore:item/test_widget"},
        }],
        "blocks": [],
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
        }],
        "assets": [{
            "id": "test_widget_texture",
            "target": "metalcore:test_widget",
            "role": "texture",
            "source": "assets/imports/test_widget.png",
            "resource": "metalcore:item/test_widget",
            "format": "png",
            "provenance": None,
            "license": None,
            "version": None,
            "scale": None,
            "pivot": None,
                "replace": False,
        }],
    }


class UnifiedContentPipelineTests(unittest.TestCase):
    def write_document(self, payload):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        path = Path(temporary.name) / "content.json"
        path.write_text(json.dumps(payload), encoding="utf-8")
        return path

    def test_loads_and_normalizes_a_complete_content_document(self):
        result = content_pipeline.load_content_catalogue(self.write_document(document()))
        self.assertEqual(result["items"][0]["id"], "test_widget")
        self.assertEqual(result["recipes"][0]["id"], "test_widget_recipe")

    def test_materials_field_can_be_omitted_or_empty(self):
        omitted_payload = document()
        del omitted_payload["materials"]
        empty_payload = document()
        empty_payload["materials"] = []

        omitted_result = content_pipeline.compile_content_catalogue(omitted_payload)
        empty_result = content_pipeline.compile_content_catalogue(empty_payload)

        self.assertEqual(omitted_result["materials"], [])
        self.assertEqual(omitted_result, empty_result)
        self.assertEqual(omitted_result["items"][0]["registry_id"], "metalcore:test_widget")

    def test_materials_field_rejects_non_array_values(self):
        payload = document()
        payload["materials"] = None
        with self.assertRaisesRegex(ValueError, "materials must be an array"):
            content_pipeline.compile_content_catalogue(payload)

    def test_generic_registry_entries_cannot_claim_vanilla_namespace(self):
        payload = document()
        payload["items"][0]["registry_id"] = "minecraft:paper"
        with self.assertRaisesRegex(ValueError, "must use the metalcore namespace"):
            content_pipeline.compile_content_catalogue(payload)

    def test_generic_item_and_block_ids_cannot_collide_with_legacy_registry(self):
        item_payload = document()
        with self.assertRaisesRegex(ValueError, "collides with existing Arcon content"):
            content_pipeline.compile_content_catalogue(
                item_payload, known_item_ids={"metalcore:test_widget"}
            )
        block_payload = document()
        block_payload["blocks"] = [{
            "id": "test_block",
            "registry_id": "metalcore:coal_generator",
            "ru": "Тестовый блок",
            "en": "Test Block",
            "creative_tab": "blocks",
            "hardness": 3.0,
            "resistance": 6.0,
            "sound": "metal",
            "tool_tier": "iron",
            "model": {"kind": "cube_all", "texture": "minecraft:block/iron_block"},
        }]
        with self.assertRaisesRegex(ValueError, "collides with existing Arcon content"):
            content_pipeline.compile_content_catalogue(
                block_payload, known_block_ids={"metalcore:coal_generator"}
            )

    def test_rejects_duplicate_forge_registry_ids_across_content_kinds(self):
        payload = document()
        payload["blocks"] = [{
            "id": "test_block",
            "registry_id": "metalcore:test_widget",
            "ru": "Тестовый блок",
            "en": "Test Block",
            "creative_tab": "blocks",
            "hardness": 2.0,
            "resistance": 3.0,
            "sound": "metal",
            "tool_tier": None,
            "model": {"kind": "cube_all", "texture": "metalcore:block/test_block"},
        }]
        with self.assertRaisesRegex(ValueError, "duplicate.*registry"):
            content_pipeline.compile_content_catalogue(payload)

    def test_rejects_unresolved_recipe_output(self):
        payload = document()
        payload["recipes"][0]["output"] = "metalcore:missing_item"
        with self.assertRaisesRegex(ValueError, "unknown recipe output"):
            content_pipeline.compile_content_catalogue(payload)

    def test_rejects_unresolved_recipe_input(self):
        payload = document()
        payload["recipes"][0]["ingredients"] = ["metalcore:missing_component"]
        payload["recipes"][0]["key"] = {"I": "metalcore:missing_component"}
        with self.assertRaisesRegex(ValueError, "unknown recipe ingredient"):
            content_pipeline.compile_content_catalogue(payload)

    def test_reordering_records_does_not_change_compiled_output(self):
        payload = document()
        payload["items"].append({
            "id": "another_widget",
            "registry_id": "metalcore:another_widget",
            "ru": "Другой предмет",
            "en": "Another Widget",
            "creative_tab": "tools",
            "model": {"kind": "generated", "texture": "metalcore:item/another_widget"},
        })
        payload["assets"].append({
            "id": "another_widget_texture",
            "target": "metalcore:another_widget",
            "role": "texture",
            "source": "assets/imports/another_widget.png",
            "resource": "metalcore:item/another_widget",
            "format": "png",
            "provenance": None,
            "license": None,
            "version": None,
            "scale": None,
            "pivot": None,
                "replace": False,
        })
        first = content_pipeline.compile_content_catalogue(payload)
        payload["items"].reverse()
        second = content_pipeline.compile_content_catalogue(payload)
        self.assertEqual(first, second)

    def test_registered_processor_uses_the_same_validation_and_registration_contract(self):
        def sample_processor(payload, context):
            return {
                "items": [{
                    "id": "processor_item",
                    "registry_id": "metalcore:processor_item",
                    "ru": "Предмет процессора",
                    "en": "Processor Item",
                    "creative_tab": "tools",
                    "model": {"kind": "generated", "texture": "minecraft:item/paper"},
                }],
                "blocks": [],
                "recipes": [],
                "assets": [],
                "materials": [],
                "worldgen": [],
            }
        content_pipeline.register_content_processor("test_processor", sample_processor)
        try:
            result = content_pipeline.compile_content_catalogue(document())
        finally:
            content_pipeline.unregister_content_processor("test_processor")
        self.assertIn("metalcore:processor_item", {item["registry_id"] for item in result["items"]})

    def test_non_material_processors_cannot_bypass_material_validation(self):
        def bypass_processor(payload, context):
            return {
                "items": [], "blocks": [], "recipes": [], "assets": [],
                "materials": [{"id": "unvalidated"}],
                "worldgen": [],
            }
        content_pipeline.register_content_processor("bypass_material_test", bypass_processor)
        try:
            with self.assertRaisesRegex(ValueError, "cannot bypass the material-family validator"):
                content_pipeline.compile_content_catalogue(document())
        finally:
            content_pipeline.unregister_content_processor("bypass_material_test")

    def test_registered_processor_worldgen_must_resolve_block_and_drop_ids(self):
        def broken_worldgen_processor(payload, context):
            return {
                "items": [], "blocks": [], "recipes": [], "assets": [], "materials": [],
                "worldgen": [{
                    "id": "missing_ore",
                    "block_id": "metalcore:missing_ore",
                    "drop_id": "metalcore:missing_chunk",
                    "world": "overworld",
                    "attempts": 1,
                    "rarity": 1,
                    "tool_tier": "stone",
                    "hardness": 3.0,
                    "resistance": 3.0,
                }],
            }
        content_pipeline.register_content_processor("broken_worldgen_test", broken_worldgen_processor)
        try:
            with self.assertRaisesRegex(ValueError, "unknown ore block reference"):
                content_pipeline.compile_content_catalogue(document())
        finally:
            content_pipeline.unregister_content_processor("broken_worldgen_test")

    def test_registered_processor_rejects_duplicate_worldgen_ids(self):
        record = {
            "id": "duplicate_ore",
            "block_id": "metalcore:tin_ore",
            "drop_id": "metalcore:raw_tin_chunk",
            "world": "overworld",
            "attempts": 1,
            "rarity": 1,
            "tool_tier": "stone",
            "hardness": 3.0,
            "resistance": 3.0,
        }
        def duplicate_worldgen_processor(payload, context):
            first = dict(record)
            second = dict(record, block_id="metalcore:zinc_ore")
            return {
                "items": [], "blocks": [], "recipes": [], "assets": [], "materials": [],
                "worldgen": [first, second],
            }
        content_pipeline.register_content_processor("duplicate_worldgen_test", duplicate_worldgen_processor)
        try:
            with self.assertRaisesRegex(ValueError, "duplicate worldgen id"):
                content_pipeline.compile_content_catalogue(
                    document(),
                    known_item_ids={"metalcore:raw_tin_chunk"},
                    known_block_ids={"metalcore:tin_ore", "metalcore:zinc_ore"},
                )
        finally:
            content_pipeline.unregister_content_processor("duplicate_worldgen_test")

    def test_rejects_repository_path_traversal_in_assets(self):
        payload = document()
        payload["assets"][0]["source"] = "../outside.png"
        with self.assertRaisesRegex(ValueError, "repository-relative"):
            content_pipeline.compile_content_catalogue(payload)

    def test_custom_model_requires_exact_registered_model_asset(self):
        payload = document()
        payload["items"][0]["model"]["kind"] = "custom"
        with self.assertRaisesRegex(ValueError, "custom model requires one item_model asset"):
            content_pipeline.compile_content_catalogue(payload)

    def test_shapeless_recipe_rejects_more_than_nine_ingredients(self):
        payload = document()
        recipe = payload["recipes"][0]
        recipe["type"] = "shapeless"
        recipe["pattern"] = None
        recipe["key"] = None
        recipe["ingredients"] = ["minecraft:iron_ingot"] * 10
        with self.assertRaisesRegex(ValueError, "shapeless crafting recipes support at most 9"):
            content_pipeline.compile_content_catalogue(payload)

    def test_cooking_recipe_rejects_multiple_output_items(self):
        payload = document()
        recipe = payload["recipes"][0]
        recipe["type"] = "smelting"
        recipe["pattern"] = None
        recipe["key"] = None
        recipe["experience"] = 0.7
        recipe["cookingtime"] = 200
        recipe["count"] = 2
        with self.assertRaisesRegex(ValueError, "exactly one output item"):
            content_pipeline.compile_content_catalogue(payload)

    def test_press_recipe_rejects_more_than_nine_serialized_ingredient_entries(self):
        payload = document()
        recipe = payload["recipes"][0]
        recipe["type"] = "press"
        recipe["ingredients"] = ["minecraft:iron_ingot"] * 10
        with self.assertRaisesRegex(ValueError, "at most 9 ingredient entries"):
            content_pipeline.compile_content_catalogue(payload)

    def test_rejects_duplicate_recipe_registry_ids(self):
        payload = document()
        duplicate = dict(payload["recipes"][0])
        duplicate["id"] = "another_recipe_alias"
        payload["recipes"].append(duplicate)
        with self.assertRaisesRegex(ValueError, "duplicate recipe registry"):
            content_pipeline.compile_content_catalogue(payload)

    def test_rejects_resource_path_traversal(self):
        payload = document()
        payload["items"][0]["model"]["texture"] = "metalcore:item/../paper"
        with self.assertRaisesRegex(ValueError, "invalid path segment"):
            content_pipeline.compile_content_catalogue(payload)

    def test_material_profile_expands_full_metal_chain_and_worldgen(self):
        payload = document()
        payload["materials"] = [{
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
        }]
        result = content_pipeline.compile_content_catalogue(
            payload, world_definitions={"overworld": {}}
        )
        item_ids = {entry["registry_id"] for entry in result["items"]}
        block_ids = {entry["registry_id"] for entry in result["blocks"]}
        recipe_ids = {entry["registry_id"] for entry in result["recipes"]}
        self.assertTrue({
            "metalcore:raw_testium_chunk", "metalcore:testium_ingot",
            "metalcore:testium_nugget", "metalcore:testium_dust",
            "metalcore:testium_plate",
        }.issubset(item_ids))
        self.assertTrue({"metalcore:testium_ore", "metalcore:testium_block"}.issubset(block_ids))
        self.assertTrue({
            "metalcore:testium_ore_smelting", "metalcore:testium_raw_chunk_smelting",
            "metalcore:testium_raw_chunk_blasting", "metalcore:testium_plate",
            "metalcore:testium_ingots_to_block", "metalcore:testium_block_to_ingots",
        }.issubset(recipe_ids))
        self.assertEqual(result["worldgen"][0]["block_id"], "metalcore:testium_ore")
        self.assertEqual(result["worldgen"][0]["drop_id"], "metalcore:raw_testium_chunk")

    def test_material_forms_can_be_added_without_generating_recipes(self):
        payload = document()
        payload["materials"] = [{
            "id": "decorative_metal",
            "kind": "metal",
            "ru": "Декоративный металл",
            "en": "Decorative Metal",
            "color": "#778899",
            "forms": ["ingot", "plate"],
            "recipes": [],
            "composition": None,
            "ore": None,
            "plate_input_count": 6,
            "component_plate_count": 3,
        }]
        result = content_pipeline.compile_content_catalogue(payload)
        generated = [item["registry_id"] for item in result["items"]]
        self.assertIn("metalcore:decorative_metal_ingot", generated)
        self.assertIn("metalcore:decorative_metal_plate", generated)
        self.assertFalse(any(recipe["id"].startswith("decorative_metal_") for recipe in result["recipes"]))

    def test_alloy_press_capacity_uses_ratio_normalized_composition(self):
        payload = document()
        payload["materials"] = [{
            "id": None,
            "kind": "alloy",
            "ru": "Нормализованный сплав",
            "en": "Normalized Alloy",
            "color": "#A0B0C0",
            "forms": ["alloy"],
            "recipes": ["alloy"],
            "composition": [
                {"kind": "metal", "id": "tin", "parts": 2},
                {"kind": "metal", "id": "zinc", "parts": 2},
            ],
            "ore": None,
            "plate_input_count": 1,
            "component_plate_count": 3,
        }]
        result = content_pipeline.compile_content_catalogue(
            payload,
            known_metal_ids={"tin", "zinc"},
            known_item_ids={"metalcore:tin_plate", "metalcore:zinc_plate"},
            known_material_names={
                ("metal", "tin"): ("Олово", "Tin"),
                ("metal", "zinc"): ("Цинк", "Zinc"),
            },
            known_material_colors={
                ("metal", "tin"): "#A0A0A0",
                ("metal", "zinc"): "#B0B0B0",
            },
        )
        recipe = next(recipe for recipe in result["recipes"] if recipe["type"] == "press")
        self.assertEqual(len(recipe["ingredients"]), 6)
        self.assertEqual(recipe["ingredients"].count("metalcore:tin_plate"), 3)
        self.assertEqual(recipe["ingredients"].count("metalcore:zinc_plate"), 3)

    def test_alloy_profile_expands_component_press_recipe(self):
        payload = document()
        payload["materials"] = [{
            "id": "test_alloy",
            "kind": "alloy",
            "ru": "Тестовый сплав",
            "en": "Test Alloy",
            "color": "#A0B0C0",
            "forms": ["alloy", "alloy_plate"],
            "recipes": ["alloy", "alloy_plate"],
            "composition": [
                {"kind": "metal", "id": "tin", "parts": 2},
                {"kind": "metal", "id": "zinc", "parts": 1},
            ],
            "ore": None,
            "plate_input_count": 6,
            "component_plate_count": 3,
        }]
        result = content_pipeline.compile_content_catalogue(
            payload, known_metal_ids={"tin", "zinc"},
            known_item_ids={"metalcore:tin_plate", "metalcore:zinc_plate"},
        )
        alloy_recipe = next(recipe for recipe in result["recipes"] if recipe["id"] == "test_alloy_alloy")
        plate_recipe = next(recipe for recipe in result["recipes"] if recipe["id"] == "test_alloy_alloy_plate")
        self.assertEqual(len(alloy_recipe["ingredients"]), 9)
        self.assertEqual(alloy_recipe["ingredients"].count("metalcore:tin_plate"), 6)
        self.assertEqual(alloy_recipe["ingredients"].count("metalcore:zinc_plate"), 3)
        self.assertEqual(plate_recipe["ingredients"], ["metalcore:test_alloy_alloy"])

    def test_stable_alloy_id_rejects_malformed_component_shapes(self):
        with self.assertRaisesRegex(ValueError, "must contain kind, id and parts"):
            material_pipeline.stable_alloy_id([["metal"]])
        with self.assertRaisesRegex(ValueError, "kind must be metal or alloy"):
            material_pipeline.stable_alloy_id([{"kind": [], "id": "tin", "parts": 1}])

    def test_optimized_stable_alloy_id_matches_canonical_json_encoding(self):
        import hashlib
        composition = material_pipeline.canonical_composition([
            {"kind": "metal", "id": "tin", "parts": 2},
            {"kind": "metal", "id": "zinc", "parts": 1},
        ])
        encoded = json.dumps(composition, ensure_ascii=True, separators=(",", ":")).encode("utf-8")
        expected = "alloy_" + hashlib.sha256(encoded).hexdigest()[:16]
        self.assertEqual(material_pipeline._stable_alloy_id_from_canonical(composition), expected)

    def test_alloy_id_name_and_color_are_derived_from_composition(self):
        payload = document()
        payload["materials"] = [{
            "id": None,
            "kind": "alloy",
            "ru": None,
            "en": None,
            "color": None,
            "forms": ["alloy", "alloy_plate"],
            "recipes": ["alloy", "alloy_plate"],
            "composition": [
                {"kind": "metal", "id": "tin", "parts": 2},
                {"kind": "metal", "id": "zinc", "parts": 1},
            ],
            "ore": None,
            "plate_input_count": 6,
            "component_plate_count": 3,
        }]
        names = {("metal", "tin"): ("Олово", "Tin"), ("metal", "zinc"): ("Цинк", "Zinc")}
        colors = {("metal", "tin"): "#AABBCC", ("metal", "zinc"): "#112233"}
        first = content_pipeline.compile_content_catalogue(
            payload, known_metal_ids={"tin", "zinc"},
            known_item_ids={"metalcore:tin_plate", "metalcore:zinc_plate"},
            known_material_names=names, known_material_colors=colors,
        )
        expected_id = material_pipeline.stable_alloy_id(payload["materials"][0]["composition"])
        scaled_composition = [dict(component, parts=component["parts"] * 2)
                              for component in payload["materials"][0]["composition"]]
        self.assertEqual(expected_id, material_pipeline.stable_alloy_id(scaled_composition))
        generated = first["materials"][0]
        self.assertEqual(generated["id"], expected_id)
        self.assertEqual(generated["ru"], "Сплав Олово + Цинк")
        self.assertEqual(generated["en"], "Tin + Zinc Alloy")
        self.assertEqual(generated["color"], "#778899")
        payload["materials"][0]["composition"].reverse()
        second = content_pipeline.compile_content_catalogue(
            payload, known_metal_ids={"tin", "zinc"},
            known_item_ids={"metalcore:tin_plate", "metalcore:zinc_plate"},
            known_material_names=names, known_material_colors=colors,
        )
        self.assertEqual(first, second)

    def test_rejects_duplicate_composition_already_present_in_legacy_alloys(self):
        payload = document()
        payload["materials"] = [{
            "id": None,
            "kind": "alloy",
            "ru": "Повторный сплав",
            "en": "Duplicate Alloy",
            "color": "#778899",
            "forms": ["alloy"],
            "recipes": [],
            "composition": [
                {"kind": "metal", "id": "tin", "parts": 2},
                {"kind": "metal", "id": "zinc", "parts": 1},
            ],
            "ore": None,
            "plate_input_count": 6,
            "component_plate_count": 3,
        }]
        legacy_compositions = [(("metal", "tin", 2), ("metal", "zinc", 1))] 
        payload["materials"][0]["composition"][0]["parts"] = 4
        payload["materials"][0]["composition"][1]["parts"] = 2
        with self.assertRaisesRegex(ValueError, "duplicate alloy composition"):
            content_pipeline.load_content_catalogue(
                self.write_document(payload), known_metal_ids={"tin", "zinc"},
                known_alloy_compositions=legacy_compositions,
            )

    def test_rejects_cyclic_alloy_dependencies(self):
        payload = document()
        base = {
            "kind": "alloy", "ru": "Сплав", "en": "Alloy", "color": "#A0B0C0",
            "forms": ["alloy", "alloy_plate"], "recipes": ["alloy"], "ore": None,
            "plate_input_count": 6, "component_plate_count": 3,
        }
        first = dict(base, id="alloy_a", composition=[{"kind": "alloy", "id": "alloy_b", "parts": 1},
                                                        {"kind": "metal", "id": "tin", "parts": 1}])
        second = dict(base, id="alloy_b", composition=[{"kind": "alloy", "id": "alloy_a", "parts": 1},
                                                         {"kind": "metal", "id": "zinc", "parts": 1}])
        payload["materials"] = [first, second]
        with self.assertRaisesRegex(ValueError, "cyclic alloy composition"):
            content_pipeline.compile_content_catalogue(payload, known_metal_ids={"tin", "zinc"})

    def test_alloy_can_use_the_same_optional_base_material_chain(self):
        payload = document()
        payload["materials"] = [{
            "id": "test_alloy",
            "kind": "alloy",
            "ru": "Тестовый сплав",
            "en": "Test Alloy",
            "color": "#A0B0C0",
            "forms": ["ore", "raw_chunk", "alloy", "nugget", "storage_block", "dust", "plate"],
            "recipes": [
                "ore_smelting", "raw_chunk_smelting", "raw_chunk_blasting",
                "nugget_conversion", "storage_block_conversion", "dust", "plate",
            ],
            "composition": [
                {"kind": "metal", "id": "tin", "parts": 1},
                {"kind": "metal", "id": "zinc", "parts": 1},
            ],
            "ore": {
                "world": "overworld",
                "attempts": 1,
                "rarity": 1,
                "tool_tier": "stone",
                "hardness": 3.0,
                "resistance": 3.0,
            },
            "plate_input_count": 2,
            "component_plate_count": 1,
        }]
        result = content_pipeline.compile_content_catalogue(
            payload,
            known_metal_ids={"tin", "zinc"},
            known_material_names={
                ("metal", "tin"): ("Олово", "Tin"),
                ("metal", "zinc"): ("Цинк", "Zinc"),
            },
            known_material_colors={
                ("metal", "tin"): "#A0A0A0",
                ("metal", "zinc"): "#B0B0B0",
            },
            world_definitions={"overworld": ("minecraft:is_overworld", "minecraft:stone_ore_replaceables", -64, 64)},
        )
        recipe_by_id = {recipe["id"]: recipe for recipe in result["recipes"]}
        primary = "metalcore:test_alloy_alloy"
        self.assertEqual(recipe_by_id["test_alloy_ore_smelting"]["output"], primary)
        self.assertEqual(recipe_by_id["test_alloy_raw_chunk_smelting"]["output"], primary)
        self.assertEqual(recipe_by_id["test_alloy_raw_chunk_blasting"]["output"], primary)
        self.assertEqual(recipe_by_id["test_alloy_dust"]["ingredients"], [primary])
        self.assertEqual(recipe_by_id["test_alloy_plate"]["ingredients"], [primary, primary])
        alloys_to_block = recipe_by_id["test_alloy_alloys_to_block"]
        self.assertEqual(alloys_to_block["ingredients"], [primary])
        self.assertEqual(alloys_to_block["pattern"], ["III", "III", "III"])
        self.assertEqual(alloys_to_block["key"], {"I": primary})
        self.assertEqual(alloys_to_block["output"], "metalcore:test_alloy_block")
        self.assertEqual(alloys_to_block["count"], 1)
        self.assertEqual(
            recipe_by_id["test_alloy_block_to_alloys"]["ingredients"],
            ["metalcore:test_alloy_block"],
        )
        self.assertEqual(
            recipe_by_id["test_alloy_block_to_alloys"]["output"],
            primary,
        )
        self.assertEqual(recipe_by_id["test_alloy_block_to_alloys"]["count"], 9)
        self.assertEqual(result["worldgen"][0]["drop_id"], "metalcore:raw_test_alloy_chunk")

    def test_alloy_without_recipe_does_not_require_component_plate_forms(self):
        payload = document()
        payload["materials"] = [
            {
                "id": "testium",
                "kind": "metal",
                "ru": "Тестиум",
                "en": "Testium",
                "color": "#91A7B8",
                "forms": ["ingot"],
                "recipes": [],
                "composition": None,
                "ore": None,
                "plate_input_count": 1,
                "component_plate_count": 1,
            },
            {
                "id": "testite",
                "kind": "metal",
                "ru": "Тестит",
                "en": "Testite",
                "color": "#A0B0C0",
                "forms": ["ingot"],
                "recipes": [],
                "composition": None,
                "ore": None,
                "plate_input_count": 1,
                "component_plate_count": 1,
            },
            {
                "id": "testium_testite_alloy",
                "kind": "alloy",
                "ru": "Тестиум-тестит",
                "en": "Testium-Testite",
                "color": "#98ACBC",
                "forms": ["alloy"],
                "recipes": [],
                "composition": [
                    {"kind": "metal", "id": "testium", "parts": 1},
                    {"kind": "metal", "id": "testite", "parts": 1},
                ],
                "ore": None,
                "plate_input_count": 1,
                "component_plate_count": 1,
            },
        ]
        result = content_pipeline.compile_content_catalogue(payload)
        self.assertIn("metalcore:testium_testite_alloy_alloy", {item["registry_id"] for item in result["items"]})
        self.assertEqual(len(result["recipes"]), 1)

        payload["materials"][2]["recipes"] = ["alloy"]
        with self.assertRaisesRegex(ValueError, "has no plate form required by the alloy recipe"):
            content_pipeline.compile_content_catalogue(payload)

    def test_rejects_generated_alloy_press_recipe_beyond_serializer_limit_before_expansion(self):
        payload = document()
        payload["materials"] = [{
            "id": "test_alloy",
            "kind": "alloy",
            "ru": "Тестовый сплав",
            "en": "Test Alloy",
            "color": "#A0B0C0",
            "forms": ["alloy", "alloy_plate"],
            "recipes": ["alloy"],
            "composition": [
                {"kind": "metal", "id": "tin", "parts": 3},
                {"kind": "metal", "id": "zinc", "parts": 1},
            ],
            "ore": None,
            "plate_input_count": 6,
            "component_plate_count": 3,
        }]
        with self.assertRaisesRegex(ValueError, "current press serializer supports at most 9"):
            content_pipeline.compile_content_catalogue(
                payload,
                known_metal_ids={"tin", "zinc"},
                known_item_ids={"metalcore:tin_plate", "metalcore:zinc_plate"},
                known_material_names={
                    ("metal", "tin"): ("Олово", "Tin"),
                    ("metal", "zinc"): ("Цинк", "Zinc"),
                },
                known_material_colors={
                    ("metal", "tin"): "#A0A0A0",
                    ("metal", "zinc"): "#B0B0B0",
                },
            )

    def test_rejects_plate_press_recipe_beyond_serializer_limit_before_expansion(self):
        payload = document()
        payload["materials"] = [{
            "id": "testium",
            "kind": "metal",
            "ru": "Тестиум",
            "en": "Testium",
            "color": "#91A7B8",
            "forms": ["ingot", "plate"],
            "recipes": ["plate"],
            "composition": None,
            "ore": None,
            "plate_input_count": 10,
            "component_plate_count": 1,
        }]
        with self.assertRaisesRegex(ValueError, "plate press recipes support at most 9"):
            content_pipeline.compile_content_catalogue(payload)

    def test_resolves_alloy_dependency_chains_deeper_than_python_recursion_limit(self):
        payload = document()
        payload["items"] = []
        payload["blocks"] = []
        payload["recipes"] = []
        payload["assets"] = []
        materials = []
        for index in range(1200):
            composition = [
                {"kind": "metal", "id": "tin", "parts": 1},
                {"kind": "metal", "id": "zinc", "parts": 1},
            ] if index == 0 else [
                {"kind": "alloy", "id": f"alloy_{index - 1:04d}", "parts": 1},
                {"kind": "metal", "id": "tin", "parts": 1},
            ]
            materials.append({
                "id": f"alloy_{index:04d}",
                "kind": "alloy",
                "ru": None,
                "en": None,
                "color": None,
                "forms": ["alloy"],
                "recipes": [],
                "composition": composition,
                "ore": None,
                "plate_input_count": 1,
                "component_plate_count": 1,
            })
        payload["materials"] = materials
        result = content_pipeline.compile_content_catalogue(
            payload,
            known_metal_ids={"tin", "zinc"},
            known_material_names={
                ("metal", "tin"): ("Олово", "Tin"),
                ("metal", "zinc"): ("Цинк", "Zinc"),
            },
            known_material_colors={
                ("metal", "tin"): "#A0A0A0",
                ("metal", "zinc"): "#B0B0B0",
            },
        )
        self.assertEqual(len(result["materials"]), 1200)
        self.assertTrue(result["materials"][-1]["ru"].startswith("Сплав "))
        self.assertLessEqual(len(result["materials"][-1]["ru"]), 120)
        self.assertLessEqual(len(result["materials"][-1]["en"]), 120)

    def test_processes_seven_thousand_alloys_deterministically(self):
        from itertools import combinations

        payload = document()
        payload["items"] = []
        payload["blocks"] = []
        payload["recipes"] = []
        payload["assets"] = []
        metal_ids = {f"metal_{index:03d}" for index in range(100)}
        pairs = list(combinations(sorted(metal_ids), 2))
        materials = []
        for index in range(7000):
            first, second = pairs[index // 2]
            first_parts = 1 if index % 2 == 0 else 2
            materials.append({
                "id": None,
                "kind": "alloy",
                "ru": None,
                "en": None,
                "color": None,
                "forms": ["alloy", "alloy_plate"],
                "recipes": ["alloy", "alloy_plate"],
                "composition": [
                    {"kind": "metal", "id": first, "parts": first_parts},
                    {"kind": "metal", "id": second, "parts": 1},
                ],
                "ore": None,
                "plate_input_count": 6,
                "component_plate_count": 3,
            })
        payload["materials"] = materials
        known_item_ids = {"metalcore:" + ident + "_plate" for ident in metal_ids}
        known_material_names = {("metal", ident): (ident, ident) for ident in metal_ids}
        known_material_colors = {("metal", ident): "#91A7B8" for ident in metal_ids}
        tracemalloc.start()
        started = time.perf_counter()
        result = content_pipeline.compile_content_catalogue(
            payload, known_metal_ids=metal_ids, known_item_ids=known_item_ids,
            known_material_names=known_material_names,
            known_material_colors=known_material_colors,
        )
        elapsed = time.perf_counter() - started
        _, peak_memory = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        print(f"7000 alloy chains: {elapsed:.3f}s, peak traced memory {peak_memory / (1024 * 1024):.2f} MiB")
        self.assertLess(elapsed, 10.0)
        self.assertLess(peak_memory, 128 * 1024 * 1024)
        self.assertEqual(len(result["materials"]), 7000)
        self.assertEqual(len(result["items"]), 14000)
        self.assertEqual(len(result["recipes"]), 14000)
        self.assertTrue(all(entry["id"].startswith("alloy_") for entry in result["materials"]))
        self.assertTrue(all(entry["ru"].startswith("Сплав ") for entry in result["materials"]))
        self.assertTrue(all(entry["color"] == "#91A7B8" for entry in result["materials"]))
        first_output = json.dumps(result, ensure_ascii=False, sort_keys=True)
        del result
        payload["materials"].reverse()
        reordered = content_pipeline.compile_content_catalogue(
            payload, known_metal_ids=metal_ids, known_item_ids=known_item_ids,
            known_material_names=known_material_names,
            known_material_colors=known_material_colors,
        )
        self.assertEqual(first_output, json.dumps(reordered, ensure_ascii=False, sort_keys=True))



if __name__ == "__main__":
    unittest.main()
