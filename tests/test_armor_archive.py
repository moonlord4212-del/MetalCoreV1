import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from PIL import Image
import io

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from inspect_armor_archive import inspect_archive


class ArmorArchiveInspectionTests(unittest.TestCase):
    def test_inventory_decodes_pngs_and_reports_dimensions(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "armor.zip"
            image = Image.new("RGBA", (16, 16), (20, 40, 60, 255))
            buffer = io.BytesIO()
            image.save(buffer, format="PNG")
            with zipfile.ZipFile(path, "w") as archive:
                archive.writestr("assets/claude_armor/item/iron_helmet.png", buffer.getvalue())
                archive.writestr("README.md", "test")
            result = inspect_archive(path)
            self.assertEqual(result["png_count"], 1)
            self.assertEqual(result["dimensions"], {(16, 16): 1})
            self.assertEqual(result["png_paths"], ["assets/claude_armor/item/iron_helmet.png"])

    def test_rejects_archive_without_pngs(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "empty.zip"
            with zipfile.ZipFile(path, "w") as archive:
                archive.writestr("README.md", "no images")
            with self.assertRaisesRegex(ValueError, "no PNG"):
                inspect_archive(path)


if __name__ == "__main__":
    unittest.main()
