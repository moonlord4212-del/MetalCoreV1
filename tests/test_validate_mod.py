import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from validate_mod import validate


class ValidateModTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.jar = Path(self.temp.name) / "Arcon-0.4.0.jar"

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


if __name__ == "__main__":
    unittest.main()
