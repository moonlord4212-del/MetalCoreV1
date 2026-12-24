import json
import sys
import tempfile
import unittest
import warnings
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from validate_mod import validate_mod, _png_dimensions


class ValidateModTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.source = self.root / "src" / "main"
        java = self.source / "java" / "com" / "metalcore"
        java.mkdir(parents=True)
        (java / "ModItems.java").write_text(
            'ITEMS.register("copper_ingot", () -> new Item());', encoding="utf-8"
        )
        self.jar = self.root / "MetalCore.jar"
        self.entries = {
            "META-INF/mods.toml": 'modId="metalcore"',
            "pack.mcmeta": json.dumps({"pack": {"pack_format": 15}}),
            "com/metalcore/MetalCore.class": b"class",
            "com/metalcore/ModItems.class": b"class",
            "com/metalcore/ModCreativeTabs.class": b"class",
            "assets/metalcore/models/item/copper_ingot.json": json.dumps({
                "parent": "minecraft:item/generated",
                "textures": {"layer0": "metalcore:item/copper_ingot"},
            }),
            "assets/metalcore/textures/item/copper_ingot.png": b"png",
            "assets/metalcore/lang/en_us.json": json.dumps({
                "item.metalcore.copper_ingot": "Copper Ingot"
            }),
            "assets/metalcore/lang/ru_ru.json": json.dumps({
                "item.metalcore.copper_ingot": "Медный слиток"
            }),
        }
        self.write_jar()

    def tearDown(self):
        self.temp.cleanup()

    def write_jar(self):
        with zipfile.ZipFile(self.jar, "w") as archive:
            for name, value in self.entries.items():
                archive.writestr(name, value)

    def test_accepts_valid_mod_jar(self):
        self.assertEqual(validate_mod(self.jar, self.source), [])

    def test_rejects_malformed_json(self):
        self.entries["pack.mcmeta"] = "{broken"
        self.write_jar()
        self.assertTrue(any("invalid JSON" in e for e in validate_mod(self.jar, self.source)))

    def test_rejects_missing_model_texture(self):
        del self.entries["assets/metalcore/textures/item/copper_ingot.png"]
        self.write_jar()
        self.assertTrue(any("missing texture" in e for e in validate_mod(self.jar, self.source)))

    def test_accepts_vanilla_texture_without_bundling_it(self):
        self.entries["assets/metalcore/models/item/copper_ingot.json"] = json.dumps({
            "parent": "minecraft:item/generated",
            "textures": {"layer0": "minecraft:block/iron_ore"},
        })
        self.write_jar()
        self.assertEqual(validate_mod(self.jar, self.source), [])

    def test_rejects_duplicate_item_registry_ids(self):
        java = self.source / "java" / "com" / "metalcore" / "ModItems.java"
        java.write_text(
            'ITEMS.register("copper_ingot", a); ITEMS.register("copper_ingot", b);',
            encoding="utf-8",
        )
        self.assertTrue(any("duplicate item registry ID" in e for e in validate_mod(self.jar, self.source)))

    def test_rejects_locale_key_mismatch(self):
        self.entries["assets/metalcore/lang/ru_ru.json"] = json.dumps({})
        self.write_jar()
        self.assertTrue(any("locale key mismatch" in e for e in validate_mod(self.jar, self.source)))

    def test_rejects_missing_required_class(self):
        del self.entries["com/metalcore/ModCreativeTabs.class"]
        self.write_jar()
        self.assertTrue(any("missing required entry" in e for e in validate_mod(self.jar, self.source)))

    def test_rejects_registered_item_without_model(self):
        del self.entries["assets/metalcore/models/item/copper_ingot.json"]
        self.write_jar()
        self.assertTrue(any("has no item model" in e for e in validate_mod(self.jar, self.source)))

    def test_rejects_registered_item_without_translation(self):
        self.entries["assets/metalcore/lang/ru_ru.json"] = json.dumps({})
        self.write_jar()
        self.assertTrue(any("has no ru_ru translation" in e for e in validate_mod(self.jar, self.source)))

    def test_rejects_duplicate_zip_entries(self):
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", UserWarning)
            with zipfile.ZipFile(self.jar, "w") as archive:
                for name, value in self.entries.items():
                    archive.writestr(name, value)
                archive.writestr("pack.mcmeta", self.entries["pack.mcmeta"])
            errors = validate_mod(self.jar, self.source)
        self.assertTrue(any("duplicate JAR entry" in e for e in errors))

    def test_catalogue_requires_exactly_200_entries(self):
        catalogue = self.source / "resources" / "data" / "metalcore" / "metal_catalogue.json"
        catalogue.parent.mkdir(parents=True, exist_ok=True)
        catalogue.write_text(json.dumps({"entries": [
            {"id": "copper", "en": "Copper", "ru": "Медь", "kind": "element"}
        ]}), encoding="utf-8")
        errors = validate_mod(self.jar, self.source)
        self.assertTrue(any("exactly 200 entries" in e for e in errors))

    def test_catalogue_requires_exactly_100_dust_ores_and_crystals(self):
        catalogue = self.source / "resources" / "data" / "metalcore" / "metal_catalogue.json"
        catalogue.parent.mkdir(parents=True, exist_ok=True)
        entries = [
            {"id": f"metal_{i}", "en": f"Metal {i}", "ru": f"Металл {i}", "kind": "element"}
            for i in range(200)
        ]
        catalogue.write_text(json.dumps({
            "entries": entries,
            "dust_ores": [f"dust_{i}" for i in range(99)],
            "crystals": [f"crystal_{i}" for i in range(100)],
        }), encoding="utf-8")
        errors = validate_mod(self.jar, self.source)
        self.assertTrue(any("exactly 100 unique dust ores" in error for error in errors))

    def test_catalogue_requires_explicit_names_for_dust_and_crystal_resources(self):
        catalogue = self.source / "resources" / "data" / "metalcore" / "metal_catalogue.json"
        catalogue.parent.mkdir(parents=True, exist_ok=True)
        entries = [
            {"id": f"metal_{i}", "en": f"Metal {i}", "ru": f"Металл {i}", "kind": "element"}
            for i in range(200)
        ]
        ids = [f"resource_{i}" for i in range(40)]
        catalogue.write_text(json.dumps({
            "entries": entries,
            "dust_ores": ids,
            "crystals": ids,
            "dust_ore_names": {},
            "crystal_names": {},
        }), encoding="utf-8")
        errors = validate_mod(self.jar, self.source)
        self.assertTrue(any("must explicitly name every registered resource" in error for error in errors))

    def test_png_dimensions_reads_native_16x16_header(self):
        import struct
        payload = b"\x89PNG\r\n\x1a\n" + b"\x00\x00\x00\rIHDR" + struct.pack(">II", 16, 16)
        self.assertEqual(_png_dimensions(payload), (16, 16))

    def test_png_dimensions_rejects_non_png(self):
        self.assertIsNone(_png_dimensions(b"not a png"))

    def test_catalogue_resource_validator_reports_missing_blocks(self):
        catalogue = self.source / "resources" / "data" / "metalcore" / "metal_catalogue.json"
        catalogue.parent.mkdir(parents=True, exist_ok=True)
        entries = [
            {"id": f"metal_{i}", "en": f"Metal {i}", "ru": f"Металл {i}", "kind": "element"}
            for i in range(200)
        ]
        catalogue.write_text(json.dumps({"entries": entries, "dust_ores": [], "crystals": []}), encoding="utf-8")
        errors = validate_mod(self.jar, self.source)
        self.assertTrue(any("missing resource" in error for error in errors))

    def test_catalogue_rejects_duplicate_ids(self):
        catalogue = self.source / "resources" / "data" / "metalcore" / "metal_catalogue.json"
        catalogue.parent.mkdir(parents=True, exist_ok=True)
        entry = {"id": "copper", "en": "Copper", "ru": "Медь", "kind": "element"}
        catalogue.write_text(json.dumps({"entries": [entry, entry]}), encoding="utf-8")
        errors = validate_mod(self.jar, self.source)
        self.assertTrue(any("duplicate generated item ID" in e for e in errors))


if __name__ == "__main__":
    unittest.main()
