import hashlib
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
JAVA = ROOT / "src/main/java/com/metalcore"
ASSETS = ROOT / "assets/reference/industrial"

PRESS_ASSET_SHA256 = {
    "press_front.png": "4b0923ea1719112dae6e31628381c584408fac212c04a7d494376aa6ddebabbd",
    "press_side.png": "3a8210560de78aa63916c7ac0524b399a67d392fea48ff3e01e8279882f47be7",
    "press_top.png": "c436a3bdd8a3ddaca120a73e467a67ec9963a91e7a8bd0ee62fd3103d4d9338d",
    "press_back.png": "6df567ca7f78cb779aa7322149c63a7ca594e5ac1da407b453e522bcdbbdc6f1",
    "press_panel.png": "076134266b0205924ff6843c1b97bc746fe72b19afe1e5e4e6642d6b25ae8ef6",
    "press_arrow_full.png": "a89e24faf1a5e0077345c28c7e0aa812799dc0a698dda596dfc9d6ea14cf0980",
    "press_energy_fill.png": "7428890d7c07fdf4dfded6b48e0ec395f83753dd3f0a738f3c16d6c93f9be3fc",
}


class ArconPressTests(unittest.TestCase):
    def test_all_seven_press_assets_are_preserved_byte_for_byte(self):
        for name, expected_hash in PRESS_ASSET_SHA256.items():
            with self.subTest(asset=name):
                path = ASSETS / name
                self.assertTrue(path.is_file(), f"missing supplied press asset: {name}")
                self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), expected_hash)

    def test_press_block_is_registered_and_added_to_existing_industrial_tab(self):
        blocks = (JAVA / "ModBlocks.java").read_text(encoding="utf-8")
        tabs = (JAVA / "ModCreativeTabs.java").read_text(encoding="utf-8")
        self.assertIn('registerCustom("press", PressBlock::new)', blocks)
        industrial = tabs.split("INDUSTRIAL_BLOCKS", 1)[1].split("PIPES", 1)[0]
        self.assertIn('ModItems.get("press")', industrial)
        self.assertNotIn('register("press"', tabs)

    def test_press_faces_player_on_placement_and_accepts_only_rear_energy_cable(self):
        block = (JAVA / "PressBlock.java").read_text(encoding="utf-8")
        entity = (JAVA / "PressBlockEntity.java").read_text(encoding="utf-8")
        self.assertIn("HORIZONTAL_FACING", block)
        self.assertIn("context.getHorizontalDirection().getOpposite()", block)
        self.assertIn("NetworkHooks.openScreen", block)
        self.assertIn("ForgeCapabilities.ENERGY", entity)
        self.assertIn('ModBlocks.get("energy_cable")', entity)
        self.assertIn("getOpposite()", entity)
        self.assertIn("rear", entity.lower())

    def test_press_energy_and_processing_balance_match_the_accepted_specification(self):
        entity = (JAVA / "PressBlockEntity.java").read_text(encoding="utf-8")
        for expected in (
            "ENERGY_CAPACITY = 1200",
            "ENERGY_PER_TICK = 4",
            "PROCESSING_TICKS = 240",
            "new ItemStackHandler(10)",
            "level.isClientSide",
            "saveAdditional",
            "load(CompoundTag",
            "setChanged()",
        ):
            with self.subTest(expected=expected):
                self.assertIn(expected, entity)

    def test_press_menu_uses_exact_3x3_and_output_slot_coordinates(self):
        menu = (JAVA / "PressMenu.java").read_text(encoding="utf-8")
        self.assertIn("30+col*18", menu)
        self.assertIn("24+row*18", menu)
        self.assertIn("122,34", menu)
        self.assertIn("addDataSlots", menu)
        self.assertIn("quickMoveStack", menu)

    def test_press_screen_uses_supplied_panel_progress_and_energy_textures(self):
        screen = (JAVA / "PressScreen.java").read_text(encoding="utf-8")
        self.assertIn("PANEL_WIDTH=176", screen)
        self.assertIn("PANEL_HEIGHT=86", screen)
        self.assertIn("press_panel.png", screen)
        self.assertIn("press_arrow_full.png", screen)
        self.assertIn("press_energy_fill.png", screen)
        self.assertIn("progress", screen.lower())
        self.assertIn("energy", screen.lower())
        self.assertIn("MenuScreens.register(ModMenuTypes.PRESS", (JAVA / "ArconClientEvents.java").read_text(encoding="utf-8"))

    def test_energy_cable_connects_to_press_only_at_its_rear_face(self):
        cable = (JAVA / "EnergyCableBlock.java").read_text(encoding="utf-8")
        self.assertIn('neighbor.is(ModBlocks.get("press").get())', cable)
        self.assertIn("neighbor.hasProperty(PressBlock.FACING)", cable)
        self.assertIn("neighbor.getValue(PressBlock.FACING) == direction", cable)

    def test_press_assets_are_generated_into_metalcore_namespace(self):
        generator = (ROOT / "scripts/generate_catalog.py").read_text(encoding="utf-8")
        self.assertIn('"press_front.png"', generator)
        self.assertIn('"press_panel.png"', generator)
        self.assertIn('"press_arrow_full.png"', generator)
        self.assertIn('"press_energy_fill.png"', generator)
        self.assertIn("assets/metalcore/textures/gui", generator)
        self.assertIn("assets/metalcore/models/block/press.json", generator)
        self.assertIn("assets/metalcore/blockstates/press.json", generator)
        self.assertIn('"uv":[0,0,16,16]', generator)

    def test_press_is_part_of_existing_fourteenth_creative_tab_without_new_tab(self):
        tabs = (JAVA / "ModCreativeTabs.java").read_text(encoding="utf-8")
        self.assertEqual(tabs.count('CREATIVE_TABS.register('), 14)
        industrial = tabs.split("INDUSTRIAL_BLOCKS", 1)[1].split("PIPES", 1)[0]
        self.assertIn('ModItems.get("coal_generator")', industrial)
        self.assertIn('ModItems.get("press")', industrial)


    def test_press_output_slot_rejects_external_item_insertion(self):
        entity = (JAVA / "PressBlockEntity.java").read_text(encoding="utf-8")
        handler = entity.split("private final ItemStackHandler inventory", 1)[1].split("};", 1)[0]
        self.assertIn("if (slot == OUTPUT_SLOT) return false;", handler)


if __name__ == "__main__":
    unittest.main()
