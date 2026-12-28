import json
import sys
import tempfile
import time
import tracemalloc
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import content_pipeline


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
        })
        first = content_pipeline.compile_content_catalogue(payload)
        payload["items"].reverse()
        second = content_pipeline.compile_content_catalogue(payload)
        self.assertEqual(first, second)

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

    def test_processes_large_synthetic_catalogue_deterministically(self):
        payload = document()
        payload["recipes"] = []
        payload["assets"] = []
        payload["items"] = [{
            "id": f"generated_{index:05d}",
            "registry_id": f"metalcore:generated_{index:05d}",
            "ru": f"Предмет {index}",
            "en": f"Item {index}",
            "creative_tab": "tools",
            "model": {"kind": "generated", "texture": "minecraft:item/paper"},
        } for index in range(7000)]
        tracemalloc.start()
        started = time.perf_counter()
        result = content_pipeline.compile_content_catalogue(payload)
        elapsed = time.perf_counter() - started
        _, peak_memory = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        print(f"7000 content records: {elapsed:.3f}s, peak traced memory {peak_memory / (1024 * 1024):.2f} MiB")
        self.assertLess(elapsed, 10.0)
        self.assertLess(peak_memory, 64 * 1024 * 1024)
        self.assertEqual(len(result["items"]), 7000)
        self.assertEqual(result["items"][0]["id"], "generated_00000")
        self.assertEqual(result["items"][-1]["id"], "generated_06999")


if __name__ == "__main__":
    unittest.main()
