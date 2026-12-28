import io
import json
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from claude_full_texture_pack import (
    ARCHIVE_PATH,
    EXPECTED_SHA256,
    apply_full_texture_pack,
)
import generate_catalog


class FullTexturePackTests(unittest.TestCase):
    def make_png(self, size, colour=(40, 80, 120, 255)):
        image = Image.new("RGBA", size, colour)
        buffer = io.BytesIO()
        image.save(buffer, format="PNG")
        return buffer.getvalue()

    def make_archive(self, path, omit=None, extra=None, wrong_size=None):
        expected = {}
        metal = "iron"
        for suffix in ("ingot", "nugget", "dust"):
            expected[f"item/{metal}_{suffix}.png"] = (16, 16)
        expected[f"item/raw_{metal}.png"] = (16, 16)
        expected[f"block/{metal}_ore.png"] = (16, 16)
        expected[f"block/{metal}_block.png"] = (32, 32)
        for kind in ("sword", "pickaxe", "axe", "shovel", "hoe",
                     "boots", "leggings", "chestplate", "helmet"):
            expected[f"item/{metal}_{kind}.png"] = (16, 16)
        for layer in (1, 2):
            expected[f"models/armor/{metal}_layer_{layer}.png"] = (64, 32)
        expected["block/calcite_ore.png"] = (16, 16)
        expected["item/calcite_dust.png"] = (16, 16)
        expected["block/amethyst_ore.png"] = (16, 16)
        expected["item/amethyst.png"] = (32, 32)

        with zipfile.ZipFile(path, "w") as archive:
            for name, size in expected.items():
                if name == omit:
                    continue
                actual_size = size
                if wrong_size and name == wrong_size[0]:
                    actual_size = wrong_size[1]
                archive.writestr(name, self.make_png(actual_size))
            if extra:
                archive.writestr(extra, self.make_png((16, 16)))

    def test_maps_all_material_families_to_registry_texture_paths(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            archive = root / "pack.zip"
            self.make_archive(archive)
            output = root / "generated"
            report = apply_full_texture_pack(
                archive, output, {"iron"}, {"calcite"}, {"amethyst"}
            )
            self.assertEqual(report["copied_pngs"], 21)
            self.assertEqual(report["metal_pngs"], 17)
            self.assertEqual(report["mineral_pngs"], 2)
            self.assertEqual(report["crystal_pngs"], 2)
            self.assertEqual(
                (output / "assets/metalcore/textures/item/raw_iron_chunk.png").read_bytes(),
                zipfile.ZipFile(archive).read("item/raw_iron.png"),
            )
            self.assertEqual(
                (output / "assets/metalcore/textures/item/amethyst_crystal.png").read_bytes(),
                zipfile.ZipFile(archive).read("item/amethyst.png"),
            )
            self.assertEqual(
                (output / "assets/metalcore/textures/models/armor/iron_layer_2.png").read_bytes(),
                zipfile.ZipFile(archive).read("models/armor/iron_layer_2.png"),
            )
            manifest = json.loads(
                (output / "data/metalcore/catalog/claude_full_texture_manifest.json").read_text(encoding="utf-8")
            )
            self.assertEqual(manifest["source_pngs"], 21)
            self.assertFalse(manifest["alloys_and_pressed_metal_sheets_included"])


    def test_new_catalogue_metal_uses_procedural_fallback_when_pack_has_no_set(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            archive = root / "pack.zip"
            self.make_archive(archive)
            output = root / "generated"
            fallback = self.make_png((16, 16), (90, 91, 92, 255))
            fallback_path = output / "assets/metalcore/textures/item/copper_ingot.png"
            fallback_path.parent.mkdir(parents=True)
            fallback_path.write_bytes(fallback)

            report = apply_full_texture_pack(
                archive, output, {"iron", "copper"}, {"calcite"}, {"amethyst"}
            )
            self.assertEqual(fallback_path.read_bytes(), fallback)
            self.assertEqual(report["metal_ids_without_archive"], ["copper"])
            self.assertEqual(report["metal_pngs"], 17)
            manifest = json.loads(
                (output / "data/metalcore/catalog/claude_full_texture_manifest.json").read_text(encoding="utf-8")
            )
            self.assertEqual(manifest["metal_ids_without_archive"], ["copper"])

    def test_rejects_missing_or_unexpected_paths_before_writing(self):
        for options, message in (
            ({"omit": "item/amethyst.png"}, "path set mismatch"),
            ({"extra": "item/steel_alloy.png"}, "path set mismatch"),
        ):
            with self.subTest(options=options), tempfile.TemporaryDirectory() as temp:
                root = Path(temp)
                archive = root / "pack.zip"
                self.make_archive(archive, **options)
                output = root / "generated"
                sentinel = output / "keep.txt"
                sentinel.parent.mkdir(parents=True)
                sentinel.write_text("unchanged", encoding="utf-8")
                with self.assertRaisesRegex(ValueError, message):
                    apply_full_texture_pack(
                        archive, output, {"iron"}, {"calcite"}, {"amethyst"}
                    )
                self.assertEqual(sentinel.read_text(encoding="utf-8"), "unchanged")
                self.assertFalse((output / "assets").exists())

    def test_rejects_wrong_image_dimensions_before_writing(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            archive = root / "pack.zip"
            self.make_archive(
                archive,
                wrong_size=("item/amethyst.png", (16, 16)),
            )
            output = root / "generated"
            with self.assertRaisesRegex(ValueError, "expected 32x32"):
                apply_full_texture_pack(
                    archive, output, {"iron"}, {"calcite"}, {"amethyst"}
                )
            self.assertFalse(output.exists())

    def test_real_uploaded_archive_matches_complete_arcon_catalogue(self):
        catalogue = generate_catalog.make_catalog()
        with tempfile.TemporaryDirectory() as temp:
            report = apply_full_texture_pack(
                ARCHIVE_PATH,
                Path(temp),
                {item["id"] for item in catalogue["metals"]},
                {item["id"] for item in catalogue["mineral_dusts"]},
                {item["id"] for item in catalogue["crystals"]},
                expected_sha256=EXPECTED_SHA256,
            )
        self.assertEqual(report["source_pngs"], 1779)
        self.assertEqual(report["copied_pngs"], 1779)
        self.assertEqual(report["metal_pngs"], 1683)
        self.assertEqual(report["mineral_pngs"], 48)
        self.assertEqual(report["crystal_pngs"], 48)
        self.assertEqual(report["metal_ids"], 99)
        self.assertEqual(report["mineral_ids"], 24)
        self.assertEqual(report["crystal_ids"], 24)


if __name__ == "__main__":
    unittest.main()
