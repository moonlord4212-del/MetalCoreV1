import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TABS_PATH = ROOT / "src/main/java/com/metalcore/ModCreativeTabs.java"
GENERATOR_PATH = ROOT / "scripts/generate_catalog.py"


class ArconCreativeTabLayoutTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tabs = TABS_PATH.read_text(encoding="utf-8")
        cls.generator = GENERATOR_PATH.read_text(encoding="utf-8")

    def tab_section(self, constant):
        marker = f"public static final RegistryObject<CreativeModeTab> {constant} ="
        start = self.tabs.index(marker)
        next_start = self.tabs.find(
            "public static final RegistryObject<CreativeModeTab>", start + len(marker)
        )
        return self.tabs[start:] if next_start == -1 else self.tabs[start:next_start]

    def test_all_custom_tabs_follow_the_approved_order(self):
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
        for constant, following in ordered:
            with self.subTest(tab=constant):
                section = self.tab_section(constant)
                self.assertIn(
                    f'withTabsBefore(new ResourceLocation(MetalCore.MOD_ID, "{following}"))',
                    section,
                )
        books = self.tab_section("ENCHANTMENT_BOOKS")
        self.assertIn('register("enchantment_books"', books)
        self.assertNotIn(".withTabsBefore(", books)

    def test_exact_twelve_tabs_exist_and_firearms_tab_is_removed(self):
        expected_ids = (
            "ores", "ingots", "dust", "crystals", "blocks", "alloys",
            "melee_weapons", "ranged_weapons", "tools", "armor",
            "ammunition", "enchantment_books",
        )
        for tab_id in expected_ids:
            with self.subTest(tab=tab_id):
                self.assertIn(f'register("{tab_id}"', self.tabs)
        self.assertNotIn('register("firearms"', self.tabs)
        self.assertNotIn("FIREARMS", self.tabs)

    def test_melee_and_ranged_tabs_have_the_approved_icons_and_contents(self):
        melee = self.tab_section("MELEE_WEAPONS")
        self.assertIn('new ItemStack(ModItems.get(GeneratedCatalog.METALS.get(0) + "_sword").get())', melee)
        self.assertIn('m + "_sword"', melee)

        ranged = self.tab_section("RANGED_WEAPONS")
        self.assertIn('new ItemStack(ModItems.get("ak47").get())', ranged)
        self.assertIn('ModItems.get("ak47").get()', ranged)
        self.assertIn("Items.BOW", ranged)
        self.assertIn("Items.CROSSBOW", ranged)

    def test_ammunition_tab_contains_existing_arrows_and_bolts_in_one_place(self):
        ammo = self.tab_section("AMMUNITION")
        for item in ("Items.ARROW", "Items.SPECTRAL_ARROW", "Items.TIPPED_ARROW"):
            with self.subTest(item=item):
                self.assertIn(f"o.accept({item})", ammo)
        self.assertIn('o.accept(ModItems.get("bolt").get())', ammo)
        self.assertNotIn("get(\"ak47\")", ammo)

    def test_generator_localizes_ranged_weapons_and_removes_firearms_label(self):
        self.assertIn('"itemGroup.metalcore.ranged_weapons"', self.generator)
        self.assertNotIn('"itemGroup.metalcore.firearms"', self.generator)
        self.assertIn('"Arcon | Ranged Weapons"', self.generator)
        self.assertIn('"Arcon | Оружие дальнего боя"', self.generator)


if __name__ == "__main__":
    unittest.main()
