import hashlib
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import generate_catalog
from texture_overlays import apply_texture_overlays


ROOT = Path(__file__).resolve().parents[1]


class TextureOverlayTests(unittest.TestCase):

    def test_new_metal_keeps_procedural_plate_texture_when_archive_has_no_plate(self):
        catalogue = generate_catalog.make_catalog()
        new_metal = dict(catalogue["metals"][0])
        new_metal["id"] = "testium"
        new_metal["ru"] = "Тестиум"
        metals = catalogue["metals"] + [new_metal]
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp)
            fallback = b"procedural testium plate"
            item_dir = output / "assets/metalcore/textures/item"
            item_dir.mkdir(parents=True)
            (item_dir / "testium_plate.png").write_bytes(fallback)
            report = apply_texture_overlays(
                ROOT / "assets/texture_packs/arcon_pressed.zip",
                ROOT / "assets/texture_packs/ARCON_SPLAVY_250.zip",
                output,
                metals,
                catalogue["alloys"],
            )
            self.assertEqual((item_dir / "testium_plate.png").read_bytes(), fallback)
            self.assertEqual(report["catalogue_metal_plates_without_archive"], ["testium"])
            self.assertEqual(report["pressed_metal_textures"], 99)

    def test_alloy_texture_mapping_ignores_localized_display_names(self):
        catalogue = generate_catalog.make_catalog()
        renamed_metals = [
            {**metal, "ru": f"Новое название металла {index}", "en": f"Renamed Metal {index}"}
            for index, metal in enumerate(catalogue["metals"])
        ]
        renamed_alloys = [
            {**alloy, "ru": f"Новое название сплава {index}", "en": f"Renamed Alloy {index}"}
            for index, alloy in enumerate(catalogue["alloys"])
        ]

        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp)
            report = apply_texture_overlays(
                ROOT / "assets/texture_packs/arcon_pressed.zip",
                ROOT / "assets/texture_packs/ARCON_SPLAVY_250.zip",
                output,
                renamed_metals,
                renamed_alloys,
            )
            self.assertEqual(report["alloy_source_textures"], 250)
            item_dir = output / "assets/metalcore/textures/item"
            expected = {
                f"{alloy['id']}{suffix}"
                for alloy in catalogue["alloys"]
                for suffix in ("_alloy.png", "_alloy_plate.png")
            }
            actual = {
                path.name
                for path in item_dir.iterdir()
                if path.name.endswith("_alloy.png") or path.name.endswith("_alloy_plate.png")
            }
            self.assertEqual(actual, expected)

    def test_real_archives_overlay_all_599_textures_byte_for_byte(self):
        catalogue = generate_catalog.make_catalog()
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp)
            report = apply_texture_overlays(
                ROOT / "assets/texture_packs/arcon_pressed.zip",
                ROOT / "assets/texture_packs/ARCON_SPLAVY_250.zip",
                output,
                catalogue["metals"],
                catalogue["alloys"],
            )
            self.assertEqual(report["pressed_metal_textures"], 99)
            self.assertEqual(report["alloy_source_textures"], 250)
            self.assertEqual(report["alloy_item_textures"], 250)
            self.assertEqual(report["alloy_plate_textures"], 250)
            self.assertTrue(report["textures_preserved_byte_for_byte"])

            with zipfile.ZipFile(ROOT / "assets/texture_packs/arcon_pressed.zip") as archive:
                for name in archive.namelist():
                    self.assertEqual(
                        (output / "assets/metalcore/textures/item" / name).read_bytes(),
                        archive.read(name),
                    )

            with zipfile.ZipFile(ROOT / "assets/texture_packs/ARCON_SPLAVY_250.zip") as archive:
                from texture_overlays import _build_alloy_mapping
                mapping = _build_alloy_mapping(
                    archive.read("spisok.txt").decode("utf-8"),
                    catalogue["metals"],
                    catalogue["alloys"],
                )
                for source_name, registry_id in mapping.items():
                    source = archive.read(source_name)
                    for suffix in ("_alloy.png", "_alloy_plate.png"):
                        target = output / "assets/metalcore/textures/item" / f"{registry_id}{suffix}"
                        self.assertEqual(target.read_bytes(), source)
                        self.assertEqual(
                            hashlib.sha256(target.read_bytes()).hexdigest(),
                            hashlib.sha256(source).hexdigest(),
                        )


if __name__ == "__main__":
    unittest.main()
