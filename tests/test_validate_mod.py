import json
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from validate_mod import AK47_DISPLAY_EXPECTATIONS, CREATIVE_TAB_IDS, expected_texture_size, validate, validate_ak47_display, validate_alloy_catalogue_counts, validate_localizations, validate_press_recipe_catalogue, validate_recipe_sets, validate_metal_crafting_table_recipe


class ValidateModTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.jar = Path(self.temp.name) / "Arcon-0.5.2.jar"

    def tearDown(self):
        self.temp.cleanup()

    def write_zip(self, entries):
        with zipfile.ZipFile(self.jar, "w") as archive:
            for name, value in entries.items():
                archive.writestr(name, value)

    def test_missing_jar_is_reported(self):
        errors = validate(self.jar)
        self.assertTrue(any("JAR not found" in error for error in errors))

    def test_duplicate_zip_entries_are_reported(self):
        with zipfile.ZipFile(self.jar, "w") as archive:
            archive.writestr("duplicate.txt", "first")
            archive.writestr("duplicate.txt", "second")
        errors = validate(self.jar)
        self.assertTrue(any("duplicate ZIP entry" in error for error in errors))

    def test_invalid_zip_is_reported(self):
        self.jar.write_bytes(b"not a zip archive")
        errors = validate(self.jar)
        self.assertTrue(any("Invalid JAR" in error for error in errors))

    def test_missing_required_entries_are_reported(self):
        self.write_zip({"pack.mcmeta": '{"pack":{"pack_format":15}}'})
        errors = validate(self.jar)
        self.assertTrue(any("missing required entry" in error for error in errors))
        self.assertTrue(any("ArconBoltEntity.class" in error for error in errors))
        self.assertTrue(any("BoltItem.class" in error for error in errors))
        self.assertTrue(any("ArconBoltRenderer.class" in error for error in errors))
        self.assertTrue(any("models/item/bolt.json" in error for error in errors))
        self.assertTrue(any("textures/item/bolt.png" in error for error in errors))

    def test_missing_catalogue_is_reported(self):
        required = {
            "META-INF/mods.toml": 'modId="metalcore"',
            "pack.mcmeta": '{"pack":{"pack_format":15}}',
            "com/metalcore/MetalCore.class": b"class",
            "com/metalcore/ModItems.class": b"class",
            "com/metalcore/ModBlocks.class": b"class",
            "com/metalcore/ModCreativeTabs.class": b"class",
            "com/metalcore/GeneratedCatalog.class": b"class",
        }
        self.write_zip(required)
        errors = validate(self.jar)
        self.assertTrue(any("missing or invalid packaged catalogue" in error for error in errors))


class RecipeSetValidatorTests(unittest.TestCase):
    def test_validator_separates_vanilla_recipes_from_machine_only_alloy_recipes(self):
        metals = [{"id": "tin", "dust": True}]
        alloys = [{"id": "bronze"}]
        vanilla = [
            "tin_ore_smelting", "tin_raw_chunk_smelting", "tin_raw_chunk_blasting",
            "tin_ingot_to_nuggets", "tin_nuggets_to_ingot", "tin_ingots_to_block",
            "tin_block_to_ingots", "tin_dust", "coal_generator", "metal_crafting_table", "tin_helmet",
        ]
        press = ["tin_plate", "bronze_alloy", "bronze_alloy_plate"]
        names = [f"data/metalcore/recipes/{name}.json" for name in vanilla]
        names += [f"data/metalcore/recipes/press/{name}.json" for name in press]
        self.assertEqual(validate_recipe_sets(names, metals, [], [], ["helmet"], alloys), [])


class MetalCraftingTableRecipeValidatorTests(unittest.TestCase):
    def validate_recipe(self, recipe):
        path = "data/metalcore/recipes/metal_crafting_table.json"
        with tempfile.TemporaryDirectory() as temp:
            jar_path = Path(temp) / "metal-crafting-table.jar"
            with zipfile.ZipFile(jar_path, "w") as archive:
                archive.writestr(path, json.dumps(recipe))
            with zipfile.ZipFile(jar_path, "r") as readback:
                return validate_metal_crafting_table_recipe(readback, [path])

    def test_validator_accepts_approved_eight_plates_and_crafting_table_recipe(self):
        recipe = {
            "type": "minecraft:crafting_shaped",
            "pattern": ["PPP", "PWP", "PPP"],
            "key": {
                "P": {"item": "metalcore:iron_plate"},
                "W": {"item": "minecraft:crafting_table"},
            },
            "result": {"item": "metalcore:metal_crafting_table"},
        }
        self.assertEqual(self.validate_recipe(recipe), [])

    def test_validator_rejects_changed_pattern_or_ingredients(self):
        recipe = {
            "pattern": ["III", "ICI", "III"],
            "key": {
                "I": {"item": "minecraft:iron_ingot"},
                "C": {"item": "minecraft:crafting_table"},
            },
            "result": {"item": "metalcore:metal_crafting_table"},
        }
        errors = self.validate_recipe(recipe)
        self.assertTrue(any("eight iron plates" in error for error in errors))
        self.assertTrue(any("ingredients" in error for error in errors))


class PressRecipeCatalogueValidatorTests(unittest.TestCase):
    def test_validator_accepts_machine_only_press_recipe_json(self):
        path = "data/metalcore/recipes/press/tin_plate.json"
        recipe = {
            "type": "metalcore:press",
            "ingredients": [{"item": "metalcore:tin_ingot"}] * 9,
            "result": {"item": "metalcore:tin_plate", "count": 1},
        }
        with tempfile.TemporaryDirectory() as temp:
            jar_path = Path(temp) / "press-recipes.jar"
            with zipfile.ZipFile(jar_path, "w") as archive:
                archive.writestr(path, json.dumps(recipe))
            with zipfile.ZipFile(jar_path, "r") as readback:
                self.assertEqual(validate_press_recipe_catalogue(readback, [path], expected_count=1), [])


class AlloyCatalogueValidatorTests(unittest.TestCase):
    def test_validator_accepts_the_approved_100_plus_150_alloy_catalogue(self):
        alloys = ([{"id": f"tier1_{i}", "tier": 1} for i in range(100)]
                  + [{"id": f"tier2_{i}", "tier": 2} for i in range(150)])
        self.assertEqual(validate_alloy_catalogue_counts(alloys), [])


class PressAnimatedTextureValidatorTests(unittest.TestCase):
    def test_validator_accepts_eight_frame_press_animation_sprite_sheets(self):
        self.assertEqual(expected_texture_size(
            "assets/metalcore/textures/block/press_front_on.png", {}), (32, 256))
        self.assertEqual(expected_texture_size(
            "assets/metalcore/textures/block/press_top_on.png", {}), (16, 128))

class CrusherTextureValidatorTests(unittest.TestCase):
    def test_validator_accepts_crusher_panel_arrow_energy_and_animation_dimensions(self):
        self.assertEqual(expected_texture_size(
            "assets/metalcore/textures/gui/crusher_panel.png", {}), (176, 86))
        self.assertEqual(expected_texture_size(
            "assets/metalcore/textures/gui/crusher_arrow_full.png", {}), (22, 15))
        self.assertEqual(expected_texture_size(
            "assets/metalcore/textures/gui/crusher_energy_fill.png", {}), (13, 55))
        self.assertEqual(expected_texture_size(
            "assets/metalcore/textures/block/crusher_top.png", {}), (64, 64))
        self.assertEqual(expected_texture_size(
            "assets/metalcore/textures/block/crusher_top_on.png", {}), (64, 512))


class AK47DisplayValidatorTests(unittest.TestCase):
    def test_validator_accepts_the_approved_first_and_third_person_transforms(self):
        self.assertEqual(validate_ak47_display(AK47_DISPLAY_EXPECTATIONS), [])

    def test_validator_rejects_a_muzzle_toward_camera_first_person_transform(self):
        invalid = {name: dict(values) for name, values in AK47_DISPLAY_EXPECTATIONS.items()}
        invalid["firstperson_righthand"]["rotation"] = [0, -90, 0]
        errors = validate_ak47_display(invalid)
        self.assertTrue(any("firstperson_righthand has incorrect rotation" in error for error in errors))


class CreativeTabValidatorTests(unittest.TestCase):
    def test_validator_requires_the_approved_fourteen_tabs_without_firearms(self):
        self.assertEqual(CREATIVE_TAB_IDS, (
            "ores", "ingots", "dust", "crystals", "blocks", "alloys",
            "melee_weapons", "ranged_weapons", "tools", "armor",
            "ammunition", "enchantment_books", "industrial_blocks", "pipes",
        ))
        self.assertNotIn("firearms", CREATIVE_TAB_IDS)


class LocalizationValidationTests(unittest.TestCase):
    def test_registered_item_and_block_names_are_required(self):
        en={"item.metalcore.tin_ingot":"Tin Ingot"}
        ru={"item.metalcore.tin_ingot":"Оловянный слиток"}
        errors=validate_localizations(en,ru,{"item.metalcore.tin_ingot","block.metalcore.tin_ore"})
        self.assertTrue(any("block.metalcore.tin_ore" in error for error in errors))

    def test_empty_translation_is_rejected(self):
        errors=validate_localizations(
            {"item.metalcore.tin_ingot":" "},
            {"item.metalcore.tin_ingot":"Оловянный слиток"},
            {"item.metalcore.tin_ingot"})
        self.assertTrue(any("empty or not text" in error for error in errors))

    def test_placeholder_mismatch_is_rejected(self):
        errors=validate_localizations(
            {"tooltip.metalcore.value":"Value: %s (%s)"},
            {"tooltip.metalcore.value":"Значение: %s"},
            {"tooltip.metalcore.value"})
        self.assertTrue(any("format placeholders differ" in error for error in errors))

    def test_locale_key_parity_is_required(self):
        errors=validate_localizations(
            {"item.metalcore.tin_ingot":"Tin Ingot"},
            {},
            {"item.metalcore.tin_ingot"})
        self.assertTrue(any("keys differ" in error for error in errors))

    def test_complete_locales_pass(self):
        keys={"item.metalcore.tin_ingot","block.metalcore.tin_ore"}
        en={"item.metalcore.tin_ingot":"Tin Ingot","block.metalcore.tin_ore":"Tin Ore"}
        ru={"item.metalcore.tin_ingot":"Оловянный слиток","block.metalcore.tin_ore":"Оловянная руда"}
        self.assertEqual(validate_localizations(en,ru,keys),[])


if __name__ == "__main__":
    unittest.main()
