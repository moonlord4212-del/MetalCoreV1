import json
import struct
from PIL import Image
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
        self.assertIn('if (!java.util.Set.of("iron", "copper", "gold").contains(m)) o.accept(ModItems.get(m + "_ingot").get());', section)
        self.assertIn('if (!java.util.Set.of("iron", "copper", "gold").contains(m)) {', section)
        self.assertIn('o.accept(ModItems.get(m + "_nugget").get());', section)
        self.assertNotIn('"_plate"', section)
        self.assertLess(section.index('m + "_ingot"'), section.index('m + "_nugget"'))

    def test_custom_tabs_are_explicitly_ordered_ores_then_ingots_then_alloys(self):
        ordered = [
            ("ORES", "ingots"),
            ("INGOTS", "dust"),
            ("DUST", "crystals"),
            ("CRYSTALS", "blocks"),
            ("BLOCKS", "alloys"),
            ("ALLOYS", "melee_weapons"),
            ("MELEE_WEAPONS", "ranged_weapons"),
            ("RANGED_WEAPONS", "tools"),
            ("TOOLS", "armor"),
            ("ARMOR", "ammunition"),
            ("AMMUNITION", "enchantment_books"),
        ]
        for constant, previous in ordered:
            with self.subTest(tab=constant):
                section = self.tabs[self.tabs.index(" " + constant + " ="):]
                self.assertIn(f'withTabsBefore(new ResourceLocation(MetalCore.MOD_ID, "{previous}"))', section.split(".build()", 1)[0])

    def test_pressed_metal_plates_no_longer_have_crafting_table_placeholder_recipes(self):
        old_out, old_java = generate_catalog.OUT, generate_catalog.JAVA
        try:
            with tempfile.TemporaryDirectory() as temp:
                root = Path(temp)
                generate_catalog.OUT = root / "resources"
                generate_catalog.JAVA = root / "java" / "GeneratedCatalog.java"
                generate_catalog.gen_resources(generate_catalog.make_catalog())
                recipes = generate_catalog.OUT / "data/metalcore/recipes"
                for metal in ("iron", "tin"):
                    with self.subTest(metal=metal):
                        self.assertFalse((recipes / f"{metal}_plate.json").exists())
        finally:
            generate_catalog.OUT, generate_catalog.JAVA = old_out, old_java

    def test_material_items_use_vanilla_generated_models_without_display_overrides(self):
        old_out, old_java = generate_catalog.OUT, generate_catalog.JAVA
        try:
            with tempfile.TemporaryDirectory() as temp:
                root = Path(temp)
                generate_catalog.OUT = root / "resources"
                generate_catalog.JAVA = root / "java" / "GeneratedCatalog.java"
                generate_catalog.gen_resources(generate_catalog.make_catalog())
                model_dir = generate_catalog.OUT / "assets/metalcore/models/item"
                for item_id in (
                    "iron_dust", "amethyst_crystal", "iron_plate",
                ):
                    with self.subTest(item=item_id):
                        model = json.loads((model_dir / f"{item_id}.json").read_text(encoding="utf-8"))
                        self.assertEqual(model, {
                            "parent": "minecraft:item/generated",
                            "textures": {"layer0": f"metalcore:item/{item_id}"},
                        })
                        self.assertNotIn("display", model)
                        self.assertNotIn("elements", model)
        finally:
            generate_catalog.OUT, generate_catalog.JAVA = old_out, old_java

    def test_metal_tools_use_vanilla_handheld_parent(self):
        old_out, old_java = generate_catalog.OUT, generate_catalog.JAVA
        try:
            with tempfile.TemporaryDirectory() as temp:
                root = Path(temp)
                generate_catalog.OUT = root / "resources"
                generate_catalog.JAVA = root / "java" / "GeneratedCatalog.java"
                generate_catalog.gen_resources(generate_catalog.make_catalog())
                model_dir = generate_catalog.OUT / "assets/metalcore/models/item"
                for item_id in ("iron_sword", "iron_pickaxe", "iron_axe", "iron_shovel", "iron_hoe"):
                    with self.subTest(item=item_id):
                        model = json.loads((model_dir / f"{item_id}.json").read_text(encoding="utf-8"))
                        self.assertEqual(model["parent"], "minecraft:item/handheld")
                        self.assertNotIn("display", model)
        finally:
            generate_catalog.OUT, generate_catalog.JAVA = old_out, old_java

    def test_alloy_tab_contains_alloy_items_and_plates(self):
        section = self.section("ALLOYS", "MELEE_WEAPONS")
        self.assertIn('o.accept(ModItems.get(id + "_alloy").get())', section)
        self.assertIn('o.accept(ModItems.get(id + "_alloy_plate").get())', section)
        self.assertIn('register(m+"_alloy_plate")', self.items)

    def test_melee_weapons_have_a_dedicated_tab(self):
        section = self.section("MELEE_WEAPONS", "RANGED_WEAPONS")
        self.assertIn('register("melee_weapons"', section)
        self.assertIn('m + "_sword"', section)
        for forbidden in ('"_helmet"', '"_pickaxe"', 'get("bolt")'):
            self.assertNotIn(forbidden, section)

    def test_armor_has_a_dedicated_tab(self):
        section = self.section("ARMOR", "AMMUNITION")
        self.assertIn('register("armor"', section)
        for part in ("helmet", "chestplate", "leggings", "boots"):
            self.assertIn('m + "_" + part', section)
            self.assertIn('"' + part + '"', section)

    def test_tools_have_a_dedicated_tab(self):
        section = self.section("TOOLS", "ARMOR")
        self.assertIn('register("tools"', section)
        for part in ("pickaxe", "axe", "shovel", "hoe"):
            self.assertIn('"' + part + '"', section)

    def test_bolts_have_a_dedicated_ammunition_tab(self):
        section = self.section("AMMUNITION", "ENCHANTMENT_BOOKS")
        self.assertIn('register("ammunition"', section)
        self.assertIn('get("bolt")', section)

    def test_ak47_is_registered_as_a_single_stack_item(self):
        self.assertIn('register("ak47",()->new Item(new Item.Properties().stacksTo(1)));', self.items)

    def test_ak47_has_a_dedicated_firearms_tab_after_ammunition(self):
        section = self.section("RANGED_WEAPONS", "TOOLS")
        self.assertIn('register("ranged_weapons"', section)
        self.assertIn('get("ak47")', section)
        self.assertIn("Items.BOW", section)
        self.assertIn("Items.CROSSBOW", section)
        self.assertIn('new ItemStack(ModItems.get("ak47").get())', section)

    def test_ak47_uses_the_user_blockbench_model_and_embedded_texture(self):
        model_dir = ROOT / "src/main/resources/assets/metalcore/models/item"
        model_path = model_dir / "ak47.json"
        source_path = ROOT / "assets/reference/ak47/ak47.bbmodel"
        texture_path = ROOT / "src/main/resources/assets/metalcore/textures/item/ak47.png"
        self.assertTrue(source_path.is_file())
        source = json.loads(source_path.read_text(encoding="utf-8"))
        self.assertEqual(source["meta"]["model_format"], "java_block")
        self.assertEqual(source["resolution"], {"width": 32, "height": 32})
        self.assertEqual(len(source["elements"]), 31)
        self.assertTrue(source["textures"][0]["source"].startswith("data:image/png;base64,"))
        model = json.loads(model_path.read_text(encoding="utf-8"))
        self.assertEqual(model["texture_size"], [32, 32])
        self.assertEqual(len(model["elements"]), 31)
        self.assertEqual(model["textures"]["0"], "metalcore:item/ak47")
        self.assertEqual(model["textures"]["particle"], "metalcore:item/ak47")
        self.assertTrue({"gui", "firstperson_righthand", "thirdperson_righthand"}.issubset(model["display"]))
        self.assertFalse((model_dir / "ak47.obj").exists())
        self.assertFalse((model_dir / "ak47.mtl").exists())
        self.assertFalse((model_dir / "ak47.obj.gz").exists())
        with Image.open(texture_path) as image:
            self.assertEqual(image.size, (32, 32))
            image.verify()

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
                    "itemGroup.metalcore.ranged_weapons",
                }
                self.assertTrue(keys.issubset(en.keys()))
                self.assertTrue(keys.issubset(ru.keys()))
                self.assertEqual(len({en[k] for k in keys}), 5)
                self.assertEqual(len({ru[k] for k in keys}), 5)
                self.assertEqual(en["itemGroup.metalcore.ranged_weapons"], "Arcon | Ranged Weapons")
                self.assertEqual(ru["itemGroup.metalcore.ranged_weapons"], "Arcon | Оружие дальнего боя")
                self.assertEqual(en["item.metalcore.ak47"], "AK-47")
                self.assertEqual(ru["item.metalcore.ak47"], "АК-47")
        finally:
            generate_catalog.OUT, generate_catalog.JAVA = old_out, old_java


    def test_vanilla_iron_copper_gold_ingots_are_not_registered_by_arcon(self):
        for ident in ("iron", "copper", "gold"):
            with self.subTest(metal=ident):
                self.assertIn('if (!vanillaBase) { register("raw_"+m+"_chunk"); register(m+"_ingot"); register(m+"_nugget"); }', self.items)
                self.assertNotIn(f'register("{ident}_ingot")', self.items)
                self.assertNotIn(f'register("{ident}_nugget")', self.items)
                self.assertNotIn(f'register("raw_{ident}_chunk")', self.items)
                self.assertNotIn(f'ModItems.get("{ident}_ingot")', self.tabs)
                self.assertNotIn(f'ModItems.get("{ident}_nugget")', self.tabs)
                self.assertNotIn(f'ModItems.get("raw_{ident}_chunk")', self.tabs)


if __name__ == "__main__":
    unittest.main()


    def test_vanilla_base_metal_duplicates_are_not_generated_but_dust_and_pressed_plates_remain(self):
        old_out, old_java = generate_catalog.OUT, generate_catalog.JAVA
        try:
            with tempfile.TemporaryDirectory() as temp:
                root = Path(temp)
                generate_catalog.OUT = root / "resources"
                generate_catalog.JAVA = root / "java" / "GeneratedCatalog.java"
                generate_catalog.gen_resources(generate_catalog.make_catalog())
                resources = generate_catalog.OUT
                generated_java = generate_catalog.JAVA.read_text(encoding="utf-8")
                for ident in ("iron", "copper", "gold"):
                    with self.subTest(metal=ident):
                        for item in (f"raw_{ident}_chunk", f"{ident}_ingot", f"{ident}_nugget"):
                            self.assertFalse((resources / f"assets/metalcore/models/item/{item}.json").exists(), item)
                        for recipe in (
                            f"{ident}_ore_smelting.json", f"{ident}_raw_chunk_smelting.json",
                            f"{ident}_raw_chunk_blasting.json", f"{ident}_ingot_to_nuggets.json",
                            f"{ident}_nuggets_to_ingot.json", f"{ident}_ingots_to_block.json",
                            f"{ident}_block_to_ingots.json",
                        ):
                            self.assertFalse((resources / f"data/metalcore/recipes/{recipe}").exists(), recipe)
                        for block in (f"{ident}_ore", f"{ident}_block"):
                            self.assertFalse((resources / f"assets/metalcore/models/block/{block}.json").exists(), block)
                            self.assertFalse((resources / f"data/metalcore/loot_tables/blocks/{block}.json").exists(), block)
                            self.assertNotIn(f'"{block}"', generated_java)
                        self.assertTrue((resources / f"assets/metalcore/models/item/{ident}_dust.json").exists())
                        self.assertTrue((resources / f"assets/metalcore/models/item/{ident}_plate.json").exists())
                        self.assertTrue((resources / f"data/metalcore/recipes/{ident}_dust.json").exists())
                        self.assertTrue((resources / f"data/metalcore/recipes/press/{ident}_plate.json").exists())
                        plate_recipe = json.loads((resources / f"data/metalcore/recipes/press/{ident}_plate.json").read_text(encoding="utf-8"))
                        self.assertTrue(all(x == {"item": f"minecraft:{ident}_ingot"} for x in plate_recipe["ingredients"]))
                        dust_recipe = json.loads((resources / f"data/metalcore/recipes/{ident}_dust.json").read_text(encoding="utf-8"))
                        self.assertEqual(dust_recipe["ingredients"], [{"item": f"minecraft:{ident}_ingot"}])
        finally:
            generate_catalog.OUT, generate_catalog.JAVA = old_out, old_java
