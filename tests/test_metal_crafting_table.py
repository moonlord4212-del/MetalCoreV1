import json
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
JAVA = ROOT / "src/main/java/com/metalcore"


def source(name):
    path = JAVA / name
    return path.read_text(encoding="utf-8") if path.exists() else ""


class MetalCraftingTableRegistrationTests(unittest.TestCase):
    def test_block_entity_menu_and_screen_are_registered(self):
        blocks = source("ModBlocks.java")
        entities = source("ModBlockEntities.java")
        menus = source("ModMenuTypes.java")
        client = source("ArconClientEvents.java")
        self.assertIn('registerCustom("metal_crafting_table", MetalCraftingTableBlock::new)', blocks)
        self.assertIn("MetalCraftingTableBlockEntity::new", entities)
        self.assertIn("ModBlocks.METAL_CRAFTING_TABLE.get()", entities)
        self.assertIn('register("metal_crafting_table"', menus)
        self.assertIn("MenuScreens.register(ModMenuTypes.METAL_CRAFTING_TABLE.get(), MetalCraftingTableScreen::new)", client)

    def test_table_is_in_existing_industrial_creative_tab(self):
        tabs = source("ModCreativeTabs.java")
        industrial = tabs.split("INDUSTRIAL_BLOCKS", 1)[1].split("PIPES", 1)[0]
        self.assertIn('ModItems.get("metal_crafting_table")', industrial)

    def test_grid_is_a_persistent_three_by_three_crafting_container(self):
        entity = source("MetalCraftingTableBlockEntity.java")
        for expected in (
            "extends BlockEntity implements net.minecraft.world.MenuProvider",
            "extends SimpleContainer implements CraftingContainer",
            "public int getWidth()",
            "public int getHeight()",
            'tag.putInt("MetalCraftingTableLogicVersion", SAVE_LOGIC_VERSION)',
            'tag.put("Items", items)',
            'tag.getList("Items", Tag.TAG_COMPOUND)',
            "getInventoryForDrops()",
        ):
            with self.subTest(expected=expected):
                self.assertIn(expected, entity)

    def test_closing_menu_does_not_clear_grid_and_block_break_drops_contents(self):
        block = source("MetalCraftingTableBlock.java")
        menu = source("MetalCraftingTableMenu.java")
        self.assertIn("dropContents(level, pos, table.getInventoryForDrops())", block)
        self.assertIn("table.removeMenu(this)", menu)
        self.assertIn("table.addMenu(this)", menu)
        self.assertNotIn("clearContent()", menu)

    def test_menu_uses_general_crafting_recipes_and_vanilla_remainders(self):
        menu = source("MetalCraftingTableMenu.java")
        for expected in (
            "RecipeType.CRAFTING",
            "getRecipesFor(RecipeType.CRAFTING, craftingGrid, level)",
            "currentRecipe.assemble(craftingGrid, level.registryAccess())",
            "recipe.getRemainingItems(craftingGrid)",
            "player.awardRecipes(List.of(recipe))",
            "player.getInventory().add(remainder)",
            "player.drop(remainder, false)",
        ):
            with self.subTest(expected=expected):
                self.assertIn(expected, menu)
        self.assertIn("extends SimpleContainer implements CraftingContainer", source("MetalCraftingTableBlockEntity.java"))

    def test_press_machine_recipes_are_not_crafting_table_recipes(self):
        press = source("PressRecipe.java")
        self.assertIn("container instanceof PressBlockEntity.PressInputContainer", press)
        self.assertNotIn("MetalCraftingTable", press)

    def test_gui_uses_vanilla_crafting_table_geometry(self):
        menu = source("MetalCraftingTableMenu.java")
        screen = source("MetalCraftingTableScreen.java")
        for expected in ("30 + (slot % 3) * 18", "17 + (slot / 3) * 18", "124, 35",
                         "84 + row * 18", "8 + column * 18, 142"):
            with self.subTest(expected=expected):
                self.assertIn(expected, menu)
        self.assertIn("imageWidth = 176", screen)
        self.assertIn("imageHeight = 166", screen)
        self.assertIn("textures/gui/container/crafting_table.png", screen)


class MetalCraftingTableGeneratedResourceTests(unittest.TestCase):
    def test_recipe_and_block_resources_are_generated_from_the_catalogue_pipeline(self):
        import sys
        sys.path.insert(0, str(ROOT / "scripts"))
        import generate_catalog

        old_out, old_java = generate_catalog.OUT, generate_catalog.JAVA
        try:
            with tempfile.TemporaryDirectory() as temp:
                root = Path(temp)
                generate_catalog.OUT = root / "resources"
                generate_catalog.JAVA = root / "java" / "GeneratedCatalog.java"
                generate_catalog.gen_resources(generate_catalog.make_catalog())

                recipe = json.loads((generate_catalog.OUT / "data/metalcore/recipes/metal_crafting_table.json").read_text(encoding="utf-8"))
                self.assertEqual(recipe["pattern"], ["PPP", "PWP", "PPP"])
                self.assertEqual(recipe["key"]["P"]["item"], "metalcore:iron_plate")
                self.assertEqual(recipe["key"]["W"]["item"], "minecraft:crafting_table")
                self.assertEqual(recipe["result"]["item"], "metalcore:metal_crafting_table")

                assets = generate_catalog.OUT / "assets/metalcore"
                state = json.loads((assets / "blockstates/metal_crafting_table.json").read_text(encoding="utf-8"))
                self.assertEqual(set(state["variants"]), {
                    "facing=north", "facing=east", "facing=south", "facing=west"
                })
                model = json.loads((assets / "models/block/metal_crafting_table.json").read_text(encoding="utf-8"))
                self.assertEqual(model["textures"]["all"], "metalcore:block/press_side")
                loot = json.loads((generate_catalog.OUT / "data/metalcore/loot_tables/blocks/metal_crafting_table.json").read_text(encoding="utf-8"))
                self.assertEqual(loot["pools"][0]["entries"][0]["name"], "metalcore:metal_crafting_table")
        finally:
            generate_catalog.OUT, generate_catalog.JAVA = old_out, old_java


if __name__ == "__main__":
    unittest.main()
