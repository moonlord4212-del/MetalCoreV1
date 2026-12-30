import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
JAVA = ROOT / "src/main/java/com/metalcore"
RESOURCES = ROOT / "src/main/resources"


def source(name):
    path = JAVA / name
    return path.read_text(encoding="utf-8") if path.exists() else ""


class WeaponStationRegistrationTests(unittest.TestCase):
    def test_station_has_a_typed_block_and_block_entity_registration(self):
        blocks = source("ModBlocks.java")
        entities = source("ModBlockEntities.java")
        self.assertIn('WEAPON_STATION = registerCustom("weapon_station", WeaponStationBlock::new)', blocks)
        self.assertIn("WeaponStationBlockEntity::new", entities)
        self.assertIn("ModBlocks.WEAPON_STATION.get()", entities)

    def test_seven_single_stack_blueprints_are_registered_and_creative_accessible(self):
        items = source("ModItems.java")
        tabs = source("ModCreativeTabs.java")
        for category in ("pistol", "smg", "rifle", "sniper", "shotgun", "chemical", "machinegun"):
            with self.subTest(category=category):
                self.assertIn(category, items)
                self.assertIn(category, tabs)
        self.assertIn('category + "_blueprint"', items)
        self.assertIn('category + "_blueprint"', tabs)
        self.assertIn('ModItems.get("weapon_station")', tabs)

    def test_station_persists_inventory_unlocks_and_selected_category(self):
        entity = source("WeaponStationBlockEntity.java")
        for expected in (
            "STATION_LOGIC_VERSION",
            'tag.put("Inventory", inventory.serializeNBT())',
            'tag.putInt("UnlockedCategories", unlockedMask)',
            'tag.putInt("SelectedCategory", selectedCategory)',
            'tag.getInt("UnlockedCategories")',
            "getInventoryForDrops()",
            "processBlueprintSlot",
        ):
            with self.subTest(expected=expected):
                self.assertIn(expected, entity)

    def test_only_matching_unlocked_blueprint_is_consumed_and_components_remain_generic(self):
        entity = source("WeaponStationBlockEntity.java")
        menu = source("WeaponStationMenu.java")
        self.assertIn("isBlueprint(ItemStack", entity)
        self.assertIn("isBlueprintForCategory", menu)
        self.assertIn("!isBlueprint(stack)", entity)
        self.assertIn("unlockedMask", entity)
        self.assertIn("extractItem(0, 1, false)", entity)

    def test_station_models_use_only_packaged_arcon_textures(self):
        generator = (ROOT / "scripts/generate_catalog.py").read_text(encoding="utf-8")
        self.assertIn('"metalcore:block/press_side"', generator)
        self.assertIn('"metalcore:item/weapon_blueprint"', generator)
        self.assertIn('weapon_blueprint.png', generator)

    def test_station_block_drops_components_and_loot_preserves_unlock_bitmask(self):
        block = source("WeaponStationBlock.java")
        generator = (ROOT / "scripts/generate_catalog.py").read_text(encoding="utf-8")
        self.assertIn("dropContents", block)
        self.assertIn("BlockEntityTag.UnlockedCategories", generator)
        self.assertIn("weapon_station.json", generator)

    def test_no_weapon_recipe_or_module_semantics_are_added(self):
        entity = source("WeaponStationBlockEntity.java")
        screen = source("WeaponStationScreen.java")
        self.assertNotIn("ak47", entity.lower())
        self.assertIn("СБОРКА НЕДОСТУПНА", screen)
        self.assertIn("modules are not implemented", screen.lower())


class WeaponStationGuiTests(unittest.TestCase):
    def test_all_seven_category_slot_layouts_match_the_supplied_coordinates(self):
        menu = source("WeaponStationMenu.java")
        expected = (
            "96,22,122,42,182,40,66,66,108,80",
            "48,44,114,46,195,46,84,80,144,80",
            "119,22,44,50,119,46,198,42,86,80,148,80",
            "108,24,46,54,108,46,196,45,76,80,122,80",
            "40,52,108,44,196,38,150,64,182,78",
            "76,38,120,56,194,56,110,82,156,80",
            "112,22,44,52,112,44,196,42,72,80,122,72",
        )
        for layout in expected:
            with self.subTest(layout=layout):
                self.assertIn(layout, menu)

    def test_menu_uses_blueprint_slot_and_inventory_positions(self):
        menu = source("WeaponStationMenu.java")
        for expected in ("121, 48", "50 + col * 18", "151 + row * 18", "213", "ContainerData"):
            with self.subTest(expected=expected):
                self.assertIn(expected, menu)

    def test_screen_uses_230_by_236_layout_and_disables_weapon_creation(self):
        screen = source("WeaponStationScreen.java")
        for expected in (
            "imageWidth = 230",
            "imageHeight = 236",
            "ВСТАВЬТЕ ЧЕРТЁЖ",
            "СБОРКА НЕДОСТУПНА",
            "CREATE_BUTTON_X = 162",
            "CREATE_BUTTON_Y = 110",
            "CREATE_BUTTON_WIDTH = 58",
            "RESULT_X = 38",
            "RESULT_Y = 107",
        ):
            with self.subTest(expected=expected):
                self.assertIn(expected, screen)

    def test_screen_and_menu_are_registered(self):
        menu_types = source("ModMenuTypes.java")
        client = source("ArconClientEvents.java")
        self.assertIn('register("weapon_station"', menu_types)
        self.assertIn("MenuScreens.register(ModMenuTypes.WEAPON_STATION.get(), WeaponStationScreen::new)", client)


if __name__ == "__main__":
    unittest.main()
