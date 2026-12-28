import io
import json
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from claude_texture_packs import apply_claude_texture_packs


class ClaudeTexturePackTests(unittest.TestCase):
    def make_png(self, size, colour):
        image = Image.new("RGBA", size, colour)
        buffer = io.BytesIO()
        image.save(buffer, format="PNG")
        return buffer.getvalue()

    def make_archives(self, root, omit_resource=None, tool_material="iron"):
        resource_path = root / "resources.zip"
        tool_path = root / "tools.zip"
        resource_files = {
            "ingots/iron_ingot.png": ((16, 16), (210, 180, 90, 255)),
            "nuggets/iron_nugget.png": ((16, 16), (210, 180, 90, 255)),
            "raw/raw_iron.png": ((16, 16), (130, 130, 130, 255)),
            "ores/iron_ore.png": ((16, 16), (90, 90, 90, 255)),
            "blocks/iron_block.png": ((32, 32), (180, 180, 180, 255)),
            "dust/iron_dust.png": ((16, 16), (170, 150, 100, 255)),
        }
        if omit_resource:
            resource_files.pop(omit_resource)
        with zipfile.ZipFile(resource_path, "w") as archive:
            for name, (size, colour) in resource_files.items():
                archive.writestr(name, self.make_png(size, colour))
        with zipfile.ZipFile(tool_path, "w") as archive:
            for tool in ("sword", "pickaxe", "axe", "shovel", "hoe"):
                archive.writestr(
                    f"{tool_material}_{tool}.png",
                    self.make_png((16, 16), (120, 130, 140, 255)),
                )
        return resource_path, tool_path

    def test_claude_pngs_replace_generated_files_byte_for_byte(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            resource_zip, tool_zip = self.make_archives(root)
            output = root / "generated"
            old_texture = output / "assets/metalcore/textures/item/iron_ingot.png"
            old_texture.parent.mkdir(parents=True)
            old_texture.write_bytes(b"old procedural texture")

            report = apply_claude_texture_packs(
                resource_zip, tool_zip, output, {"iron"}, expected_material_count=1
            )

            self.assertEqual(
                old_texture.read_bytes(),
                zipfile.ZipFile(resource_zip).read("ingots/iron_ingot.png"),
            )
            self.assertEqual(report["resource_pngs"], 6)
            self.assertEqual(report["tool_pngs"], 5)
            self.assertEqual(report["copied_pngs"], 11)
            self.assertEqual(report["active_material_ids"], ["iron"])
            self.assertEqual(report["archive_only_ids"], [])
            self.assertEqual(report["catalogue_ids_without_archive"], [])
            block = output / "assets/metalcore/textures/block/iron_block.png"
            with Image.open(block) as image:
                self.assertEqual(image.size, (32, 32))
            manifest = output / "data/metalcore/catalog/claude_texture_manifest.json"
            self.assertTrue(manifest.is_file())
            data = json.loads(manifest.read_text(encoding="utf-8"))
            self.assertEqual(data["schema_version"], 2)
            self.assertEqual(data["superseded_resource_dust_pngs"], 0)

    def test_reports_catalogue_ids_without_texture_coverage(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            resource_zip, tool_zip = self.make_archives(root)
            report = apply_claude_texture_packs(
                resource_zip, tool_zip, root / "generated",
                {"iron", "copper"}, expected_material_count=1
            )
            self.assertEqual(report["catalogue_ids_without_archive"], ["copper"])

    def test_rejects_incomplete_resource_categories(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            resource_zip, tool_zip = self.make_archives(
                root, omit_resource="dust/iron_dust.png"
            )
            with self.assertRaisesRegex(ValueError, "resource PNGs|category|sets"):
                apply_claude_texture_packs(
                    resource_zip, tool_zip, root / "generated",
                    {"iron"}, expected_material_count=1
                )

    def test_rejects_tool_pack_material_mismatch(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            resource_zip, tool_zip = self.make_archives(root, tool_material="copper")
            with self.assertRaisesRegex(ValueError, "same material IDs"):
                apply_claude_texture_packs(
                    resource_zip, tool_zip, root / "generated",
                    {"iron"}, expected_material_count=1
                )


    def test_dust_pack_overlays_metal_and_mineral_dust_textures(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            resource_zip, tool_zip = self.make_archives(root)
            dust_zip = root / "dust.zip"
            with zipfile.ZipFile(dust_zip, "w") as archive:
                archive.writestr("metal/iron_dust.png", self.make_png((16, 16), (1, 2, 3, 255)))
                archive.writestr("mineral/calcite_dust.png", self.make_png((16, 16), (4, 5, 6, 255)))
            output = root / "generated"
            report = apply_claude_texture_packs(
                resource_zip, tool_zip, output, {"iron"},
                expected_material_count=1,
                dust_archive=dust_zip,
                mineral_catalogue_ids={"calcite"},
                expected_metal_dust_count=1,
                expected_mineral_dust_count=1,
            )
            self.assertEqual((output / "assets/metalcore/textures/item/iron_dust.png").read_bytes(),
                             zipfile.ZipFile(dust_zip).read("metal/iron_dust.png"))
            self.assertEqual((output / "assets/metalcore/textures/item/calcite_dust.png").read_bytes(),
                             zipfile.ZipFile(dust_zip).read("mineral/calcite_dust.png"))
            self.assertEqual(report["dust_pngs"], 2)
            self.assertEqual(report["superseded_resource_dust_pngs"], 1)
            self.assertEqual(report["dust_metal_ids"], ["iron"])
            self.assertEqual(report["dust_mineral_ids"], ["calcite"])
            self.assertEqual(report["copied_pngs"], 12)


    def test_new_catalogue_metal_keeps_generated_dust_when_archive_has_no_texture(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            resource_zip, tool_zip = self.make_archives(root)
            dust_zip = root / "dust.zip"
            with zipfile.ZipFile(dust_zip, "w") as archive:
                archive.writestr("metal/iron_dust.png", self.make_png((16, 16), (1, 2, 3, 255)))
                archive.writestr("mineral/calcite_dust.png", self.make_png((16, 16), (4, 5, 6, 255)))
            output = root / "generated"
            fallback = self.make_png((16, 16), (90, 91, 92, 255))
            fallback_path = output / "assets/metalcore/textures/item/copper_dust.png"
            fallback_path.parent.mkdir(parents=True)
            fallback_path.write_bytes(fallback)

            report = apply_claude_texture_packs(
                resource_zip, tool_zip, output, {"iron", "copper"},
                expected_material_count=1,
                dust_archive=dust_zip,
                mineral_catalogue_ids={"calcite"},
                expected_metal_dust_count=1,
                expected_mineral_dust_count=1,
            )
            self.assertEqual(fallback_path.read_bytes(), fallback)
            self.assertEqual(report["catalogue_ids_without_dust_archive"], ["copper"])
            self.assertEqual(report["dust_archive_only_ids"], [])

    def test_rejects_dust_pack_metal_catalogue_mismatch(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            resource_zip, tool_zip = self.make_archives(root)
            dust_zip = root / "dust.zip"
            with zipfile.ZipFile(dust_zip, "w") as archive:
                archive.writestr("metal/iron_dust.png", self.make_png((16, 16), (1, 2, 3, 255)))
            with self.assertRaisesRegex(ValueError, "Expected 2 dust PNGs"):
                apply_claude_texture_packs(
                    resource_zip, tool_zip, root / "generated", {"iron"},
                    expected_material_count=1,
                    dust_archive=dust_zip,
                    expected_metal_dust_count=1,
                    expected_mineral_dust_count=1,
                )

if __name__ == "__main__":
    unittest.main()
