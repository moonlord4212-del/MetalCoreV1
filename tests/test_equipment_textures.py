import sys
import tempfile
import unittest
from pathlib import Path
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import generate_catalog


class Arcon041EquipmentTextureTests(unittest.TestCase):
    def test_equipment_icons_and_armor_layers_are_generated(self):
        catalogue = generate_catalog.make_catalog()
        previous_out = generate_catalog.OUT
        try:
            with tempfile.TemporaryDirectory() as temp:
                generate_catalog.OUT = Path(temp)
                generate_catalog.make_textures(catalogue)
                items = generate_catalog.OUT / "assets/metalcore/textures/item"
                armor = generate_catalog.OUT / "assets/metalcore/textures/models/armor"
                for metal in catalogue["metals"]:
                    for part in ("helmet", "chestplate", "leggings", "boots",
                                 "sword", "pickaxe", "axe", "shovel", "hoe"):
                        path = items / f"{metal['id']}_{part}.png"
                        self.assertTrue(path.is_file(), str(path))
                        with Image.open(path) as image:
                            self.assertEqual(image.size, (16, 16))
                    for layer in (1, 2):
                        path = armor / f"{metal['id']}_layer_{layer}.png"
                        self.assertTrue(path.is_file(), str(path))
                        with Image.open(path) as image:
                            self.assertEqual(image.size, (64, 32))
        finally:
            generate_catalog.OUT = previous_out


if __name__ == "__main__":
    unittest.main()
