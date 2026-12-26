import json
import struct
import tempfile
import unittest
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import generate_catalog


class ArconCreativeInventoryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tabs = (ROOT / "src/main/java/com/metalcore/ModCreativeTabs.java").read_text(encoding="utf-8")
        cls.items = (ROOT / "src/main/java/com/metalcore/ModItems.java").read_text(encoding="utf-8")

    def section(self, constant, next_constant):
        start = self.tabs.index(" " + constant + " =")
        end = self.tabs.index(" " + next_constant + " =", start)
        return self.tabs[start:end]

    def test_existing_six_material_tabs_and_book_tab_are_preserved(self):
        for tab in ("ores", "ingots", "alloys", "blocks", "dust", "crystals", "enchantment_books"):
            with self.subTest(tab=tab):
                self.assertIn('register("' + tab + '"', self.tabs)

    def test_ingots_tab_contains_only_metal_forms(self):
        section = self.section("INGOTS", "ALLOYS")
        for forbidden in ('"_helmet"', '"_chestplate"', '"_leggings"', '"_boots"',
                          '"_sword"', '"_pickaxe"', '"_axe"', '"_shovel"', '"_hoe"',
                          'get("bolt")'):
            self.assertNotIn(forbidden, section)
        self.assertIn('for (String m : GeneratedCatalog.METALS) o.accept(ModItems.get(m + "_ingot").get());', section)
        self.assertIn('for (String m : GeneratedCatalog.METALS) o.accept(ModItems.get(m + "_nugget").get());', section)
        self.assertNotIn('"_plate"', section)
        self.assertLess(section.index('m + "_ingot"'), section.index('m + "_nugget"'))

    def test_custom_tabs_are_explicitly_ordered_ores_then_ingots_then_alloys(self):
        ordered = [
            ("INGOTS", "ores"),
            ("ALLOYS", "ingots"),
            ("BLOCKS", "alloys"),
            ("DUST", "blocks"),
            ("CRYSTALS", "dust"),
        ]
        for constant, previous in ordered:
            with self.subTest(tab=constant):
                section = self.tabs[self.tabs.index(" " + constant + " ="):]
                self.assertIn(f'withTabsBefore(new ResourceLocation(MetalCore.MOD_ID, "{previous}"))', section.split(".build()", 1)[0])

    def test_pressed_metal_plate_has_temporary_four_ingot_2x2_recipe(self):
        old_out, old_java = generate_catalog.OUT, generate_catalog.JAVA
        try:
            with tempfile.TemporaryDirectory() as temp:
                root = Path(temp)
                generate_catalog.OUT = root / "resources"
                generate_catalog.JAVA = root / "java" / "GeneratedCatalog.java"
                generate_catalog.gen_resources(generate_catalog.make_catalog())
                recipes = generate_catalog.OUT / "data/metalcore/recipes"
                for metal in ("iron", "tin"):
                    recipe = json.loads((recipes / f"{metal}_plate.json").read_text(encoding="utf-8"))
                    self.assertEqual(recipe["pattern"], ["II", "II"])
                    self.assertEqual(recipe["key"]["I"]["item"], f"metalcore:{metal}_ingot")
                    self.assertEqual(recipe["result"]["item"], f"metalcore:{metal}_plate")
        finally:
            generate_catalog.OUT, generate_catalog.JAVA = old_out, old_java

    def test_ingot_gui_model_presents_the_broad_face(self):
        old_out, old_java = generate_catalog.OUT, generate_catalog.JAVA
        try:
            with tempfile.TemporaryDirectory() as temp:
                root = Path(temp)
                generate_catalog.OUT = root / "resources"
                generate_catalog.JAVA = root / "java" / "GeneratedCatalog.java"
                generate_catalog.gen_resources(generate_catalog.make_catalog())
                model = json.loads((generate_catalog.OUT / "assets/metalcore/models/item/iron_ingot.json").read_text(encoding="utf-8"))
                self.assertEqual(model["display"]["gui"]["rotation"], [25, 0, 0])
        finally:
            generate_catalog.OUT, generate_catalog.JAVA = old_out, old_java

    def test_melee_weapons_have_a_dedicated_tab(self):
        section = self.section("MELEE_WEAPONS", "ARMOR")
        self.assertIn('register("melee_weapons"', section)
        self.assertIn('m + "_sword"', section)
        for forbidden in ('"_helmet"', '"_pickaxe"', 'get("bolt")'):
            self.assertNotIn(forbidden, section)

    def test_armor_has_a_dedicated_tab(self):
        section = self.section("ARMOR", "TOOLS")
        self.assertIn('register("armor"', section)
        for part in ("helmet", "chestplate", "leggings", "boots"):
            self.assertIn('m + "_" + part', section)
            self.assertIn('"' + part + '"', section)

    def test_tools_have_a_dedicated_tab(self):
        section = self.section("TOOLS", "AMMUNITION")
        self.assertIn('register("tools"', section)
        for part in ("pickaxe", "axe", "shovel", "hoe"):
            self.assertIn('"' + part + '"', section)

    def test_bolts_have_a_dedicated_ammunition_tab(self):
        section = self.section("AMMUNITION", "FIREARMS")
        self.assertIn('register("ammunition"', section)
        self.assertIn('get("bolt")', section)

    def test_ak47_is_registered_as_a_single_stack_item(self):
        self.assertIn('register("ak47",()->new Item(new Item.Properties().stacksTo(1)));', self.items)

    def test_ak47_has_a_dedicated_firearms_tab_after_ammunition(self):
        section = self.section("FIREARMS", "ENCHANTMENT_BOOKS")
        self.assertIn('register("firearms"', section)
        self.assertIn('get("ak47")', section)
        self.assertIn('withTabsBefore(new ResourceLocation(MetalCore.MOD_ID, "ammunition"))', section)

    def test_ak47_model_is_uncompressed_and_credited(self):
        model_dir = ROOT / "src/main/resources/assets/metalcore/models/item"
        obj = model_dir / "ak47.obj"
        mtl = model_dir / "ak47.mtl"
        texture = ROOT / "src/main/resources/assets/metalcore/textures/item/ak47.png"
        license_file = ROOT / "assets/reference/ak47/LICENSE.txt"
        self.assertTrue(obj.is_file())
        self.assertFalse((model_dir / "ak47.obj.gz").exists())
        self.assertIn("mtllib ak47.mtl", obj.read_text(encoding="utf-8"))
        self.assertIn("usemtl ak47_material", obj.read_text(encoding="utf-8"))
        self.assertTrue(mtl.is_file())
        license_text = license_file.read_text(encoding="utf-8")
        self.assertIn("FireWarden", license_text)
        self.assertIn("CC-BY-4.0", license_text)
        png = texture.read_bytes()
        self.assertEqual(png[:8], bytes((137, 80, 78, 71, 13, 10, 26, 10)))
        self.assertEqual(struct.unpack(">II", png[16:24]), (128, 128))

    def test_equipment_tab_names_are_generated_in_both_locales(self):
        old_out, old_java = generate_catalog.OUT, generate_catalog.JAVA
        try:
            with tempfile.TemporaryDirectory() as temp:
                root = Path(temp)
                generate_catalog.OUT = root / "resources"
                generate_catalog.JAVA = root / "java" / "GeneratedCatalog.java"
                generate_catalog.gen_resources(generate_catalog.make_catalog())
                en = json.loads((generate_catalog.OUT / "assets/metalcore/lang/en_us.json").read_text(encoding="utf-8"))
                ru = json.loads((generate_catalog.OUT / "assets/metalcore/lang/ru_ru.json").read_text(encoding="utf-8"))
                keys = {
                    "itemGroup.metalcore.melee_weapons",
                    "itemGroup.metalcore.armor",
                    "itemGroup.metalcore.tools",
                    "itemGroup.metalcore.ammunition",
                }
                self.assertTrue(keys.issubset(en.keys()))
                self.assertTrue(keys.issubset(ru.keys()))
                self.assertEqual(len({en[k] for k in keys}), 4)
                self.assertEqual(len({ru[k] for k in keys}), 4)
                self.assertEqual(en["itemGroup.metalcore.firearms"], "Arcon | Firearms")
                self.assertEqual(ru["itemGroup.metalcore.firearms"], "Arcon | Огнестрельное оружие")
                self.assertEqual(en["item.metalcore.ak47"], "AK-47")
                self.assertEqual(ru["item.metalcore.ak47"], "АК-47")
        finally:
            generate_catalog.OUT, generate_catalog.JAVA = old_out, old_java


if __name__ == "__main__":
    unittest.main()
