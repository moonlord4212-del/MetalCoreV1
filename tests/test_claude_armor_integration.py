import io
import tempfile
import unittest
import zipfile
from pathlib import Path

from PIL import Image

import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from claude_armor import apply_claude_armor


class ClaudeArmorIntegrationTests(unittest.TestCase):
    def make_png(self, size, colour):
        image = Image.new("RGBA", size, colour)
        buffer = io.BytesIO()
        image.save(buffer, format="PNG")
        return buffer.getvalue()

    def test_copies_complete_matching_set_byte_for_byte(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            archive_path = root / "armor.zip"
            payloads = {}
            with zipfile.ZipFile(archive_path, "w") as archive:
                for slot in ("helmet", "chestplate", "leggings", "boots"):
                    path = f"assets/claude_armor/items/iron_{slot}.png"
                    payloads[path] = self.make_png((16, 16), (20, 40, 60, 255))
                    archive.writestr(path, payloads[path])
                for layer in (1, 2):
                    path = f"assets/claude_armor/armor/iron_layer_{layer}.png"
                    payloads[path] = self.make_png((64, 32), (70, 80, 90, 255))
                    archive.writestr(path, payloads[path])
                archive.writestr(
                    "assets/claude_armor/items/copernicium_helmet.png",
                    self.make_png((16, 16), (1, 2, 3, 255)),
                )

            result = apply_claude_armor(archive_path, root / "generated", {"iron"})
            self.assertEqual(result["matched_sets"], 1)
            self.assertEqual(result["copied_pngs"], 6)
            self.assertEqual(result["archive_only_ids"], ["copernicium"])
            for source, payload in payloads.items():
                filename = Path(source).name
                if "/items/" in source:
                    destination = root / "generated/assets/metalcore/textures/item" / filename
                else:
                    destination = root / "generated/assets/metalcore/textures/models/armor" / filename
                self.assertEqual(destination.read_bytes(), payload)

    def test_does_not_overlay_incomplete_or_unmatched_sets(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            archive_path = root / "armor.zip"
            with zipfile.ZipFile(archive_path, "w") as archive:
                archive.writestr(
                    "assets/claude_armor/items/iron_helmet.png",
                    self.make_png((16, 16), (1, 2, 3, 255)),
                )
            result = apply_claude_armor(archive_path, root / "generated", {"iron", "gold"})
            self.assertEqual(result["matched_sets"], 0)
            self.assertEqual(result["incomplete_ids"], ["iron"])
            self.assertEqual(result["catalogue_ids_without_archive_set"], ["gold"])
            self.assertFalse((root / "generated").exists())


if __name__ == "__main__":
    unittest.main()
